# Publishing a release

Everything runs on the build machine as root. Settings are in `release.conf`
(release name, signing key, where things are staged, mirror addresses).

| Where | What |
|---|---|
| `https://dl.rift.example/apt/` | apt tree on Cloudflare R2, first mirror |
| `https://dl.rift.example/iso/<release>/` | ISO, SHA256SUMS(.asc), key, release notes |
| `https://riftos-linux.github.io/packages/` | the same apt tree on GitHub Pages (RiftOs-linux/packages) |
| `github.com/RiftOs-linux/releases` | the ISO in two parts, in a release tagged `v<release>`; the signed OTA bundle when published (see "OTA updates from GitHub Releases") |

Installed systems read `/etc/apt/mirrors/rift.list` (from rift-archive-keyring):
R2 first, GitHub second; apt switches by itself when one does not answer.

## Once

1. Cloudflare: an R2 bucket, its custom domain `dl.rift.example`, and an
   API token with Object Read & Write on that bucket. Write
   `/var/lib/rift-release/r2.env` (root, 0600):

       R2_ACCOUNT_ID=...
       R2_ACCESS_KEY_ID=...
       R2_SECRET_ACCESS_KEY=...
       R2_BUCKET=...

2. `apt install rclone` on the build machine.
3. GitHub: public repos `RiftOs-linux/packages` (empty is fine) and
   `RiftOs-linux/releases` (with a README, a release needs one commit).

## Each release

    tools/publish-repo              # signed apt tree from the last image build -> /srv/publish/apt
    tools/release-files             # checksums, signature, parts -> /srv/publish/release/<release>
    tools/publish-mirrors           # R2 then GitHub Pages, the apt tree only, in one gesture

`publish-mirrors` runs `publish-r2 apt` and `publish-github apt`, tries
both even if one fails, and then fails loudly naming the mirror that did
not take the tree. The master copy is `/srv/publish/apt`, on the
host's SSD: R2 and GitHub are copies, a change made on them by hand is
overwritten. On the build machine the units in `tools/systemd/` run it by
themselves: `rift-publish-mirrors.path` when InRelease is signed again,
`rift-publish-mirrors.timer` every 30 min to catch up (a failed sync, or
a change made on the host, which virtiofs does not report here). The
last sync is in `/srv/publish/mirrors.state`.

    install -m 644 tools/systemd/rift-publish-mirrors.* /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable --now rift-publish-mirrors.path rift-publish-mirrors.timer

The tools one by one, for the ISO once it may be public:

    tools/publish-r2                # R2, apt tree only: "all" adds the ISO, which stays private for now
    tools/publish-github            # GitHub Pages, through the GitHub machine; "all" adds the ISO release

Every one of them takes `--dry-run`. Then the download page:

    cd /srv/rift/website
    python3 tools/build_pages.py --release /srv/publish/release/<release>/release.json

`/srv/publish/apt` is the published state: keep it. A package whose
version is already published must keep the same contents, or publish-repo
stops: raise the version in its `debian/changelog`. The ISO parts can be
deleted once publish-github is done.

## Folder pages

Every folder of the tree gets an `index.html` (`rift_pages.py`), written
after Release is signed: apt never reads them, a visitor browses the
tree. publish-r2 also puts a page at the top of the bucket
(`$STAGE/www/index.html`, outside `apt/`). R2 does not serve
`index.html` by itself; two Cloudflare rules on the zone rift.example,
for the host dl.rift.example only, do:

- URL rewrite (phase `http_request_transform`): a path ending in `/`
  is fetched as that path + `index.html`;
- redirect (phase `http_request_dynamic_redirect`): a folder path with
  no trailing `/` gets a 301 to the same with `/` -- the folders of
  `dists/` by name (`Release`, `Packages` and the by-hash files have no
  dot, so no general "no dot" rule may touch `dists/`), and under
  `pool/` any path without a dot (every pool file has one).

The rules are written by `tools/cloudflare-dl-rules` (`--apply`), which
reads `CF_API_TOKEN` from `$R2_ENV` and leaves the other rules of those
phases alone.

GitHub Pages does both by itself.

## Old versions stay downloadable for 72 hours

