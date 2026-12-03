\# http-toolkit



一个不依赖第三方库的 HTTP/1.1 客户端，用 Python 标准库 `socket` 从零实现。



\## 能做什么

\- 有 Content-Length 时按声明长度读取，不依赖服务器关闭连接

\- 对任意 host + path 发 GET 请求（仅 HTTP，80 端口）

\- 域名解析出多个 IP 时自动逐个尝试

\- 解析响应：状态码、响应头（字典）、正文

\- 解码 `Transfer-Encoding: chunked` 的分块正文

\- 支持任意方法（GET / POST…），可携带请求体并自动计算 Content-Length

\- 有超时、大小上限和四种异常分类，坏网络下不崩溃、不裸抛 traceback

\- 发送前就拒绝超限响应（声明长度超过 1MB 时一个字节都不读）


\## 不能做什么

\- 不支持 HTTPS（需要 TLS，本版本未实现）

\- 不处理 gzip 压缩



\## 函数



| 函数 | 职责 |

|---|---|

| `build_request(host, path, method="GET", body=None,timeout=10, port=80)` | 拼出完整请求字节 |

| `fetch(host, path, method="GET", body=None)` | 连接、发送、按长度读取 |

| `parse\_response(data)` | 把原始字节拆成 (状态码, 头字典, 正文) |

| `dechunk(body)` | 剥掉 Transfer-Encoding: chunked 的包装，返回真正的正文 |

| `_recv(s, host)` | 收一批数据，把超时/重置翻译成本模块异常 |

| `HttpError` 及 4 个子类 | `ConnectFailed` / `RequestTimeout` / `TruncatedResponse` / `ResponseTooLarge` |

\## 一次请求的完整往返

拼请求 → 建立连接 → 发送 → 循环 recv 拿到原始字节
→ 按 \r\n\r\n 切成 head / sep / body
→ 从 head 第一行拆出状态码
→ 从 head 其余行拆出头字典
→ 看头里有没有 Transfer-Encoding: chunked
→ 有就 dechunk，没有就直接用 body


\## 关键决策



1\. \*\*解析头用 `partition(":")` 而不是 `split(":")`\*\* —— 如果出现多个":",split会出现分隔错误,partition只会提取第一个出现的":"

2\. \*\*头用 `latin-1` 解码而不是 `utf-8`\*\* —— latin-1可以识别任意字节

3\. \*\*头的值存成列表而不是字符串\*\* —— `Set-Cookie` 这类头会重复出现，用普通字典赋值会让后一个覆盖前一个，导致 cookie 丢失。

4\. \*\*Content-Length 用字节数而不是字符数** —— `len("张三")` 是 2,但 UTF-8 编码后是 6 字节。报错长度会让服务器读不完整，剩下的字节被当成下一个请求的开头。

5\. \*\*声明超限就立刻拒绝，不先读后判** —— 对方在头里说明要发 2MB，那么正文一个字节都不该读。先收再报错时内存已经涨过了。



\## 已知限制

\- chunked 响应仍依赖服务器关闭连接来判定结束

\- 端口写死 80，无法访问 HTTPS 站点 


\## 怎么运行



```bash

python http\_client.py

```



\## 我还没真懂的地方


\- 不知道为什么建立连接时用create\_connection()

\- 头部超长或者有二进制垃圾时 `latin-1` 之后打印出来会乱码，不确定要不要处理

\- `dechunk` 没有校验每块结尾那个 `\\\\r\\\\n` 到底在不在

\- 不知道服务器为什么有时候忽略 `Connection: close`

\- 容易把「头名小写」错记成「头值也小写」，导致 Location、ETag 这类值被改坏

\- 我容易把 partition(":") 写成 split(":")，忘了值里可能有冒号

```





