# ngh2 Repository Guidance

Read [CONTRIBUTING.md](CONTRIBUTING.md) first: its setup, checks, and code
and test rules apply to every change. This file adds what an agent needs
beyond them.

## Product Boundary

- `ngh2` is a Sans-I/O HTTP/2 protocol library for Python (RFC 9113, 7541,
  9218, 8441, 7838, 8336), implemented as a Cython binding over the vendored
  libnghttp2 source.
- libnghttp2 owns HTTP/2 connection and stream state, framing, HPACK, flow
  control, scheduling, and protocol validation. Do not reimplement native
  behavior in the binding without a demonstrated need.
- The binding owns Python-facing objects, event and error translation, buffer
  lifetimes, configuration mapping, type stubs, and distribution packaging.
- Sockets, TLS, async runtimes, HTTP clients and servers, connection pools,
  routing, retries, and application timeouts stay outside: callers pass
  received bytes in, and send what comes out.
- RFCs, nghttp2 documentation and pinned source are authority. Upstream
  rules libnghttp2 does not follow are recorded in `tests/test_upstream.py`,
  not worked around. hyper-h2 is observed practice, evidence about tradeoffs
  rather than specification.

## Design Rules

- Share a conversion or helper rather than copying it; two copies of one
  rule drift apart.
- An error surfaces on the object the caller holds, so the caller knows
  what failed.
- Public API grows only for a caller who needs it.
- Platform-specific code builds and runs only where it is implemented, and
  its tests skip elsewhere with a stated reason.
- Vendored libraries are pinned upstream releases, never edited in place.

## Native Code Rules

- Callbacks from libnghttp2 never raise: they store the exception and return
  an error code, and the binding raises it once control is back with the
  caller.
- A pointer from native code is valid only as long as its API documents;
  copy what must outlive that. Data handed to libnghttp2 stays alive until
  libnghttp2 is done with it.
- Build lists in Cython with loops, not comprehensions: Cython 3.3 releases
  a comprehension's item twice when appending it fails
  ([cython#8162](https://github.com/cython/cython/issues/8162)). A generator
  passed to `str.join()` compiles to one too.
- Ruff and ty do not check Cython: binding changes must also pass
  `cython-lint`, compile, and run the relevant tests.

## Working Rules

- Read the affected implementation, its callers, tests, exports, stubs and
  configuration before editing. Establish the requested outcome and its
  non-goals before adding files or abstractions.
- Open an issue or ask before adding public API or changing protocol
  behavior, as CONTRIBUTING.md asks.
- A Python contract changes in its runtime code, exports, stub, tests and
  changelog together.
- Fixtures live in `conftest.py`; tests never import from each other.
- Name a test as its claim, and assert the whole observable result, with
  `pytest.raises(..., match=...)` on the part of an error the caller relies
  on. Allocation-failure tests fail one allocation at a time with
  `_testcapi.set_nomemory()` in isolated, untraced subprocesses.
- Verify platform-specific behavior on that platform. For a fix, break the
  code once by hand and confirm a test fails.
- Iterate with focused tests, such as
  `uv run --locked pytest tests/test_connection.py`, and run
  `uv run --locked pytest -m h2spec` when the external `h2spec` executable is
  installed and the change affects protocol interoperability.
- Run the checks of CONTRIBUTING.md on what you touch, and report exactly
  which ran and their results. Never claim that a check passed without
  running it.
- Read the Docs builds and publishes the documentation from
  `.readthedocs.yaml`; do not add a second publishing path.
- Keep generated output, local environments, editor state, temporary
  reports and personal instructions out of version control.
