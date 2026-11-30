---
title: 处理事件
description: ngh2 的每个事件、它的作用范围，以及通常随之采取的操作。
---

# 处理事件

ngh2 以不可变的事件报告协议的进展。在 `receive_data()`、`data_to_send()` 和 `initiate_upgrade()` 之后，都要取完 `events()`。流事件按流 ID 分发，连接事件则在拥有该 `Connection` 的代码中处理。

## 保持驱动循环 {#keep-the-driver-cycle}

```python
connection.receive_data(incoming)
handle_events(connection.events())

outgoing = connection.data_to_send()
if outgoing:
    transport.write(outgoing)
handle_events(connection.events())
```

先写出返回的字节，再处理第二批事件：`ConnectionClosed` 可能与连接最后的 GOAWAY 字节一起出现。这一批事件也可能结束某个流，或者报告先前已接受的某个操作再也无法完成。

每个事件类都支持按字段进行 `match`，字段顺序与它的 `__match_args__` 一致：

```python
match event:
    case ngh2.DataReceived(stream_id, data, end_stream):
        ...
    case ngh2.StreamClosed(stream_id, error_code, local_error):
        ...
```

## 流事件 {#stream-events}

| 事件 | 含义 | 通常的操作 |
| --- | --- | --- |
| `RequestReceived` | 一个完整的请求标头节 | 查找或创建该流的状态，执行应用的策略，路由请求 |
| `ResponseReceived` | 一个完整的最终响应标头节 | 记录状态码和字段；继续等待流关闭 |
| `InformationalResponseReceived` | 最终响应之前的 `1xx` 响应 | 转发或记录；请求尚未完成 |
| `TrailersReceived` | 主体之后的尾部字段（trailer） | 附加到该流的结果上；继续等待流关闭 |
| `PushedStreamReceived` | 服务器为预测的请求保留了 `promised_stream_id` | 为承诺流准备状态，或者用 `reset_stream(..., CANCEL)` 拒绝它 |
| `DataReceived` | 主体的一个 DATA 帧 | 交付或缓存这个分块；使用手动流量控制时，随后报告它已被消费 |
| `StreamReset` | 对端用 RST_STREAM 结束了一个流 | 让该流失败或取消它；其他流继续运行 |
| `StreamClosed` | 流已结束 | 发布它的结果或失败，并释放它的状态，只做一次 |

请求、响应和数据事件上的 `end_stream` 描述的是对端的发送方向。无论流以何种方式结束，`StreamClosed` 都是它的最后一个事件，除非连接先结束：这时 `ConnectionClosed` 结束所有仍打开的流，不会再为每个流产生 `StreamClosed`。它的几个字段要结合起来读：

```python
if isinstance(event, ngh2.StreamClosed):
    if event.local_error is not None:
        fail_stream(event.stream_id, event.local_error)
    elif event.error_code != ngh2.ErrorCode.NO_ERROR:
        fail_stream(event.stream_id, event.error_code)
    else:
        finish_stream(event.stream_id)
```

只有本端先前放入队列的操作在生成输出时失败，才会设置 `local_error`；否则它为 `None`。`error_code` 是结束该流的 HTTP/2 错误码，正常关闭时为 `NO_ERROR`。对端重置流时，先产生 `StreamReset`，再产生 `StreamClosed`。

例如，如果对端的新设置使队列中的推送承诺（push promise）失效，承诺流会以 `local_error=PushDisabledError(...)` 关闭。让这个可选的推送失败即可；它的父流和兄弟流继续运行。

## 连接事件 {#connection-events}

| 事件 | 含义 | 通常的操作 |
| --- | --- | --- |
| `SettingsReceived` | 对端发送了新的设置 | 根据 `remote_settings` 调整策略；确认会自动发送 |
| `SettingsAcknowledged` | 对端确认了最早一个待确认的本端 SETTINGS | 视这些本端设置为已生效；需要时读取 `local_settings` |
| `PingReceived` | 对端发送了 PING | 无需操作：ngh2 会把确认放入队列 |
| `PingAcknowledged` | 对端回显了 8 字节的 PING 载荷 | 用载荷匹配你的定时器或健康检查 |
| `WindowUpdated` | WINDOW_UPDATE 增大了某个流或整个连接的发送窗口 | 调用 `data_to_send()`，然后在你的[队列上限](flow-control.md)内恢复生产者 |
| `GoAwayReceived` | 对端开始或完成了连接的关闭 | 不再打开新流；改用新连接，并且只重试对端没有处理的请求 |
| `ConnectionClosed` | 连接不再需要输入，也没有更多输出 | 写出同一次 `data_to_send()` 返回的字节后，关闭传输并释放连接 |
| `AltSvcReceived` | 收到了备选服务通告 | 只有客户端实现了 Alt-Svc 并认证了备选服务，才使用它 |
| `OriginReceived` | 服务器通告了它的源集合 | 没有经过认证的 TLS 时忽略它；否则在证书检查之后用于连接复用（connection reuse） |
| `PriorityUpdateReceived` | 客户端发送了 RFC 9218 优先级信号 | 读取已经应用的优先级，或者用 `set_stream_priority()` 覆盖它 |

ngh2 不认识的设置在 `SettingsReceived.settings` 中保留为整数键。除非你的应用实现了定义它们的扩展，否则忽略它们。

`ConnectionClosed` 描述的是协议状态，而不是套接字。传输可能先遇到文件结束（EOF）；对端发出 GOAWAY 之后，已接受的流也可以继续运行，直到完成。等你的关闭策略和剩余的流允许时，再关闭传输。
