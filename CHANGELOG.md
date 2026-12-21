# Changelog

User-visible changes to ngh2 are recorded here.

## [0.6.2] - 2026-12-21

Built on libnghttp2 1.72.0, up from 1.71.0. No API changes; a server that
sends `MAX_HEADER_LIST_SIZE` should check that it fits the requests it expects.

### Changed

- A received header list larger than the `MAX_HEADER_LIST_SIZE` this side
  sent resets its stream with `PROTOCOL_ERROR` instead of being delivered.
- A PRIORITY_UPDATE for a stream the client has not opened yet is discarded
  instead of applying once the stream opens.
- More wasteful frames, such as padding-only DATA, count toward the limit
  that closes the connection with `ENHANCE_YOUR_CALM`.

### Fixed

- A later `send_goaway()` no longer raises the last stream ID of a GOAWAY
  still queued.
- A stream whose RST_STREAM is still queued no longer counts against
  `MAX_CONCURRENT_STREAMS`, so a peer that ends it and opens another no
  longer fails the connection.
- An invalid parameter in a Priority field value is ignored on its own
  instead of discarding the whole field.

## [0.6.1] - 2026-11-30

Built on libnghttp2 1.71.0, as 0.6.0.

### Changed

- Docstrings moved to the type stubs: editors such as Pyright and Pylance
  show them, and `help()` on compiled objects shows signatures only.

### Fixed

- A RST_STREAM or PRIORITY_UPDATE arriving after its stream closed no longer
  publishes `StreamReset` or `PriorityUpdateReceived` after `StreamClosed`.
- A PRIORITY_UPDATE for a stream the client has not opened yet publishes no
  event; libnghttp2 still applies it when the stream opens.
- `send_request()` and `send_push_promise()` raise `ConnectionStateError`,
  and `can_send_request` is `False`, while 5,000 frames wait to be sent,
  instead of the next `receive_data()` raising `DenialOfServiceError`.
- A stream call on a request or push promise whose headers are still queued
  raises `StreamUnavailableError` saying so, not that the stream is unknown.
- A push promise left unsendable by its parent stream or the connection
  closing sets the promised stream's `local_error` to
  `StreamUnavailableError` or `ConnectionClosingError`, not `None`.
- `send_priority_update()` checks that `field_value` is bytes first, so a
  `str` raises `TypeError` instead of returning `False`.
- The documentation now matches the library on which limits raise
  `DenialOfServiceError` or send GOAWAY, on `ConnectionClosed` ending every
  open stream, and on several methods' exceptions and `stream_id` range.

## [0.6.0] - 2026-11-23

Built on libnghttp2 1.71.0, up from 1.70.0.

### Changed

- A DATA frame longer than the receive window closes the connection with
  `FLOW_CONTROL_ERROR` at its frame header, even if window updates queued
  meanwhile would have made room.
- `receive_data()` raises `DenialOfServiceError` when more than 5,000
  non-DATA frames, including requests waiting for a stream slot, are queued.
- Trailers on a CONNECT or extended CONNECT stream reset it with
  `PROTOCOL_ERROR`.

## [0.5.0] - 2026-11-02

Built on libnghttp2 1.70.0, as 0.4.0.

### Added

- `Configuration.max_send_data_frame_size`, default 64 KiB: DATA frames use
  up to it and the peer's `SETTINGS_MAX_FRAME_SIZE`, no longer 16 KiB at most.

### Changed

- Large bodies take less CPU: `data_to_send()` copies its output once and a
  split DATA frame is assembled in one buffer, so a local 1 MiB upload took
  about a third less time (45% less with 1 MiB frames).
- `Connection()` without a `Configuration` is created in about a third less
  time, because connections share one default `Configuration`.
- `data_to_send(amount)` stops taking body bytes at `amount`, so
  `queued_body_size()` no longer drops by a DATA frame not returned.

### Fixed

- With `auto_window_update=False`, resetting a stream with a partly received
  DATA frame no longer loses that part's connection-window credit, which
  could stall every stream.
- `set_stream_priority()` treats `Priority.incremental` as a truth value;
  `2` used to mean non-incremental.

## [0.4.0] - 2026-10-28

Built on libnghttp2 1.70.0, as 0.3.0.

### Added

- `reset_stream(..., after_end_stream=True)` sends the stream's queued
  headers, body and trailers before RST_STREAM.
- `StreamStateError`, for a call that does not fit a stream's current state.

### Changed

- **Breaking:** `acknowledge_received_data(amount, stream_id)` is now
  `consume_received_data(stream_id, amount)`.
- **Breaking:** Local misuse raises state errors: a wrong-role call raises
  `ConnectionStateError` (was `ConnectionProtocolError`), and an invalid
  stream operation `StreamStateError` (was `StreamProtocolError`).
