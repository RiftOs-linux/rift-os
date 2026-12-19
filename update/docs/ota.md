# Rift OS OTA updates from GitHub Releases

Rift OS updates arrive through **Settings → System Update** and the
`rift-update` service (v2). GitHub Releases is the official delivery
channel for Rift OS releases: the client checks the public releases of
`RiftOs-linux/releases`, verifies a signed release bundle, stages the `.deb`
packages and installs them during the normal restart transaction. It never
installs from a branch, commit or arbitrary URL, and it never asks for a
GitHub login.

The apt archive (R2 / GitHub Pages, [insider.md](insider.md)) keeps working
for package updates. OTA packages are merged into the same pending set as
apt updates and use the same download queue, start-up install and snapper
restore points; nothing here is a second package manager.

## Release channels and selection

| User channel (`otaChannel`) | Released versions accepted |
|---|---|
| `stable` (default) | plain `vMAJOR.MINOR.PATCH` releases that are not GitHub prereleases |
| `beta` | any semver release, including prereleases such as `v2.1.0-beta.1`; a plain release is newer than its prereleases |

The channel is an OTA preference only. It is independent of the Rift
Insider apt suites (`stable`, `public-beta`, `beta`, `dev`).

How a release is selected:

1. `GET https://api.github.com/repos/RiftOs-linux/releases/releases?per_page=30`
   with `Accept: application/vnd.github+json` and `X-GitHub-Api-Version:
   2022-11-28`. No token is sent. Public rate limits apply (60 requests per
   hour per IP address without a token).
2. Draft releases, non-`v` tags and tags that are not semver are skipped.
3. A release is a candidate only when it carries all three bundle files:
   `rift-ota.json`, `SHA256SUMS` and `SHA256SUMS.asc`.
4. A release is treated as a prerelease when GitHub marks it `prerelease` or
   its tag has a semver prerelease suffix (`v2.1.0-beta.1`). Stable skips
   those; beta accepts them.
5. The newest candidate by semver wins. The manifest and its signature are
   verified (below) before any package is offered.

A version is newer than the installed one only if its semver tuple is newer
than `VERSION_ID` from `/etc/os-release` (`/usr/lib/os-release` fallback;
`2.0` is treated as `2.0.0`). The client never downgrades: if the newest
candidate is equal to or older than the installed version it is reported as
not available (`available: false`). Packages already installed at that
version or newer are left out of `pending`.

`RiftOs-linux/releases` is also where ISO releases live. A release with no OTA
assets is simply not an OTA candidate, so ISO-only tags such as `v2.0` are
ignored. OTA assets may be attached to the same semver tag as the ISO
release or to their own release.

## Release bundle format

Every OTA release carries these files as GitHub release assets:

| Asset | Purpose | Client limit |
|---|---|---|
| `rift-ota.json` | manifest: version, channel, arch, notes, packages | 1 MiB |
| `SHA256SUMS` | SHA-256 of `rift-ota.json` and of every package asset | 4 MiB |
| `SHA256SUMS.asc` | detached OpenPGP signature over `SHA256SUMS` | 64 KiB |
| `<package>.deb` | the package files named by the manifest | 2 GiB each |

