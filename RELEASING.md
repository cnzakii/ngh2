# Releasing

This applies only to maintainers preparing and publishing a release.

## Versions

The version is `__version__` in `src/ngh2/_version.py`, released from `main`
as `X.Y.Z`: `X` for incompatible changes after 1.0, `Y` for new functionality
(and, before 1.0, intentional incompatible changes), `Z` for fixes to bugs,
security issues, packaging or published artifacts. Documentation, tests, CI
and tooling changes do not by themselves trigger a release.

## Prepare

Release in a pull request that:

1. sets `__version__`;
2. refreshes the README benchmark results with `benchmarks/compare.py
   --readme`, as [CONTRIBUTING.md](CONTRIBUTING.md#benchmarks) describes;
3. turns `## [Unreleased]` into a `## [X.Y.Z] - YYYY-MM-DD` section, with the
   UTC date, written for users, that records the vendored libnghttp2 version.

That section opens the GitHub release notes; preview them as they will
appear with:

```console
python3 .github/scripts/release_notes.py X.Y.Z
```

Release pull requests build and test every wheel and the sdist without
publishing.

## Publish

Once the required checks pass and no release-blocking issue is known, merge
the pull request and tag the merge commit:

```console
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
```

The **Release** workflow (`.github/workflows/release.yml`) checks that the
tag matches the version, is on `main`, and has a CHANGELOG section, and stops
before publishing otherwise. It builds wheels for 64-bit CPython on Linux
(manylinux and musllinux), macOS and Windows, each on x86_64 and Arm64
(32-bit wheels are not built), and the sdist, publishes them to PyPI, and
creates the GitHub release.

Publishing uses PyPI Trusted Publishing from the `release` environment, so no
token is stored; renaming the workflow file or the environment breaks
publishing until PyPI is updated. PyPI files are immutable: fix a broken
release with a new version.

Afterwards, verify the PyPI files and installation, the GitHub release, and
the `stable` documentation on Read the Docs.
