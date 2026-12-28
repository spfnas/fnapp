#!/usr/bin/env python3
"""Magpie Web 入口代理。

fnOS 的 app/ui/config 里 url 不能带查询参数：写成 "/?k=KEY" 会被它解析成路径 "/KEY"，
magpie 收到这种路径就 404。所以让入口 url 指向 "/k"，由这层代理 302 到 "/?k=KEY"，
其余请求原样转发给 magpie 自己的 web 服务。纯标准库，无第三方依赖。
"""
import argparse
import socket
import socketserver
import sys
import threading


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", default="0.0.0.0:3430")
    ap.add_argument("--backend", default="127.0.0.1:3431")
    ap.add_argument("--key", required=True)
    args = ap.parse_args()

    lh, lp = args.listen.rsplit(":", 1)
    bh, bp = args.backend.rsplit(":", 1)
    backend = (bh, int(bp))
    key = args.key.strip()
    key_paths = {"/k", "/k/", "/key", "/key/", "/" + key, "/" + key + "/"}

    class Handler(socketserver.BaseRequestHandler):
        def handle(self):
            conn = self.request
            conn.settimeout(20)
            data = b""
            try:
                while b"\r\n\r\n" not in data and len(data) < 131072:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    data += chunk
            except Exception:
                return
            if not data:
                return

            first = data.split(b"\r\n", 1)[0].decode("latin1", "ignore")
            bits = first.split(" ")
            path = bits[1] if len(bits) > 1 else "/"
            path_only = path.split("?", 1)[0]

            if path_only in key_paths:
                body = b"redirecting to magpie web..."
                resp = (
                    "HTTP/1.1 302 Found\r\n"
                    "Location: /?k=%s\r\n"
                    "Content-Length: %d\r\n"
                    "Cache-Control: no-store\r\n"
                    "Connection: close\r\n\r\n" % (key, len(body))
                ).encode() + body
                try:
                    conn.sendall(resp)
                except Exception:
                    pass
                return

            try:
                up = socket.create_connection(backend, timeout=10)
            except Exception:
                try:
                    conn.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                except Exception:
                    pass
                return

            try:
                up.sendall(data)
            except Exception:
                up.close()
                return

            conn.settimeout(None)
            up.settimeout(None)

            def pump(src, dst):
                try:
                    while True:
                        buf = src.recv(65536)
                        if not buf:
                            break
                        dst.sendall(buf)
                except Exception:
                    pass
                finally:
                    try:
                        dst.shutdown(socket.SHUT_WR)
                    except Exception:
                        pass

            t = threading.Thread(target=pump, args=(up, conn), daemon=True)
            t.start()
            pump(conn, up)
            t.join(timeout=2)
            try:
                up.close()
            except Exception:
                pass

    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    sys.stderr.write("magpie webwrap listening on %s -> %s\n" % (args.listen, args.backend))
    sys.stderr.flush()
    try:
        Server((lh, int(lp)), Handler).serve_forever()
    except Exception as e:
        sys.stderr.write("webwrap error: %s\n" % e)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
