import asyncio
import hashlib
from hypercorn.asyncio import serve
from hypercorn.config import Config


async def app(scope, receive, send):
    if scope["type"] != "http":
        return

    path = scope["path"]
    method = scope["method"]
    http_version = scope["http_version"]

    if path == "/" and method == "GET":
        headers = []
        if http_version != "3":
            headers.append((b"alt-svc", b'h3=":4433"'))
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": b""})

    elif path == "/proto" and method == "GET":
        body = f"HTTP/{http_version}".encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"text/plain")],
        })
        await send({"type": "http.response.body", "body": body})

    elif path == "/hash" and method == "POST":
        hasher = hashlib.sha256()
        more_body = True
        while more_body:
            message = await receive()
            hasher.update(message.get("body", b""))
            more_body = message.get("more_body", False)

        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"text/plain")],
        })
        await send({"type": "http.response.body", "body": hasher.hexdigest().encode("ascii")})

    else:
        await send({"type": "http.response.start", "status": 404, "headers": []})
        await send({"type": "http.response.body", "body": b""})


def main():
    config = Config()
    config.bind = ["0.0.0.0:4433"]
    config.quic_bind = ["0.0.0.0:4433"]
    config.certfile = "server.crt"
    config.keyfile = "server.key"
    print("Listening on TCP/UDP 0.0.0.0:4433")
    asyncio.run(serve(app, config))


if __name__ == "__main__":
    main()
