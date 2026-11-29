# Contributing to ngh2

Bug fixes, tests, documentation, API feedback, performance improvements, and
changes that simplify the binding are welcome. Please open an issue before
adding public API or changing protocol behavior. Report vulnerabilities through
[SECURITY.md](SECURITY.md), not a public issue.
Participation is governed by the
[Code of Conduct](https://github.com/cnzakii/ngh2/blob/main/CODE_OF_CONDUCT.md).

## Development Setup

You need Git, uv, and a C compiler supported by CPython: Visual Studio Build
Tools on Windows, Xcode Command Line Tools on macOS, or the platform compiler
toolchain on Linux. Clone the nghttp2 submodule with the repository:

```console
git clone --recurse-submodules https://github.com/cnzakii/ngh2.git
cd ngh2
uv sync --locked
uv run --locked pre-commit install
```

`.python-version` sets the development interpreter. Building from source
compiles libnghttp2 statically into `ngh2._core`.

## Checks

Run the same static checks as the pre-commit hook, then the tests and both
distribution formats:

```console
uv run --locked pre-commit run --all-files
uv run --locked pytest -m "not h2spec"
uv build
```

The full [h2spec](https://github.com/summerwind/h2spec) suite runs, with its
expected failures listed in `tests/test_interop_h2spec.py`, when the external
`h2spec` executable is installed:

```console
uv run --locked pytest -m h2spec
```

CI runs the same checks and adds what a laptop cannot: the tests on every
supported Python and platform (CPython 3.10 through 3.15, free-threaded 3.14t
and 3.15t, on Linux, macOS and Windows, each on x86_64 and Arm64), in Alpine
for the musllinux wheels, and under AddressSanitizer and UBSan, a coverage
floor over the traced Cython modules, a wheel rebuilt from the sdist, and
h2spec (a failure outside its expected-failure table fails). Changes to the
build, the vendored library or the version also build every release wheel.

The coverage floor, `fail_under` in `pyproject.toml`, is the measured total
rounded down, minus one point, and never below 90. The pull request that
raises the total raises the floor to match; the floor is never lowered.
Codecov likewise fails a pull request that lowers the total by more than one
point from its base.

Allocation-failure tests run in isolated, untraced subprocesses: failing the
interpreter's allocator also interferes with coverage's own bookkeeping.
These tests still gate correctness where CPython provides `_testcapi`, but
their child processes are not included in the coverage percentage. Remaining
gaps include native allocation failures, rare error translations, and
internal consistency guards.

Add or update tests for observable behavior changes. Keep public exports,
type stubs, documentation and native behavior synchronized.

## Documentation

The site is built with Zensical from `zensical.toml`. English pages live in
`docs/en` and are the source; every other language mirrors them page for page
under `docs/<lang>`, as [docs/translating/README.md](docs/translating/README.md)
describes. The API reference is generated from the type stubs, which hold the
public docstrings of the compiled modules, so the docs build never compiles
the extension. Build every language into `site/` and preview them together:

```console
uv run --locked --group docs python docs/build.py --strict
python -m http.server --directory site
```

Theme colors, fonts and the logo live in `docs/overrides/assets`.

Keep tutorials progressive and connected, guides task-oriented, and the API
reference complete and neutral. Explain what the user does, why, and what they
observe, without binding internals that do not change how ngh2 is used.

Code on the documentation pages is included from `examples/python` with
`--8<--` snippets, using named sections for parts of a program; do not keep
copies. Examples are standalone teaching programs: explain important protocol
phases and ownership decisions with comments, show the printed result on the
matching page, and add deterministic programs to `tests/test_examples.py`,
which compares their output exactly. Do not replace a runnable lesson with
assertion-oriented test code or hide its setup in a shared test helper.

Read the Docs builds pull request previews with strict validation, `latest`
from `main`, `stable` from the newest release, and versioned documentation
from release tags using `.readthedocs.yaml`.

## Code Conventions

### Scope

- Back protocol and libnghttp2 claims with RFCs, official documentation, or
  pinned source, and cite them in the pull request. Treat mature
  implementations such as hyper-h2 as observed practice, not authority.
- Follow the trade-offs libnghttp2 makes deliberately. When it misses an RFC
  rule it could fix, do not work around it in the binding: record the rule as
  a strict expected failure in `tests/test_upstream.py` and in the table in
  `tests/interop/README.md`.
- Prefer the standard library and existing dependencies. Add a dependency
  only for a current need.
- Before 1.0, an incorrect design is replaced directly, without
  compatibility aliases or shims.

### Boundaries

- Validate protocol ranges, ownership, and C conversion boundaries where
  values enter from the caller. Bytes from the network go to libnghttp2,
  which validates them.
- Inside the binding, trust the value. Do not add checks that restate type
  hints unless they stabilize a public error contract.
- Treat callback pointers and borrowed native buffers as callback-scoped
  unless the upstream API explicitly guarantees a longer lifetime. Comment
  ownership and callback lifetimes where they are not obvious.

### Naming and Data

- Public names and docstrings follow Python conventions and describe HTTP/2
  behavior rather than C binding mechanics.
- Protocol activity is reported as events returned by `Connection.events()`,
  not as callbacks.

### Style

- Ruff formats and lints Python, ty checks types, and cython-lint checks
  Cython.
- Order class members: class attributes, `__init__` and alternate
  constructors, properties, public methods, protocol methods such as
  `__repr__`, then private methods.
- Separate the logical steps of a function with a single blank line.
- Comments state what the code does, or why when the code cannot show it.
  They do not discuss alternatives or history. Docstrings state the
  contract: what a method returns, raises and owns.

## Tests

A test states one claim about a contract and fails when that claim breaks.

### What to Test

- Start from a contract the code owns: a public docstring, an RFC
  requirement the binding is responsible for, a lifecycle promise, or an
  error the caller can act on.
- Name the plausible wrong implementation the test would catch; if no
  realistic bug fails it, do not write it.
- Do not test libnghttp2 internals, private helpers, or annotation spelling.
  Do test that the binding wires them correctly.
- Do not add tests that only restate constants, types, or implementation
  spelling.

### Tests Never Justify Defensive Code

Do not add guards, `isinstance` checks or fallback branches to `src` so that
a test passes with an impossible input.

### How to Write a Test

- Name the test as its claim:
  `test_normal_completion_closes_the_stream_on_both_peers`.
- Separate arrange, act and assert with single blank lines, and assert the
  whole observable result with equality where possible.
- Use `pytest.raises` with the specific exception and a `match` on the part
  the caller relies on, and `pytest.mark.parametrize` with readable ids for
  one rule over many inputs.
- Use behavior tests for documented results, and hyper-h2 or h2spec
  interoperability for bytes on the wire.
- The allocation-failure tests fail one allocation of a call at a time with
  CPython's `_testcapi.set_nomemory()`. uv-managed interpreters leave
  `_testcapi` out and skip these tests; CI's sanitizer and coverage jobs run
  them on setup-python's interpreter, and locally `--python` with a
  python.org or Homebrew build does.
- Warnings are errors. For a contract whose failure is costly, such as a
  lifecycle or a wire format, break the code once by hand and confirm that a
  test fails.

## Benchmarks

CodSpeed measures the benchmarks in `benchmarks/test_codspeed.py`, the
ngh2 side of the published scenarios, on every pull request and reports
changes against `main`. Run them locally with:

```console
uv run --locked pytest benchmarks/test_codspeed.py --codspeed
```

The comparison the README publishes, `benchmarks/compare.py`, runs ngh2
against h2: a client and a server of one library joined in memory, so the
numbers are protocol work on one core, without sockets or an event loop. It
measures connection setup, bulk transfer, requests per second with their
latency and memory per idle connection, timed with pyperf;
its module docstring lists the terms both libraries are held to and the
sources the scenarios follow.

`compare.py --readme` writes the README's tables and environment line
between `<!-- benchmark:start -->` and `<!-- benchmark:end -->`; never edit
them by hand. Measure a committed checkout on an otherwise idle machine:

```console
uv run --locked python benchmarks/compare.py --readme
```

`benchmarks/environment.py` records the environment with the results: the
CPU model, the operating system and architecture, the Python version and
implementation and whether it is free-threaded, the measured libraries'
versions and the date. It never records host or user names, paths, the
interpreter's location or the kernel release, and `--readme` refuses a
partial run.

pyperf's own metadata stays out of the results. On Linux, run
`uv run --locked python -m pyperf system tune` first, and read pyperf's
warnings before publishing. `--quick`, `--stack` and `--only` give fast,
partial runs while iterating.

Refresh the results for each release, and include before and after
measurements in a pull request that claims a performance change.

## Releases

ngh2 publishes final releases as `X.Y.Z`: increment `X` for incompatible
public changes after 1.0, `Y` for backward-compatible functionality (and,
before 1.0, intentional incompatible changes), and `Z` for fixes for bugs,
security issues, installation and packaging failures, or faults in published
artifacts. Documentation, tests, CI, and internal tooling changes do not by
themselves trigger a release.

Every release updates `src/ngh2/_version.py` and records the vendored
libnghttp2 version. Its CHANGELOG section, dated, opens the GitHub release
notes, above the list of pull requests, so write it for users;
`python3 .github/scripts/release_notes.py X.Y.Z` prints the notes as they
will appear, and the release stops before publishing if the section is
missing. Release pull requests build and test every wheel and the source
distribution without publishing. Tag the merge commit only after the
required checks have passed and no release-blocking issue is known:

```console
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
```

The tag publishes the wheels and source distribution to PyPI through Trusted
Publishing, then creates the GitHub release. PyPI files are immutable; fix a
broken release with a new version. Afterwards, verify the PyPI files and
installation, the GitHub release, and the `stable` documentation build on
Read the Docs.

Wheels are built for 64-bit CPython on Linux (manylinux and musllinux),
macOS and Windows, each on x86_64 and Arm64; 32-bit wheels are not built.

By contributing, you agree that your contribution is licensed under the
project's [MIT License](LICENSE).
