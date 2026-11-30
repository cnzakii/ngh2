from collections.abc import Iterable, Mapping
from typing import TypeAlias

from .config import Configuration, Role
from .enums import ErrorCode, Setting
from .events import Event
from .types import Header, Priority

SettingsInput: TypeAlias = Mapping[int, int] | Mapping[Setting, int]

def pack_settings_payload(settings: SettingsInput) -> bytes:
    """Serialize settings for the h2c ``HTTP2-Settings`` header.

    Each setting is encoded as a two-byte identifier followed by a four-byte
    value. The returned payload is not base64url encoded; the HTTP/1.1 layer
    is responsible for that encoding before placing it in the header.

    Args:
        settings: Mapping of HTTP/2 setting identifiers to values.

    Returns:
        The binary HTTP2-Settings payload.

    Raises:
        TypeError: If the input is not an integer mapping.
        ValueError: If an identifier or value is invalid.
    """

class Connection:
    """One client or server endpoint's HTTP/2 protocol state.

    Drive an individual connection from one thread or task at a time. Separate
    connections may be driven concurrently.

    Args:
        role: The local endpoint's role.
        config: Connection behavior and resource limits.

    Attributes:
        role: The immutable local endpoint role.
        config: The immutable connection configuration.

    Raises:
        TypeError: If ``role`` or ``config`` has the wrong type.
        ValueError: If a resource limit is outside its supported range.
        MemoryError: If the HTTP/2 connection state cannot be allocated.
    """

    def __init__(
        self,
        role: Role,
        config: Configuration | None = None,
    ) -> None: ...
    @property
    def role(self) -> Role: ...
    @property
    def config(self) -> Configuration: ...
    def initiate_connection(
        self,
        settings: SettingsInput | None = None,
    ) -> None:
        """Submit the initial SETTINGS frame.

        Args:
            settings: Optional mapping of setting identifiers to values.

        Raises:
            ConnectionStateError: If the connection is already initiated or failed.
            TypeError: If settings are not an integer mapping.
            ValueError: If settings are invalid or exceed the configured limit.
        """
    def initiate_upgrade(
        self,
        settings_payload: bytes,
        *,
        local_settings: SettingsInput | None = None,
        head_request: bool = False,
    ) -> None:
        """Initialize a connection after an HTTP/1.1 h2c upgrade.

        Args:
            settings_payload: Decoded HTTP2-Settings binary payload.
            local_settings: Server settings to send after accepting the upgrade.
            head_request: Whether the upgraded request used the HEAD method.

        Raises:
            ConnectionStateError: If the connection was already initiated or
                failed, or if submitting ``local_settings`` fails after the
                upgrade, which leaves the connection failed.
            TypeError: If an argument has the wrong type.
            ValueError: If the settings payload cannot be decoded, a client
                passes ``local_settings``, or ``local_settings`` exceed the
                configured entry limit. A payload that decodes to an invalid
                setting value does not raise; the connection then ends with
                GOAWAY.
        """
    def receive_data(self, data: bytes | bytearray | memoryview) -> None:
        """Process bytes received from the peer.

        Peer violations that the HTTP/2 state machine handles with GOAWAY do
        not raise here; drive ``data_to_send()`` and handle
        ``ConnectionClosed``. Fatal processing failures raise and invalidate
        the connection.

        Args:
            data: Any object supporting the buffer protocol.

        Raises:
            ConnectionStateError: If the connection is not active or has failed.
            TypeError: If ``data`` does not support the buffer protocol.
            BufferError: If ``data`` is not contiguous.
            ConnectionProtocolError: If peer input fatally violates HTTP/2.
            DenialOfServiceError: If peer input exceeds a resource limit.
        """
    def events(self) -> list[Event]:
        """Return and clear events produced while processing protocol actions.

        Events can be produced by ``initiate_upgrade()``, ``receive_data()``,
        and ``data_to_send()``. When ``data_to_send()`` also produces
        ``ConnectionClosed``, write its returned bytes before closing the
        transport.

        Returns:
            Events in protocol order.
        """
    def data_to_send(self, amount: int | None = None) -> bytes:
        """Return bytes currently ready for a network transport.

        Args:
            amount: Maximum bytes to return, or ``None`` for no limit.

        Returns:
            Serialized bytes ready for a transport. Before initialization or
            when no output is schedulable, returns ``b""``.

        Raises:
            TypeError: If ``amount`` is not an integer or ``None``.
            ValueError: If ``amount`` is negative.
            ConnectionStateError: If the connection has failed.
            MemoryError: If output staging cannot be allocated.
        """
    def send_request(
        self,
        headers: Iterable[Header],
        *,
        end_stream: bool = False,
    ) -> int:
        """Queue request headers and create a client stream.

        Args:
            headers: Iterable of request fields in transmission order. The
                caller supplies the required pseudo-header fields and RFC
                9113-compliant values.
            end_stream: Whether the request has no body or trailers.

        Returns:
            The stream identifier allocated by the HTTP/2 state machine.

        Raises:
            ConnectionStateError: If the connection is not active, is a
                server, or already has 5,000 frames waiting to be sent.
            ConnectionClosingError: If GOAWAY, shutdown or exhausted stream
                identifiers prevent a new request.
            TypeError: If headers or ``end_stream`` have invalid types.
        """
    def send_response(
        self,
        stream_id: int,
        headers: Iterable[Header],
        *,
        end_stream: bool = False,
    ) -> None:
        """Queue final response headers for a server stream.

        Args:
            stream_id: Stream receiving the response.
            headers: Iterable of final response fields in transmission order.
                The caller supplies ``:status`` and RFC 9113-compliant field
                values.
            end_stream: Whether the response has no body or trailers.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
            StreamStateError: If a final response is already pending.
            StreamUnavailableError: If the stream cannot accept a response.
            TypeError: If headers, ``stream_id``, or ``end_stream`` are invalid.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def send_informational_response(
        self,
        stream_id: int,
        headers: Iterable[Header],
    ) -> None:
        """Queue an informational response on an existing stream.

        Args:
            stream_id: Stream receiving the response.
            headers: Iterable of informational response fields in transmission
                order. The caller supplies a valid 1xx ``:status`` and
                otherwise RFC 9113-compliant fields.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
            StreamStateError: If a final response is already pending.
            StreamUnavailableError: If the stream no longer exists.
            TypeError: If headers or ``stream_id`` are invalid.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def send_trailers(self, stream_id: int, headers: Iterable[Header]) -> None:
        """Queue trailers after all queued stream body bytes.

        Args:
            stream_id: Stream whose local direction will be ended.
            headers: Iterable of trailer fields in transmission order. The
                caller is responsible for omitting pseudo-headers and otherwise
                meeting RFC 9113 field requirements.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamStateError: If the stream has no open body or was ended.
            TypeError: If headers or ``stream_id`` are invalid.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def send_push_promise(
        self,
        stream_id: int,
        headers: Iterable[Header],
    ) -> int:
        """Queue a server push promise and reserve a stream.

        Args:
            stream_id: Existing request stream associated with the push.
            headers: Iterable of promised request fields. The caller supplies
                the required pseudo-header fields and RFC 9113-compliant values.

        Returns:
            The reserved promised stream identifier.

        Raises:
            ConnectionStateError: If the connection is not active, is a
                client, or already has 5,000 frames waiting to be sent.
            StreamUnavailableError: If the associated stream is unavailable.
            TypeError: If headers or ``stream_id`` are invalid.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def send_data(
        self,
        stream_id: int,
        data: bytes | bytearray | memoryview,
        *,
        end_stream: bool = False,
    ) -> None:
        """Queue body bytes for a stream.

        Args:
            stream_id: Stream whose body receives the bytes.
            data: Body bytes retained in the outbound queue until the HTTP/2
                engine takes them for DATA framing.
            end_stream: Whether these are the final body bytes.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamStateError: If the stream has no open body or already ended.
            TypeError: If ``data`` is not bytes, bytearray or memoryview.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def end_stream(self, stream_id: int) -> None:
        """End a stream after all queued body bytes are consumed.

        Args:
            stream_id: Stream whose local sending direction should end.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamStateError: If the stream has no open body.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def reset_stream(
        self,
        stream_id: int,
        error_code: int = ErrorCode.CANCEL,  # noqa: PYI011 - documented default
        *,
        after_end_stream: bool = False,
    ) -> None:
        """Queue an RST_STREAM frame.

        By default the stream stops at once, and headers, body bytes, and
        trailers still queued for it are discarded. With
        ``after_end_stream=True``, those frames are sent first and
        RST_STREAM follows the frame that ends the local direction. If the
        peer has ended its direction by then, the stream closes normally and
        no RST_STREAM is sent. A server can use this with ``NO_ERROR`` to stop
        a request body it no longer needs after a complete response.

        Args:
            stream_id: Stream to terminate.
            error_code: HTTP/2 wire error code.
            after_end_stream: Whether to send the stream's queued frames
                first. The local direction must already be ended.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamStateError: If ``after_end_stream`` is set before the
                local direction is ended.
            StreamUnavailableError: If ``after_end_stream`` is set for a
                stream that is not open.
            TypeError: If an argument is not an integer.
            ValueError: If an argument is outside its wire range.
        """
    def update_settings(self, settings: SettingsInput) -> None:
        """Queue a SETTINGS update.

        Args:
            settings: Mapping of setting identifiers to unsigned values.

        Raises:
            ConnectionStateError: If the connection is not active.
            TypeError: If settings are not an integer mapping.
            ValueError: If values are invalid or the mapping is too large.
        """
    def send_ping(
        self, opaque_data: bytes = b"\x00\x00\x00\x00\x00\x00\x00\x00"
    ) -> None:
        """Queue a PING frame with an eight-byte payload.

        Args:
            opaque_data: Exactly eight opaque bytes echoed by the peer.

        Raises:
            ConnectionStateError: If the connection is not active.
            TypeError: If ``opaque_data`` is not bytes.
            ValueError: If it is not exactly eight bytes long.
        """
    def send_goaway(
        self,
        error_code: int = ErrorCode.NO_ERROR,  # noqa: PYI011 - documented default
        *,
        last_stream_id: int | None = None,
        debug_data: bytes = b"",
    ) -> None:
        """Queue a GOAWAY frame without closing the transport.

        Args:
            error_code: HTTP/2 wire error code.
            last_stream_id: Last peer stream that may have been processed.
            debug_data: Opaque diagnostic bytes copied into the frame.

        Raises:
            ConnectionStateError: If the connection is not active.
            TypeError: If an argument has the wrong type.
            ValueError: If an integer is outside its wire range.
        """
    def send_shutdown_notice(self) -> None:
        """Queue the first GOAWAY in a server graceful-shutdown sequence.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
        """
    def terminate_connection(
        self,
        error_code: int = ErrorCode.NO_ERROR,  # noqa: PYI011 - documented default
        *,
        last_stream_id: int | None = None,
    ) -> None:
        """Queue a final GOAWAY and terminate session processing.

        Frames still queued for any stream, including body bytes and
        trailers, are discarded. Use ``send_goaway()`` instead to let accepted
        streams finish first.

        After this call, use ``data_to_send()`` to obtain the final output.
        Writing that output and handling ``ConnectionClosed`` completes the
        caller-owned transport lifecycle.

        Args:
            error_code: HTTP/2 wire error code.
            last_stream_id: Optional final peer stream identifier.

        Raises:
            ConnectionStateError: If the connection is not active.
            TypeError: If an argument is not an integer.
            ValueError: If an argument is outside its wire range.
        """
    def consume_received_data(self, stream_id: int, amount: int) -> None:
        """Release manually consumed application data bytes.

        Args:
            stream_id: Stream that delivered those bytes.
            amount: Application data bytes consumed, normally
                ``len(event.data)`` for a ``DataReceived`` event. Frame padding
                is consumed internally.

        Raises:
            ConnectionStateError: If the connection is not active or automatic
                receive-window updates are enabled.
            TypeError: If ``amount`` or ``stream_id`` is not an integer.
            ValueError: If ``stream_id`` is outside its wire range, or ``amount``
                exceeds the bytes received on the stream and not yet consumed, including
                on a stream that delivered none.
        """
    def set_local_window_size(
        self,
        window_size: int,
        *,
        stream_id: int = 0,
    ) -> None:
        """Set an absolute receive-window target.

        Args:
            window_size: Bytes this endpoint is prepared to receive at the
                selected scope.
            stream_id: Stream to update, or zero for the connection window.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamUnavailableError: If a nonzero stream does not exist.
            TypeError: If an argument is not an integer.
            ValueError: If an argument is outside its protocol range.

        This changes advertised capacity without marking received application
        data as consumed. Use ``consume_received_data()`` for consumption
        accounting when automatic window updates are disabled.
        """
    def send_priority_update(self, stream_id: int, field_value: bytes) -> bool:
        """Queue an RFC 9218 PRIORITY_UPDATE frame from a client.

        Args:
            stream_id: Stream whose priority is updated.
            field_value: Raw RFC 9218 Priority field value as bytes, including
                bytes subclasses.

        Returns:
            ``True`` when queued, or ``False`` once the peer's SETTINGS have not
            enabled extensible priority by sending ``NO_RFC7540_PRIORITIES=1``.

        Raises:
            ConnectionStateError: If the connection is not active or is a server.
            TypeError: If ``field_value`` is not bytes.
            ValueError: If ``stream_id`` is outside its wire range, or the payload
                cannot fit in an HTTP/2 frame.
        """
    def set_stream_priority(
        self,
        stream_id: int,
        priority: Priority,
        *,
        ignore_client_signal: bool = False,
    ) -> bool:
        """Apply RFC 9218 scheduling parameters to a server stream.

        Args:
            stream_id: Existing stream to reschedule.
            priority: New urgency and incremental parameters.
            ignore_client_signal: Whether future client updates are ignored.

        Returns:
            ``True`` when applied, or ``False`` when local extensible priority
            has not been enabled.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
            StreamUnavailableError: If the stream does not exist.
            TypeError: If ``priority`` is not a ``Priority``.
            ValueError: If ``stream_id`` is outside its wire range, or urgency is
                negative or does not fit 32 bits.
        """
    def get_stream_priority(self, stream_id: int) -> Priority | None:
        """Return RFC 9218 priority for a server stream.

        Args:
            stream_id: Existing stream to query.

        Returns:
            Current priority, or ``None`` when extensible priority is disabled.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
            StreamUnavailableError: If the stream does not exist.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def send_alt_svc(
        self,
        field_value: bytes,
        *,
        stream_id: int = 0,
        origin: bytes = b"",
    ) -> None:
        """Queue an RFC 7838 ALTSVC frame from a server.

        Args:
            field_value: Raw Alt-Svc field value as bytes, including bytes
                subclasses.
            stream_id: Associated stream, or zero for an origin advertisement.
            origin: Required origin for connection-level advertisements, as
                bytes including bytes subclasses.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
            TypeError: If byte fields or ``stream_id`` have wrong types.
            ValueError: If ``stream_id`` is outside its wire range, or origin and stream
                scope are inconsistent.
        """
    def send_origins(self, origins: Iterable[bytes]) -> None:
        """Queue an RFC 8336 ORIGIN frame from a server.

        Args:
            origins: Byte origins advertised by this connection.

        Raises:
            ConnectionStateError: If the connection is not active or is a client.
            TypeError: If an origin is not bytes.
            ValueError: If the payload cannot fit in an HTTP/2 frame.
        """
    @property
    def want_read(self) -> bool:
        """Whether the session expects more peer input.

        Returns:
            ``True`` while reading may advance the connection.

        Raises:
            ConnectionStateError: If the connection is not active.
        """
    @property
    def want_write(self) -> bool:
        """Whether the session has schedulable output.

        Returns:
            ``True`` while ``data_to_send()`` may advance output.

        Raises:
            ConnectionStateError: If the connection is not active.
        """
    @property
    def next_stream_id(self) -> int:
        """Return the next locally initiated stream ID.

        Returns:
            The next client or server stream identifier for this role.

        Raises:
            ConnectionStateError: If the connection is not active.
        """
    @property
    def can_send_request(self) -> bool:
        """Whether a client request can currently be submitted.

        Returns:
            ``False`` after peer GOAWAY, shutdown, or ID exhaustion, and while
            5,000 frames are waiting to be sent.

        Raises:
            ConnectionStateError: If the connection is not active.
        """
    def queued_body_size(self, stream_id: int | None = None) -> int:
        """Return body bytes still waiting in ngh2's outbound queue.

        Args:
            stream_id: Stream to query, or ``None`` for the connection total.

        Returns:
            Body bytes accepted by ``send_data()`` that the HTTP/2 engine has
            not yet taken. This excludes framed output and transport buffers.

        Raises:
            TypeError: If ``stream_id`` is not an integer or ``None``.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def remote_window_size(self, stream_id: int = 0) -> int:
        """Return an outbound flow-control window.

        Args:
            stream_id: Stream to query, or ``0`` for the connection.

        Returns:
            Bytes the peer currently permits at the selected scope.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamUnavailableError: If a nonzero stream does not exist.
            TypeError: If ``stream_id`` is not an integer.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    def local_window_size(self, stream_id: int = 0) -> int:
        """Return an inbound flow-control window.

        Args:
            stream_id: Stream to query, or ``0`` for the connection.

        Returns:
            Bytes this endpoint currently permits at the selected scope.

        Raises:
            ConnectionStateError: If the connection is not active.
            StreamUnavailableError: If a nonzero stream does not exist.
            TypeError: If ``stream_id`` is not an integer.
            ValueError: If ``stream_id`` is outside its wire range.
        """
    @property
    def local_settings(self) -> dict[Setting, int]:
        """Return local SETTINGS values acknowledged by the peer.

        ``NO_RFC7540_PRIORITIES`` is ``0xFFFFFFFF``, an unknown value, until
        the peer acknowledges SETTINGS that include it.

        Returns:
            A new mapping containing known setting identifiers and values.

        Raises:
            ConnectionStateError: If the connection is not active.
        """
    @property
    def remote_settings(self) -> dict[Setting, int]:
        """Return effective peer SETTINGS values.

        Before the peer's first SETTINGS, ``NO_RFC7540_PRIORITIES`` is
        ``0xFFFFFFFF`` to represent an unknown value.

        Returns:
            A new mapping containing known setting identifiers and values.

        Raises:
            ConnectionStateError: If the connection is not active.
        """
