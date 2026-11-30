from collections.abc import Callable, Mapping

import pytest

from ngh2 import Configuration, Connection, Role

Handshake = Callable[..., None]


@pytest.fixture
def handshake() -> Handshake:
    """Initiate two existing connections and consume their SETTINGS events.

    Optional ``settings`` are sent by both sides.
    """

    def exchange_settings(
        client: Connection,
        server: Connection,
        settings: Mapping[int, int] | None = None,
    ) -> None:
        client.initiate_connection(settings)
        server.initiate_connection(settings)
        for _ in range(2):
            server.receive_data(client.data_to_send())
            client.receive_data(server.data_to_send())
        client.events()
        server.events()

    return exchange_settings


@pytest.fixture
def connected(handshake: Handshake) -> Callable[..., tuple[Connection, Connection]]:
    """Return a factory for a client and server that have exchanged SETTINGS."""

    def connect(
        settings: Mapping[int, int] | None = None,
    ) -> tuple[Connection, Connection]:
        client, server = Connection(Role.CLIENT), Connection(Role.SERVER)
        handshake(client, server, settings)
        return client, server

    return connect


@pytest.fixture
def pending_upload(handshake: Handshake) -> tuple[Connection, Connection, int]:
    """Return a client stream whose request body is still queued."""
    client = Connection(Role.CLIENT)
    server = Connection(Role.SERVER)
    handshake(client, server)
    stream_id = client.send_request(
        [
            (b":method", b"POST"),
            (b":scheme", b"https"),
            (b":authority", b"example.test"),
            (b":path", b"/"),
        ]
    )
    server.receive_data(client.data_to_send())
    server.events()
    client.send_data(stream_id, b"still queued")
    return client, server, stream_id


@pytest.fixture
def manual_server() -> Connection:
    """Return an initiated server with manual receive-window updates."""
    connection = Connection(Role.SERVER, Configuration(auto_window_update=False))
    connection.initiate_connection()
    return connection
