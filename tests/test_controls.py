from collections.abc import Callable
from enum import Enum
from typing import cast

import pytest

from ngh2 import (
    AltSvcReceived,
    Configuration,
    Connection,
    ConnectionStateError,
    ErrorCode,
    GoAwayReceived,
    OriginReceived,
    PingAcknowledged,
    PingReceived,
    Priority,
    PriorityUpdateReceived,
    PushDisabledError,
    PushedStreamReceived,
    ResponseReceived,
    Role,
    Setting,
    SettingsAcknowledged,
    SettingsReceived,
    StreamClosed,
    StreamReset,
    StreamUnavailableError,
    WindowUpdated,
    pack_settings_payload,
)

Connect = Callable[..., tuple[Connection, Connection]]


class FieldBytes(bytes):
    def __len__(self):
        raise AssertionError("field lengths must use the underlying bytes")

    def __bool__(self):
        raise AssertionError("field emptiness must use the underlying bytes")

    def __bytes__(self):
        raise AssertionError("field conversion must use the underlying bytes")


class FieldEnum(bytes, Enum):
    ALT_SVC = b'h3=":443"'
    ORIGIN = b"https://example.test"
    EMPTY = b""
    PRIORITY = b"u=1, i"
    PING = b"12345678"
    SHORT = b"short"
    DEBUG = b"done"
    SETTINGS = b"\x00\x03\x00\x00\x00\x0a"


