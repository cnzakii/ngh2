# ngh2 Agent Guide

This file is an entry point. [CONTRIBUTING.md](CONTRIBUTING.md) is the guide
for every change: read its Design, Native code, Specifications, Tests, and
Pull requests sections before editing, and its Benchmarks section before
optimizing. [RELEASING.md](RELEASING.md) covers releases.

`ngh2` is a Sans-I/O HTTP/2 library for Python: a Cython binding over
libnghttp2, pinned as a submodule in `vendor/nghttp2`. The binding is
`src/ngh2/_core.pyx` and `events.pyx`, with the libnghttp2 declarations in
`_nghttp2.pxd` and the public docstrings in the `.pyi` stubs. `docs/en` is
the documentation source and `examples/python` its tutorial code;
`benchmarks/` holds the CodSpeed suite and the comparison with h2.

## Rules for agents

- Ask before adding public API or a dependency, changing protocol behavior,
  or making a substantial design change; bring the RFC section and what
  libnghttp2 and hyper-h2 do.
- Never loosen an assertion, delete a test, or lower the coverage floor to
  make a check pass; an RFC rule libnghttp2 misses is a strict `xfail` in
  `tests/test_upstream.py`.
- Iterate with `uv run --locked pytest tests/test_<area>.py`, which rebuilds
  the extension after a Cython change, and `uv run --locked pytest -m h2spec`
  when `h2spec` is installed and the change affects interoperability; then
  run `uv run --locked pre-commit run --all-files` and
  `uv run --locked pytest -m "not h2spec"`.