- **Breaking:** `StreamUnavailableError` and `PushDisabledError` derive from
  `StreamStateError`; `ConnectionClosingError` and `NoAvailableStreamIDError`
  from `ConnectionStateError`.
- **Breaking:** `remote_window_size()` and `local_window_size()` are methods
  with an optional `stream_id` (`0` for the connection), replacing the
  properties and `stream_*_window_size()`.
- **Breaking:** `ping()` is now `send_ping()`.
- **Breaking:** `Configuration.peer_max_concurrent_streams` is now
  `initial_peer_max_concurrent_streams`.
- Known error codes and settings identifiers in events and settings mappings
  are `ErrorCode` and `Setting` members; unknown ones stay integers.
- `reset_stream()`, `send_goaway()` and `terminate_connection()` show
  `ErrorCode` defaults, and document discarding the streams' queued frames.
- Lower per-call overhead: a small exchange with trailers and manual flow
  control uses about 13% less CPU.
- `data_to_send(amount)` copies body bytes once when a whole DATA frame fits.

### Fixed

- Every public `bytes` input accepts subclasses, including byte-valued enums.
- Serialization uses a subclass's underlying bytes even when it overrides
  `__len__`, `__bool__` or `__bytes__`.
- Queued trailers snapshot byte subclasses, whose finalizers could re-enter
  the connection and crash the process.

## [0.3.0] - 2026-10-20

Built on libnghttp2 1.70.0, as 0.2.2.

### Added

- Header-taking APIs accept iterables of byte pairs, such as generators and
  `headers.items()`.
- CPython 3.15 and free-threaded 3.15t, with wheels.
- `musllinux_1_2` wheels for x86_64 and aarch64, for Alpine and other musl
  distributions.

### Changed

- `data_to_send()` frees its temporary buffers before returning, and makes
  fewer body copies without a byte limit.
- Arguments are converted before connection-state checks, so a call wrong in
  both ways may report the input error first.

### Fixed

- Header submission keeps valid field bytes from lazy sequences and tuple
  subclasses; deferred trailers are snapshotted when queued.
- ORIGIN serialization validates the actual bytes buffer and uses its length,
  including for subclasses.
- Uninitialized connections, and inputs that invalidate one during
  conversion, raise `ConnectionStateError` safely.
- An output failure after serialization begins invalidates the connection
  instead of later output silently losing frame bytes.
- Configuration limits use the integers validated at construction, including
  those given through `__index__`.
- The priority example and guide show that client priority signals apply
  automatically when extensible priorities are enabled.

## [0.2.2] - 2026-08-01

Built on libnghttp2 1.70.0, up from 1.69.0.

### Fixed

- CONTINUATION frame limits no longer count partial frame-header reads, so
  valid input is accepted however the transport splits it.
- A failed push promise for an unavailable associated stream no longer
  consumes the next promised stream ID.
- PRIORITY_UPDATE payload sizes and server priority urgency values are
  validated before reaching libnghttp2.

## [0.2.1] - 2026-07-26

Built on libnghttp2 1.69.0, as 0.2.0. Only metadata, documentation hosting
and release infrastructure changed; the API and HTTP/2 behavior did not.

### Fixed

- Package metadata and README links lead to versioned documentation on Read
  the Docs.

## [0.2.0] - 2026-07-25

Built on libnghttp2 1.69.0, as 0.1.0.

### Added

- `Connection.set_local_window_size()` sets a connection or stream receive
  window to an absolute size.
- `ConnectionClosed`, ending the HTTP/2 connection lifecycle.

### Changed

- The outbound body query is now `Connection.queued_body_size()`, counting
  only body bytes not yet framed.
- `StreamClosed.local_error` reports a delayed local stream-operation
  failure, alongside the HTTP/2 error code.
- Invalid peer header fields fail the stream with a protocol error instead
  of being ignored.
- Configuration and wire integers reject non-integers instead of truncating
  them; `max_settings` must be positive.
- `SettingsReceived.settings` is a read-only snapshot.
- Native stream lookup uses a randomized seed per session.

### Fixed

- h2c upgrade keeps exceptions raised in callbacks, and reports an oversized
  HTTP2-Settings payload as invalid input, not an internal failure.

### Removed

- `FrameNotSent`: delayed outbound failures close the stream through
  `StreamClosed`.
- `FrameType`, which no public event field uses any more.

## [0.1.0] - 2026-07-20

Built on libnghttp2 1.69.0.

### Added

- Sans-I/O HTTP/2 over libnghttp2: client and server connections, h2c
  upgrade, flow control, server push, priority, extension frames and typed
  events.
- GIL-enabled CPython 3.10 through 3.14 and free-threaded CPython 3.14t.
