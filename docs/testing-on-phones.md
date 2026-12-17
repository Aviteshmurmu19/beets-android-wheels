# Testing on phones

Smoke-test commands for the five physical test phones. In every URL below,
`Aviteshmurmu19` is the GitHub account/organization hosting this repository's
GitHub Pages site (for this repo: `Aviteshmurmu19`). Replace it with your
own owner only if you fork the repository and publish your own Pages site.

> **Status: PHONE 1 VERIFIED (fresh Termux 2026-12-17; original PASS
> 2026-12-15).** Phone 1 — Moto G4 Plus, Android 7.0 (SDK 24),
> `armeabi-v7a`, Termux Python 3.14.10, NumPy 2.5.5, `libc++` 30 — **PASS**:
> binary-only `jellyfish 1.3.0` + `lap 0.5.14` cp314 wheels installed from
> the live Termux index and both import tests passed on a fresh Termux
> install (SSH over Tailscale). The pure-Python shims wheels were also
> verified on this phone in an isolated venv (2026-12-17), before the live
> `/shims/simple/` index is published. Phones 2–5 are not available for
> testing at the moment. Treat any failure on an untested phone as "wheel
> missing for this arch/phone" until the environment info below shows
> otherwise — never work around it by compiling on-device.

The three indexes are strictly separate and must never be mixed:

- Android app (PEP 738) wheels: `https://Aviteshmurmu19.github.io/beets-android-wheels/android/simple/`
- Termux wheels: `https://Aviteshmurmu19.github.io/beets-android-wheels/termux/simple/`
- Pure-Python shims (zero native `.so`; Stage 3 Chaquopy app): `https://Aviteshmurmu19.github.io/beets-android-wheels/shims/simple/`

## Termux (all five phones)

Applies to every test phone — Phone 1 (Moto G4 Plus) is active; Phones 2–5
are not available at the moment:

| Phone | Android | Termux arch | Wheel ABI | Status |
|---|---|---|---|---|
| Phone 1 (Moto G4 Plus) | Android 7 | `arm` | `v7a` (`armeabi-v7a`) | **PASS 2026-12-15 + fresh-Termux PASS 2026-12-17** — Termux Python 3.14.10, NumPy 2.5.5, `libc++` 30; `jellyfish 1.3.0` + `lap 0.5.14` cp314 wheels installed binary-only, both import tests pass. Shims wheels verified on-device in venv 2026-12-17. Our lap wheel `DT_NEEDED` (on-device `llvm-readelf -d`): `libandroid-support.so`, `libpython3.14.so`, `libc.so`. |
| Phone 2 | Android 11 | `arm` | `v7a` (`armeabi-v7a`) | POSTPONED (unavailable) |
| Phone 3 | Android 10 | `aarch64` | `v8a` (`arm64-v8a`) | POSTPONED (unavailable) |
| Phone 4 | Android 15 | `aarch64` | `v8a` (`arm64-v8a`) | POSTPONED (unavailable) |
| Phone 5 | Android 16 | `aarch64` | `v8a` (`arm64-v8a`) | POSTPONED (unavailable) |

Step 1 — install Python, NumPy, and an up-to-date `libc++` in Termux
(Phone 1 result: PASS with exactly this, 2026-12-15):

```sh
pkg install python python-numpy libc++ -y
```

NumPy is needed so `lap`'s `numpy` import resolves on Termux. `libc++` is
required at a current version: Phone 1 had `libc++ 27c`, whose
`libc++_shared.so` lacks the `__ndk1::__hash_memory` symbol that
python-numpy 2.5.5's `.so` references, so `import numpy` failed with a
`dlopen failed: cannot locate symbol` error until `libc++` was upgraded
(27c → 30). Including `libc++` in this install line upgrades it in place.
If you ever see that dlopen error, run `pkg install -y libc++` and retest
before reporting a wheel failure.

Step 2 — install `jellyfish` and `lap` binary-only from the Termux index. The
`--only-binary=:all:` flag guarantees pip can never silently fall back to
compiling from source on the phone. Do **not** add `--force-reinstall`:
on Termux that makes pip try to reinstall the apt-installed NumPy from a
binary index (none exists) and the whole install fails (observed on
Phone 1, 2026-12-15):

