---
title: 错误与关闭
description: 区分异常与对端事件，在合适的范围内恢复，限制不可信的输入，并优雅地关闭连接。
---

# 处理错误与关闭

如何恢复取决于失败的是什么、在什么时候失败，而不只看异常的名称。ngh2 拒绝一次调用时会抛出 Python 异常。一旦它接受了某个流操作，这个操作之后的结果就通过该流的事件报告。

## 在合适的范围内恢复 {#recover-at-the-right-scope}

| 情况 | 你得到的是 | 仍然可用的部分 |
| --- | --- | --- |
| 参数或操作在放入队列之前就被拒绝 | `TypeError`、`ValueError` 或 `NGH2Error` 子类之类的异常 | 连接，除非异常另有说明 |
| 对端输入无法安全处理，或者超出了会让连接失败的限制 | `receive_data()` 抛出的 `ConnectionProtocolError` 或 `DenialOfServiceError` | 都不可用：连接已失败，关闭它的传输 |
| 连接级协议错误以最终 GOAWAY 结束 | 生成输出后出现 `ConnectionClosed` | 都不可用：写出最后的输出，然后关闭传输 |
| 某个流无法接受某个操作 | `StreamStateError` 或其子类 | 其他流和连接 |
| 对端重置了某个流 | `StreamReset`，随后是 `StreamClosed` | 其他流和连接 |
| 先前已接受的操作无法完成 | `StreamClosed.local_error` | 其他流和连接（通常如此） |
| 对端发来格式错误的消息，导致流错误 | `error_code` 不是 `NO_ERROR` 的 `StreamClosed` | 其他流和连接 |
| 对端开始关闭连接 | `GoAwayReceived` | 已在进行中的流，但不能再打开新流 |

`receive_data()` 抛出致命错误后，之后的每个协议调用都会抛出 `ConnectionStateError`。不要把这个对象重新用于新的传输。

## 区分本地误用与协议违规 {#tell-local-misuse-from-protocol-violations}

状态错误拒绝的是不符合角色、或者不符合连接或流当前状态的调用。协议错误报告的是有人违反了 HTTP/2 规则，违反者通常是对端：

| 异常 | 通常的含义 | 下一步 |
| --- | --- | --- |
| `NGH2Error` | ngh2 各种错误的基类 | 只在同一种兜底处理适用于所有情况的地方捕获它 |
| `ConnectionStateError` | 调用太早、太晚、角色不对，或者发生在连接失败之后 | 修正调用顺序；接收时发生致命错误后，关闭传输并丢弃该对象 |
| `ConnectionClosingError` | GOAWAY 或关闭过程禁止发起新请求 | 在新连接上发送 |
| `NoAvailableStreamIDError` | 推送承诺已没有可用的流 ID；请求遇到这种情况时得到的是 `ConnectionClosingError` | 让连接排空，再打开新连接 |
| `StreamStateError` | 调用不符合该流的消息状态 | 修正该流或让它失败；其他流照常运行 |
| `StreamUnavailableError` | 流已不存在，或者无法接受该调用，或者它的请求或推送承诺仍在队列中 | 流已关闭时，停止它的工作并释放它的状态；仍在队列中的流会在 `data_to_send()` 发出它的标头后打开 |
| `PushDisabledError` | 对端的设置使一个已接受的推送承诺（push promise）失效 | 丢弃承诺流；它的父流照常运行 |
| `ProtocolError` | 违反 HTTP/2 规则的各种错误的基类 | 查看具体的子类 |
| `ConnectionProtocolError` | 对端输入在连接范围内违反了 HTTP/2 | 关闭失败的连接 |
| `DenialOfServiceError` | 对端输入超出了配置的限制 | 关闭传输；不要把这些字节重放给限制更宽松的连接 |
| `StreamProtocolError` | 已接受的流操作在发送时违反了规则；通过 `StreamClosed.local_error` 报告 | 让该流失败；其他流照常运行 |
| `InternalError` | 协议引擎意外失败 | 关闭传输并丢弃连接 |

`TypeError`、`ValueError`、`BufferError` 和 `MemoryError` 保持它们在 Python 中的通常含义，会抛出它们的每个方法都有说明。

## 限制不可信的输入 {#bound-untrusted-input}

在接受对端的字节之前选好 `Configuration`。默认值已经限制了解码后标头的大小和数量、CONTINUATION 帧、SETTINGS 条目、待处理的确认、保留的推送流，以及可疑控制帧的速率：

```python
config = ngh2.Configuration(
    max_inbound_header_list_size=32_768,
    max_inbound_header_count=256,
)
connection = ngh2.Connection(ngh2.Role.SERVER, config)
```

