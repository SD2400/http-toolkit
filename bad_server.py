import socket
import sys
import time

mode = sys.argv[1] if len(sys.argv) > 1 else "hang"
PORT = 8080

srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", PORT))
srv.listen(1)
print(f"[bad-server] mode={mode}  listening on 127.0.0.1:{PORT}")

conn, addr = srv.accept()
req = conn.recv(4096)
print(f"[bad-server] 收到请求 {len(req)} 字节")

if mode == "hang":
    print("[bad-server] 故意不回，等 60 秒")
    time.sleep(60)

elif mode == "half":
    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n0123456789")
    print("[bad-server] 声明 100 字节，只发 10 字节，然后断开")
    conn.close()

elif mode == "huge":
    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2000000\r\n\r\n")
    sent = 0
    while sent < 2000000:
        conn.sendall(b"x" * 8192)
        sent += 8192
    print("[bad-server] 发了 2MB")
    conn.close()

srv.close()