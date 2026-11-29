---
title: 第一次交换
description: 安装 ngh2，然后在内存中运行一个 HTTP/2 客户端和服务器，完成一次请求与响应的交换。
source_commit: 96c18ac
---

# 完成第一次 HTTP/2 交换

学完本教程，你会得到一个 Python 脚本：其中的 HTTP/2 客户端发送 `GET /hello`，服务器以 `200` 和一段简短的主体作答。整个过程不打开任何套接字，每个字节都由你的代码从一端交给另一端；ngh2 对真实程序的要求也正是如此。

## 准备工作 {#before-you-start}

- CPython 3.10 或更高版本，以及一个终端。

## 安装 ngh2 {#install-ngh2}

为这几篇教程新建一个目录，在其中安装 ngh2。后面各页的脚本都放在这个目录里。

=== "uv"

    ```console
    uv init --bare h2-tour
    cd h2-tour
    uv add ngh2
    ```

    教程中用 `python` 运行脚本；在 uv 项目里请换成 `uv run`，例如 `uv run first_round_trip.py`。

=== "pip"

    ```console
    mkdir h2-tour
    cd h2-tour
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install ngh2
    ```

    在 Windows 上，用 `.venv\Scripts\activate` 激活虚拟环境。

wheel 已打包 libnghttp2，覆盖 Linux（glibc 和 musl）、macOS 和 Windows，无需安装任何系统库。

## 运行示例 {#run-the-exchange}

把下面的程序保存到 `h2-tour` 中，命名为 `first_round_trip.py`：

```python title="first_round_trip.py"
--8<-- "examples/python/first_round_trip.py"
```

运行：

```console
python first_round_trip.py
```

输出如下：

```text
server received GET /hello on stream 1
client received 200 with b'Hello over HTTP/2\n'
```

接下来的五节逐段讲解这个程序。其中的代码都摘自 `first_round_trip.py`，不需要再输入。

## 在两端之间传递字节 {#carry-bytes-between-the-two-sides}

```python
--8<-- "examples/python/first_round_trip.py:transfer"
```

`Connection` 从不读写套接字。`data_to_send()` 返回它为对端排好的字节，`receive_data()` 接收从对端到达的字节。`transfer()` 把一端的输出直接交给另一端，以此代替网络。

## 在两端建立连接 {#open-the-connection-on-both-sides}

```python
--8<-- "examples/python/first_round_trip.py:setup"
```

每一端按自己的 `Role` 创建 `Connection`，再调用 `initiate_connection()`，把自己的连接前言（connection preface）放入队列：连接前言是一个 SETTINGS 帧，客户端还要在它前面加上一个固定的魔术字符串（[RFC 9113 第 3.4 节](https://www.rfc-editor.org/rfc/rfc9113#section-3.4)）。每一端都必须确认对方的 SETTINGS（[第 6.5.3 节](https://www.rfc-editor.org/rfc/rfc9113#section-6.5.3)）；ngh2 会替你把确认放入队列，但仍要由你的代码把它送过去。所以建立连接需要四次单向传递。

`events()` 返回上次调用之后发生的事件。建立连接时会产生 `SettingsReceived` 和 `SettingsAcknowledged` 事件，这个程序用不到，所以取出后直接丢弃。

## 发送请求 {#send-the-request}

```python
--8<-- "examples/python/first_round_trip.py:request"
```

`send_request()` 接收由 `(name, value)` 字节对组成的标头字段。请求以伪标头字段 `:method`、`:scheme`、`:authority` 和 `:path` 开头，它们必须排在所有普通字段之前（[RFC 9113 第 8.3.1 节](https://www.rfc-editor.org/rfc/rfc9113#section-8.3.1)）。`end_stream=True` 表示后面没有主体。

这次调用会打开一个新流并返回它的 ID。客户端的流使用奇数 ID，从 1 开始（[RFC 9113 第 5.1.1 节](https://www.rfc-editor.org/rfc/rfc9113#section-5.1.1)）。把请求放入队列时还不会发送任何内容：这些字节要等到 `transfer()` 中下一次调用 `data_to_send()` 时才会发出。

## 在服务器上作答 {#answer-on-the-server}

```python
--8<-- "examples/python/first_round_trip.py:server"
```

服务器收到的字节变成一个 `RequestReceived` 事件，其中带有请求的 `stream_id` 和 `headers`。服务器在同一个流上作答：`send_response()` 把以 `:status` 开头的标头节放入队列，`send_data()` 把主体放入队列。最后一次调用传入 `end_stream=True`，结束响应。

## 读取响应 {#read-the-response}

```python
--8<-- "examples/python/first_round_trip.py:client"
```

客户端先收到带有响应标头节的 `ResponseReceived`，再收到带有主体的 `DataReceived`。每个 `DataReceived` 对应一个 DATA 帧，所以较大的主体会分成多个事件到达；这里的主体一个事件就装得下。

## 小结 {#recap}

- 每一端一个 `Connection`，按自己的 `Role` 创建，用 `initiate_connection()` 启动。
- `send_request()`、`send_response()` 和 `send_data()` 只把协议工作放入队列；`data_to_send()` 返回要写出的字节。
- 读到的字节交给 `receive_data()`，`events()` 告诉你这些字节意味着什么。

## 下一步 {#next-steps}

- [理解协议模型](protocol-model.md)：在一个连接上运行两个请求，并说明哪些工作归你的程序负责。
- `Connection` 见 [API 参考](../reference/connection.md)，这里用到的事件见[事件参考](../reference/events.md)。
