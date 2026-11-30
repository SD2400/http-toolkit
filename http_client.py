import socket

def build_request(host, path):
    """拼出一个 HTTP/1.1 GET 请求的完整文本。"""
    lines = [
        f"GET {path} HTTP/1.1",
        f"Host: {host}",
        "User-Agent: my-first-client/0.1",
        "Connection: close",
    ]
    return "\r\n".join(lines) + "\r\n\r\n"


def fetch(host, path, timeout=10):
    """建立连接、发送请求、读到连接关闭，返回原始响应字节。"""
    s = socket.create_connection((host, 80), timeout=timeout)
    try:
        s.sendall(build_request(host, path).encode())

        chunks = []
        while True:
            data = s.recv(4096)
            if not data:
                break
            chunks.append(data)

        return b"".join(chunks)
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


if __name__ == "__main__":
    data = fetch("example.com", "/")
    code, headers, body = parse_response(data)

    if "chunked" in headers.get("transfer-encoding", []):
        body = dechunk(body)

    print("status:", code)
    print("bytes :", len(body))
    print(body[:200].decode("utf-8", errors="replace"))