```sh
pip install --only-binary=:all: --extra-index-url https://Aviteshmurmu19.github.io/beets-android-wheels/termux/simple/ jellyfish lap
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
the phone, Android version, and verbatim error, and report it (using the
info-capture section below). Do not retry without `--only-binary=:all:`.

### Optional: `/shims/simple/` sanity check on Moto G4 Plus (Termux)

Optional Termux-only check of the isolated pure-Python shims index (Stage 3
Chaquopy app usage; these are `py3-none-any` wheels with zero `.so` files).
**Status: LIVE and verified on-device 2026-12-17** (publish run 50002437477;
`phone-smoke shims` installed `2.99.0 0.99.0 1.99.0` from the live index and
printed `SHIMS_SMOKE_OK`). Use a throwaway venv: on a phone that
already installed the Stage 2 Termux wheels (and apt `python-numpy`), an
unversioned `pip install numpy lap jellyfish` reports "Requirement already
satisfied", and the real `jellyfish 1.3.0` has no `__version__` attribute.
On Phone 1 (Moto G4 Plus, Android 7 `v7a`, Termux):

```sh
python -m venv ~/shims-venv
~/shims-venv/bin/pip install --only-binary=:all: --extra-index-url https://Aviteshmurmu19.github.io/beets-android-wheels/shims/simple/ numpy lap jellyfish
~/shims-venv/bin/python -c "import numpy, lap, jellyfish; print(numpy.__version__, lap.__version__, jellyfish.__version__)"
```

Expected: `2.99.0 0.99.0 1.99.0` and all imports work (verified on-device
against the live `/shims/simple/` index on 2026-12-17). Keep
`--only-binary=:all:` and do
not add `--force-reinstall`; the isolated venv avoids touching Termux's apt
NumPy and the Stage 2 Termux wheels. Do not mix this index with the Termux
index in one command.

## If it fails: capture phone + environment info first

The agent debugging this runs in Colab and has **no access to your phones** —
it can only reason from what you paste. An error log alone is usually not
enough: the same message can mean a wheel is missing for your arch/Python,
the index did not load, NumPy is absent, or a `.so` fails to link, and each
cause has a different fix. The read-only commands below (safe to run any
time, before or after a failure) capture exactly the variables needed to
tell those apart. Paste their full output **plus the verbatim error** when
you report a failure:

```sh
getprop ro.product.model
getprop ro.build.version.release
getprop ro.build.version.sdk
getprop ro.product.cpu.abi
uname -m
python --version; pip --version
python -c "import sysconfig, os; print(sysconfig.get_platform()); print('page_size:', os.sysconf('SC_PAGE_SIZE'))"
python -c "import numpy; print('numpy', numpy.__version__)"
curl -s -o /dev/null -w 'termux index: %{http_code}\n' https://Aviteshmurmu19.github.io/beets-android-wheels/termux/simple/jellyfish/
df -h "$HOME" | tail -1
```

If pip said "No matching distribution found", also capture the verbose log —
it shows exactly which wheel files pip considered, accepted, or rejected
for this device's tags (usually the single most useful artifact):

```sh
pip install -v --only-binary=:all: --extra-index-url https://Aviteshmurmu19.github.io/beets-android-wheels/termux/simple/ jellyfish lap 2>&1 | tail -n 100
```

For a fuller dump, `termux-info` prints device, Termux, and package versions
(it is long). Deliberately **not** included above: `env`/`printenv` dumps —
they are unnecessary here and can leak tokens if any are set.

| Symptom | Likely cause | Info above that confirms it |
|---|---|---|
| `No matching distribution found` | No wheel for this arch or Python version, **or** index unreachable | `ro.product.cpu.abi` + Python version vs the wheel filenames in the verbose log; index `curl` code (200 = reachable, so the wheel truly is missing) |
| `ModuleNotFoundError: numpy` | Step 1 (`python-numpy`) skipped/not installed | numpy probe line errors |
| `ImportError` naming a `.so` (e.g. `cannot load library` / `undefined symbol`) | Wheel was chosen but its native library doesn't link/load on this device | Which exact `.whl` filename pip installed (verbose log) — the agent can then download that same wheel in CI-land and inspect its ELF `DT_NEEDED`/`p_align` |
| `AssertionError` from the import test | Right wheel installed, wrong behaviour | Python version + wheel filename; treat as a real bug report with both `python -c` lines' output |
| Termux arch surprises (`uname -m` ≠ `ro.product.cpu.abi`) | Termux was installed for a different arch than the phone reports | Both values together — pip follows the Termux/Python side, the phone side explains mismatches |

What the agent can do with this, without your phones: download the identical
wheel by filename in Colab, inspect its ELF headers and hashes, compare
against the live index, and classify the failure as *expected-missing*
(wheel doesn't exist for that combo yet), *our bug* (wheel exists but is
rejected/broken), or *environment* (precondition/network). What it still
cannot see: on-device SELinux/exec restrictions that only surface when
loading the `.so` — those present as the `ImportError` row above, with the
exact loader message needed as evidence.

## SSH-to-phone debugging playbook (optional, avoids paste corruption)

Pasting long commands through mobile chat/clipboard repeatedly corrupted
lines on Phone 1 (spaces inserted into `--only-binary=:all:`, URLs, and the
SSH public key). When that bites — or when several iterations are expected —
debug over SSH instead. Template only: no personal addresses or keys here;
per-device details live in the owner's private notes, never in this repo.

- Path: Tailscale on both the phone and the Colab VM (same tailnet), plus
  Termux `openssh` (`pkg install openssh`, then `sshd`; port **8022**),
  `termux-wake-lock` + battery-unrestricted so Android doesn't kill it.
  Same-Wi-Fi LAN addresses are **not** reachable from Colab (cloud ≠ LAN).
- Auth: key-only. Generate an ephemeral keypair on the VM
  (`ssh-keygen -t ed25519`), user pastes the **public** key into
  `~/.ssh/authorized_keys` on the phone (verify with `cat` = one line and
  `wc -c` before retrying — a space inside the base64 silently truncates
  the key). Never share the phone's password or the private key in chat.
  Colab userspace Tailscale (`--tun=userspace-networking`) cannot route
  host `ssh` directly; proxy via its socket:
  `ssh -i ~/.ssh/id_ed25519 -p 8022 -o ConnectTimeout=20 -o BatchMode=yes -o ProxyCommand="tailscale --socket=/run/tailscale/tailscaled.sock nc %h %p" <user>@<tailnet-ip> "<cmd>"`
  (adjust the socket path to your daemon; with a TUN-mode daemon, plain
  `ssh -p 8022 <user>@<tailnet-ip>` works).
- Diagnostic checklist when a wheel import fails on-device — run each
  separately and record exit codes, in this order:
  1. `pip install …` outcome (which exact `.whl` filenames were chosen);
  2. `python -c "import jellyfish; …"` (no NumPy dependency — isolates our wheel);
  3. `python -c "import numpy; …"` (apt NumPy health, incl. `dlopen` errors);
  4. `python -c "import lap; …"` (fails at NumPy C-API init if NumPy is broken,
     even when our lap `.so` itself is fine).
  Then inspect, on the phone: `llvm-readelf -d <wheel .so> | grep NEEDED`
  (our lap wheel: `libandroid-support.so`, `libpython3.14.so`, `libc.so` —
  no `libc++_shared`) and `apt-cache policy libc++` (27c = the broken
  `__ndk1::__hash_memory` case; upgrade to current). Only blame our wheels
  after 1–4 + these two checks point at the wheel itself.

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

## Stage 3A `beets-android` app smoke — Moto G4 Plus (2026-12-17, FINAL PASS)

Repo 2 (`Aviteshmurmu19/beets-android`) Stage 3A completed and final
`legacyV7a` debug APK (30,720,109 B, sha256
`46c4656ded0771aa1864a251b1dba9521d61f5c1b4853c49d207acd6fbce06bb`, main
`2bd47f3` + final status docs) passed smoke attempt 2 on Moto G4 Plus
(Android 7.0, SDK 24, `armeabi-v7a`, storage granted):
- Self-test: `ok=true`, all checks true, `tracebacks=[]`.
- URL-less Find Matches on tagless `Thriller 1982` folder: top
  `Thriller | Michael Jackson | 1982` (9 tracks).
- Apply + 30 s screen lock: `tagged=9 skipped=0 errors=0`, cover
  `downloaded raw=25166 B -> jpeg=23333 B`, MediaStore scan requested 9 paths,
  no `.tmp` leftovers; ID3v2.4 probe confirmed tags/MBIDs and preserved APIC.
- Pull diagnostics over SSH:
  `phone-ssh 'cat /sdcard/Android/data/com.beetsandroid/files/diagnostics/latest.md'`.
  On success `Last Error`/`Error Stack Trace` are `(none)`; non-fatal cover/
  MediaStore and Python action failures now populate `error`/`errorStackTrace`.
- Android 7.0 note: cover TLS requires bundled ISRG Root X1/X2 trust anchors
  (APK builds after `2bd47f3`); existing embedded art is preserved by default
  (`overwrite_cover=false`). Only MP3s were available; `.m4a` lyrics/ISRC and
  `.flac` cover-clearing remain device-unverified and are unit-tested.
- Evidence/report lives in Drive `handover-2026-12-17/` (`handover.md`,
  `SESSION-REPORT-2026-12-17.md`, raw latest.md + APK). Phones 2–5 postponed.
