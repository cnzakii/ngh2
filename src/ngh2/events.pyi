from collections.abc import Mapping

from .enums import ErrorCode, Setting
from .exceptions import NGH2Error
from .types import Header

class Event:
    """Base type for events produced during HTTP/2 protocol processing."""

    __match_args__ = ()

class RequestReceived(Event):
    """A complete request header block was received.

    Attributes:
        stream_id: Stream carrying the request.
        headers: Decoded request fields in wire order.
        end_stream: Whether the peer ended its sending direction.
    """

    __match_args__ = ("stream_id", "headers", "end_stream")

    def __init__(
        self,
        stream_id: int,
        headers: tuple[Header, ...],
        end_stream: bool,
    ) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def headers(self) -> tuple[Header, ...]: ...
    @property
    def end_stream(self) -> bool: ...

class ResponseReceived(Event):
    """A complete final response header block was received.

    Attributes:
        stream_id: Stream carrying the response.
        headers: Decoded response fields in wire order.
        end_stream: Whether the peer ended its sending direction.
    """

    __match_args__ = ("stream_id", "headers", "end_stream")

    def __init__(
        self,
        stream_id: int,
        headers: tuple[Header, ...],
        end_stream: bool,
    ) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def headers(self) -> tuple[Header, ...]: ...
    @property
    def end_stream(self) -> bool: ...

class InformationalResponseReceived(Event):
    """A 1xx response other than the forbidden 101 response was received.

    Attributes:
        stream_id: Stream carrying the response.
        headers: Decoded informational response fields.
    """

    __match_args__ = ("stream_id", "headers")

    def __init__(self, stream_id: int, headers: tuple[Header, ...]) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def headers(self) -> tuple[Header, ...]: ...

class TrailersReceived(Event):
    """A trailing header block was received for a stream.

    Attributes:
        stream_id: Stream carrying the trailers.
        headers: Decoded trailer fields.
    """

    __match_args__ = ("stream_id", "headers")

    def __init__(self, stream_id: int, headers: tuple[Header, ...]) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def headers(self) -> tuple[Header, ...]: ...

class PushedStreamReceived(Event):
    """A server reserved a stream with a PUSH_PROMISE frame.

    Attributes:
        stream_id: Existing stream associated with the promise.
        promised_stream_id: Newly reserved stream.
        headers: Decoded promised request fields.
    """

    __match_args__ = ("stream_id", "promised_stream_id", "headers")

    def __init__(
        self,
        stream_id: int,
        promised_stream_id: int,
        headers: tuple[Header, ...],
    ) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def promised_stream_id(self) -> int: ...
    @property
    def headers(self) -> tuple[Header, ...]: ...

class DataReceived(Event):
    """One complete DATA frame payload was received.

    Attributes:
        stream_id: Stream carrying the payload.
        data: Application data, excluding frame padding.
        end_stream: Whether the peer ended its sending direction.
    """

    __match_args__ = (
        "stream_id",
        "data",
        "end_stream",
    )

    def __init__(
        self,
        stream_id: int,
        data: bytes,
        end_stream: bool,
    ) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def data(self) -> bytes: ...
    @property
    def end_stream(self) -> bool: ...

class StreamReset(Event):
    """The peer sent RST_STREAM for a stream.

    A reset that arrives after the stream has closed publishes no event.

    Attributes:
        stream_id: Reset stream.
        error_code: Wire error code supplied by the peer, as an ``ErrorCode``
            member when known.
    """

    __match_args__ = ("stream_id", "error_code")

    def __init__(self, stream_id: int, error_code: int) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def error_code(self) -> ErrorCode | int: ...

class StreamClosed(Event):
    """The HTTP/2 state machine closed a stream.

    Attributes:
        stream_id: Closed stream.
        error_code: State-machine closure reason, including zero for ordinary
            completion.
        local_error: Delayed local operation failure that caused closure, or
            ``None`` when closure followed normal protocol progress or peer
            action.
    """

    __match_args__ = ("stream_id", "error_code", "local_error")

    def __init__(
        self,
        stream_id: int,
        error_code: int,
        local_error: NGH2Error | None,
    ) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def error_code(self) -> ErrorCode | int: ...
    @property
    def local_error(self) -> NGH2Error | None: ...