A version that leaves the index keeps its `.deb` in the pool for
`GRACE_HOURS` (72), out of every index: a PC that read the lists just
before a publish still finishes its download, then Rift Update reads the
lists again and takes the newest (it never installs a version its lists no
longer name). Both mirrors copy the tree as it is, so they keep these files
too, and drop them at the first publish after the 72 hours. A kept file's
time is the time it left the index. If the tree would weigh more than
`GRACE_BUDGET` (900 MB, GitHub Pages stays under 1 GB) the oldest go first.
A kept version cannot come back with other contents: raise its version.

## What may go out

The apt tree is public; the ISO is not, and never goes in it. Before a
new tree replaces the old one, publish-repo audits it
(`rift_publish.audit_tree`), and publish-github audits it again right
before the push, then the job looks once more on the GitHub machine after its copy.
Refused: an image under any name (`.iso`, `.iso.*`, or ISO 9660 content
under another name), secret key material (armored or binary OpenPGP
secret keys, a GnuPG home, `r2.env`), anything at the top that is not
`dists/`, `pool/`, `.nojekyll` or `index.html`, a non-package file in
`pool/` (an `index.html` excepted), an `index.html` that is not a folder
page (it must start with `<!DOCTYPE html>` and stay under 1 MB), a package
file of 2 GB or more, a file of 100 MB or more outside `pool/`, a GitHub copy of 1 GB or more, and a Release that is not
signed by the shipped keyring -- InRelease must sign the very Release
that is in the tree.

    tools/publish-repo --check /srv/publish/apt

Source packages of the patched packages go in with
`--sources DIR` (a folder of `.dsc` and the files they name); they are
indexed in `dists/resolute/main/source/Sources`.

## Packages of 100 MB or more stay on R2

GitHub refuses a file of 100 MB or more, so the Rift kernel image and Rift Proton cannot go
in the GitHub Pages copy. Such a package goes in the tree and on R2 as usual; publish-github
lists them (`rift_publish.r2_only`), removes them from its copy before the push, and checks
that nothing of 100 MB or more is left. The 1 GB limit, and the 72-hour budget, count the
GitHub copy only. A PC reads R2 first: while R2 is down, the other packages still come from
GitHub and only these few fail to download until R2 answers again.

## Tests

    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tools/tests

## Sources of the patched desktop

    UBUNTU_SRC="<folders with Ubuntu's .dsc>" tools/desktop-sources /var/tmp/rift/desktop-srcpkgs
    tools/publish-repo --sources /var/tmp/rift/desktop-srcpkgs

`desktop-sources` makes the source packages of plasma-workspace and
plasma-desktop as Rift ships them: Ubuntu's source, the Rift series as
quilt patches `debian/patches/rift-*`, and the Rift changelog entry of
the shipped binary. `COMPARE=source=<build tree>` refuses to write one
that does not unpack to the tree its binaries were built from.

## Rift Insider channels and the release flow

One tree, one suite per update channel. Rift Update's `rift-insider.sources` names them;
a PC reads Stable plus the suite of its channel.

| Channel | Suite | What goes there |
|---|---|---|
| Dev | `resolute-dev` | **every build, as soon as it is built**, with no VM check by us: the developers test it and report back |
| Beta | `resolute-beta` | the build with the fixes for what Dev found (promoted from Dev) |
| Public Beta | `resolute-public-beta` | the public beta, for everyone who signed up (promoted from Beta) |
| Stable | `resolute` | finished versions (promoted from Public Beta) |

The flow, for every version:

    build -> publish to resolute-dev at once -> fix -> promote to resolute-beta
          -> promote to resolute-public-beta -> promote to resolute (Stable)

    tools/publish-repo --suite resolute-dev --debs <the built .debs>        # at once
    tools/publish-repo --suite resolute-beta --from-suite resolute-dev       # the fixed build
    tools/publish-repo --suite resolute-public-beta --from-suite resolute-beta
    tools/publish-repo --suite resolute --from-suite resolute-public-beta    # Stable
    tools/publish-mirrors                                                    # after each step

`--from-suite` republishes the exact package files the channel below has now (nothing is
built again), one step up only: Dev -> Beta -> Public Beta -> Stable. Add `--dry-run` to list
them. The other suites are carried over unchanged (signed indexes and every file they name),
so publishing one channel never removes another. A fix found in Beta is a new build: it goes
to Dev first, then up again.

