"""Compare the HTTP/2 protocol engines of ngh2 and the pure-Python h2.

Both libraries are Sans-I/O, so each scenario joins a client and a server of
one library in memory, and each side reads its peer's output in 64 KiB
pieces, as from a socket: the numbers are what the protocol work costs one
core, with no sockets, TLS or event loop. Work a library leaves to its caller
is timed with it: h2 callers split bodies to the flow-control window and frame
size and acknowledge received data, which ngh2 does natively. Before
timing, every scenario checks that both libraries deliver the same requests,
responses and body bytes.

The scenarios follow what HTTP/2 load tools report. Requests per second
follow gRPC's benchmarking guide (https://grpc.io/docs/guides/benchmarking/):
one request in flight for latency, then 100 in flight on one connection, the
outstanding messages per channel of its throughput tests and the smallest
SETTINGS_MAX_CONCURRENT_STREAMS RFC 9113 section 6.5.2 recommends. As
h2load, the load tester of the nghttp2 project ngh2 binds
(https://nghttp2.org/documentation/h2load.1.html), reports requests per
second and request time, the request scenarios report P50 and P99 latency,
and one of them sends 15 request and 11 response headers to make HPACK
(RFC 7541) work.
Bulk transfer moves 10 MiB on one stream each way, at the default
65,535-byte flow-control window and at the maximum of 2**31 - 1 (RFC 9113
section 6.9), and uploads 1 MiB in 100 writes of 10 KiB, as a streamed body.
Connection setup covers the preface and the SETTINGS exchange (RFC 9113
sections 3.4 and 6.5.3).

Timing uses pyperf as its documentation advises
(https://pyperf.readthedocs.io/en/latest/run_benchmark.html): 20 worker
processes, each calibrated to values of at least 100 ms, with one warm-up
value discarded and three kept; rates are the inverse of the mean. Latency
percentiles come from timing each request of a separate run after a warm-up,
the median of five. Memory per idle connection is the growth in resident
memory over 1,000 connected pairs, which counts libnghttp2's own allocations
too, the median of three fresh processes. Run on an idle machine (on Linux,
after `python -m pyperf system tune`), and quote numbers only with the
environment they record.

    uv run --locked python benchmarks/compare.py --readme
"""

from __future__ import annotations

import gc
import statistics
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import environment
import h2
import h2.events
import pyperf
import render_results
from h2.config import H2Configuration
from h2.connection import H2Connection
from h2.settings import SettingCodes, Settings

import ngh2

README = Path(__file__).parents[1] / "README.md"
Headers = tuple[tuple[bytes, bytes], ...]

READ_SIZE = 65_536
DEFAULT_WINDOW = 65_535
MAX_WINDOW = 2**31 - 1
KiB, MiB = 1024, 1024 * 1024
BULK = 10 * MiB
IN_FLIGHT = 100
IDLE_PAIRS = 1000
_ZEROS = bytes(BULK)

