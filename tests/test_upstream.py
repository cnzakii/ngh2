"""HTTP/2 rules the pinned libnghttp2 v1.71.0 does not follow.

ngh2 leaves these to libnghttp2 rather than working around them. Each test
asserts the RFC behavior and is a strict expected failure, so a dependency
update that fixes one fails here until its marker is removed.
"""

from collections.abc import Callable

import pytest

from ngh2 import (
    Connection,
    ConnectionClosed,
    ErrorCode,
    OriginReceived,
    Priority,
    PriorityUpdateReceived,
    Setting,
)

REQUEST = [
    (b":method", b"GET"),
    (b":scheme", b"https"),
    (b":authority", b"example.test"),
    (b":path", b"/"),
]
PRIORITIES = {Setting.NO_RFC7540_PRIORITIES: 1}
Connect = Callable[..., tuple[Connection, Connection]]


def upstream(reason: str) -> pytest.MarkDecorator:
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=reason)


def frame(frame_type: int, flags: int, payload: bytes) -> bytes:
    """Serialize one frame on stream 0."""
    return (
        len(payload).to_bytes(3, "big")
        + bytes([frame_type, flags, 0, 0, 0, 0])
        + payload
    )


def closed_with(connection: Connection) -> ErrorCode | int | None:
    connection.data_to_send()
    closed = [
        item for item in connection.events() if isinstance(item, ConnectionClosed)
    ]
    return closed[0].error_code if closed else None


def goaway_stream_ids(data: bytes) -> list[int]:
    stream_ids = []
    while data:
        length = int.from_bytes(data[:3], "big")
        if data[3] == 0x7:
            stream_ids.append(int.from_bytes(data[9:13], "big"))
        data = data[9 + length :]
    return stream_ids


def rejects(call: Callable[[], object]) -> bool:
    try:
        call()
    except ValueError:
        return True
    return False


@upstream("PRIORITY on stream 0 is ignored; RFC 9113 section 6.3")
def test_priority_frame_on_stream_zero_is_a_connection_error(
    connected: Connect,
) -> None:
    _, server = connected()

    server.receive_data(frame(0x2, 0, bytes(5)))

    assert closed_with(server) == ErrorCode.PROTOCOL_ERROR


@upstream("PRIORITY_UPDATE for stream 0 is accepted; RFC 9218 section 7.1")
def test_priority_update_for_stream_zero_is_a_connection_error(
    connected: Connect,
) -> None:
    _, server = connected(PRIORITIES)

    server.receive_data(frame(0x10, 0, bytes(4) + b"u=1"))

    assert not any(isinstance(item, PriorityUpdateReceived) for item in server.events())
    assert closed_with(server) == ErrorCode.PROTOCOL_ERROR


@upstream("queued GOAWAY frames can raise last_stream_id; RFC 9113 section 6.8")
def test_goaway_never_raises_the_last_stream_id(connected: Connect) -> None:
    client, server = connected()
    for _ in range(2):
        client.send_request(REQUEST, end_stream=True)
    server.receive_data(client.data_to_send())
    server.events()

    server.send_goaway(last_stream_id=1)
    server.send_goaway(last_stream_id=3)

    assert goaway_stream_ids(server.data_to_send()) == [1, 1]


@upstream("a server may queue ENABLE_PUSH=1; RFC 9113 section 6.5.2")
def test_server_cannot_enable_push(connected: Connect) -> None:
    _, server = connected()

    assert rejects(lambda: server.update_settings({Setting.ENABLE_PUSH: 1}))


@upstream("extended CONNECT can be withdrawn; RFC 8441 section 3")
def test_extended_connect_cannot_be_withdrawn(connected: Connect) -> None:
    _, server = connected({Setting.ENABLE_CONNECT_PROTOCOL: 1})

    assert rejects(
        lambda: server.update_settings({Setting.ENABLE_CONNECT_PROTOCOL: 0}),
    )


@upstream("ORIGIN flag handling is inverted; RFC 8336 section 2.2")
@pytest.mark.parametrize(("flags", "processed"), [(0x01, False), (0x10, True)])
def test_origin_flags(connected: Connect, flags: int, processed: bool) -> None:
    client, _ = connected()
    origin = b"https://example.test"

    client.receive_data(frame(0xC, flags, len(origin).to_bytes(2, "big") + origin))

    received = any(isinstance(item, OriginReceived) for item in client.events())
    assert received is processed


@upstream("a stream with an unsent RST_STREAM still counts; RFC 9113 section 5.1.2")
def test_closed_stream_with_an_unsent_reset_frees_its_concurrency_slot(
    connected: Connect,
) -> None:
    client, server = connected({Setting.MAX_CONCURRENT_STREAMS: 1})
    stream_id = client.send_request(REQUEST)
    server.receive_data(client.data_to_send())
    server.send_response(stream_id, [(b":status", b"204")], end_stream=True)
    client.receive_data(server.data_to_send())
    server.reset_stream(stream_id, ErrorCode.NO_ERROR)

    # The reset waits unsent while the client ends the stream and opens the next.
    client.end_stream(stream_id)
    client.send_request(REQUEST, end_stream=True)
    server.receive_data(client.data_to_send())

    assert closed_with(server) is None


@upstream("one invalid priority parameter discards the field; RFC 9218 section 4")
@pytest.mark.parametrize(
    ("field_value", "priority"),
    [(b"u=1, i=42", Priority(1)), (b"u=99, i", Priority(3, True))],
)
def test_invalid_priority_parameters_are_ignored_individually(
    connected: Connect,
    field_value: bytes,
    priority: Priority,
) -> None:
    client, server = connected(PRIORITIES)
    stream_id = client.send_request(
        [*REQUEST, (b"priority", field_value)], end_stream=True
    )
    server.receive_data(client.data_to_send())
    server.events()

    assert server.get_stream_priority(stream_id) == priority
