# Testing on phones

Smoke-test commands for the five physical test phones. In every URL below,
`Aviteshmurmu19` is the GitHub account/organization hosting this repository's
GitHub Pages site (for this repo: `Aviteshmurmu19`). Replace it with your
own owner only if you fork the repository and publish your own Pages site.

> **Status: UNTESTED on physical hardware.** These commands are written
> from the published index layout and `packages.toml`. They become tested
> only after a live `/termux/simple/` (and `/android/simple/`) deployment
> exists and each command below has been run on the named phone. Until
> then, treat any failure as "wheel missing for this arch/phone" and
> report it — never work around it by compiling on-device.

The two indexes are strictly separate and must never be mixed:

- Android app (PEP 738) wheels: `https://Aviteshmurmu19.github.io/beets-android-wheels/android/simple/`
- Termux wheels: `https://Aviteshmurmu19.github.io/beets-android-wheels/termux/simple/`

## Termux (all five phones)

Applies to every test phone:

| Phone | Android | Termux arch | Wheel ABI |
|---|---|---|---|
| Phone 1 | Android 7 | `arm` | `v7a` (`armeabi-v7a`) |
| Phone 2 | Android 11 | `arm` | `v7a` (`armeabi-v7a`) |
| Phone 3 | Android 10 | `aarch64` | `v8a` (`arm64-v8a`) |
| Phone 4 | Android 15 | `aarch64` | `v8a` (`arm64-v8a`) |
| Phone 5 | Android 16 | `aarch64` | `v8a` (`arm64-v8a`) |

Step 1 — install Python and NumPy in Termux (UNTESTED on physical hardware;
see the status note at the top of this file):

```sh
pkg install python python-numpy -y
```

NumPy is needed so `lap`'s `numpy` import resolves on Termux.

Step 2 — install `jellyfish` and `lap` binary-only from the Termux index. The
`--only-binary=:all:` flag guarantees pip can never silently fall back to
compiling from source on the phone:

```sh
pip install --force-reinstall --only-binary=:all: --extra-index-url https://Aviteshmurmu19.github.io/beets-android-wheels/termux/simple/ jellyfish lap
```

Then run each package's `import_test` from `packages.toml` verbatim
(`import_test` is already a full command, so run it exactly as written):

```sh
python -c "import jellyfish; assert jellyfish.jaro_similarity('anri', 'anri') == 1.0"
python -c "import lap, numpy as np; lap.lapjv(np.array([[1.0, 2.0], [2.0, 1.0]]))"
```

Expected: both commands exit with no output and a zero exit status. Any
`ImportError`, assertion failure, or "No matching distribution found"
error means the wheel for that phone's arch is missing or wrong — record
the phone, Android version, and verbatim error, and report it. Do not
retry without `--only-binary=:all:`.

## Android app / PEP 738 (Android 10, 15, 16 `v8a` phones only)

Stage 1 app wheels target 64-bit ABIs only, so this section applies to
the three `v8a` phones (Android 10, Android 15, Android 16) — **not** to
the Android 7 / Android 11 `v7a` phones.

Point Chaquopy 17.2 at the Android-app index with `extraIndexUrl` in the
Gradle build script:

```kotlin
chaquopy {
    defaultConfig {
        pip {
            install("jellyfish")
            install("lap")
            extraIndexUrl("https://Aviteshmurmu19.github.io/beets-android-wheels/android/simple/")
        }
    }
}
```

Then confirm the device's page size from inside the app (the same check
runs in the Chaquopy `python` source tree):

```python
import os

page_size = os.sysconf("SC_PAGE_SIZE")
print(page_size)
```

Expected: `16384` (16 KB) on the Android 15 and Android 16 phones, which
load 16 KB-aligned libraries natively. On the Android 10 phone just
record the reported value (it may be `4096`); the load check that matters
there is that the `jellyfish`/`lap` imports above succeed at all.
