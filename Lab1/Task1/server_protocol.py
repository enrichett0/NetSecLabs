import socket
import threading

HOST = "0.0.0.0"
PORT = 9001
store = {}
lock = threading.Lock()


def handle_client(conn):
    with conn, conn.makefile("r", encoding="ascii", newline="\n") as f_in:
        for line in f_in:
            if line.endswith("\n"):
                line = line[:-1]
            if not line:
                continue

            parts = line.split(" ", 1)
            cmd = parts[0].upper()
            res = "ERR"

            if cmd == "PING":
                res = "PONG"
            elif cmd == "ECHO":
                if len(parts) > 1:
                    res = parts[1]
            elif cmd == "SET":
                if len(parts) > 1:
                    sub = parts[1].split(" ", 1)
                    if len(sub) == 2 and " " not in sub[0]:
                        with lock:
                            store[sub[0]] = sub[1]
                        res = "OK"
            elif cmd == "GET":
                if len(parts) > 1:
                    key = parts[1]
                    if " " not in key:
                        with lock:
                            res = store.get(key, "NOT_FOUND")

            conn.sendall((res + "\n").encode("ascii"))


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"TCP server listening on {HOST}:{PORT}")

    while True:
        conn, _ = server.accept()
        threading.Thread(target=handle_client, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()
