# Releasing

Releases are built and uploaded by `.github/workflows/release.yml` using PyPI
[Trusted Publishing](https://docs.pypi.org/trusted-publishers/): GitHub proves
to PyPI which repository, workflow and environment the upload comes from, so
there are no API tokens to create, store or leak.

## One-time setup

1. **Check the name is free** at <https://pypi.org/project/fastprefix/>.
2. **Register a pending publisher** on both PyPI and TestPyPI
   (<https://pypi.org/manage/account/publishing/> and
   <https://test.pypi.org/manage/account/publishing/>), with:

   | field | PyPI | TestPyPI |
   |---|---|---|
   | PyPI project name | `fastprefix` | `fastprefix` |
   | Owner | `nickzoic` | `nickzoic` |
   | Repository | `fastprefix` | `fastprefix` |
   | Workflow filename | `release.yml` | `release.yml` |
   | Environment | `pypi` | `testpypi` |

   A pending publisher does not reserve the name; it is only claimed by the
   first successful upload, so register and release promptly.
3. **Create the GitHub environments** (Settings → Environments): `pypi` and
   `testpypi`.  On `pypi`, add yourself as a *required reviewer* so every
   release waits for your approval, and restrict it to tags `v*`.

## Dry run on TestPyPI

Actions → *release* → *Run workflow*, tick **Upload to TestPyPI**.  Then:

```sh
python -m venv /tmp/t && /tmp/t/bin/pip install \
    --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ fastprefix
```

TestPyPI, like PyPI, never lets a filename be uploaded twice, so bump the
version for each real upload (the workflow uses `skip-existing` on TestPyPI so
a re-run doesn't fail).

## Real release

1. Set `version` in `pyproject.toml`, commit and push to `main`; wait for the
   *test* workflow to go green.
2. Tag with the **same** version, prefixed `v` (use PEP 440 form, e.g.
   `v0.2.0` or `v0.2.0rc1`), and push the tag:

   ```sh
   git tag v0.2.0 && git push origin v0.2.0
   ```

3. The workflow builds the sdist and wheels (running the test suite against
   every wheel), checks that every file's version matches the tag, and waits
   for approval on the `pypi` environment.  Approve it and the upload happens.

A mismatch between tag and `pyproject.toml` version fails the *collect* job
before anything is published.

## What gets built

| runner | wheels |
|---|---|
| `ubuntu-latest` | manylinux and musllinux x86_64, manylinux i686 |
| `ubuntu-24.04-arm` | manylinux and musllinux aarch64 |
| `windows-latest` | AMD64 and x86 |
| `windows-11-arm` | ARM64 |
| `macos-15-intel` | x86_64 |
| `macos-14` | arm64 |
| QEMU on `ubuntu-latest` | ppc64le and s390x (releases and manual runs only; allowed to fail) |

Each for the CPython versions cibuildwheel supports at the pinned version
(`pypa/cibuildwheel@v4.3.5`; bump it periodically).  Free-threaded (`cp3xxt`)
wheels are not built; add `enable = ["cpython-freethreading"]` to
`[tool.cibuildwheel]` once the module has been tested on a free-threaded
interpreter.
