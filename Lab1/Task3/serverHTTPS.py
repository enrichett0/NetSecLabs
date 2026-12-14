import json
import secrets
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sessions = {}
lock = threading.Lock()


class SecureHTTPHandler(BaseHTTPRequestHandler):
    def get_session_cookie(self):
        cookie_header = self.headers.get("Cookie")
        if cookie_header:
            for item in cookie_header.split(";"):
                item = item.strip()
                if item.startswith("session_id="):
                    return item[len("session_id="):]
        return None

    def do_GET(self):
        port = self.server.server_port

        if port == 8443:
            if self.path == "/":
                self.send_response(200)
                self.end_headers()
            elif self.path == "/me":
                sid = self.get_session_cookie()
                user = None
                if sid:
                    with lock:
                        user = sessions.get(sid)

                if user:
                    body = json.dumps({"user": user}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(401)
                    self.end_headers()
            else:
                self.send_response(404)
                self.end_headers()

        elif port == 8444:
            if self.path == "/whoami":
                cert = self.connection.getpeercert()
                cn = "Unknown"
                for sub in cert.get("subject", ()):
                    for key, value in sub:
                        if key == "commonName":
                            cn = value
                            break

                body = cn.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

    def do_POST(self):
        port = self.server.server_port

        if port == 8443 and self.path == "/login":
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                data = json.loads(body)
            except Exception:
                self.send_response(400)
                self.end_headers()
                return

            if data.get("password") == "netsec":
                user = data.get("user", "unknown")
                sid = secrets.token_hex(16)
                with lock:
                    sessions[sid] = user

                self.send_response(200)
                self.send_header("Set-Cookie", f"session_id={sid}; Secure; HttpOnly")
                self.end_headers()
            else:
                self.send_response(401)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()


def start_server(port, context):
    server = ThreadingHTTPServer(("0.0.0.0", port), SecureHTTPHandler)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    print(f"TLS server listening on 0.0.0.0:{port}")
    server.serve_forever()


def main():
    ctx_8443 = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx_8443.load_cert_chain(certfile="server.crt", keyfile="server.key")

    ctx_8444 = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx_8444.load_cert_chain(certfile="server.crt", keyfile="server.key")
    ctx_8444.verify_mode = ssl.CERT_REQUIRED
    ctx_8444.load_verify_locations(cafile="ca.crt")

    t = threading.Thread(target=start_server, args=(8443, ctx_8443), daemon=True)
    t.start()
    start_server(8444, ctx_8444)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
