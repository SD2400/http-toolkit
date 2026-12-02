import socket


MAX_BODY = 1_000_000


class HttpError(Exception):
    """本模块所有错误的基类。"""


class ConnectFailed(HttpError):
    """连不上目标主机或端口。"""


class RequestTimeout(HttpError):
    """在规定时间内没等到数据。"""


class TruncatedResponse(HttpError):
    """对方提前断开，响应不完整。"""


class ResponseTooLarge(HttpError):
    """响应超过大小上限。"""



def build_request(host, path, method="GET", body=None):
    """拼出一个 HTTP 请求的完整字节（含 body 时自动加 Content-Type/Content-Length）"""
    lines = [
        f"{method} {path} HTTP/1.1",
        f"Host: {host}",
        "User-Agent: my-first-client/0.1",
        "Connection: close",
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

def _recv(s, host):
    """收一批数据；超时翻译成本模块的异常。"""
    try:
        return s.recv(4096)
    except TimeoutError as e:
        raise RequestTimeout(f"等待 {host} 响应超时（{s.gettimeout()} 秒）") from e
    except ConnectionResetError as e:
        raise TruncatedResponse(f"{host} 重置了连接") from e
def fetch(host, path, method="GET", body=None, timeout=10, port=80):
    """连接、发送、按 Content-Length 读取正文（无长度则读到关闭），返回原始响应字节"""
    try:
        s = socket.create_connection((host, port), timeout=timeout)
    except OSError as e:
        raise ConnectFailed(f"无法连接{host}:{port} ({e})") from e
    try:
        s.sendall(build_request(host, path, method=method, body=body))

        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = _recv(s, host)
            if not chunk:
                raise TruncatedResponse(f"{host} 在响应头结束前断开")
            buf += chunk

        head, sep, rest = buf.partition(b"\r\n\r\n")

        length = None
        for line in head.decode("latin-1").split("\r\n")[1:]:
            name, _, value = line.partition(":")
            if name.strip().lower() == "content-length":
                length = int(value.strip())
        if length is not None and length > MAX_BODY:
            raise ResponseTooLarge(f"声明{length}字节,超过上限{MAX_BODY}")
        if length is None:
            while True:
                chunk = _recv(s, host)
                if not chunk:
                    break
                rest += chunk
                if len(rest) > MAX_BODY:
                    raise ResponseTooLarge(f"响应超过上限 {MAX_BODY} 字节")
        else:
            while len(rest) < length:
                chunk = _recv(s, host)
                if not chunk:
                    raise TruncatedResponse(f"{host} 声明 {length} 字节，实际只收到 {len(rest)} 字节")
                rest += chunk
            rest = rest[:length]

        return head + sep + rest
    finally:
        s.close()


def parse_response(data):
    """把原始字节拆成 (状态码, 头字典, 正文)。"""
    head, sep, body = data.partition(b"\r\n\r\n")
    if not sep:
        raise TruncatedResponse("响应里没有头/正文分隔符")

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
            raise TruncatedResponse("chunked 正文不完整")

        size = int(body[pos:line_end].split(b";")[0], 16)
        if size == 0:
            break

        start = line_end + 2
        out.append(body[start:start + size])
        pos = start + size + 2

    return b"".join(out)

if __name__ == "__main__":
    try:
        data = fetch("127.0.0.1", "/", timeout=3, port=8080)
        code, headers, body = parse_response(data)
        if "chunked" in headers.get("transfer-encoding", []):
            body = dechunk(body)
        print("status:", code, "| len:", len(body))
    except HttpError as e:
        print("错误类型:", type(e).__name__)
        print("错误信息:", e)