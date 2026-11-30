---
title: 协议模型
description: 在一个 HTTP/2 连接上运行两个请求，看清流、事件和输出如何配合，以及哪些工作归你的程序负责。
---

# 理解协议模型

学完本教程，你会得到一个客户端和一个服务器：客户端在一个连接上发出两个请求，服务器按相反的顺序作答。在这个过程中，你会看到 ngh2 提供给程序的接口、不同请求的事件如何共用一个连接，以及哪些工作仍归你的代码负责。

## 准备工作 {#before-you-start}

- 先完成[第一次交换](first-exchange.md)。本教程使用同一个 `h2-tour` 目录。

## 运行两个请求 {#run-two-requests}

把下面的程序保存到 `h2-tour` 中，命名为 `multiplexed_round_trip.py`：

```python title="multiplexed_round_trip.py"
--8<-- "examples/python/multiplexed_round_trip.py"
```

运行：

```console
python multiplexed_round_trip.py
```

输出如下：

```text
client opened /slow on stream 1
client opened /fast on stream 3
client completed /fast: response for /fast
client completed /slow: response for /slow
```

`transfer()` 和 `handshake()` 的作用与第一篇教程相同。下一节介绍程序用到的接口，之后三节分部分讲解程序本身。代码都摘自 `multiplexed_round_trip.py`，不需要再输入。

## 两种输入，两种输出 {#two-inputs-two-outputs}

进入 ngh2 的都是方法调用，从 ngh2 出来的都是返回值：

| 你的程序传入 | ngh2 返回 |
| --- | --- |
| 从传输层读到的字节：`receive_data(data)` | 发生了什么：`events()` |
| 应用的操作：`send_request()`、`send_data()`、`reset_stream()`…… | 要写出的字节：`data_to_send()` |

两种输入都可能产生两种输出。收到的字节可能让输出进入队列，例如对 SETTINGS 帧或 PING 帧的确认；序列化输出也可能产生事件，例如某个流的最后一帧刚刚发出时产生的 `StreamClosed`。因此每次输入之后，驱动程序都要取完 `events()` 和 `data_to_send()`：

```mermaid
sequenceDiagram
    participant T as 传输
    participant D as 你的驱动程序
    participant C as Connection
    T->>D: 字节
    D->>C: receive_data(data)
    D->>C: events()
    C-->>D: 事件
    Note over D: 作出响应：send_response()、send_data() 等
    D->>C: data_to_send()
    C-->>D: 字节
    D->>T: 写出字节
    D->>C: events()
    C-->>D: 序列化期间产生的事件
```

`send_*()` 调用成功，表示连接接受了这项操作，并不表示下一次 `data_to_send()` 会包含它的全部字节：DATA 何时能发出，取决于其他流和流量控制。

## 打开两个流 {#open-two-streams}

```python
--8<-- "examples/python/multiplexed_round_trip.py:requests"
```

每次 `send_request()` 都会打开一个新流并返回它的 ID。一个 HTTP/2 连接可以同时承载许多流，每个请求及其响应占用一个流。客户端的流使用递增的奇数 ID，这里是 1 和 3；服务器为推送而打开的流使用偶数 ID；同一个连接上的 ID 从不重复使用（[RFC 9113 第 5.1.1 节](https://www.rfc-editor.org/rfc/rfc9113#section-5.1.1)）。

客户端自己维护一份以流 ID 为键的记录 `paths_by_stream`。之后到达的事件只能靠这个 ID 对应到所属的请求。

## 以任意顺序作答 {#answer-in-any-order}

```python
--8<-- "examples/python/multiplexed_round_trip.py:responses"
```

服务器先答复 `/fast`，再答复 `/slow`。响应不必按请求发出的顺序完成：每个响应都在自己的流上传输，不同流的帧可以在连接上交错发送。

## 按流 ID 分发事件 {#route-events-by-stream-id}

```python
--8<-- "examples/python/multiplexed_round_trip.py:events"
```

所有流的事件都在 `events()` 返回的同一个列表里。客户端用 `event.stream_id` 找到每个事件所属的状态：

- `ResponseReceived` 表示响应开始。
- `DataReceived` 带有响应主体的一个 DATA 帧。主体可能分成任意多个这样的事件到达，所以客户端把每个分块追加起来。
- `StreamClosed` 表示流结束。它是流收到的最后一个事件，所以要在这里释放每个流的状态。如果整个连接先结束，则由 `ConnectionClosed` 结束所有仍打开的流。

`StreamClosed` 还会说明流是否正常结束。`error_code` 是结束该流的 HTTP/2 错误码，正常关闭时为 `NO_ERROR`。本端已经放入队列的操作无法完成时，`local_error` 是一个异常，否则为 `None`。只有两者都没有出现的流，才能作为成功的响应交给上层。

有些帧属于整个连接，而不属于某个流：SETTINGS、PING 和 GOAWAY。它们的事件不带流 ID，应当由负责这个连接的代码处理，而不是交给处理单个请求的代码。

## 职责划分 {#who-owns-what}

| ngh2 负责 | 你的程序负责 |
| --- | --- |
| 连接和流的状态 | 创建和关闭传输层 |
| 分帧和 HPACK（标头压缩） | TLS、证书校验和 ALPN（应用层协议协商） |
| 协议校验 | 事件循环、线程和任务 |
| HTTP/2 流量控制窗口 | 传输层上的写缓冲和背压（backpressure） |
| 已接受的主体数据队列 | 产生多少主体、路由、重试和超时 |
| 事件 | 如何应对事件 |

每个 `Connection` 同一时刻只能由一个线程或任务驱动，并且要按协议顺序调用。不同的连接可以并发运行。

在第一个字节到达 ngh2 之前，由传输层决定是否使用 HTTP/2。在 TLS 上，双方商定 ALPN 协议 `h2`（[RFC 9113 第 3.2 节](https://www.rfc-editor.org/rfc/rfc9113#section-3.2)）；在明文 TCP 上，已知服务器支持 HTTP/2 的客户端可以直接开始（[第 3.3 节](https://www.rfc-editor.org/rfc/rfc9113#section-3.3)）。通过 HTTP/1.1 升级到 `h2c` 的方式已被弃用（[第 3.1 节](https://www.rfc-editor.org/rfc/rfc9113#section-3.1)）；ngh2 出于兼容性仍然支持它，见 [h2c 与扩展 CONNECT](../features/h2c-and-connect.md)。

## 小结 {#recap}

- 驱动程序用 `receive_data()` 传入字节，每次输入之后都取完 `events()` 和 `data_to_send()`。
- 一个连接承载许多流；每个流事件都按 `event.stream_id` 分发。
- `StreamClosed` 是流的最后一个事件：先检查 `local_error` 和 `error_code`，再释放该流的状态。`ConnectionClosed` 会结束所有仍打开的流。

## 下一步 {#next-steps}

- [收发完整的 HTTP 消息](message-lifecycle.md)：加入请求主体、尾部字段（trailer）、信息响应和取消。
- [驱动 asyncio 客户端](../guides/client.md)：用 TLS 连接替换 `transfer()`。
- 每个事件类见[事件参考](../reference/events.md)。
