---
title: 用 asyncio 搭建服务器
description: 通过 asyncio TLS 接受 HTTP/2，为每个套接字创建独立的服务器 Connection，并在请求完整后再响应。
source_commit: 96c18ac
---

# 用 asyncio 搭建服务器

服务器运行的字节与事件循环和[客户端](client.md)相同：接受一个 TLS 套接字，为它创建一个服务器 `Connection`，在每个请求所在的流上作答。下面的程序处理 `GET /`，对其他路径返回 `404`，对其他方法返回 `405`；路由保持精简，好让驱动程序一目了然。

## 运行服务器 {#run-the-server}

把下面的程序保存为 `asyncio_server.py`：

```python title="asyncio_server.py"
--8<-- "examples/python/asyncio_server.py"
```

创建一个用于本地测试的自签名证书，有效期一天：

```console
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -subj "/CN=localhost" -keyout key.pem -out cert.pem
```

用证书及其私钥启动服务器：

```console
python asyncio_server.py cert.pem key.pem
```

服务器监听 `https://127.0.0.1:8443/`。在另一个终端中用 curl 请求这个页面：

```console
curl --http2 --insecure https://127.0.0.1:8443/
```

curl 打印：

```text
Hello over HTTP/2
```

`--insecure` 让 curl 接受自签名证书，仅用于本地测试。正式部署的服务器要出示客户端信任的证书。

## 通过 ALPN 提供 h2 {#offer-h2-with-alpn}

```python
--8<-- "examples/python/asyncio_server.py:tls"
```

服务器的 TLS 上下文通过 ALPN（应用层协议协商）提供 `h2`。每个连接处理程序在创建任何 ngh2 状态之前都会检查 `selected_alpn_protocol()`：选择了其他协议的客户端说的不是 HTTP/2，它的字节不得传给 `receive_data()`。

## 为每个套接字创建独立的连接 {#give-every-socket-its-own-connection}

```python
--8<-- "examples/python/asyncio_server.py:connection"
```

`asyncio.start_server()` 为每个接受的套接字运行一个处理程序协程，处理程序创建一个 `Connection(Role.SERVER)`。这个协程是该连接唯一的所有者：它依次写出输出并等待 `drain()`、处理事件、读取输入、再次处理事件。每个客户端都有独立的 `Connection`；同一客户端的所有流共用拥有其连接的那一个协程。

每一轮都先写出数据，这样 `ConnectionClosed` 事件就不会丢掉与它一同产生的最终 GOAWAY 字节。

## 请求完整后再响应 {#respond-once-the-request-is-complete}

```python
--8<-- "examples/python/asyncio_server.py:events"
```

`RequestReceived` 携带请求的标头节。没有主体的请求在 `end_stream` 为真时就已完整；否则服务器按流 ID 保存标头，直到带 `end_stream` 的 `DataReceived` 或者 `TrailersReceived` 结束请求。在此之前被重置或关闭的流会被丢弃。

这个服务器忽略请求主体，因为它的响应不依赖主体。需要读取主体的服务器要处理每个 `DataReceived` 分块，并自行限制主体大小。

```python
--8<-- "examples/python/asyncio_server.py:respond"
```

响应在请求所在的流上发送。对 `HEAD` 的响应在标头节之后就结束；其他响应用一次 `send_data()` 调用发送主体。这些调用只把响应放入队列，由驱动程序的下一轮写出。

路由、主体大小限制、超时、日志、过载策略和进程关闭都不属于 `Connection`，而是放在这个驱动程序的外围。

## 下一步 {#next-steps}

- 处理大型主体，见[管理流量控制与背压](flow-control.md)。
- 处理失败的连接和分两步发送 GOAWAY 的优雅关闭，见[处理错误与关闭](errors-and-shutdown.md)。
