import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

last_token = ""
lock = threading.Lock()


class DualHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_text(self, status, text="", content_type="text/plain"):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    def _read_exact(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.rfile.read(n - len(buf))
            if not chunk:
                raise EOFError("Connection closed early")
            buf.extend(chunk)
        return bytes(buf)

    def _read_body(self):
        transfer_encoding = self.headers.get("Transfer-Encoding", "").lower()
        if "chunked" in transfer_encoding:
            chunks = bytearray()
            while True:
                line = self.rfile.readline()
                if not line:
                    raise EOFError("Unexpected EOF in chunked body")
                size = int(line.split(b";", 1)[0].strip(), 16)
                if size == 0:
                    while True:
                        trailer = self.rfile.readline()
                        if not trailer or trailer in (b"\r\n", b"\n"):
                            break
                    break
                chunks.extend(self._read_exact(size))
                self.rfile.readline()
            return bytes(chunks).decode("utf-8")

        length = int(self.headers.get("Content-Length", 0))
        if length < 0:
            raise ValueError("Negative Content-Length")
        return self._read_exact(length).decode("utf-8")

    def do_HEAD(self):
        port = self.server.server_port
        path = urllib.parse.urlparse(self.path).path
        if port == 8080 and path == "/":
            self._send_text(200, "")
        else:
            self._send_text(404, "")

    def do_GET(self):
        port = self.server.server_port
        path = urllib.parse.urlparse(self.path).path

        if port == 8080:
            if path == "/":
                self._send_text(200, "")
            else:
                self._send_text(404, "")
        elif port == 8090:
            if path == "/claim":
                with lock:
                    token = last_token
                self._send_text(200, token)
            else:
                self._send_text(404, "")

    def do_POST(self):
        global last_token
        port = self.server.server_port
        path = urllib.parse.urlparse(self.path).path

        if port == 8080 and path == "/claim":
            try:
                body = self._read_body()
            except Exception:
                self._send_text(400, "")
                return

            with lock:
                last_token = body
            self._send_text(200, "")
        else:
            self._send_text(404, "")


def start_server(host, port):
    server = ThreadingHTTPServer((host, port), DualHTTPHandler)
    print(f"Listening on {host}:{port}")
    server.serve_forever()


def main():
    t = threading.Thread(target=start_server, args=("127.0.0.1", 8080), daemon=True)
    t.start()
    start_server("0.0.0.0", 8090)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