class SettingsReceived(Event):
    """A non-acknowledgement SETTINGS frame was received.

    Attributes:
        settings: Received values keyed by ``Setting`` members, or by
            integers for unknown identifiers.
    """

    __match_args__ = ("settings",)

    def __init__(self, settings: dict[int, int]) -> None: ...
    @property
    def settings(self) -> Mapping[Setting | int, int]: ...

class SettingsAcknowledged(Event):
    """The peer acknowledged the oldest outstanding local SETTINGS frame."""

    __match_args__ = ()

class PingReceived(Event):
    """A PING request was received; its acknowledgement is automatic.

    Attributes:
        opaque_data: Eight bytes supplied by the peer.
    """

    __match_args__ = ("opaque_data",)

    def __init__(self, opaque_data: bytes) -> None: ...
    @property
    def opaque_data(self) -> bytes: ...

class PingAcknowledged(Event):
    """The peer acknowledged a PING payload.

    Attributes:
        opaque_data: Eight bytes echoed by the peer.
    """

    __match_args__ = ("opaque_data",)

    def __init__(self, opaque_data: bytes) -> None: ...
    @property
    def opaque_data(self) -> bytes: ...

class WindowUpdated(Event):
    """The peer increased a stream or connection send window.

    Attributes:
        stream_id: Updated stream, or zero for connection scope.
        increment: Positive window increment from the frame.
    """

    __match_args__ = ("stream_id", "increment")

    def __init__(self, stream_id: int, increment: int) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def increment(self) -> int: ...

class GoAwayReceived(Event):
    """The peer began or completed connection shutdown with GOAWAY.

    Attributes:
        last_stream_id: Last local stream the peer may have processed.
        error_code: Wire shutdown reason, as an ``ErrorCode`` member when
            known.
        debug_data: Opaque diagnostics supplied by the peer.
    """

    __match_args__ = ("last_stream_id", "error_code", "debug_data")

    def __init__(
        self,
        last_stream_id: int,
        error_code: int,
        debug_data: bytes,
    ) -> None: ...
    @property
    def last_stream_id(self) -> int: ...
    @property
    def error_code(self) -> ErrorCode | int: ...
    @property
    def debug_data(self) -> bytes: ...

class ConnectionClosed(Event):
    """The HTTP/2 state machine has finished connection processing.

    When this event is produced by ``Connection.data_to_send()``, the caller
    must write the bytes returned by that call before closing its transport.
    It also ends every stream still open, which gets no ``StreamClosed``.

    Attributes:
        error_code: Final HTTP/2 shutdown reason, as an ``ErrorCode``
            member when known.
        debug_data: Opaque diagnostics associated with that reason.
    """

    __match_args__ = ("error_code", "debug_data")

    def __init__(
        self,
        error_code: int,
        debug_data: bytes,
    ) -> None: ...
    @property
    def error_code(self) -> ErrorCode | int: ...
    @property
    def debug_data(self) -> bytes: ...

class AltSvcReceived(Event):
    """An RFC 7838 alternative service advertisement was received.

    Attributes:
        stream_id: Associated stream, or zero for origin scope.
        origin: Advertised origin for connection-level advertisements.
        field_value: Raw Alt-Svc field value.
    """

    __match_args__ = ("stream_id", "origin", "field_value")

    def __init__(self, stream_id: int, origin: bytes, field_value: bytes) -> None: ...
    @property
    def stream_id(self) -> int: ...
    @property
    def origin(self) -> bytes: ...
    @property
    def field_value(self) -> bytes: ...

class OriginReceived(Event):
    """An RFC 8336 authoritative-origin advertisement was received.

    Attributes:
        origins: Origins for which the connection claims authority.
    """

    __match_args__ = ("origins",)

    def __init__(self, origins: tuple[bytes, ...]) -> None: ...
    @property
    def origins(self) -> tuple[bytes, ...]: ...

class PriorityUpdateReceived(Event):
    """An RFC 9218 priority field value was received for an open stream.

    An update for a closed stream publishes no event. An update for a stream
    the client has not opened yet publishes none either; it applies once the
    stream opens.

    Attributes:
        prioritized_stream_id: Stream targeted by the update.
        field_value: Raw Priority field value.
    """

    __match_args__ = ("prioritized_stream_id", "field_value")

    def __init__(self, prioritized_stream_id: int, field_value: bytes) -> None: ...
    @property
    def prioritized_stream_id(self) -> int: ...
    @property
    def field_value(self) -> bytes: ...