class TestControlFrames:
    def test_settings_payload_uses_http2_settings_wire_format(self):
        payload = pack_settings_payload({Setting.MAX_FRAME_SIZE: 32_768})

        assert payload == b"\x00\x05\x00\x00\x80\x00"

    def test_settings_payload_rejects_non_mapping_input(self):
        with pytest.raises(TypeError, match="settings must be a mapping"):
            pack_settings_payload(cast(dict[int, int], []))

    def test_wire_integer_arguments_reject_fractional_values(self):
        with pytest.raises(TypeError):
            pack_settings_payload({Setting.MAX_FRAME_SIZE: cast(int, 1.5)})

        server = Connection(Role.SERVER)
        server.initiate_connection()
        with pytest.raises(TypeError):
            server.data_to_send(cast(int, 1.5))
        with pytest.raises(TypeError):
            server.send_goaway(cast(int, 1.5))
        with pytest.raises(TypeError):
            server.send_alt_svc(b'h3=":443"', stream_id=cast(int, 1.5))
        with pytest.raises(ValueError, match="last_stream_id is out of range"):
            server.send_goaway(last_stream_id=-1)

    @pytest.mark.parametrize("byte_type", [bytes, FieldBytes, FieldEnum])
    def test_ping_requires_exactly_eight_bytes(self, byte_type):
        client = Connection(Role.CLIENT)
        client.initiate_connection()

        with pytest.raises(ValueError, match="exactly 8 bytes"):
            client.send_ping(byte_type(b"short"))

    def test_goaway_requires_a_peer_stream_identifier(self):
        server = Connection(Role.SERVER)
        server.initiate_connection()

        with pytest.raises(ValueError, match="Invalid argument"):
            server.send_goaway(last_stream_id=2)
        with pytest.raises(ValueError, match="Invalid argument"):
            server.terminate_connection(last_stream_id=2)
        server.send_ping()

    @pytest.mark.parametrize("byte_type", [bytes, FieldBytes, FieldEnum])
    def test_h2c_upgrade_uses_binary_settings_payload(self, byte_type):
        settings = {Setting.MAX_CONCURRENT_STREAMS: 10}
        payload = byte_type(pack_settings_payload(settings))
        client = Connection(Role.CLIENT)
        server = Connection(Role.SERVER)

        client.initiate_upgrade(payload)
        server.initiate_upgrade(payload)
        server.receive_data(client.data_to_send())
        client.receive_data(server.data_to_send())
        client.events()
        server.events()

        server.send_response(1, [(b":status", b"204")], end_stream=True)
        client.receive_data(server.data_to_send())
        events = client.events()
        assert any(isinstance(event, ResponseReceived) for event in events)
        assert any(isinstance(event, StreamClosed) for event in events)

    @pytest.mark.parametrize("head_request", [False, True])
    def test_h2c_upgrade_of_a_head_request_accepts_a_bodiless_length(
        self, head_request: bool
    ):
        client = Connection(Role.CLIENT)
        server = Connection(Role.SERVER)
        client.initiate_upgrade(b"", head_request=head_request)
        server.initiate_upgrade(b"", head_request=head_request)
        server.receive_data(client.data_to_send())
        client.receive_data(server.data_to_send())
        client.events()
        server.events()

        # RFC 9110 section 8.6: a response to HEAD has a length but no content.
        response = [(b":status", b"200"), (b"content-length", b"10")]
        server.send_response(1, response, end_stream=True)
        client.receive_data(server.data_to_send())
        client.data_to_send()

        closed = next(e for e in client.events() if isinstance(e, StreamClosed))
        expected = ErrorCode.NO_ERROR if head_request else ErrorCode.PROTOCOL_ERROR
        assert closed.error_code == expected

    def test_h2c_upgrade_preserves_callback_errors(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ):
        def fail_settings_event(_: dict[int, int]) -> SettingsReceived:
            raise MemoryError("settings event allocation failed")

        monkeypatch.setattr("ngh2._core.SettingsReceived", fail_settings_event)
        server = Connection(Role.SERVER)
        payload = pack_settings_payload({Setting.MAX_CONCURRENT_STREAMS: 10})

        with pytest.raises(MemoryError, match="settings event allocation failed"):
            server.initiate_upgrade(payload)

    def test_h2c_upgrade_rejects_too_many_settings_as_invalid_input(self):
        server = Connection(Role.SERVER, Configuration(max_settings=1))
        payload = pack_settings_payload(
            {
                Setting.MAX_CONCURRENT_STREAMS: 10,
                Setting.MAX_FRAME_SIZE: 32_768,
            }
        )

        with pytest.raises(ValueError):
            server.initiate_upgrade(payload)

        server.initiate_upgrade(
            pack_settings_payload({Setting.MAX_CONCURRENT_STREAMS: 10})
        )

    @pytest.mark.parametrize("byte_type", [bytes, FieldBytes, FieldEnum])
    def test_settings_ping_reset_and_goaway_events(self, connected: Connect, byte_type):
        client, server = connected()

        client.update_settings({Setting.MAX_FRAME_SIZE: 32_768})
        client.send_ping(byte_type(b"12345678"))
        server.receive_data(client.data_to_send())
        received = server.events()
        assert any(isinstance(item, SettingsReceived) for item in received)
        assert (
            next(
                item for item in received if isinstance(item, PingReceived)
            ).opaque_data
            == b"12345678"
        )

        client.receive_data(server.data_to_send())
        acknowledgements = client.events()
        assert any(isinstance(item, SettingsAcknowledged) for item in acknowledgements)
        assert (
            next(
                item for item in acknowledgements if isinstance(item, PingAcknowledged)
            ).opaque_data
            == b"12345678"
        )

        stream_id = client.send_request(
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/"),
            ],
            end_stream=True,
        )
        server.receive_data(client.data_to_send())
        server.events()
        server.reset_stream(stream_id, ErrorCode.CANCEL)
        client.receive_data(server.data_to_send())
        reset = next(item for item in client.events() if isinstance(item, StreamReset))
        assert reset.error_code == ErrorCode.CANCEL

        server.send_goaway(
            ErrorCode.NO_ERROR,
            last_stream_id=stream_id,
            debug_data=byte_type(b"done"),
        )
        client.receive_data(server.data_to_send())
        goaway = next(
            item for item in client.events() if isinstance(item, GoAwayReceived)
        )
        assert goaway.last_stream_id == stream_id
        assert goaway.debug_data == b"done"

    def test_settings_event_owns_a_read_only_snapshot(self):
        source: dict[int, int] = {int(Setting.MAX_FRAME_SIZE): 32_768}
        event = SettingsReceived(source)

        source[Setting.MAX_FRAME_SIZE] = 65_535

        assert event.settings[Setting.MAX_FRAME_SIZE] == 32_768
        mutable = cast(dict[int, int], event.settings)
        with pytest.raises(TypeError):
            mutable[Setting.MAX_FRAME_SIZE] = 16_384

    def test_query_surface_exposes_native_state(self, connected: Connect):
        client, server = connected()
        stream_id = client.send_request(
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/"),
            ],
        )
        server.receive_data(client.data_to_send())
        server.events()

        assert client.want_read
        assert client.can_send_request
        assert client.next_stream_id == 3
        assert client.remote_window_size() > 0
        assert client.local_window_size() > 0
        assert client.remote_window_size(stream_id) > 0
        assert client.local_window_size(stream_id) > 0
        assert client.remote_settings[Setting.MAX_FRAME_SIZE] == 16_384

        with pytest.raises(StreamUnavailableError):
            client.remote_window_size(99)
        with pytest.raises(StreamUnavailableError):
            client.local_window_size(99)

    def test_set_local_window_size_updates_connection_and_stream_capacity(
        self, connected: Connect
    ):
        client, server = connected()
        stream_id = client.send_request(
            [
                (b":method", b"POST"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/"),
            ],
        )
        server.receive_data(client.data_to_send())
        server.events()

        server.set_local_window_size(100_000)
        server.set_local_window_size(90_000, stream_id=stream_id)
        client.receive_data(server.data_to_send())

        updates = [
            event for event in client.events() if isinstance(event, WindowUpdated)
        ]
        assert {(event.stream_id, event.increment) for event in updates} == {
            (0, 34_465),
            (stream_id, 24_465),
        }
        assert server.local_window_size() == 100_000
        assert server.local_window_size(stream_id) == 90_000

        with pytest.raises(StreamUnavailableError):
            server.set_local_window_size(1, stream_id=99)
        with pytest.raises(TypeError):
            server.set_local_window_size(cast(int, 1.5))
        with pytest.raises(TypeError):
            server.set_local_window_size(1, stream_id=cast(int, 1.5))
        with pytest.raises(TypeError):
            server.set_local_window_size(1, stream_id=cast(int, 0.0))
        with pytest.raises(ValueError):
            server.set_local_window_size(1 << 31)

    def test_invalid_upgrade_settings_do_not_initiate_the_connection(self):
        server = Connection(Role.SERVER)

        with pytest.raises(TypeError):
            server.initiate_upgrade(
                b"",
                local_settings=cast(dict[int, int], {"invalid": 1}),
            )

        server.initiate_connection()
        assert server.data_to_send()

    def test_local_settings_respect_the_configured_entry_limit(self):
        client = Connection(Role.CLIENT, Configuration(max_settings=1))
        server = Connection(Role.SERVER, Configuration(max_settings=1))

        with pytest.raises(ValueError, match="configured entry limit"):
            client.initiate_connection(
                {
                    Setting.MAX_CONCURRENT_STREAMS: 10,
                    Setting.MAX_FRAME_SIZE: 32_768,
                }
            )
        with pytest.raises(ValueError, match="configured entry limit"):
            server.initiate_upgrade(
                b"",
                local_settings={
                    Setting.MAX_CONCURRENT_STREAMS: 10,
                    Setting.MAX_FRAME_SIZE: 32_768,
                },
            )

        client.initiate_connection()
        with pytest.raises(ValueError, match="configured entry limit"):
            client.update_settings(
                {
                    Setting.MAX_CONCURRENT_STREAMS: 10,
                    Setting.MAX_FRAME_SIZE: 32_768,
                }
            )

    def test_local_settings_reject_protocol_invalid_values(self):
        client = Connection(Role.CLIENT)
        invalid_settings = {Setting.ENABLE_PUSH: 2}

        with pytest.raises(ValueError, match="Invalid argument"):
            client.initiate_connection(invalid_settings)
        client.initiate_connection()
        with pytest.raises(ValueError, match="Invalid argument"):
            client.update_settings(invalid_settings)
        client.send_ping()

        server = Connection(Role.SERVER)
        with pytest.raises(ValueError, match="Invalid argument"):
            server.initiate_upgrade(b"", local_settings=invalid_settings)
        with pytest.raises(ConnectionStateError, match="no longer usable"):
            server.initiate_upgrade(b"")

    def test_client_upgrade_rejects_server_local_settings(self):
        client = Connection(Role.CLIENT)

        with pytest.raises(ValueError, match="does not accept local_settings"):
            client.initiate_upgrade(
                b"",
                local_settings={Setting.MAX_CONCURRENT_STREAMS: 10},
            )

        client.initiate_upgrade(b"")

    @pytest.mark.parametrize(
        "method",
        ["send_response", "send_informational_response"],
    )
    def test_responses_reject_unknown_streams_immediately(self, method):
        server = Connection(Role.SERVER)
        server.initiate_connection()

        with pytest.raises(StreamUnavailableError):
            getattr(server, method)(99, [(b":status", b"200")])

        assert server.queued_body_size() == 0

    def test_push_requires_a_client_initiated_parent_without_consuming_an_id(
        self,
        connected: Connect,
    ) -> None:
        client, server = connected()
        headers = [
            (b":method", b"GET"),
            (b":scheme", b"https"),
            (b":authority", b"example.test"),
            (b":path", b"/"),
        ]
        stream_id = client.send_request(headers, end_stream=True)
        server.receive_data(client.data_to_send())
        server.events()
        promised_id = server.send_push_promise(stream_id, headers)
        next_id = server.next_stream_id

        with pytest.raises(ValueError, match="Invalid argument"):
            server.send_push_promise(promised_id, headers)

        assert server.next_stream_id == next_id
        for response_id in (stream_id, promised_id):
            server.send_response(response_id, [(b":status", b"204")], end_stream=True)
        client.receive_data(server.data_to_send())

        events = client.events()
        pushed = [event for event in events if isinstance(event, PushedStreamReceived)]
        assert [event.promised_stream_id for event in pushed] == [promised_id]
        responses = [event for event in events if isinstance(event, ResponseReceived)]
        assert {event.stream_id for event in responses} == {stream_id, promised_id}
        assert all(event.end_stream for event in responses)
        closed = [event for event in server.events() if isinstance(event, StreamClosed)]
        assert {event.stream_id for event in closed} == {stream_id, promised_id}
        assert all(
            event.error_code == ErrorCode.NO_ERROR and event.local_error is None
            for event in closed
        )

    def test_push_promise_rejects_an_unknown_associated_stream(
        self, connected: Connect
    ):
        _, server = connected()
        next_stream_id = server.next_stream_id

        with pytest.raises(StreamUnavailableError):
            server.send_push_promise(
                99,
                [
                    (b":method", b"GET"),
                    (b":scheme", b"https"),
                    (b":authority", b"example.test"),
                    (b":path", b"/asset"),
                ],
            )
        assert server.next_stream_id == next_stream_id

    @pytest.mark.parametrize("byte_type", [bytes, FieldBytes, FieldEnum])
    def test_builtin_extension_frames_are_exposed_as_events(
        self, connected: Connect, byte_type
    ):
        client, server = connected()

        server.send_alt_svc(
            byte_type(b'h3=":443"'), origin=byte_type(b"https://example.test")
        )
        server.send_origins([b"https://example.test", b"https://cdn.example.test"])
        client.receive_data(server.data_to_send())

        events = client.events()
        alt_svc = next(item for item in events if isinstance(item, AltSvcReceived))
        origins = next(item for item in events if isinstance(item, OriginReceived))
        assert alt_svc.origin == b"https://example.test"
        assert alt_svc.field_value == b'h3=":443"'
        assert origins.origins == (
            b"https://example.test",
            b"https://cdn.example.test",
        )

        with pytest.raises(TypeError):
            server.send_origins(cast(list[bytes], [3]))

    def test_role_specific_operations_reject_the_wrong_endpoint(
        self, connected: Connect
    ):
        client, server = connected()

        with pytest.raises(ConnectionStateError, match="server cannot send requests"):
            server.send_request([])
        with pytest.raises(ConnectionStateError, match="client cannot send responses"):
            client.send_response(1, [])
        with pytest.raises(ConnectionStateError, match="informational responses"):
            client.send_informational_response(1, [])
        with pytest.raises(ConnectionStateError, match="push promises"):
            client.send_push_promise(1, [])
        with pytest.raises(ConnectionStateError, match="shutdown notices"):
            client.send_shutdown_notice()
        with pytest.raises(ConnectionStateError, match="PRIORITY_UPDATE"):
            server.send_priority_update(1, b"u=1")
        with pytest.raises(ConnectionStateError, match="set server scheduling"):
            client.set_stream_priority(1, Priority())
        with pytest.raises(ConnectionStateError, match="query server scheduling"):
            client.get_stream_priority(1)
        with pytest.raises(ConnectionStateError, match="ALTSVC"):
            client.send_alt_svc(b'h3=":443"')
        with pytest.raises(ConnectionStateError, match="ORIGIN"):
            client.send_origins([])

    def test_extensible_priority_reports_disabled_state(self, connected: Connect):
        client, server = connected()

        assert not client.send_priority_update(1, b"u=1")
        assert not server.set_stream_priority(1, Priority())
        assert server.get_stream_priority(1) is None
        with pytest.raises(TypeError, match="priority must be a Priority"):
            server.set_stream_priority(1, cast(Priority, object()))

    @pytest.mark.parametrize("byte_type", [bytes, FieldBytes, FieldEnum])
    def test_alt_svc_rejects_inconsistent_scope(self, connected: Connect, byte_type):
        _, server = connected()

        with pytest.raises(ValueError):
            server.send_alt_svc(byte_type(b'h3=":443"'), origin=byte_type(b""))
        with pytest.raises(ValueError):
            server.send_alt_svc(
                byte_type(b'h3=":443"'),
                stream_id=1,
                origin=byte_type(b"https://example.test"),
            )

    def test_origin_payload_must_fit_one_frame(self, connected: Connect):
        _, server = connected()

        with pytest.raises(ValueError):
            server.send_origins([b"x" * (1 << 16)])

    def test_delayed_frame_failure_is_an_event(self, connected: Connect):
        client, server = connected()
        client.update_settings({Setting.ENABLE_PUSH: 0})
        server.receive_data(client.data_to_send())
        client.receive_data(server.data_to_send())
        client.events()
        server.events()
        stream_id = client.send_request(
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/"),
            ],
            end_stream=True,
        )
        server.receive_data(client.data_to_send())
        server.events()

        promised_stream_id = server.send_push_promise(
            stream_id,
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/asset"),
            ],
        )
        server.data_to_send()

        closed = next(
            item for item in server.events() if isinstance(item, StreamClosed)
        )
        assert closed.stream_id == promised_stream_id
        assert closed.error_code == ErrorCode.INTERNAL_ERROR
        assert isinstance(closed.local_error, PushDisabledError)

    def test_push_promise_after_its_parent_closed_reports_the_cause(
        self, connected: Connect
    ):
        client, server = connected()
        request = [
            (b":method", b"GET"),
            (b":scheme", b"https"),
            (b":authority", b"example.test"),
            (b":path", b"/"),
        ]
        stream_id = client.send_request(request, end_stream=True)
        server.receive_data(client.data_to_send())
        server.events()
        promised_stream_id = server.send_push_promise(stream_id, request)

        client.reset_stream(stream_id)
        server.receive_data(client.data_to_send())
        server.data_to_send()

        closed = [item for item in server.events() if isinstance(item, StreamClosed)]
        assert closed[-1].stream_id == promised_stream_id
        assert isinstance(closed[-1].local_error, StreamUnavailableError)

    @pytest.mark.parametrize("byte_type", [bytes, FieldBytes, FieldEnum])
    def test_extensible_priority_round_trip(self, byte_type):
        client = Connection(Role.CLIENT)
        server = Connection(Role.SERVER)
        settings = {Setting.NO_RFC7540_PRIORITIES: 1}
        client.initiate_connection(settings)
        server.initiate_connection(settings)
        server.receive_data(client.data_to_send())
        client.receive_data(server.data_to_send())
        server.receive_data(client.data_to_send())
        client.receive_data(server.data_to_send())
        client.events()
        server.events()
        stream_id = client.send_request(
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/"),
            ],
            end_stream=True,
        )
        server.receive_data(client.data_to_send())
        server.events()

        assert client.send_priority_update(stream_id, byte_type(b"u=1, i"))
        server.receive_data(client.data_to_send())
        update = next(
            item for item in server.events() if isinstance(item, PriorityUpdateReceived)
        )
        assert update.field_value == b"u=1, i"
        assert client.send_priority_update(stream_id, b"x" * (16_384 - 4))
        with pytest.raises(ValueError):
            client.send_priority_update(stream_id, b"x" * (16_384 - 3))
        assert server.set_stream_priority(stream_id, Priority(2, True))
        assert server.get_stream_priority(stream_id) == Priority(2, True)
        assert server.set_stream_priority(stream_id, Priority(99))
        assert server.get_stream_priority(stream_id) == Priority(7)
        assert server.set_stream_priority(stream_id, Priority(3, cast(bool, 2)))
        assert server.get_stream_priority(stream_id) == Priority(3, True)
        with pytest.raises(ValueError, match=r"priority\.urgency is out of range"):
            server.set_stream_priority(stream_id, Priority(-1))

    def test_priority_update_validates_its_field_when_the_peer_disabled_it(
        self, connected: Connect
    ):
        client, _ = connected()

        assert client.send_priority_update(1, b"u=1") is False
        with pytest.raises(TypeError, match="field_value must be bytes"):
            client.send_priority_update(1, cast(bytes, "u=1"))

    def test_priority_update_for_a_stream_not_open_publishes_no_event(
        self, connected: Connect
    ):
        client, server = connected({Setting.NO_RFC7540_PRIORITIES: 1})
        request = [
            (b":method", b"GET"),
            (b":scheme", b"https"),
            (b":authority", b"example.test"),
            (b":path", b"/"),
        ]
        closed = client.send_request(request, end_stream=True)
        server.receive_data(client.data_to_send())
        server.send_response(closed, [(b":status", b"204")], end_stream=True)
        server.data_to_send()
        server.events()
        idle = client.next_stream_id

        for stream_id in (closed, idle):
            payload = stream_id.to_bytes(4, "big") + b"u=1, i"
            server.receive_data(b"\x00\x00\x0a\x10\x00\x00\x00\x00\x00" + payload)
            assert server.events() == []

        # libnghttp2 discards the update for the idle stream, so it opens at
        # the default priority.
        assert client.send_request(request, end_stream=True) == idle
        server.receive_data(client.data_to_send())
        server.events()
        assert server.get_stream_priority(idle) == Priority()

    def test_extensible_priority_before_settings_acknowledgement(self):
        client = Connection(Role.CLIENT)
        server = Connection(Role.SERVER)
        client.initiate_connection()
        server.initiate_connection({Setting.NO_RFC7540_PRIORITIES: 1})
        stream_id = client.send_request(
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", b"example.test"),
                (b":path", b"/"),
            ],
            end_stream=True,
        )

        assert client.local_settings[Setting.NO_RFC7540_PRIORITIES] == 0xFFFFFFFF
        assert client.remote_settings[Setting.NO_RFC7540_PRIORITIES] == 0xFFFFFFFF
        assert client.send_priority_update(stream_id, b"u=1")

        server.receive_data(client.data_to_send())
        server.events()
        assert server.set_stream_priority(stream_id, Priority(2))
        assert server.get_stream_priority(stream_id) == Priority(2)