Which version goes where (debian/changelog): `X.Y~devN` builds go to Dev only;
`X.Y~betaN` and `X.Y~rcN` are promoted to Beta and Public Beta; `X.Y` (no `~`) is the only
pattern promoted to Stable. `~` sorts before the release, so a PC on a channel always moves
forward to the final version, and leaving a channel never downgrades (Rift Update keeps the
newer versions until Stable catches up).

A channel suite that has never been published makes `apt update` fail on the PCs that chose
it: publish-r2 and publish-github refuse a tree where one of the four suites is missing or
not signed (`rift_publish.audit_channels`), and publish-r2 reads the InRelease of all four on
dl.rift.example after the upload.

## First publication of Rift OS 1.0 (prepared, not run)

The rc3 set (`/var/tmp/rift/v1/debs-1.0-rc3`, then the 1.0 set built from it) goes to all
four suites the first time, so no channel points to a missing suite:

    D=/var/tmp/rift/v1/debs-1.0-rc3          # or the final 1.0 set
    tools/publish-repo --dry-run --debs $D                                   # read the list
    tools/publish-repo --suite resolute-dev --debs $D
    tools/publish-repo --suite resolute-beta --from-suite resolute-dev
    tools/publish-repo --suite resolute-public-beta --from-suite resolute-beta
    tools/publish-repo --suite resolute --from-suite resolute-public-beta
    tools/publish-repo --check /srv/publish/apt                              # every suite
    tools/publish-r2 apt --dry-run && tools/publish-github apt --dry-run
    tools/publish-mirrors                                                    # R2, then GitHub Pages
    for s in resolute resolute-public-beta resolute-beta resolute-dev; do
        curl -fsS -o /dev/null -w "%{http_code} $s\n" https://dl.rift.example/apt/dists/$s/InRelease
        curl -fsS -o /dev/null -w "%{http_code} $s\n" https://riftos-linux.github.io/packages/dists/$s/InRelease
    done
    /root/rift-final/tools/push-mirrors.py && /root/rift-final/tools/publish-git-mirror.py   # code mirrors

Only then does the website's Rift Insider page go out.

## OTA updates from GitHub Releases

Settings → System Update takes Rift OS releases from public GitHub Releases
of `RiftOs-linux/releases` (`update/docs/ota.md` has the bundle schema, client
checks, installation and rollback details). It never installs from
branches, commits or arbitrary URLs and needs no GitHub login. The apt
mirrors above keep working; OTA packages merge into the same pending set
and use the same download queue and snapper restore points.

An OTA release is tagged `v<version>` and carries these release assets:

| Asset | Content |
|---|---|
| `rift-ota.json` | manifest (schema 1): version, channel, arch, notes and each package's name, version, file, SHA-256, size and kind |
| `SHA256SUMS` | `sha256sum` lines for the manifest and every package |
| `SHA256SUMS.asc` | detached signature of `SHA256SUMS` by the archive signing subkey in `release.conf` |
| `<package>.deb` | every package named in the manifest |

`channel` is `stable` for a plain `X.Y.Z` version and `beta` for a
prerelease such as `X.Y.Z-beta.N`; `publish-ota` refuses a channel and
version that disagree, and marks beta releases as GitHub prereleases. The
manifest may set `minVersion`/`maxVersion`; the client never downgrades
and ignores a release that lacks any of the three bundle files.

`tools/publish-ota` builds, signs, verifies and uploads the bundle:

    tools/publish-ota prepare --version 2.1.0 --channel stable \
        --deb-dir /var/tmp/rift/iso-build/var/tmp/rift-build/debs \
        --out /srv/publish/ota/2.1.0 --notes-file docs/release-notes-2.1.0.md
    tools/publish-ota upload --version 2.1.0 --channel stable \
        --out /srv/publish/ota/2.1.0 --repo RiftOs-linux/releases \
        --notes-file docs/release-notes-2.1.0.md