REQUEST: Headers = (
    (b":method", b"GET"),
    (b":scheme", b"http"),
    (b":authority", b"127.0.0.1"),
    (b":path", b"/hello"),
)
UPLOAD: Headers = ((b":method", b"POST"), *REQUEST[1:3], (b":path", b"/upload"))
# A browser navigation and its answer; the path changes with every request.
MANY_REQUEST: Headers = (
    (b":method", b"GET"),
    (b":scheme", b"https"),
    (b":authority", b"www.example.com"),
    (b":path", b"/items/0"),
    (
        b"user-agent",
        b"Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
    ),
    (b"accept", b"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
    (b"accept-language", b"en-US,en;q=0.5"),
    (b"accept-encoding", b"gzip, deflate, br, zstd"),
    (b"referer", b"https://www.example.com/items/"),
    (
        b"cookie",
        b"session=8f14e45fceea167a5a36dedd4bea2543c4ca4238a0b923820dcc509a6f75849b;"
        b" theme=dark; consent=1",
    ),
    (b"cache-control", b"no-cache"),
    (b"sec-fetch-dest", b"document"),
    (b"sec-fetch-mode", b"navigate"),
    (b"sec-fetch-site", b"same-origin"),
    (b"priority", b"u=0, i"),
)
MANY_RESPONSE: Headers = (
    (b":status", b"200"),
    (b"content-type", b"text/html; charset=utf-8"),
    (b"cache-control", b"private, max-age=0"),
    (b"date", b"Mon, 21 Oct 2013 20:13:21 GMT"),
    (b"etag", b'"33a64df551425fcc55e4d42a148795d9f25f89d4"'),
    (b"last-modified", b"Mon, 21 Oct 2013 20:13:21 GMT"),
    (b"server", b"example"),
    (b"set-cookie", b"foo=ASDJKHQKBZXOQWEOPIUAXQWEOIU; max-age=3600; version=1"),
    (b"strict-transport-security", b"max-age=63072000"),
    (b"vary", b"accept-encoding"),
    (b"x-content-type-options", b"nosniff"),
)


def payload(size: int) -> bytes:
    """``size`` zero bytes, sliced from one buffer so no scenario times it."""
    return _ZEROS[:size]


@dataclass(frozen=True)
class Workload:
    """One request and its response, repeated on a reused connection."""

    request: Headers = REQUEST
    response: Headers = ((b":status", b"200"), (b"content-length", b"0"))
    upload: bytes = b""
    writes: int = 0
    download: bytes = b""
    window: int | None = None
    vary_path: bool = False

    @classmethod
    def transfer(cls, size: int, *, up: bool, window: int | None) -> Workload:
        if up:
            return cls(
                request=(*UPLOAD, (b"content-length", b"%d" % size)),
                upload=payload(size),
                writes=1,
                window=window,
            )
        return cls(
            response=((b":status", b"200"), (b"content-length", b"%d" % size)),
            download=payload(size),
            window=window,
        )


# ---- one client and one server of one library, joined in memory


class Pair:
    """A connected client and server; subclasses speak one library."""

    def __init__(self, workload: Workload) -> None:
        self.workload = workload
        self.requests = 0
        self.finished: list[tuple[int, float]] = []
        self.received = [0, 0, 0, 0]  # requests, their body bytes, responses, theirs
        self.pump()

    def request_headers(self) -> Headers:
        headers = self.workload.request
        self.requests += 1
        if self.workload.vary_path:
            return (
                *headers[:3],
                (b":path", b"/items/%d" % self.requests),
                *headers[4:],
            )
        return headers

    def start(self) -> int:
        """Send one request and its body; return its stream ID."""
        raise NotImplementedError

    def deliver(self, *, at_server: bool) -> bool:
        raise NotImplementedError

    def pump(self) -> None:
        """Move bytes both ways until neither peer has anything to send."""
        while self.deliver(at_server=True) | self.deliver(at_server=False):
            pass


class Ngh2Pair(Pair):
    def __init__(self, workload: Workload) -> None:
        self.client = ngh2.Connection(ngh2.Role.CLIENT)
        self.server = ngh2.Connection(ngh2.Role.SERVER)
        for connection in (self.client, self.server):
            if workload.window is None:
                connection.initiate_connection()
            else:
                connection.initiate_connection(
                    {ngh2.Setting.INITIAL_WINDOW_SIZE: workload.window}
                )
                connection.set_local_window_size(workload.window)
        super().__init__(workload)

    def start(self) -> int:
        workload = self.workload
        writes = workload.writes
        stream_id = self.client.send_request(
            self.request_headers(), end_stream=not writes
        )
        for index in range(writes):
            self.client.send_data(
                stream_id, workload.upload, end_stream=index == writes - 1
            )
        return stream_id

    def deliver(self, *, at_server: bool) -> bool:
        source, destination = self.client, self.server
        if not at_server:
            source, destination = destination, source
        # At most one read's worth per round, as a driver fills a socket buffer.
        wire = source.data_to_send(READ_SIZE)
        received = self.received
        if wire:
            destination.receive_data(wire)
            for event in destination.events():
                if isinstance(event, ngh2.DataReceived):
                    received[1 if at_server else 3] += len(event.data)
                    if event.end_stream:
                        self.ended(event.stream_id, at_server)
                elif isinstance(event, (ngh2.RequestReceived, ngh2.ResponseReceived)):
                    received[0 if at_server else 2] += 1
                    if event.end_stream:
                        self.ended(event.stream_id, at_server)
        return bool(wire)

    def ended(self, stream_id: int, at_server: bool) -> None:
        if not at_server:
            self.finished.append((stream_id, perf_counter()))
            return
        body = self.workload.download
        self.server.send_response(
            stream_id, self.workload.response, end_stream=not body
        )
        if body:
            self.server.send_data(stream_id, body, end_stream=True)


class H2Pair(Pair):
    def __init__(self, workload: Workload) -> None:
        self.client = self.open(workload, client_side=True)
        self.server = self.open(workload, client_side=False)
        self.pending: dict[H2Connection, dict[int, list[list]]] = {
            self.client: {},
            self.server: {},
        }
        super().__init__(workload)

    @staticmethod
    def open(workload: Workload, *, client_side: bool) -> H2Connection:
        connection = H2Connection(H2Configuration(client_side=client_side))
        if workload.window is not None:
            connection.local_settings = Settings(
                client=client_side,
                initial_values={SettingCodes.INITIAL_WINDOW_SIZE: workload.window},
            )
        connection.initiate_connection()
        if workload.window is not None:
            connection.increment_flow_control_window(workload.window - DEFAULT_WINDOW)
        return connection

    def start(self) -> int:
        workload = self.workload
        writes = workload.writes
        stream_id = self.client.get_next_available_stream_id()
        self.client.send_headers(
            stream_id, self.request_headers(), end_stream=not writes
        )
        for index in range(writes):
            self.send_data(
                self.client, stream_id, workload.upload, end_stream=index == writes - 1
            )
        return stream_id

    def send_data(
        self, connection: H2Connection, stream_id: int, data: bytes, *, end_stream: bool
    ) -> None:
        """Queue body bytes; flush() frames them as flow control allows."""
        self.pending[connection].setdefault(stream_id, []).append([data, 0, end_stream])

    def flush(self, connection: H2Connection) -> None:
        """Frame at most one read's worth of body, as ngh2's side sends it."""
        pending = self.pending[connection]
        budget = READ_SIZE
        for stream_id in list(pending):
            queue = pending[stream_id]
            while queue and budget > 0:
                data, offset, end_stream = queue[0]
                remaining = len(data) - offset
                size = min(
                    remaining,
                    budget,
                    connection.local_flow_control_window(stream_id),
                    connection.max_outbound_frame_size,
                )
                if size == 0 and remaining:
                    break
                # Slice one frame at a time; slicing off the remainder would
                # copy large bodies once per frame.
                connection.send_data(
                    stream_id,
                    data[offset : offset + size],
                    end_stream=end_stream and size == remaining,
                )
                budget -= size
                if size == remaining:
                    queue.pop(0)
                else:
                    queue[0][1] = offset + size
            if not queue:
                del pending[stream_id]

    def deliver(self, *, at_server: bool) -> bool:
        source, destination = self.client, self.server
        if not at_server:
            source, destination = destination, source
        self.flush(source)
        wire = source.data_to_send()
        received = self.received
        for offset in range(0, len(wire), READ_SIZE):
            for event in destination.receive_data(wire[offset : offset + READ_SIZE]):
                if isinstance(event, h2.events.DataReceived):
                    received[1 if at_server else 3] += len(event.data)
                    destination.acknowledge_received_data(
                        event.flow_controlled_length, event.stream_id
                    )
                elif isinstance(
                    event, (h2.events.RequestReceived, h2.events.ResponseReceived)
                ):
                    received[0 if at_server else 2] += 1
                elif isinstance(event, h2.events.StreamEnded):
                    self.ended(event.stream_id, at_server)
        return bool(wire)

    def ended(self, stream_id: int, at_server: bool) -> None:
        if not at_server:
            self.finished.append((stream_id, perf_counter()))
            return
        body = self.workload.download
        self.server.send_headers(stream_id, self.workload.response, end_stream=not body)
        if body:
            self.send_data(self.server, stream_id, body, end_stream=True)


STACKS: dict[str, type[Pair]] = {"ngh2": Ngh2Pair, "h2": H2Pair}


# ---- what each scenario runs


def run_requests(
    pair: Pair, count: int, in_flight: int, latencies: list[float] | None = None
) -> None:
    """Complete ``count`` requests, keeping ``in_flight`` of them outstanding."""
    started: dict[int, float] = {}
    sent = done = 0
    while done < count:
        while len(started) < in_flight and sent < count:
            started[pair.start()] = perf_counter()
            sent += 1
        pair.pump()
        for stream_id, finished in pair.finished:
            begun = started.pop(stream_id)
            if latencies is not None:
                latencies.append(finished - begun)
        done += len(pair.finished)
        pair.finished.clear()


def time_requests(loops: int, pair: Pair, in_flight: int) -> float:
    start = perf_counter()
    run_requests(pair, loops, in_flight)
    return perf_counter() - start


def time_connections(loops: int, kind: type[Pair]) -> float:
    start = perf_counter()
    for _ in range(loops):
        kind(SETUP)
    return perf_counter() - start


SETUP = Workload()


@dataclass(frozen=True)
class Scenario:
    """A timed workload and how its mean time per loop becomes a metric."""

    name: str
    metric: str
    rate: float  # the metric is rate / mean seconds per loop
    workload: Workload | None = None  # None: connection setup
    in_flight: int = 1
    latency: bool = False

    def timer(self, kind: type[Pair]) -> tuple[Callable[..., float], tuple]:
        if self.workload is None:
            return time_connections, (kind,)
        return time_requests, (kind(self.workload), self.in_flight)


def transfer(name: str, size: int, **options) -> Scenario:
    return Scenario(name, "Gbit/s", size * 8 / 1e9, Workload.transfer(size, **options))


SCENARIOS = (
    Scenario("connection setup", "connections/s", 1),
    Scenario("requests, 1 in flight", "requests/s", 1, Workload(), latency=True),
    Scenario(
        f"requests, {IN_FLIGHT} in flight",
        "requests/s",
        1,
        Workload(),
        in_flight=IN_FLIGHT,
        latency=True,
    ),
    Scenario(
        "requests, 1 in flight, many headers",
        "requests/s",
        1,
        Workload(request=MANY_REQUEST, response=MANY_RESPONSE, vary_path=True),
        latency=True,
    ),
    transfer("download, default window", BULK, up=False, window=None),
    transfer("upload, default window", BULK, up=True, window=None),
    transfer("download, maximum window", BULK, up=False, window=MAX_WINDOW),
    transfer("upload, maximum window", BULK, up=True, window=MAX_WINDOW),
    Scenario(
        "upload, 100 writes of 10 KiB",
        "Gbit/s",
        100 * 10 * KiB * 8 / 1e9,
        # A streamed body has no content-length.
        Workload(
            request=UPLOAD,
            upload=payload(10 * KiB),
            writes=100,
        ),
    ),
)


def check_workloads() -> None:
    """Verify both libraries deliver the same totals for every workload."""
    for scenario in SCENARIOS:
        workload = scenario.workload or SETUP
        upload = len(workload.upload) * workload.writes
        expected = [2, 2 * upload, 2, 2 * len(workload.download)]
        for name, kind in STACKS.items():
            pair = kind(workload)
            run_requests(pair, 2, 1)
            assert pair.received == expected, (scenario.name, name, pair.received)


# ---- the measurements that are not pyperf timings


def latency(kind: type[Pair], scenario: Scenario, count: int) -> dict[str, float]:
    """P50 and P99 per request, the median of five runs."""
    assert scenario.workload is not None
    runs = []
    for _ in range(5):
        pair = kind(scenario.workload)
        run_requests(pair, count // 10, scenario.in_flight)  # warm-up
        latencies: list[float] = []
        run_requests(pair, count, scenario.in_flight, latencies)
        quantiles = statistics.quantiles(latencies, n=100)
        runs.append(
            {
                "P50 µs": quantiles[49] * 1e6,
                "P99 µs": quantiles[98] * 1e6,
            }
        )
    return {
        metric: statistics.median(run[metric] for run in runs) for metric in runs[0]
    }


def peak_rss() -> int:
    import resource  # Unix only, so imported where used

    # Linux reports KiB, macOS bytes.
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def idle_memory(stack: str) -> None:
    """Print the KiB of resident memory one idle connection adds, in this process."""
    kind = STACKS[stack]
    kind(SETUP)
    gc.collect()
    before = peak_rss()
    pairs = [kind(SETUP) for _ in range(IDLE_PAIRS)]
    gc.collect()
    # A pair is a client and a server connection.
    print((peak_rss() - before) / len(pairs) / 2 / 1024)


def memory(stack: str) -> dict[str, float]:
    """The median of three fresh processes, so no earlier scenario's heap counts."""
    command = [sys.executable, __file__, "--idle-memory", stack]
    runs = [
        float(
            subprocess.run(command, capture_output=True, check=True, text=True).stdout
        )
        for _ in range(3)
    ]
    return {"KiB/connection": statistics.median(runs)}


# ---- the run


def versions() -> dict[str, str]:
    return {"ngh2": ngh2.__version__, "h2": h2.__version__}


def main() -> None:
    def add_cmdline_args(command: list[str], args) -> None:
        if args.stack:
            command.extend(("--stack", args.stack))
        if args.only:
            command.extend(("--only", args.only))

    runner = pyperf.Runner(add_cmdline_args=add_cmdline_args)
    parser = runner.argparser
    parser.description = __doc__.splitlines()[0]
    parser.add_argument(
        "--readme", action="store_true", help="write the tables into README.md"
    )
    parser.add_argument(
        "--quick", action="store_true", help="3 processes and 10 ms values"
    )
    parser.add_argument("--stack", choices=tuple(STACKS), help="measure one only")
    parser.add_argument("--only", default="", help="scenarios whose name has this")
    args = runner.parse_args()
    # Any other option makes a partial run or changes pyperf's timing.
    if args.readme and sys.argv[1:] != ["--readme"]:
        sys.exit("--readme publishes a full run with pyperf's default timing only")
    if args.quick:
        args.processes, args.values, args.min_time = 3, 2, 0.01

    stacks = {name: kind for name, kind in STACKS.items() if args.stack in (None, name)}
    chosen = [scenario for scenario in SCENARIOS if args.only in scenario.name]
    if not args.worker:
        check_workloads()
        env = environment.collect(versions())
    means: dict[tuple[str, str], float] = {}
    for scenario in chosen:
        for stack, kind in stacks.items():
            function, function_args = scenario.timer(kind)
            benchmark = runner.bench_time_func(
                f"{scenario.name} / {stack}", function, *function_args
            )
            if benchmark is not None and not args.worker:
                means[scenario.name, stack] = benchmark.mean()
    if args.worker:
        return

    rows = []
    count = 1000 if args.quick else 10_000
    for scenario in chosen:
        values = {
            stack: scenario.rate / means[scenario.name, stack] for stack in stacks
        }
        rows.append({"scenario": scenario.name, "metric": scenario.metric, **values})
        if scenario.latency:
            results = {
                stack: latency(kind, scenario, count) for stack, kind in stacks.items()
            }
            rows.extend(
                {
                    "scenario": scenario.name,
                    "metric": metric,
                    **{stack: results[stack][metric] for stack in stacks},
                }
                for metric in next(iter(results.values()))
            )
    if args.only in "idle connections":
        results = {stack: memory(stack) for stack in stacks}
        rows.append(
            {
                "scenario": "idle connections",
                "metric": "KiB/connection",
                **{stack: results[stack]["KiB/connection"] for stack in stacks},
            }
        )
    section = render_results.render({"environment": env, "results": rows})
    print(section, end="")
    if args.readme:
        readme = README.read_text(encoding="utf-8")
        README.write_text(
            render_results.replace_marked(readme, section), encoding="utf-8"
        )


if __name__ == "__main__":
    if sys.argv[1:2] == ["--idle-memory"]:
        idle_memory(sys.argv[2])
    else:
        main()
