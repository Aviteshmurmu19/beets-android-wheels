# Session Handoff — 2026-12-17 (JustBeetIt / beets-android-wheels + beets-android)

Read this first on resume, then `reports/latest-status.md`. This is the committed
snapshot; full private evidence/report is on Drive under
`handover-2026-12-17/` (`handover.md`, `SESSION-REPORT-2026-12-17.md`,
`deepseek-closeout-2026-12-17.md`, raw diagnostics, final APK). No secrets or
device addresses here.

## TL;DR

- **Repo 1 `beets-android-wheels`:** all three indexes live and verified
  (publish run 50002437477); all open PRs #28–#31 integrated via #32; Termux
  CI fixed (#33 stale upstream patch); status docs #34; `main` @ `8009f08`.
- **Repo 2 `beets-android` Stage 3A COMPLETE:** PRs #1–#10 merged
  (`main` @ `f453aba`; PR #11 updates AGENTS/smoke-guide closeout docs);
  Moto G4 Plus `legacyV7a` smoke attempt 2 **FINAL PASS** on final APK
  sha256 `46c4656d…` (30,720,109 bytes).
- No open PRs needing owner merge after #11; phone token released, no phone
  work active; Stage 3B is future work.

## Repo 2 (`Aviteshmurmu19/beets-android`) — where things are

- **Python bridge** (`python/beets_bridge/`):
  - `atomic_io.py`: cache-copy (`shutil.copyfile`, not `copy2` on Android FUSE),
    sibling hidden `.tmp` + `fsync` + `os.replace`, cleanup; `embed_jpeg_cover`
    (`if_empty=True` preserves existing art), `clear_artwork` via `mf.art=None`.
  - `runtime.py`: single-init beets config, PIL-free fetchart keys forbidden,
    ephemeral SQLite in cache, loguru sinks `diagnose=False`.
  - `api.py`: `init_bridge`, `run_self_test`, `inspect_folder`, `group_albums`,
    `find_matches` (untagged filename fill, recording-lookup artist inference,
    folder album hint; explicit `search_id`/artist/album precedence),
    `apply_match` (atomic per-file, progress/cancel, protected tags),
    `get_bridge_log`.
- **Kotlin app** (`app/src/main/java/com/beetsandroid/`):
  - `MainActivity.kt`: 1-screen Material 3 smoke UI (folder, optional MB URL,
    Find Matches, Apply top candidate, Cancel, Copy Diagnostics). Debug install
    needs owner tap; UI button taps cannot be automated via exported service.
  - `service/TaggingForegroundService.kt`: single-threaded executor, partial
    WakeLock, `ForegroundServiceType=dataSync`, actions SELF_TEST/FIND_MATCHES/
    APPLY_MATCH, cover download via `HttpURLConnection` + `CoverDownscaler`,
    failure promotion via `ErrorReporting` into `ServiceState.error`/
    `errorStackTrace` + service log while keeping `lastJson`/`tagged`;
    MediaStore scan requested after apply.
  - `diagnostics/Diagnostics.kt` renders `latest.md`; `DiagnosticsStore.kt`
    persists external + internal copies and `files/logs/service.log`;
    `DiagnosticsCollector.kt`; `ErrorReporting.kt` pure formatter/combiner
    (`Cover failed: …`, `Self-test failed: …`, `Find Matches failed: …`,
    `Apply failed for N path(s) after tagging M …`).
  - `os/CoverDownscaler.kt` (two-pass `BitmapFactory`, ≤1200×1200 JPEG q88),
    `MediaStoreNotifier.kt`, `StoragePermissions.kt`.
  - `res/raw/isrg_root_x1.pem` + `isrg_root_x2.pem`,
    `res/xml/network_security_config.xml` (`system` + both `@raw`),
    manifest `android:networkSecurityConfig` (Android 7.0 TLS trust).
- **Tests:** `tests/` pytest (70 total incl. `tests/test_app_assets.py` static
  guard) + JVM `app/src/test/.../DiagnosticsTest.kt`, `CoverDownscalerTest.kt`,
  `StoragePermissionsTest.kt`, `ErrorReportingTest.kt`.
- **CI:** `.github/workflows/ci.yml` job 1 lint/actionlint/yamllint/shellcheck/
  ruff/pytest (incl. static assets); job 2 JDK 17 + Python 3.11/3.13 + ffmpeg,
  Gradle JVM tests + both debug APKs + 16 KB verifier + artifact upload.
  Never run Gradle/JDK locally (Colab headless rule).
- **Device diagnostics:** `/storage/emulated/0/Android/data/com.beetsandroid/files/diagnostics/latest.md`
  pull via `phone-ssh 'cat /sdcard/Android/data/com.beetsandroid/files/diagnostics/latest.md'`;
  internal copy `filesDir/diagnostics/latest.md`; logs `filesDir/logs/service.log`
  + `cacheDir/beets_bridge/logs/bridge.jsonl` (tails embedded in latest.md).

## Live observations (2026-12-17)

- Android 7.0 FUSE cache: `shutil.copy2` raised `[Errno 13]` on metadata copy →
  changed to `shutil.copyfile` (PR #5).
- Real Moto G4 Thriller folder `/storage/emulated/0/Music/To_Convert/Thriller 1982`
  contained 9 MP3s with **zero embedded tags**; old Find Matches sent empty
  MusicBrainz terms → irrelevant release. Fix PR #8: filename track/title →
  `tag_item` recording lookup (`Michael Jackson`) + folder hint `Thriller 1982`
  → `Thriller` → top `Thriller | Michael Jackson | 1982`. On device lookup took
  ~25–31 s for 9 tracks. `01 - Thriller` parser bug caught in review/fixed.
- Android 7.0 `/system/etc/security/cacerts` lacks Let's Encrypt ISRG Root
  X1/X2; `coverartarchive.org` chain leaf→YE1→Root YE→X2→X1. Python TLS via
  certifi worked, Java `HttpURLConnection` failed `Trust anchor … not found`.
  Fixed PR #9 with bundled official ISRG roots + Network Security Config;
  cover then logged `downloaded raw=25166 B -> jpeg=23333 B`.
- Original Thriller MP3s already had 640×640 JPEG APIC (`ImageType.other`,
  77,317 B, sha256 prefix `1bc167af05e1e862`); `overwrite_cover=false` →
  `embed_jpeg_cover(if_empty=True)` preserved it across re-tags; downloaded
  cover path verified but not embedded over existing art.
- Apply + screen lock: foreground service completed 9 files in ~13–25 s
  (`tagged=9 skipped=0 errors=0`), no `.tmp` leftovers; MediaStore scan requested
  for 9 paths; ID3v2.4 probe verified title/artist/album/track/date/MBIDs.
- Error-reporting gap observed by owner: cover failure appeared only in
  `coverStatus`/Cover Status while `Last Error`/`Error Stack Trace`/UI stayed
  none; PR #9 promoted all action failure sources (cover/self-test/find_matches/
  apply errors/MediaStore) into canonical error fields + UI/log. Success path
  clean (`error: (none)`); no device failure drill yet (JVM tests cover).
- Moto G4 Plus fresh Termux: live `/termux/simple/` binary-only `jellyfish 1.3.0`
  + `lap 0.5.14` imports PASS; `/shims/simple/` isolated venv `2.99.0/0.99.0/
  1.99.0` + `jaro_similarity` PASS; page_size 4096.

## What remains / caveats

- `.m4a` synced lyrics/ISRC and `.flac` cover clearing were **not** exercised
  on device (Thriller folder only had MP3s; covered by unit tests).
- No device failure drill for new error surfacing; no visual Namida/Poweramp
  check recorded (MediaStore scan requested; raw ID3 probe used).
- Tagless singles with non-album names (`humsafar…m4a`, `hard_d.m4a`, `lol4.mp3`)
  are unmatchable without tags/hints; pasted MB URL remains optional.
- Parser tradeoff: numeric-leading artist names (`50 Cent - In Da Club`) parse
  as track 50; album hint strips only trailing year/brackets; no album-only
  retry if inferred artist returns zero candidates; singleton path ignores
  folder hint.
- Static ISRG roots expire 2035/2040 — update before then.
- Stage 3B (full multi-screen UI, SAF/Google Play, signed releases, optional
  ffmpeg, cover overwrite toggle, candidate selection) is future work in Repo 2.
- Repo 1 debts: tag-release ZIP path untested live (no tags yet); companion
  design spec never created; Phones 2–5 postponed.

## Closeout state (ephemeral VM)

Local `/content/work` and `/tmp/opencode` are ephemeral. All needed artifacts
and reports are on Drive `handover-2026-12-17/`; git clones are recoverable from
GitHub (`Aviteshmurmu19/beets-android`, `Aviteshmurmu19/beets-android-wheels`).
Phone SSH key/scripts persist in Drive Workspace (`handover-2026-12-17/ssh/`,
`phone-ssh.sh`, etc.); phone token released. Do not run `stop-opencode.sh` from
inside an agent; use it from a shell after agents finish.
