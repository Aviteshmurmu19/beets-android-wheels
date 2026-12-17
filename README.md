# beets-android-wheels

Zero-fork CI/CD that compiles, verifies, and publishes Android wheels for
[beets](https://beets.io/) dependencies — so Termux installs and a future
Kotlin Android app never need a C/Rust compiler on the device.

Only two libraries need native builds today (everything else in beets'
dependency tree is pure Python or already ships Android wheels):

| Package | Version | Type | manifest |
|---|---|---|---|
| `jellyfish` | 1.3.0 | Rust (maturin/PyO3) | `rust = true` |
| `lap` | 0.5.14 | Cython/C++ (+ NumPy headers) | `build_requires = ["numpy"]` |

Upstream source is **never forked, vendored, or patched**. GitHub Actions
fetches the official PyPI sdist, SHA-256-verifies it, builds it unmodified,
verifies the wheel, and publishes it to a static PEP 503 index. Adding or
dropping a library is a one-entry edit to [`packages.toml`](packages.toml) —
the only plug-in/plug-out point.

## Live indexes

The three indexes are strictly separate and must never be mixed:

- Landing page: https://aviteshmurmu19.github.io/beets-android-wheels/
- **Android app (PEP 738) wheels:** https://aviteshmurmu19.github.io/beets-android-wheels/android/simple/
- **Termux wheels:** https://aviteshmurmu19.github.io/beets-android-wheels/termux/simple/
- **Pure-Python shims:** https://aviteshmurmu19.github.io/beets-android-wheels/shims/simple/

The Android app and Termux indexes were verified HTTP 200 on 2026-12-15
(all 14 wheels, sampled SHA-256 downloads match their `#sha256=` fragments).
The `/shims/simple/` index is published by `publish-pages.yml`; its first live
verification is **PENDING** the PR merge + publish dispatch (UNTESTED live —
only local publish-step simulations have run so far).

Why they stay separate: Termux wheels link against Termux's prefix/libc layout
and do not load inside a normal APK; PEP 738 app wheels link against stock
Android/Bionic; `/shims/simple/` holds only `py3-none-any` pure-Python wheels
(zero `.so`/native members) for the future Stage 3 Chaquopy app.

## Quick start — Termux (Android 7–17)

> **Status: PARTIALLY TESTED on physical hardware.** Phone 1 (Moto G (4),
> Android 7 `v7a`) **passed** the full sequence below on 2026-12-15
> (binary-only install + both import tests; required upgrading Termux
> `libc++` 27c → 30 first). **Phones 2–5 are POSTPONED** — the owner currently
> has only Phone 1 (Moto G4 Plus, Android 7 `v7a`) free, which is the only
> active test device for now. See
> [`docs/testing-on-phones.md`](docs/testing-on-phones.md).

On each phone (Android 7/11 `armeabi-v7a`, Android 10/15/16 `arm64-v8a`):

```sh
pkg install python python-numpy libc++ -y
pip install --only-binary=:all: --extra-index-url https://aviteshmurmu19.github.io/beets-android-wheels/termux/simple/ jellyfish lap
python -c "import jellyfish; assert jellyfish.jaro_similarity('anri', 'anri') == 1.0"
python -c "import lap, numpy as np; lap.lapjv(np.array([[1.0, 2.0], [2.0, 1.0]]))"
```

Expected: both `python -c` commands print nothing and exit 0. The
`--only-binary=:all:` flag guarantees pip can never silently fall back to
compiling from source on the phone. Do **not** add `--force-reinstall`
(it tries to reinstall Termux's apt NumPy from a binary index and fails —
observed on Phone 1). `libc++` must be current: very old Termux installs
ship `libc++ 27c`, whose `libc++_shared.so` lacks a symbol NumPy needs
(`dlopen failed: cannot locate symbol "_ZNSt6__ndk113__hash_memory…"`);
the install line above upgrades it. If you get `No matching distribution
found` or an import error, the wheel for that arch is missing/wrong — do not
retry without `--only-binary=:all:`. Instead capture the phone/environment
info block and verbose pip log from
[`docs/testing-on-phones.md`](docs/testing-on-phones.md#if-it-fails-capture-phone--environment-info-first)
(device, Android version, ABI, Python/pip versions, page size, index HTTP
code) and report it with the verbatim error: the same error line can mean a
missing wheel, an unreachable index, or a broken `.so`, and only that
context tells them apart.

## Quick start — Android app (Chaquopy / PEP 738)

### Native wheels — `/android/simple/` (64-bit only)

64-bit only (`arm64-v8a`, `x86_64`), `minSdk 24`, Python 3.13/3.14,
16 KB page-aligned `.so` files. In a Chaquopy 17.2 Gradle build:

```kotlin
chaquopy {
    defaultConfig {
        pip {
            install("jellyfish")
            install("lap")
            extraIndexUrl("https://aviteshmurmu19.github.io/beets-android-wheels/android/simple/")
        }
    }
}
```

### Pure-Python zero-native shims — `/shims/simple/` (Stage 3 preferred)

For Stage 3 (`beets-android`, Chaquopy 17.2 two-flavor APK: `armeabi-v7a`
Python 3.11 + `arm64-v8a` Python 3.13), point Chaquopy at the isolated
pure-Python index instead — all wheels are `py3-none-any` with zero `.so`
files (`numpy 2.99.0`, `lap 0.99.0`, `jellyfish 1.99.0`, plus pure-Python
`PyYAML 6.0.5` and `langdetect 1.0.9`):

```kotlin
chaquopy {
    defaultConfig {
        pip {
            options("--extra-index-url", "https://aviteshmurmu19.github.io/beets-android-wheels/shims/simple/")
            install("beets==2.15.0")
        }
    }
}
```

This Gradle snippet is **UNTESTED** in a real Gradle build / on device
(Stage 3 repo does not exist yet); the index build, both Chaquopy resolver
gates, and the zero-native `beets==2.15.0` smoke test are implemented in
`.github/workflows/build-shims.yml` (CI run pending PR). Do not add
`/android/simple/` or `/termux/simple/` to this pip block — the indexes stay
isolated.

## How it works

```
packages.toml ──► GitHub Actions matrix (per package × target)
  ├─ Stage 1: cibuildwheel --platform android   → /android/simple/
  └─ Stage 2: Termux Docker cross-build         → /termux/simple/
        │
        ├─ scripts/fetch_sdist.py     PyPI sdist + SHA-256 verify (partial file deleted on mismatch)
        ├─ scripts/verify_wheel.py    PEP 425 tags, 16 KB ELF p_align >= 0x4000, DT_NEEDED glibc ban
        ├─ scripts/generate_pep503.py static PEP 503 index with #sha256= links
        ├─ scripts/write_summary.py   step summary + <120-line handoff report
        └─ scripts/check_pypi_updates.py  weekly: flags new releases, and any upstream
                                          official android_24_* wheels (then we stop building)
        │
        └─ publish-pages.yml          fail-closed guards → Pages deploy →
                                      post-deploy live download + SHA-256 verification
```

- Workflows are thin orchestrators that call the unit-tested scripts above;
  logic never lives in YAML.
- Every workflow runs with top-level `permissions: { contents: read }`;
  only the publish job is elevated.
- Tagged releases (`v*`) attach `android-wheels-<tag>.zip`,
  `termux-wheels-<tag>.zip`, and `shims-wheels-<tag>.zip` — never raw `.whl`
  files, because Android and Termux cp314 wheels share filenames with
  different contents (and the shims ZIP stays isolated).
- Rust 16 KB alignment is forced via workflow `env:`
  (`RUSTFLAGS="-C link-arg=-Wl,-z,max-page-size=16384"` through
  `CIBW_ENVIRONMENT_ANDROID`), never by patching upstream (jellyfish's 4 KB
  `.so` was caught by our own verifier in CI before this fix).
- If an upstream build fails, the PR stays unmerged and gets reported —
  a red PR left unmerged is a correct outcome; a patched fork is a failure.

## Repository layout

```
packages.toml                  # the only plug-in/plug-out point for libraries
shims.toml                     # manifest for the 3 local shims + 2 pure-Python sdists
shims/{numpy,lap,jellyfish}/   # minimal original pure-Python shim packages (0 native libs)
scripts/*.py                   # manifest, logging, fetch, verify, index, update-check, summary
tests/test_*.py                # one no-network test file per script/shim
.github/workflows/             # ci-lint, build-android-app, build-termux,
                               # build-shims, auto-update-pypi, publish-pages
colab/bootstrap.sh             # fresh-VM setup: uv, gh, actionlint, yamllint, shellcheck
docs/testing-on-phones.md      # exact on-device smoke-test commands (see status above)
reports/latest-status.md       # agent handoff contract (current state, every session)
AGENTS.md + nested AGENTS.md   # rules for AI agents, per subtree
```

## Development

Headless rule: this environment edits and lints only. All NDK/Rust/Docker/
emulator builds run on GitHub Actions runners — never install them locally.

```bash
bash colab/bootstrap.sh        # fresh VM: tools + uv sync --extra dev
uv run pytest -v               # 59 tests, no network
uv run ruff check scripts shims tests
actionlint && yamllint .github/workflows && shellcheck colab/bootstrap.sh
```

Work on a branch (`feat/task-<N>-<slug>`), open a PR, keep checks green —
**never push directly to `main`** (`protect-main` requires the
`Lint and test` check). Read [`AGENTS.md`](AGENTS.md) and the nearest nested
`AGENTS.md` before changing anything; update `reports/latest-status.md`
after every task and every failed CI run.

## Status / roadmap

- **Stage 1 (PEP 738 Android-app wheels):** ✅ live (above).
- **Stage 2 (Termux wheels, Android 7–17):** ✅ live (above); physical-phone
  testing in progress — Phone 1 (Moto G4 Plus, Android 7 `v7a`) passed
  2026-12-15 and is the only active device for now; Phones 2–5 testing is
  **POSTPONED** by the owner (see status note under Quick start).
- **Shims index (`/shims/simple/`):** pure-Python wheels implemented on
  `feat/shims-index`; live publish/verification **PENDING** PR merge + owner
  `publish-pages.yml` dispatch (see `reports/latest-status.md`).
- **Stage 3 (separate future repo `beets-android`):** Kotlin + Jetpack
  Compose Material 3 + Chaquopy + a headless `beets_bridge` — planned, not
  started; starts after `/shims/simple/` is live (Phones 2–5 tests postponed).

Design record: [`docs/superpowers/plans/2026-12-15-beets-android-wheels-stage1-stage2.md`](docs/superpowers/plans/2026-12-15-beets-android-wheels-stage1-stage2.md)
and [`reports/latest-status.md`](reports/latest-status.md).