`prepare` copies the `.deb` files from `--deb-dir` (point it at a folder
holding exactly the packages to ship), skipping live-only installer
packages (`casper`, `calamares`, `calamares-data`, `calamares-settings-rift`
and `libcalamares*`, which the installer removes from the installed system
— see `iso/build.sh`), reads their metadata with `dpkg-deb -f`, rejects
wrong architectures, duplicates, unsafe names and files larger than 2 GiB,
writes `rift-ota.json` and `SHA256SUMS`, signs
with `SIGNING_KEY` in the `GNUPGHOME` from `release.conf` (environment
variables override both), verifies the bundle with
`packages/rift-base/keyring/rift-archive-keyring.gpg`, and replaces
`--out`. It never uses the network. Optional flags: `--arch` (default
`amd64`), `--min-version`, `--max-version`, `--published-at`, `--notes`
and `--kind NAME=KIND` (kernel, driver, security, app, system).

`upload` verifies the bundle again, checks the manifest version and
channel, runs `gh release view v<version> --repo <repo>`, and refuses an
existing release: published releases are never overwritten, a wrong one
is replaced by a new higher version. For a new release it runs
`gh release create ... --title "Rift OS <version>"` (`--prerelease` for
beta, with the notes file or a default message), then attaches every
bundle file with `gh release upload` (without `--clobber`). `GH_TOKEN`
(or a logged-in `gh`) needs write access to the release repository.
`--dry-run` prints the commands without uploading and also refuses an
existing release. Never reuse a published version with different
packages; publish a higher version instead.

### GitHub Actions workflow

`.github/workflows/ota-release.yml` runs by hand (`workflow_dispatch`)
with `version` (without `v`), `channel` (`stable`/`beta`), `arch`
(default `amd64`), optional `min_version`, `max_version`, `notes_file`,
`kind_overrides` (space- or comma-separated `NAME=KIND`), `deb_run_id`,
`deb_artifact` (default `rift-ota-debs`) and `dry_run`.

It runs on `vars.RIFT_RUNNER` when set, otherwise `ubuntu-24.04`. With
`deb_run_id` it downloads that run's `deb_artifact`; otherwise it builds
packages on the runner with `LOCAL_REPO=1 ./build.sh packages`. The runner
needs the build dependencies and the external package folders set through
repository variables `DESKTOP_DEBS`, `WINE_DEBS`, `PROTON_DEBS` and
`PUBLISHED_DEBS` (optional `RIFT_WORK`, default `/var/tmp/rift-build`). A
GitHub-hosted runner therefore needs a prebuilt artifact, while a prepared
self-hosted runner can build the set itself.

The workflow imports the armored archive signing subkey from the
`RIFT_OTA_SIGNING_KEY` secret into a temporary `GNUPGHOME` and checks that
it matches `SIGNING_KEY` from `release.conf`. It picks notes from
`notes_file`, else `docs/release-notes-<version>.md`, then the base
version (`X.Y.Z` for `X.Y.Z-beta.N`), then `X.Y.md`. It runs `publish-ota
prepare` with the shipped keyring and `publish-ota upload` with `GH_TOKEN`
from `OTA_RELEASE_TOKEN`. `RIFT_RELEASES_REPO` overrides the release
repository (default `RiftOs-linux/releases`). The workflow token is
read-only (`contents: read`, `actions: read`), so the source repository
token cannot upload releases. The signed bundle is kept as the
`rift-ota-<version>` workflow artifact.

Secrets: `RIFT_OTA_SIGNING_KEY` (required; unprotected archive signing
subkey) and `OTA_RELEASE_TOKEN` (required; a fine-grained token with
`contents: write` on `RiftOs-linux/releases` only, not on the source
repository).

### Publishing an OTA release

1. Publish the packages/channel as usual (above), so the `.deb` set matches
   the release.
2. Add `docs/release-notes-<version>.md` (or let the workflow fall back).
3. Dispatch `.github/workflows/ota-release.yml` with `version` and
   `channel` (`stable` for `X.Y.Z`, `beta` for `X.Y.Z-beta.N`), or run
   `tools/publish-ota prepare` and `tools/publish-ota upload` on the build
   machine with the archive signing key available.
4. Check `gh release view v<version> --repo RiftOs-linux/releases` lists
   `rift-ota.json`, `SHA256SUMS`, `SHA256SUMS.asc` and the packages, and
   that a test PC's `rift-update check-now` offers the release.
5. If an OTA install misbehaves, boot the earlier snapper restore point
   (`Before updates of …`) and publish a fixed higher version. See
   `update/docs/ota.md` for the bundle schema, client checks and rollback.