根据端点预期的流量来设置这些限制。超出限制时，连接会以下列三种方式之一结束：

| 限制 | 结果 |
| --- | --- |
| 解码后的标头大小或数量、CONTINUATION 帧、待发送的确认 | `receive_data()` 抛出 `DenialOfServiceError`，连接已失败 |
| SETTINGS 条目、RST_STREAM 或可疑帧的速率 | 写出 GOAWAY 后得到 `ConnectionClosed`，错误码为 `ENHANCE_YOUR_CALM` 或 `INTERNAL_ERROR` |
| 预留的推送流 | 超出的承诺流以 `CANCEL` 重置，连接继续工作 |

## 重置单个流 {#reset-one-stream}

`ErrorCode` 包含 RST_STREAM 帧和 GOAWAY 帧携带的错误码（[RFC 9113 第 7 节](https://www.rfc-editor.org/rfc/rfc9113#section-7)）。事件把已知的错误码报告为 `ErrorCode` 成员，把扩展错误码报告为普通整数。要取消一个请求而不关闭连接：

```python
connection.reset_stream(stream_id, ngh2.ErrorCode.CANCEL)
```

对端收到 `StreamReset`，随后双方都收到 `StreamClosed`。该流仍在队列中的标头节、主体和尾部字段（trailer）都会被丢弃。在下一次 `receive_data()` 之前，先写出 `data_to_send()` 的输出：RST_STREAM 发出之前，libnghttp2 仍把该流计入 `MAX_CONCURRENT_STREAMS`，如果对端在此期间结束了该流并打开另一个流，连接会以 `PROTOCOL_ERROR` 失败。

服务器如果已经把完整的响应放入队列，又不需要请求主体的剩余部分，可以停止接收主体，同时保留响应：

```python
connection.reset_stream(stream_id, ngh2.ErrorCode.NO_ERROR, after_end_stream=True)
```

先发送响应，再发送 RST_STREAM（[RFC 9113 第 8.1 节](https://www.rfc-editor.org/rfc/rfc9113#section-8.1)）。如果客户端在响应发出之前就结束了请求，流则会正常关闭。

ngh2 还会拒绝对端发来的无效 HTTP 字段，而不是把它们传递下去。格式错误的请求或响应不会产生消息事件：ngh2 把 RST_STREAM 放入队列，并在生成输出后通过 `StreamClosed.error_code` 报告错误。

## 优雅关闭服务器 {#shut-a-server-down-gracefully}

示例在一个请求仍在进行时，分两步停止连接。把它保存为 `graceful_shutdown.py`：

```python title="graceful_shutdown.py"
--8<-- "examples/python/graceful_shutdown.py"
```

运行：

```console
python graceful_shutdown.py
```

输出如下：

```text
server stopped new streams after GOAWAY 2147483647
client can open another request: False
final GOAWAY covers streams through 1
in-flight stream 1 completed
```

```python
--8<-- "examples/python/graceful_shutdown.py:notice"
```

`send_shutdown_notice()` 发送第一个 GOAWAY，其中带有可能的最大流 ID。它通知客户端停止打开新流，同时不会把在线路上与这个通知交错而过的请求排除在外。

```python
--8<-- "examples/python/graceful_shutdown.py:goaway"
```

随后，`send_goaway()` 指明服务器可能处理的最后一个客户端流。在真实的服务器中，按照 [RFC 9113 第 6.8 节](https://www.rfc-editor.org/rfc/rfc9113#section-6.8)的建议，两步之间至少要间隔一个往返时间（RTT）。

```python
--8<-- "examples/python/graceful_shutdown.py:finish"
```

GOAWAY 不会取消已接受的流：服务器把它们处理完，并在收到 `ConnectionClosed` 后关闭传输。

`terminate_connection()` 是立即关闭的途径：它把最终 GOAWAY 放入队列，停止处理，并丢弃所有流仍在队列中的帧。写出它产生的输出，处理 `ConnectionClosed`，然后关闭传输。连接已无法恢复，或者你的关闭策略不再允许任何流上的工作时，就使用它。

## 只重试未被处理的请求 {#retry-only-what-was-not-processed}

`GoAwayReceived.last_stream_id` 是本端打开的流中，对端可能已经处理的最大那个流。比它大的流没有被处理，可以在新连接上重试。对于不大于它的流，重试是否安全取决于请求本身，例如请求是否幂等（[RFC 9113 第 8.7 节](https://www.rfc-editor.org/rfc/rfc9113#section-8.7)）。重试策略由你决定，ngh2 不替你处理。
