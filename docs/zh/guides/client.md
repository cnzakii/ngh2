---
title: 驱动 asyncio 客户端
description: 借助 asyncio 流 API 把客户端 Connection 连接到 HTTPS 服务器，通过 ALPN 协商 h2，并驱动“读取、事件、写入”循环。
source_commit: 96c18ac
---

# 驱动 asyncio 客户端

本指南借助 asyncio 流 API 和标准库的 `ssl` 模块，把客户端 `Connection` 连接到真实的 HTTPS 服务器。示例只获取一个 URL；长期运行的客户端沿用同一个驱动程序，通过它发送多个请求。

## 运行客户端 {#run-the-client}

把下面的程序保存为 `asyncio_client.py`：

```python title="asyncio_client.py"
--8<-- "examples/python/asyncio_client.py"
```

获取默认 URL，或者传入另一个 HTTPS URL：

```console
python asyncio_client.py
python asyncio_client.py https://example.com/
```

程序打印响应状态和解码后的主体。为了保持简短，程序把整个主体缓存在内存中；响应可能很大时，应改为把各个分块交给它们的使用方。

## 在 ngh2 收到任何字节之前协商 h2 {#negotiate-h2-before-ngh2-sees-a-byte}

```python
--8<-- "examples/python/asyncio_client.py:tls"
```

TLS 上下文只提供 `h2`，这是标识基于 TLS 的 HTTP/2 的 ALPN（应用层协议协商）协议（[RFC 9113 第 3.2 节](https://www.rfc-editor.org/rfc/rfc9113#section-3.2)）。握手完成后检查 `selected_alpn_protocol()`：如果服务器没有选择 `h2`，它发来的字节就属于其他协议，不得传给 `receive_data()`。

`ssl.create_default_context()` 保持证书和主机名验证开启。ngh2 从不需要关闭它们。

## 启动连接并把请求放入队列 {#start-the-connection-and-queue-the-request}

```python
--8<-- "examples/python/asyncio_client.py:request"
```

创建 `Connection` 的协程是它唯一的所有者：所有协议调用都在这个协程中按顺序进行。客户端把 `SETTINGS_ENABLE_PUSH` 设为 0 发送，因为它用不到推送的响应。请求只是放入了内存中的队列，此时套接字还没有被动过。

## 驱动“读取、事件、写入”循环 {#drive-the-read-event-write-cycle}

```python
--8<-- "examples/python/asyncio_client.py:loop"
```

第一次调用 `data_to_send()` 返回连接前言（connection preface）、SETTINGS 和请求。传输的写缓冲区已满时，`writer.drain()` 会等待，这是传输自身的背压（backpressure）。之后，循环的每一轮：

1. 读取服务器发来的数据，传给 `receive_data()`；
2. 处理这些输入产生的事件；
3. 写出 `data_to_send()` 返回的所有数据，例如确认和 WINDOW_UPDATE 帧，并等待写缓冲区排空；
4. 处理序列化输出时产生的事件。

先写出输出，再处理第二批事件：`ConnectionClosed` 事件可能与同一次 `data_to_send()` 调用返回的最终 GOAWAY 字节一起出现。

客户端要发送许多请求时，把这个循环放在一个驱动任务中。其他任务通过队列把工作交给它，再通过 future 取回结果；它们从不自己调用 `Connection`。

## 判断响应何时完成 {#know-when-the-response-is-complete}

```python
--8<-- "examples/python/asyncio_client.py:events"
```

`ResponseReceived` 携带最终响应的标头节，`DataReceived` 事件携带主体。`StreamClosed` 表示请求结束，响应没有主体时也是如此；出现 `local_error`，或者 `error_code` 不是 `NO_ERROR`，都应视为失败。如果 `GoAwayReceived` 的 `last_stream_id` 小于请求所在的流，说明服务器没有处理这个请求，可以放心地在新连接上重试（[RFC 9113 第 6.8 节](https://www.rfc-editor.org/rfc/rfc9113#section-6.8)）。

传输遇到文件结束（EOF）就意味着整个连接结束。如果它出现在流关闭之前，说明响应没有完成。

超时由你的程序负责：读取超时、请求截止时间和用于存活检测的 PING 回答的是不同的问题，它们都不应放在 `Connection` 内部。

## 下一步 {#next-steps}

- [用 asyncio 搭建服务器](server.md)在服务器端运行同样的循环。
- [处理事件](events.md)列出每个事件以及通常随之采取的操作。
