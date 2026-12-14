import os
import shutil
import struct
import subprocess
import sys
import zlib

PCAP_FILE = sys.argv[1] if len(sys.argv) > 1 else "capture-8.pcap"
DEFAULT_TSHARK = r"C:\Program Files\Wireshark\tshark.exe"


def find_tshark():
    path = shutil.which("tshark")
    if path:
        return path
    if os.path.isfile(DEFAULT_TSHARK):
        return DEFAULT_TSHARK
    raise FileNotFoundError("tshark not found")


def xor_bytes(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def load_sessions(pcap_path):
    cmd = [
        find_tshark(),
        "-r", pcap_path,
        "-Y", "btatt",
        "-T", "fields",
        "-E", "separator=\t",
        "-e", "btle.access_address",
        "-e", "btatt.opcode",
        "-e", "btatt.handle",
        "-e", "btatt.value",
    ]
    out = subprocess.check_output(cmd, text=True)

    sessions = {}
    order = []
    for line in out.splitlines():
        if not line.strip():
            continue
        parts = (line.split("\t") + ["", "", "", ""])[:4]
        aa = parts[0].strip().lower()
        opcode = parts[1].strip().lower()
        handle = parts[2].strip().lower()
        val = parts[3].strip().replace(":", "").lower()
        if not aa:
            continue
        if aa not in sessions:
            sessions[aa] = {"aa": aa}
            order.append(aa)
        if opcode == "0x0b" and handle == "0x002a" and val:
            sessions[aa]["counter"] = val
        elif opcode == "0x1b" and handle == "0x0022" and val:
            sessions[aa]["challenge"] = val
        elif opcode == "0x12" and handle == "0x0025" and val:
            sessions[aa]["cmd"] = val
        elif opcode == "0x1b" and handle == "0x0027" and val:
            sessions[aa]["status"] = val

    return [sessions[aa] for aa in order]


def main():
    sessions = load_sessions(PCAP_FILE)
    keys = set()
    max_counter = 0

    for s in sessions:
        read_cnt = struct.unpack("<H", bytes.fromhex(s["counter"]))[0]
        frame_cnt = read_cnt + 1
        max_counter = max(max_counter, frame_cnt)

        chal = bytes.fromhex(s["challenge"])
        cmd_enc = bytes.fromhex(s["cmd"])
        st_enc = bytes.fromhex(s["status"])

        st_body = struct.pack("<BH", 0x00, frame_cnt) + chal
        st_crc = zlib.crc32(st_body) & 0xFFFFFFFF
        st_plain = st_body + struct.pack("<I", st_crc)
        key = xor_bytes(st_enc, st_plain)
        keys.add(key.hex())

        cmd_plain = xor_bytes(cmd_enc, key)
        op, cnt = struct.unpack("<BH", cmd_plain[:3])
        crc_recv = struct.unpack("<I", cmd_plain[7:11])[0]
        crc_ok = crc_recv == (zlib.crc32(cmd_plain[:7]) & 0xFFFFFFFF)
        print(f"{s['aa']} | cnt={cnt} | op=0x{op:02x} | crc_ok={crc_ok} | key={key.hex()}")

    print("Unique keys:", keys)
    print("Next counter:", max_counter + 1)


if __name__ == "__main__":
    main()
