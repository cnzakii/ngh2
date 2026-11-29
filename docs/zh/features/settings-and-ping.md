---
title: SETTINGS、PING 与状态
description: 修改 HTTP/2 设置，利用 PING 确认，读取连接状态，并把输出限制在传输能接受的范围内。
source_commit: 96c18ac
---

# 控制和检查连接

SETTINGS 改变对端对待某个连接的方式。PING 把 8 个字节带到对端再带回来。查询属性向驱动程序展示连接的协议状态；它们不能取代传输的就绪状态或应用策略。

## 运行示例 {#run-the-example}

把下面的程序保存为 `connection_controls.py`：

```python title="connection_controls.py"
--8<-- "examples/python/connection_controls.py"
```

运行：

```console
python connection_controls.py
```

输出如下：

```text
client role=client next_stream=1 read=True write=False
connection windows local=65535 remote=65535
server received max frame size 32768
server received PING b'health01'
client settings acknowledged at 32768
client received PING acknowledgement b'health01'
server effective peer setting 32768
```

## Configuration 作用于本端，SETTINGS 发给对端 {#configuration-is-local-settings-go-to-the-peer}

`Configuration` 设定本端的行为和资源限制，例如标头存储和自动 WINDOW_UPDATE。它在创建 `Connection` 时就已确定。

SETTINGS 参数则发送给对端（[RFC 9113 第 6.5 节](https://www.rfc-editor.org/rfc/rfc9113#section-6.5)）：

```python
--8<-- "examples/python/connection_controls.py:settings"
```

- 把初始设置传给 `initiate_connection()`，之后的修改传给 `update_settings()`。
- 从 `remote_settings` 读取对端发送的值。
- 从 `local_settings` 读取本端的值；对端确认之后，也就是收到 `SettingsAcknowledged` 时，这些值才会改变。

ngh2 会自行把 SETTINGS 和 PING 的确认放入队列，但仍要由你的传输把它们送出去。

## 明确 PING 的用途 {#give-ping-a-purpose}

`send_ping()` 接受恰好 8 个字节，内容由你决定。对端回显这些字节，`PingAcknowledged` 把回显交给你。用载荷把探测与它的定时器对应起来：ngh2 不维护时钟，判定无响应的连接已经失效是你的程序的事。

## 读取连接状态 {#read-connection-state}

```python
--8<-- "examples/python/connection_controls.py:queries"
```

| 属性或方法 | 回答的问题 | 不做的事 |
| --- | --- | --- |
| `role`、`config` | 本端的角色和配置，创建时即已确定 | 修改运行中的连接 |
| `want_read`、`want_write` | 协议处理是否还能继续推进 | 报告套接字是否可读或可写 |
| `next_stream_id` | 下一个本端流将获得的 ID | 预留这个 ID；请使用 `send_request()` 或 `send_push_promise()` 返回的 ID |
| `can_send_request` | 客户端现在能否发起请求 | 保证下一次调用可行；仍要处理 `ConnectionClosingError` |
| `queued_body_size()` | 仍在 ngh2 队列中等待的主体 | 报告分帧、传输或交付的进度；见[流量控制](../guides/flow-control.md) |
| `remote_window_size()` | 对端现在接受多少 DATA | 为生产者预留容量 |
| `local_window_size()` | 本端还能接受多少 DATA | 衡量你的应用自己的队列 |
| `local_settings`、`remote_settings` | 已确认的本端设置和对端的设置 | 描述应用策略 |

流不再被跟踪后，针对该流的窗口查询会抛出 `StreamUnavailableError`。

## 把输出限制在传输能接受的范围内 {#limit-output-to-what-the-transport-accepts}

`data_to_send(amount)` 最多返回 `amount` 字节；下一次调用从上次停下的地方继续：

```python
--8<-- "examples/python/connection_controls.py:chunked"
```

结果为空也可能意味着 DATA 正在等待流量控制。要继续读取对端的输入，让它的 WINDOW_UPDATE 和其他控制帧能够到达。
