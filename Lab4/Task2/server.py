import socket
import struct
import zlib

HOST = "0.0.0.0"
PORT = 9101
KEY = bytes.fromhex("8433dc89c21679e9d9b532")
CMD_HANDLE = 0x0025
UNLOCK_OPCODE = 0x01
START_COUNTER = 373


def xor_bytes(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def build_frame(opcode, counter, challenge):
    body = struct.pack("<BH", opcode, counter) + challenge
    crc = zlib.crc32(body) & 0xFFFFFFFF
    plain = body + struct.pack("<I", crc)
    return xor_bytes(plain, KEY)


def parse_frame(enc):
    plain = xor_bytes(enc, KEY)
    status, counter = struct.unpack("<BH", plain[:3])
    challenge = plain[3:7]
    crc_recv = struct.unpack("<I", plain[7:11])[0]
    crc_ok = crc_recv == (zlib.crc32(plain[:7]) & 0xFFFFFFFF)
    return status, counter, challenge, crc_ok


def handle_connection(conn, counter):
    conn.settimeout(10.0)
    reader = conn.makefile("r", encoding="utf-8", errors="replace")

    line = reader.readline().strip()
    if not line:
        return counter
    print("<-", line)

    parts = line.split()
    if len(parts) != 3 or parts[0].upper() != "NOTIFY":
        return counter

    challenge = bytes.fromhex(parts[2])
    frame = build_frame(UNLOCK_OPCODE, counter, challenge)
    msg = f"WRITE 0x{CMD_HANDLE:04x} {frame.hex()}\n"
    conn.sendall(msg.encode("ascii"))
    print("->", msg.strip())

    reply = reader.readline().strip()
    if reply:
        print("<-", reply)
        rparts = reply.split()
        if len(rparts) == 3 and rparts[0].upper() == "NOTIFY":
            status, st_cnt, st_chal, crc_ok = parse_frame(bytes.fromhex(rparts[2]))
            print(f"status=0x{status:02x} cnt={st_cnt} chal={st_chal.hex()} crc_ok={crc_ok}")

    return counter + 1


def main():
    counter = START_COUNTER
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((HOST, PORT))
        srv.listen(5)
        print(f"Listening on {HOST}:{PORT} (counter={counter})")
        try:
            while True:
                conn, _ = srv.accept()
                with conn:
                    counter = handle_connection(conn, counter)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
