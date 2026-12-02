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

## Code and tests

- Back protocol and libnghttp2 claims with RFCs, the nghttp2 documentation or
  pinned source, and cite them in the pull request; hyper-h2 is observed
  practice, not authority. Follow the trade-offs libnghttp2 makes
  deliberately. Where it misses an RFC rule, do not work around it: record a
  strict expected failure in `tests/test_upstream.py` and in the table in
  `tests/interop/README.md`.
- libnghttp2 validates bytes from the network. The binding validates protocol
  ranges, ownership and C conversions where values enter from the caller, and
  trusts them inside. Callback pointers and borrowed native buffers live only
  for the callback unless upstream guarantees more; comment ownership where it
  is not obvious.
- Public names and docstrings follow Python conventions and describe HTTP/2
  behavior, not binding mechanics; protocol activity is reported as events
  from `Connection.events()`, not callbacks. Ruff, ty and cython-lint check
  the code through the pre-commit hooks. Keep public exports, type stubs,
  documentation and native behavior in step.
- A test states one claim about a contract (a docstring, an RFC requirement,
  a lifecycle promise or an actionable error) and fails on a plausible wrong
  implementation. Test that the binding wires libnghttp2 correctly, not its
  internals; use hyper-h2 or h2spec interoperability for bytes on the wire.
  Warnings are errors. Never add guards or fallbacks to `src` so that a test
  can pass an impossible input.
- Add a dependency only for a current need. Before 1.0, a wrong design is
  replaced, not kept beside its replacement.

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
a version for each release tag.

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

Refresh the results for each release, and include before and after
measurements in a pull request that claims a performance change.

## Pull requests

A pull request does one thing, fills in the pull request template, and
includes:

- tests for the change;
- updated docstrings, type stubs and documentation, with translations updated
  or marked as lagging as the translation guide asks;
- an entry under `## [Unreleased]` in CHANGELOG.md (add the heading if it is
  missing) for anything a user would notice.

It is merged once CI passes and a maintainer approves it. By contributing, you
agree that your contribution is licensed under the project's
[MIT License](https://github.com/cnzakii/ngh2/blob/main/LICENSE).

## Releases

Maintainers release from `main` as `X.Y.Z`: `X` for incompatible changes
after 1.0, `Y` for new functionality (and, before 1.0, intentional
incompatible changes), `Z` for fixes to bugs, security issues, packaging or
published artifacts. Documentation, tests, CI and tooling changes do not by
themselves trigger a release.

A release pull request updates `src/ngh2/_version.py` and turns
`## [Unreleased]` into a dated CHANGELOG section written for users, which
records the vendored libnghttp2 version. That section opens the GitHub release
notes, and `python3 .github/scripts/release_notes.py X.Y.Z` prints them as
they will appear. Release pull requests build and test every wheel and the
sdist without publishing. Once the required checks pass and no
release-blocking issue is known, tag the merge commit:

```console
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
```

The tag publishes the wheels and sdist to PyPI through Trusted Publishing and
creates the GitHub release; it stops before publishing if the CHANGELOG
section is missing. PyPI files are immutable: fix a broken release with a new
version. Afterwards, verify the PyPI files and installation, the GitHub
release, and the `stable` documentation on Read the Docs.

Wheels are built for 64-bit CPython on Linux (manylinux and musllinux), macOS
and Windows, each on x86_64 and Arm64; 32-bit wheels are not built.
