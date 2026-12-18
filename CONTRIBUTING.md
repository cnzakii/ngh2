# Contributing to ngh2

Bug reports, fixes, tests, documentation, API feedback and performance
improvements are welcome. Participation is governed by the
[Code of Conduct](https://github.com/cnzakii/ngh2/blob/main/CODE_OF_CONDUCT.md);
report vulnerabilities as
[SECURITY.md](https://github.com/cnzakii/ngh2/blob/main/SECURITY.md)
describes, not in a public issue.

## Reporting a bug

Open an issue with:

- the ngh2 version (`ngh2.__version__`; CHANGELOG.md notes which libnghttp2
  version a release bundles), the Python version and whether it is
  free-threaded, the operating system and architecture, and whether ngh2 came
  from a PyPI wheel or was built from source (then the commit and the output
  of `git submodule status`);
- the smallest reproduction: the bytes passed to `receive_data()` as a Python
  `bytes` literal and the calls made, the events `events()` returned, and what
  you expected instead, with the RFC section if you rely on one;
- the complete traceback or error, and for an interoperability problem the
  peer and its version.

## Proposing a change

Open an issue before a pull request, for a fix as for a feature, so that the
problem and the approach are agreed before the code. A pull request without an
agreed issue may be closed.

## Development setup

Install Git, [uv](https://docs.astral.sh/uv/) and a C compiler supported by
CPython (Visual Studio Build Tools on Windows, Xcode Command Line Tools on
macOS, the platform toolchain on Linux), then clone with the nghttp2
submodule:

```console
git clone --recurse-submodules https://github.com/cnzakii/ngh2.git
cd ngh2
uv sync --locked
uv run --locked pre-commit install
```

`.python-version` sets the development interpreter; building from source
compiles libnghttp2 statically into `ngh2._core`. Run the checks that CI runs
before you push:

```console
uv run --locked pre-commit run --all-files
uv run --locked pytest -m "not h2spec"
uv build
```

Ruff and ty do not read Cython: cython-lint checks it, and `uv run` rebuilds
the extension when a Cython or C source changes, so the tests run it.

The [h2spec](https://github.com/summerwind/h2spec) suite runs when the
`h2spec` executable is installed; its expected failures are listed in
`tests/test_interop_h2spec.py`:

```console
uv run --locked pytest -m h2spec
```

The allocation-failure tests need CPython's `_testcapi`, which uv-managed
interpreters leave out, so they skip locally unless you pass `--python` a
python.org or Homebrew build.

CI adds the tests on every supported Python (CPython 3.10 through 3.15,
free-threaded 3.14t and 3.15t) on Linux, macOS and Windows, each on x86_64 and
Arm64, in Alpine for musllinux, under AddressSanitizer and UBSan, h2spec, and
a wheel rebuilt from the sdist. A change to the build, the vendored library or
the version also builds every release wheel.

CI also enforces a coverage floor over the traced Cython modules, `fail_under`
in `pyproject.toml`: the measured total rounded down, minus one point, and
never below 90. The pull request that raises the total raises the floor to
match, and the floor is never lowered. Codecov fails a pull request that
lowers the total by more than one point.

## Design

- ngh2 is a Sans-I/O HTTP/2 library for Python (RFC 9113, 7541, 9218, 8441,
  7838, 8336): a Cython binding over the vendored libnghttp2 source.
- libnghttp2 owns HTTP/2 connection and stream state, framing, HPACK, flow
  control, scheduling and protocol validation. Do not reimplement native
  behavior in the binding without a demonstrated need.
- The binding owns the Python objects, event and error translation, buffer
  lifetimes, configuration mapping, type stubs and packaging.
- Sockets, TLS, async runtimes, HTTP clients and servers, connection pools,
  routing, retries and application timeouts stay outside: callers pass
  received bytes in, and send what comes out.
- libnghttp2 validates bytes from the network. The binding validates protocol
  ranges, ownership and C conversions where values enter from the caller, and
  trusts them inside.
- Public API grows only for a caller who needs it. Public names and
  docstrings follow Python conventions and describe HTTP/2 behavior, not
  binding mechanics; protocol activity is reported as events from
  `Connection.events()`, not callbacks.
- An error surfaces on the object the caller holds, so the caller knows what
  failed.
- Share a conversion or helper rather than copying it; two copies of one rule
  drift apart.
- Platform-specific code builds and runs only where it is implemented, is
  verified on that platform, and its tests skip elsewhere with a stated
  reason.
- Add a dependency only for a current need. Before 1.0, a wrong design is
  replaced, not kept beside its replacement.

## Native code

- Callbacks from libnghttp2 never raise: they store the exception and return
  an error code, and the binding raises it once control is back with the
  caller.
- A pointer from native code is valid only as long as its API documents;
  callback pointers and borrowed buffers live only for the callback unless
  upstream guarantees more. Copy what must outlive that, and comment
  ownership where it is not obvious. Data handed to libnghttp2 stays alive
  until libnghttp2 is done with it.
- Build lists in Cython with loops, not comprehensions: Cython 3.3 releases a
  comprehension's item twice when appending it fails
  ([cython#8162](https://github.com/cython/cython/issues/8162)). A generator
  passed to `str.join()` compiles to one too.
- Vendored libraries are pinned upstream releases, never edited in place.

## Specifications

Back protocol and libnghttp2 claims with RFCs, the nghttp2 documentation or
pinned source, and cite them in the pull request; hyper-h2 is observed
practice, evidence about trade-offs rather than authority. Follow the
trade-offs libnghttp2 makes deliberately. Where it misses an RFC rule, do not
work around it: record a strict expected failure in `tests/test_upstream.py`
and in the table in `tests/interop/README.md`.

## Tests

- A test states one claim about a contract (a docstring, an RFC requirement,
  a lifecycle promise or an actionable error) and fails on a plausible wrong
  implementation. Name it as its claim, assert the whole observable result,
  and use `pytest.raises(..., match=...)` on the part of an error the caller
  relies on. For a fix, break the code once by hand and confirm a test fails.
- Test that the binding wires libnghttp2 correctly, not its internals; use
  hyper-h2 or h2spec interoperability for bytes on the wire.
- Fixtures live in `conftest.py`; tests never import from each other.
  Warnings are errors.
- Allocation-failure tests fail one allocation at a time with
  `_testcapi.set_nomemory()` in isolated, untraced subprocesses.
- Never add guards or fallbacks to `src` so that a test can pass an
  impossible input.

## Documentation

The site is built with Zensical from `zensical.toml`. English pages in
`docs/en` are the source; each other language mirrors them page for page under
`docs/<lang>`, as
[docs/translating/README.md](https://github.com/cnzakii/ngh2/blob/main/docs/translating/README.md)
describes. The API reference is generated from the type stubs, so the docs
build never compiles the extension. Build every language into `site/` and
preview them:

```console
uv run --locked --group docs python docs/build.py --strict
python -m http.server --directory site
```

Keep tutorials progressive, guides task-oriented, and the API reference
complete and neutral. Code on the pages is included from `examples/python`
with `--8<--` snippets; do not keep copies. Examples are standalone, commented
programs, and `tests/test_examples.py` runs the deterministic ones and
compares their output exactly. Read the Docs builds pull request previews with
strict validation, `latest` from `main`, `stable` from the newest release and
a version for each release tag. `.readthedocs.yaml` configures those builds
and is the only publishing path for the documentation; do not add another.

## Benchmarks

CodSpeed measures `benchmarks/test_codspeed.py` on every pull request against
`main`. Run it locally with:

```console
uv run --locked pytest benchmarks/test_codspeed.py --codspeed
```

The README's comparison with h2, `benchmarks/compare.py`, joins a client and a
server of one library in memory and times them with pyperf; its module
docstring lists the scenarios and the terms both libraries are held to.
`--readme` writes the tables between `<!-- benchmark:start -->` and
`<!-- benchmark:end -->`, which are never edited by hand. Measure a committed
checkout on an idle machine:

```console
uv run --locked python benchmarks/compare.py --readme
```

On Linux, run `uv run --locked python -m pyperf system tune` first, and read
pyperf's warnings before publishing. `--quick`, `--stack` and `--only` give
fast, partial runs; `--readme` refuses a partial run. The recorded
environment never includes host or user names or paths.

Include before and after measurements in a pull request that claims a
performance change.

## Pull requests

A pull request does one thing and fills in the pull request template. A
contract changes in one pull request: its runtime code, exports, type stubs
and docstrings, tests, documentation (with translations updated or marked as
lagging as the translation guide asks), and an entry under `## [Unreleased]`
in CHANGELOG.md (add the heading if it is missing) for anything a user would
notice, a line or two each.

It is merged once CI passes and a maintainer approves it. Releases are
described in
[RELEASING.md](https://github.com/cnzakii/ngh2/blob/main/RELEASING.md). By
contributing, you agree that your contribution is licensed under the
project's [MIT License](https://github.com/cnzakii/ngh2/blob/main/LICENSE).