`SHA256SUMS` uses the standard `sha256sum` format (64 hex digits, two
spaces, file name). Every package in the manifest must have a line, and the
manifest itself must have a line. File names must be plain basenames (no
`/` or `\`).

### `rift-ota.json`, schema 1

```json
{
  "schema": 1,
  "version": "2.1.0",
  "channel": "stable",
  "arch": "amd64",
  "publishedAt": 1793376000,
  "notes": "Kernel 7.4 and a faster shell",
  "minVersion": "2.0",
  "maxVersion": "2.9",
  "packages": [
    {
      "name": "rift-system",
      "version": "2.1.0",
      "file": "rift-system_2.1.0_amd64.deb",
      "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
      "size": 1234567,
      "kind": "system"
    }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `schema` | no | must be `1` when present |
| `version` | yes | semver matching the release tag without its leading `v`; must be newer than the installed version to offer updates |
| `channel` | yes | `stable` or `beta`; must match the release: `beta` only for a prerelease |
| `arch` | yes | architecture string (for example `amd64`) or list of strings; must include the machine's native architecture (`amd64` or `arm64`) |
| `publishedAt` | no | Unix seconds, or an ISO-8601 string; 0 when unknown |
| `notes` | no | release notes/changelog (string, or list of strings joined by newlines). Empty falls back to the GitHub release body; the client keeps at most 65,536 characters |
| `minVersion` / `maxVersion` | no | inclusive Rift OS version bounds (`X.Y` or `X.Y.Z`); an installed system outside them gets `incompatible` |
| `packages` | yes | 1 to 200 package objects |

Each `packages` entry:

| Field | Required | Meaning |
|---|---|---|
| `name` | yes | Debian package name: `[a-z0-9][a-z0-9+.-]*` |
| `version` | yes | Debian package version string; compared with the installed version to skip packages already current |
| `file` | yes | release asset name: `[A-Za-z0-9][A-Za-z0-9.+_-]*\.deb`, no path; `prepare` maps Debian version characters GitHub rewrites (`~`, `:` and the like) to `.`, e.g. `0.5~beta1+rift1` becomes `0.5.beta1+rift1`, while the entry's `version` stays the real Debian version |
| `sha256` | yes | 64 hex digits, lower-case recommended |
| `size` | yes | integer bytes, `1 .. 2 GiB` |
| `kind` | no | `kernel`, `driver`, `security`, `app` or `system`; default `system` |

Duplicate package names or duplicate file names are rejected. Release
assets are downloaded only from `https://` URLs supplied by GitHub's
release API; anything else is refused as invalid.

### Signing and verification

The archive's signing subkey (`2AAD1A3DB8D6B66D06887165C7173415BDE2E855`,
or the primary key `EEEE6CBE611955B6632D3D3335EE701EE5FF4598`) signs
`SHA256SUMS`:

    gpg --batch --yes --quiet --local-user 2AAD1A3DB8D6B66D06887165C7173415BDE2E855! \
        --digest-algo SHA512 --armor --detach-sign --output SHA256SUMS.asc SHA256SUMS

On the PC, `rift-update` verifies the bundle before trusting any of it:

1. The three small files are fetched into a temporary folder, with the
   size limits above.
2. `gpgv --status-fd=1 --keyring /usr/share/keyrings/rift-archive-keyring.gpg
   SHA256SUMS.asc SHA256SUMS` must return success and report `VALIDSIG` for
   a pinned fingerprint (`OTA_FINGERPRINTS` in `rift_update.py`, separate
   from the provisional archive-check pins).
3. `SHA256SUMS` must cover `rift-ota.json` with a matching digest, and
   `rift-ota.json` must parse as schema 1 with the same version as the
   release tag and a channel consistent with the prerelease state.
4. Every package entry is checked for safe name/file/digest/size, its asset
   must exist on the release with an `https://` URL, and `SHA256SUMS` must
   agree with the manifest's `sha256`. This covers all listed packages, not
   only the ones pending on this machine.
5. The new verified small files replace `/var/lib/rift-update/ota/cache/<tag>/`
   atomically. A failed fetch or bad signature leaves any previously
   verified cache untouched.

A missing, bad or wrong-key signature is `signature`; malformed bundles,
version/tag/channel mismatches and checksum disagreements are `invalid`;
architecture or OS version bounds are `incompatible`. These are reported to
the UI as `ota-invalid` and never install anything.

## Network behavior, caching and rate limits

The client caches:

- `/var/lib/rift-update/ota/cache/releases.json` — the last release list;
- `/var/lib/rift-update/ota/cache/<tag>/` — the verified manifest,
  `SHA256SUMS` and `SHA256SUMS.asc` of that release;
- `state.ota.etag` — the ETag of the last release list answer.

On the next check `If-None-Match` is sent. `304 Not Modified` reuses the
cached release list; `200` replaces it atomically. If the manifest fetch
fails with a network/server/rate-limit error and a verified copy of the same
tag is cached, the cached copy is used with the error recorded.

HTTP 403/429 responses that indicate a GitHub rate limit (or
`X-RateLimit-Remaining: 0`) produce `rate-limit`. The wait time comes from
`Retry-After` or `X-RateLimit-Reset` (one hour when neither says), is stored
as `state.ota.rateLimitUntil`, and the check uses the cached release list
until it expires. The Settings error code is `ota-rate-limit`.

| Failure | Raw `state.ota.error` | Settings `state.error.code` | What happens |
|---|---|---|---|
| no network / DNS / TLS / timeout | `offline` | `no-internet` | an already prepared OTA set on the same channel stays pending; otherwise error |
| GitHub 5xx or other HTTP error | `server` | `server` | same fallback |
| API rate limit | `rate-limit` | `ota-rate-limit` | same fallback, `rateLimitUntil` set |
| 404 downloading a release asset | `not-found` | `server` | fallback does **not** keep an old set |
| bad signature | `signature` | `ota-invalid` | refused, old set dropped |
| malformed/inconsistent manifest/checksum | `invalid` | `ota-invalid` | refused, old set dropped |
| architecture / `minVersion` / `maxVersion` | `incompatible` | `ota-invalid` | refused, old set dropped |
| not enough disk for staging/download | `no-space` | `no-space` | download stops, error reported |

An `ota.error` is recorded in `state.ota` even when a previously prepared
set is kept (`fallback`); `state.error` is set when there is nothing else
pending to install, so the page and notifier show the failure. A failed
check never removes a user's downloaded-ready set just because GitHub is
unreachable.

## Downloading and staging

Packages are staged under `/var/lib/rift-update/ota/<tag>/<package file>`
(folders mode `0700`). Downloads:

- go to `<file>.part` and are resumed on the next attempt with
  `Range: bytes=<part size>-`;
- accept `206 Partial Content` only when `Content-Range` starts at the
  requested offset; a `200` response restarts the file from zero; `416`
  discards the partial file and retries once;
- keep `.part` when the connection stops early or times out, so the next
  check resumes from what arrived;
- reject a file larger than its manifest `size`, and on completion verify
  its SHA-256 against the manifest. A partial file that is longer than
  declared or fails the digest is discarded;
- fsync and atomically rename `.part` to `<file>`, then write `<file>.ok`
  containing the verified SHA-256. A file counts as ready only when its
  size, digest and `.ok` marker all agree.

Free-space checks cover both `/var/cache/apt/archives` (apt updates) and
the OTA staging folder, keeping 1 GiB spare. Download progress is reported
in `state.downloadedBytes`, `state.totalBytes`, `state.bytesPerSecond` and
`state.secondsLeft` (speed/time fields are 0 when they cannot be told).
Interrupted downloads resume rather than starting over; the state watcher
makes Settings show progress as it goes.

Staged files for a tag are removed when that release is no longer pending
(after a newer release is verified and selected), and all staging is
cleared after a successful install. A failed install keeps the verified
set on disk so the next check/install can retry without downloading again.

## Installation, restart and rollback

OTA packages are merged into the normal `pending` list as entries with:

```json
{"name": "rift-system", "from": "2.0", "to": "2.1.0", "origin": "Rift OTA",
 "kind": "system", "restart": true, "ota": true,
 "file": "rift-system_2.1.0_amd64.deb", "sha256": "…", "size": 1234567,
 "tag": "v2.1.0"}
```

If apt also offers the same package, the newer version wins; on an equal
version the entry from the signed OTA bundle is used.

**OTA packages always install in the start-up transaction, never live in
use.** `offline_names()` includes every `ota: true` entry, so `restart` is
always true and Settings offers the restart dialog ("Restart now" /
"Restart later") instead of an in-use install. Downloading happens while
the PC runs; installation happens in `system-update.target` through
`rift-update-install.service` at the next restart, so a failed install has
the restore-point/rollback safety net that start-up updates already have.

At start-up the existing service:

1. sets up `snapper` restore points (`-t pre`, then `-t post --pre-number`)
   around the whole install, with userdata `important=yes,rift=update` and
   descriptions `Before updates of <date>` / `After updates`; the pre number
   is remembered in `/var/lib/rift-update/restore-point` while the install
   is under way, and apt's own snapshot creation is disabled for that run so
   one pair covers everything;
2. runs the existing offline apt upgrade (`--no-download --fix-missing`) for
   apt updates;
3. installs the staged OTA files with
   `apt-get -o Dir::Cache::archives=<staged tag>/.apt-cache -y --no-download --fix-missing install <staged files>`
   (after `dpkg --configure -a` and retry on failure), using the same
   `--force-confdef --force-confold` policy so conffiles are preserved.
   With `--no-download` apt only takes archives already in its cache, under
   the name it derives from the Debian version (epochs as `%3a`, GitHub-safe
   names mapped back), so the verified staged files are hard-linked into that
   private cache folder under the names apt expects; it is removed after the
   attempt. Packages already installed at that version or newer are skipped;
   a staged file that is missing, has a wrong size or fails its SHA-256 is
   skipped and re-downloaded on the next check;
4. installs firmware, then creates the post-restore-point, clears the
   pending set and OTA staging, and restarts or shuts down as chosen.

If dpkg fails and is left half-configured, the existing logic keeps
`/system-update` and retries at the next start, up to 3 boots
(`installAttempts`); after that it reports `install-failed`. User files,
home directories, installed applications and settings are not part of the
package transaction; package postinst scripts and apt's conffile policy
behave exactly as for archive updates. Snapper restore points cover the
root system: from the boot menu's **Rift OS, earlier states** entry or the
Restore Points app, pick the `Before updates of …` snapshot to roll the
system back. Because OTA and apt share this transaction, one rollback
reverts both.

The `state.error.code` shown for failed installs is `install-failed` (or
`firmware-failed`); the install leaves the download in place and the next
check offers it again. A failed install does not overwrite user data.

## Settings → System Update

The update page (`settings/src/qml/pages/update/UpdatePage.qml`) reads the
OTA fields from `/var/lib/rift-update/state.json` and talks to
`rift-update` through the existing `UpdateStatus` backend and pkexec/polkit
action `org.rift.update`:

- shows the installed Rift OS version (`currentVersion`, falling back to
  `VERSION_ID` in `/etc/os-release`) and the offered version
  (`latestVersion`, tag/release link);
- **Check for updates** runs `rift-update check-now`; when a newer release is
  available it shows the release panel with version, **What's new**
  (`notes`), release date, a link to the GitHub release page and a
  **Download and install** button (`downloadNow()` → `check-now`, which
  downloads the pending set because the service was explicitly asked);
- shows download/check/install progress, speed and time left from the
  shared state fields;
- shows **Rift OS release channel** (`stable` / `beta`) and **Check for
  updates automatically** (`autoCheck`). Changing them runs
  `rift-update ota-channel stable|beta` or `rift-update auto-check on|off`;
  `autoCheck` gates the timer's `auto` checks while manual checks still
  work; the values are owner settings in `state.json`;
- lists OTA package rows with origin **Rift OTA** under Rift's updates
  (not under "Other updates"); the launch-screen card shows
  `Rift OS <version> is available`;
- maps OTA failures to messages: `ota-invalid` ("The Rift OS update
  couldn't be verified, so it wasn't installed."), `ota-rate-limit`
  ("GitHub is limiting update checks right now. We'll try again later."),
  plus the shared `no-internet`, `server`, `no-space` messages;
- offers **Restart now** and **Restart later** once the set is downloaded;
  "Restart later" leaves the verified set ready and installs at the next
  start.

## State, commands and logs

State schema details are in [state.md](state.md). OTA adds these owner and
metadata keys to the version 2 state file:

| Key | Default | Meaning |
|---|---|---|
| `otaChannel` | `stable` (omitted when default) | OTA channel: `stable` or `beta` |
| `autoCheck` | `true` (omitted when default) | automatic checks in the timer (`auto`); manual `check-now` still works |
| `ota` | `null` (omitted when null) | last check metadata: `channel`, `currentVersion`, `latestVersion`, `tag`, `releaseUrl`, `notes`, `publishedAt`, `available`, `packages`, `checkedAt`, `etag`, `error`, `detail`, `rateLimitUntil` |
| `pending[].ota` | false | true for a package from a signed OTA release |
| `pending[].file`, `sha256`, `size`, `tag` | — | OTA package asset and verification/staging identity |

Error codes `ota-invalid` and `ota-rate-limit` are part of `ERROR_CODES`.
`checkedEverything` is false while `ota.error` is set, so readers never
claim "up to date" while GitHub had a problem.

Terminal commands (the Settings page calls the first two through pkexec):

    rift-update ota-channel                 # {"channel": "stable", "channels": ["stable", "beta"]}
    rift-update ota-channel stable|beta     # as root; also via pkexec
    rift-update auto-check status|on|off    # status needs no root
    rift-update status                      # includes ota, otaChannel, autoCheck

Logs go to the journal through the usual units (`rift-update`,
`rift-update-install`, `rift-update-live@auto`, `rift-update.service`):

    journalctl -u rift-update -u rift-update-install -u rift-update-live@auto

The state file carries a bounded `detail` (last part of tool/HTTP output)
for the page's Details expander; it is never used as the main message.

## Publishing a release

Packaging, signing and uploading are done by `iso/tools/publish-ota` (on
the build machine or in `.github/workflows/ota-release.yml`):

    iso/tools/publish-ota prepare \
        --version 2.1.0 --channel stable \
        --deb-dir /var/tmp/rift/iso-build/var/tmp/rift-build/debs \
        --out dist/ota --notes-file iso/docs/release-notes-2.1.0.md
    iso/tools/publish-ota upload \
        --version 2.1.0 --channel stable --out dist/ota \
        --notes-file iso/docs/release-notes-2.1.0.md --repo RiftOs-linux/releases

`prepare` copies every `.deb` in `--deb-dir` (point it at a folder holding
exactly the packages to ship), skipping live-only installer packages
(`casper`, `calamares`, `calamares-data`, `calamares-settings-rift` and
`libcalamares*`, which the installer removes from the new system), reads
`Package`, `Version` and `Architecture` from each with `dpkg-deb -f` and
checks:

- `--channel stable` requires a plain version; `--channel beta` requires a
  prerelease version (`2.1.0-beta.1`); the tag is `v` + version;
- package names, file names, architecture (target arch or `all`), package
  count (at most 200), duplicate names/files and the 2 GiB asset limit;
  package copies get the same file names GitHub gives release assets
  (`~`, `:` and other special characters become `.`), collisions are
  refused, and the manifest records those safe file names while `version`
  keeps the original Debian version;
- optional `--min-version`, `--max-version`, `--published-at`, `--arch`,
  `--kind NAME=KIND` (repeated) and `--notes`/`--notes-file`.

It writes the manifest and `SHA256SUMS` in `--out.new`, signs `SHA256SUMS` detached with the key from
`iso/tools/release.conf` (`SIGNING_KEY`, `GNUPGHOME`; environment variables
override), verifies the result with the shipped archive keyring
(`iso/packages/rift-base/keyring/rift-archive-keyring.gpg`), then replaces
`--out` with the verified bundle. `upload` calls `verify_bundle()` again,
checks the manifest version/channel match the arguments, then runs
`gh release view`. If the release does not exist it creates it with
`gh release create v<version> --repo <repo> --title "Rift OS <version>"
[--prerelease for beta] --notes-file <notes>` (or `--notes "Rift OS
<version>"` when no notes file is given) and attaches every bundle file
with `gh release upload v<version> --repo <repo>` (without `--clobber`).
It then lists the release assets once more and fails if any uploaded file
is missing or was renamed by GitHub (for example `~` to `.`).
An existing release is refused rather than replaced: publish a new higher
version instead. Use `--dry-run` to print the commands without uploading
(it still checks for an existing release and refuses it); `GH_TOKEN` must
have write access to the releases repository. `publish-ota` never touches
the network during `prepare`.

### GitHub Actions

`.github/workflows/ota-release.yml` is a manual workflow
(`workflow_dispatch`) with inputs `version`, `channel`, `arch` (default
`amd64`), `min_version`, `max_version`, `notes_file`, `kind_overrides`,
`dry_run`, `deb_run_id`, `deb_artifact` (default `rift-ota-debs`) and
repository variable `RIFT_RELEASES_REPO` (default `RiftOs-linux/releases`). It:

1. checks out the repo on `runs-on: ${{ vars.RIFT_RUNNER || 'ubuntu-24.04' }}`;
2. either downloads the `rift-ota-debs` artifact from `deb_run_id` or
   builds the packages on the runner with `LOCAL_REPO=1 ./iso/build.sh
   packages` and copies `$WORK/debs/*.deb` (`$WORK` from `vars.RIFT_WORK`,
   default `/var/tmp/rift-build`; build variables `DESKTOP_DEBS`,
   `WINE_DEBS`, `PROTON_DEBS`, `PUBLISHED_DEBS` may be repository
   variables; a hosted runner works with a prebuilt artifact or a prepared
   self-hosted runner that has those dependency outputs);
3. imports the armored signing key from the `RIFT_OTA_SIGNING_KEY` secret
   into a temporary `GNUPGHOME`, checks that the `SIGNING_KEY` from
   `release.conf` is present, and exports `GNUPGHOME`;
4. finds the release notes (`notes_file`, else
   `iso/docs/release-notes-<version>.md`, then the base version, then
   `major.minor`), runs `publish-ota prepare` (with the shipped keyring),
   then `publish-ota upload` with `GH_TOKEN` from `OTA_RELEASE_TOKEN`.
   The workflow token is read-only (`contents: read`, `actions: read`) and
   is not used for release uploads.
5. keeps the signed bundle as the `rift-ota-<version>` workflow artifact
   even when the upload step fails.

Secrets required: `RIFT_OTA_SIGNING_KEY` (unprotected armored archive
signing subkey, same key as `release.conf`) and `OTA_RELEASE_TOKEN` (a
fine-grained token with `contents: write` on `RiftOs-linux/releases` only;
required because the workflow token is read-only). `dry_run` runs
`upload --dry-run`;
it still checks that the release exists so it can print the
create/upload commands and still needs a token with read access. The
runner needs `bash`, Python 3, `dpkg-deb`, `gpg`, `gpgv` and `gh` (all
present on `ubuntu-24.04`).

## Tests

- `update/tests/test_ota.py`: 82 tests covering manifest/signature
  verification, tampering, semver/channel selection, rate-limit handling,
  ETag/caching, resumable/atomic downloads, merge with apt, start-up install
  including staged checksum failures, state schema and CLI.
- `update/tests` (full suite): `786 passed, 1 xfailed`.
- `settings/tests`: `update_surfaces`, `updatepage` and `updatestatus`
  targets pass (OTA parsing/defaults, channel/auto-check actions,
  download-now, QML surface checks).
- `iso/tools/tests/test_publish_ota.py`: 14 tests covering bundle
  creation, GitHub-safe asset naming, signing, verification, tamper
  detection, upload commands, post-upload asset checks and CLI.

Run them with:

    cd update && PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests
    cd iso && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools/tests -p 'test_publish_ota.py'
    cd settings && cmake -S . -B build -G Ninja -DBUILD_TESTING=ON && ninja -C build test-updatestatus test-updatepage test-update_surfaces
    cd settings && ctest --test-dir build -R '^(updatestatus|updatepage|update_surfaces)$' --output-on-failure

## Not yet, and future publishing notes

- The running client targets `RiftOs-linux/releases` (`OTA_REPO` in
  `rift_update.py`). Changing the repository or the pinned fingerprints is
  a code change, not a runtime setting.
- All releases on that repository are public; private repositories would
  need authenticated API calls and are deliberately not supported.
- Future publishing steps: add the release notes to
  `iso/docs/release-notes-<version>.md`, build/publish the apt packages as
  usual (`iso/tools/publishing.md`), choose `channel` (`stable` for
  `X.Y.Z`, `beta` for `X.Y.Z-beta.N`), dispatch
  `.github/workflows/ota-release.yml` (or run `publish-ota prepare`/`upload`
  locally on the build machine), then verify with
  `gh release view v<version> --repo RiftOs-linux/releases` and a fresh
  `rift-update check-now` on a test installation. If a release is wrong,
  fix it with a new higher version; do not reuse a version with different
  package contents.
