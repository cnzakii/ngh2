---
title: Your first exchange
description: Install ngh2, then run an HTTP/2 client and server that exchange one request and response in memory.
---

# Run your first HTTP/2 exchange

By the end of this tutorial you will have a Python script in which an HTTP/2
client sends `GET /hello` and a server answers `200` with a short body. No
socket is opened: your code carries every byte from one side to the other,
which is what ngh2 expects a real program to do too.

## Before you start

- CPython 3.10 or newer, and a terminal.

## Install ngh2

Create a directory for the tutorials and install ngh2 there. Every script on
these pages goes in this directory.

=== "uv"

    ```console
    uv init --bare h2-tour
    cd h2-tour
    uv add ngh2
    ```

    The tutorials run scripts with `python`; in a uv project, type `uv run`
    in its place, as in `uv run first_round_trip.py`.

=== "pip"

    ```console
    mkdir h2-tour
    cd h2-tour
    python -m venv .venv
    source .venv/bin/activate
    python -m pip install ngh2
    ```

    On Windows, activate the environment with `.venv\Scripts\activate`.

Wheels bundle libnghttp2 for Linux (glibc and musl), macOS and Windows, so no
system library is needed.

## Run the exchange

Save this program as `first_round_trip.py` in `h2-tour`:

```python title="first_round_trip.py"
--8<-- "examples/python/first_round_trip.py"
```

Run it:

```console
python first_round_trip.py
```

It prints:

```text
server received GET /hello on stream 1
client received 200 with b'Hello over HTTP/2\n'
```

The next five sections explain the program part by part. Their code is
copied from `first_round_trip.py`, so there is nothing more to type.

## Carry bytes between the two sides

```python
--8<-- "examples/python/first_round_trip.py:transfer"
```

A `Connection` never reads or writes a socket. `data_to_send()` returns the
bytes it has queued for the peer, and `receive_data()` takes bytes that
arrived from the peer. `transfer()` stands in for the network by handing one
side's output straight to the other.

## Open the connection on both sides

```python
--8<-- "examples/python/first_round_trip.py:setup"
```

Each side creates a `Connection` for its `Role` and calls
`initiate_connection()`, which queues its connection preface: a SETTINGS
frame, preceded on the client by a fixed magic string
([RFC 9113 §3.4](https://www.rfc-editor.org/rfc/rfc9113#section-3.4)).
Each side must acknowledge the other's SETTINGS
([§6.5.3](https://www.rfc-editor.org/rfc/rfc9113#section-6.5.3)); ngh2 queues
the acknowledgement for you, but your code still has to carry it. That is why
four one-way transfers complete the setup.

`events()` returns what happened since the last call. The setup produces
`SettingsReceived` and `SettingsAcknowledged` events, which this program does
not need, so it drains and discards them.

## Send the request

```python
--8<-- "examples/python/first_round_trip.py:request"
```

`send_request()` takes the header fields as `(name, value)` byte pairs. A
request starts with the pseudo-header fields `:method`, `:scheme`,
`:authority` and `:path`, before any ordinary field
([RFC 9113 §8.3.1](https://www.rfc-editor.org/rfc/rfc9113#section-8.3.1)).
`end_stream=True` says no body follows.

The call opens a new stream and returns its ID. Clients number their streams
with odd IDs, starting at 1
([RFC 9113 §5.1.1](https://www.rfc-editor.org/rfc/rfc9113#section-5.1.1)).
Queuing the request sends nothing yet: the bytes leave with the next
`data_to_send()`, inside `transfer()`.

## Answer on the server

```python
--8<-- "examples/python/first_round_trip.py:server"
```

The bytes the server received become a `RequestReceived` event, with the
request's `stream_id` and its `headers`. The server answers on the same
stream: `send_response()` queues the header section, starting with
`:status`, and `send_data()` queues the body. `end_stream=True` on the last
call ends the response.

## Read the response

```python
--8<-- "examples/python/first_round_trip.py:client"
```

The client gets `ResponseReceived` with the response's header section, then
`DataReceived` with the body. Each `DataReceived` carries one DATA frame, so a
larger body arrives as several events; this one fits in one.

## Recap

- One `Connection` per side, created for its `Role` and started with
  `initiate_connection()`.
- `send_request()`, `send_response()` and `send_data()` only queue protocol
  work; `data_to_send()` returns the bytes to write.
- Bytes you read go to `receive_data()`, and `events()` tells you what they
  meant.

## Next steps

- [Understand the protocol model](protocol-model.md) runs two requests on one
  connection and shows what your program owns.
- The [API reference](../reference/connection.md) for `Connection`, and the
  [events reference](../reference/events.md) for the events used here.
