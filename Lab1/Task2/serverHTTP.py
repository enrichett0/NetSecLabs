import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

notes = {}
next_id = 1
lock = threading.Lock()


class HTTPHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload=None):
        self.send_response(status)
        if payload is not None:
            body_bytes = json.dumps(payload).encode("utf-8")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body_bytes)))
            self.end_headers()
            self.wfile.write(body_bytes)
        else:
            self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/":
            self.send_response(200)
            self.end_headers()
        elif path == "/echo":
            query = urllib.parse.parse_qs(parsed.query)
            msg = query.get("msg", [""])[0]
            self.send_json(200, {"msg": msg})
        elif path.startswith("/notes/"):
            id_str = path.split("/")[-1]
            if not id_str.isdigit():
                self.send_response(404)
                self.end_headers()
                return

            note_id = int(id_str)
            with lock:
                if note_id in notes:
                    self.send_json(200, {"id": note_id, "text": notes[note_id]})
                else:
                    self.send_response(404)
                    self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/notes":
            content_type = self.headers.get("Content-Type", "").split(";")[0].strip()
            if content_type != "application/json":
                self.send_response(415)
                self.end_headers()
                return

            try:
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length).decode("utf-8")
                data = json.loads(body)
            except (ValueError, json.JSONDecodeError):
                self.send_response(400)
                self.end_headers()
                return

            if not isinstance(data, dict) or "text" not in data or not isinstance(data["text"], str):
                self.send_response(400)
                self.end_headers()
                return

            global next_id
            with lock:
                note_id = next_id
                notes[note_id] = data["text"]
                next_id += 1

            self.send_json(201, {"id": note_id})
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path.startswith("/notes/"):
            id_str = parsed.path.split("/")[-1]
            if not id_str.isdigit():
                self.send_response(404)
                self.end_headers()
                return

            note_id = int(id_str)
            with lock:
                if note_id in notes:
                    del notes[note_id]
                    self.send_response(204)
                    self.end_headers()
                else:
                    self.send_response(404)
                    self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def handle_unsupported(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/notes" or parsed.path.startswith("/notes/"):
            self.send_response(405)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    do_PUT = do_PATCH = do_OPTIONS = handle_unsupported


def main():
    server = ThreadingHTTPServer(("0.0.0.0", 8080), HTTPHandler)
    print("HTTP server listening on 0.0.0.0:8080")
    server.serve_forever()


if __name__ == "__main__":
    main()
