---
title: 完整的消息
description: 发送请求主体和响应主体、尾部字段和信息响应，显式结束一个流，并取消另一个流。
source_commit: 96c18ac
---

# 收发完整的 HTTP 消息

学完本教程，你会得到这样一个脚本：客户端上传一段带尾部字段（trailer）的主体；服务器依次发回一个信息响应、一个最终响应、一段主体以及自己的尾部字段；第二个请求则被取消。这些都是前两篇教程没有涉及的 HTTP 消息组成部分。

## 准备工作 {#before-you-start}

- 先完成[理解协议模型](protocol-model.md)。本教程使用同一个 `h2-tour` 目录。

## 运行示例 {#run-the-exchange}

把下面的程序保存到 `h2-tour` 中，命名为 `message_lifecycle.py`：

```python title="message_lifecycle.py"
--8<-- "examples/python/message_lifecycle.py"
```

运行：

```console
python message_lifecycle.py
```

输出如下：

```text
server received b'hello world' with digest sha-256=:demo:
client received informational 103
client received final 200
client received b'stored' with result accepted
client observed CANCEL on stream 3
```

接下来的五节分部分讲解这个程序。代码都摘自 `message_lifecycle.py`，不需要再输入。

## 上传带尾部字段的主体 {#upload-a-body-with-trailers}

```python
--8<-- "examples/python/message_lifecycle.py:upload"
```

不传 `end_stream=True` 时，`send_request()` 会让客户端这一方向的流保持打开。每次调用 `send_data()` 把主体的一个分块放入队列，`send_trailers()` 则把尾部字段节（trailer section）放入队列，即在主体之后发送的标头字段（[RFC 9110 第 6.5 节](https://www.rfc-editor.org/rfc/rfc9110#section-6.5)）。尾部字段总会结束发送方这一方向的流。

每一端都恰好结束一次自己的发送方向，用的是发送最后一部分内容的那次调用：

| 最后要发送的内容 | 调用 |
| --- | --- |
| 标头节，没有主体和尾部字段 | `send_request(..., end_stream=True)` 或 `send_response(..., end_stream=True)` |
| 一个主体分块 | `send_data(..., end_stream=True)` |
| 尾部字段 | `send_trailers()` |
| 在之前的主体分块之后，没有更多内容 | `end_stream()` |

后面还要发送尾部字段时，不要传 `end_stream=True`。一个方向结束之后，再发送主体分块或尾部字段节都是错误。

## 在服务器上读取请求 {#read-the-request-on-the-server}

```python
--8<-- "examples/python/message_lifecycle.py:server"
```

主体通过 `DataReceived` 事件到达，每个 DATA 帧对应一个事件，服务器把每个分块追加起来。尾部字段通过 `TrailersReceived` 到达。`RequestReceived`、`ResponseReceived` 和 `DataReceived` 的 `end_stream` 字段表示该事件是否结束了对端的发送方向；尾部字段总会结束它。

## 发送信息响应和最终响应 {#send-informational-and-final-responses}

```python
--8<-- "examples/python/message_lifecycle.py:response"
```

`send_informational_response()` 发送一个 `1xx` 响应，这里是 `103 Early Hints`；在 `send_response()` 发送最终响应之前，它可以调用任意多次。随后服务器发送主体，并像客户端一样以尾部字段结束自己这一方向。

## 读取响应 {#read-the-response}

```python
--8<-- "examples/python/message_lifecycle.py:client"
```

每个 `1xx` 响应都会让客户端收到一个 `InformationalResponseReceived`，最终响应则对应一个 `ResponseReceived`。信息响应并不完成请求，客户端会继续等待。尾部字段通过 `TrailersReceived` 到达，它是主体之后的元数据，而不是另一个响应。

和上一篇教程一样，客户端要等到 `StreamClosed`，确认流关闭时没有出错，才发布结果。

## 结束或取消流 {#end-or-cancel-a-stream}

```python
--8<-- "examples/python/message_lifecycle.py:cancel"
```

第二个请求先让主体保持打开，再调用 `end_stream()`，在不发送更多数据的情况下结束它。服务器调用 `reset_stream(stream_id, ErrorCode.CANCEL)` 取消这个流，发出 RST_STREAM。客户端先收到 `StreamReset`，再收到 `StreamClosed`；其他流和连接照常运行。某次交换无法继续或不必继续时，就重置它的流；整个连接出现故障时的处理方式则不同，见[处理错误与关闭](../guides/errors-and-shutdown.md)。

!!! note "备注"
    HPACK（标头压缩）可以把标头字段存入整个连接共用的动态表。敏感字段（例如 `authorization`）不要以字节对的形式传入，而要写成 `NeverIndexedHeader(name, value)`：HPACK 会把它编码为永不索引（never indexed），使它不进入动态表，中介转发时也必须照此处理（[RFC 7541 第 7.1.3 节](https://www.rfc-editor.org/rfc/rfc7541#section-7.1.3)）。这只影响压缩，不涉及机密性：字节仍由 TLS 保护。

## 小结 {#recap}

- 要发送主体，就不传 `end_stream`；每个方向只结束一次，用发送最后一部分内容的那次调用结束。
- 主体以 `DataReceived` 分块到达，尾部字段以 `TrailersReceived` 到达；`1xx` 响应以 `InformationalResponseReceived` 到达，排在最终的 `ResponseReceived` 之前。
- `reset_stream()` 取消一个流；对端先看到 `StreamReset`，再看到 `StreamClosed`。

## 下一步 {#next-steps}

- [驱动 asyncio 客户端](../guides/client.md)和[用 asyncio 提供服务](../guides/server.md)：在 TLS 上运行这些交换。
- [管理流量控制和背压（backpressure）](../guides/flow-control.md)：处理无法一次放入队列的大主体。
- 每个 `send_*()` 方法见[连接参考](../reference/connection.md)。
