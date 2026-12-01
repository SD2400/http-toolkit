import socket

def build_request(host, path, method="GET", body=None):
    """拼出一个 HTTP/1.1 GET 请求的完整文本"""
    lines = [
        f"{method} {path} HTTP/1.1",
        f"Host: {host}",
        "User-Agent: my-first-client/0.1",
        "Connection: keep-alive",
    ]

    if body is not None:
        if isinstance(body, str):
            body = body.encode("utf-8")
        lines.append("Content-Type: application/json")
        lines.append(f"Content-Length: {len(body)}")
    else:
        body = b""

    head = "\r\n".join(lines) + "\r\n\r\n"
    return head.encode("latin-1") + body

def fetch(host, path, method="GET", body=None, timeout=10):
    """建立连接、发送请求、读到连接关闭，返回原始响应字节"""
    s = socket.create_connection((host, 80), timeout=timeout)
    try:
        s.sendall(build_request(host, path, method=method, body=body))

        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = s.recv(4096)
            if not chunk:
                raise ConnectionError("connection closed before headers finished")
            buf += chunk

        head, sep, rest = buf.partition(b"\r\n\r\n")

        length = None
        for line in head.decode("latin-1").split("\r\n")[1:]:
            name, _, value = line.partition(":")
            if name.strip().lower() == "content-length":
                length = int(value.strip())

        if length is None:
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    break
                rest += chunk
        else:
            while len(rest) < length:
                chunk = s.recv(4096)
                if not chunk:
                    raise ConnectionError("connection closed before body finished")
                rest += chunk
            rest = rest[:length]

        return head + sep + rest
    finally:
        s.close()


def parse_response(data):
    """把原始字节拆成 (状态码, 头字典, 正文)。"""
    head, sep, body = data.partition(b"\r\n\r\n")
    if not sep:
        raise ValueError("response has no header/body separator")

    lines = head.decode("latin-1").split("\r\n")
    version, code, reason = lines[0].split(" ", 2)

    headers = {}
    for line in lines[1:]:
        if not line:
            continue
        name, _, value = line.partition(":")
        headers.setdefault(name.strip().lower(), []).append(value.strip())

    return int(code), headers, body


def dechunk(body):
    """剥掉 Transfer-Encoding: chunked 的包装，返回真正的正文。"""
    out = []
    pos = 0

    while True:
        line_end = body.find(b"\r\n", pos)
        if line_end == -1:
            raise ValueError("bad chunked body")

        size = int(body[pos:line_end].split(b";")[0], 16)
        if size == 0:
            break

        start = line_end + 2
        out.append(body[start:start + size])
        pos = start + size + 2

    return b"".join(out)


data = fetch(
    "httpbin.org", "/post",
    method="POST",
    body='{"name": "张三"}',
)

code, headers, body = parse_response(data)

if "chunked" in headers.get("transfer-encoding", []):
    body = dechunk(body)

print("status:", code)
print("ctype :", headers.get("content-type"))
print(body.decode("utf-8", errors="replace")[:800])
print("body len:", len(body), "| header:", headers.get("content-length"))