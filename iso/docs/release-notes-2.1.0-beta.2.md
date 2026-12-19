# Rift OS 2.1.0-beta.2

This Beta is the corrected signed Rift OS release delivered through Rift
Update's new GitHub Releases pipeline. It supersedes 2.1.0-beta.1, whose
bundle used package file names that GitHub rewrote on upload. It is offered
only on the Beta channel and is meant for testing the complete update flow
before any Stable release is published.

## What's new

- **Rift Update checks GitHub Releases.** Open Settings › Rift Update,
  choose **Beta** under **Rift OS release channel**, and click **Check for
  updates**. When the release is found, click **Download and install**,
  then **Restart now** when asked.
- **Signed release bundles.** Each release carries `rift-ota.json`,
  `SHA256SUMS` and `SHA256SUMS.asc`, signed with the Rift OS archive key.
  Rift Update verifies the signature and checksums before offering or
  downloading any package. An invalid, unsigned or mismatched release is
  refused and nothing is installed.
- **GitHub-safe package asset names.** Package copies in the release bundle
  now use the same file names GitHub stores (`~` and `:` become `.`), so the
  signed manifest and `SHA256SUMS` match every uploaded asset.
- **Complete bundle checks.** Rift Update 1.0.8+rift3 checks every package
  listed in the signed manifest for a matching release asset and checksum,
  not only the packages pending on the current machine.
- **Download while you work, install on restart.** Packages are downloaded
  to `/var/lib/rift-update/ota` and checked against the SHA-256 digests in
  the signed manifest. They install during the normal start-up update
  transaction, with the usual Snapper restore point taken first.
- **Stable and Beta channels.** Beta accepts prereleases such as
  `2.1.0-beta.2`; Stable accepts only plain `X.Y.Z` releases. The channel
  is a preference on the Rift Update page and can be changed at any time.

## About this Beta

- This test release updates Rift Update and Rift Settings. The Rift OS
  version reported by `/etc/os-release` stays 2.0 until a full 2.1 image
  is released, so after installing this Beta the updater reports no
  further packages to install.
- If an installed update does not work, boot **Rift OS, earlier states**
  from the boot menu and choose the **Before updates of …** Snapper
  restore point to roll the system back.
- Stable stays unchanged while this Beta is being tested. If you are not
  helping test the Beta channel, stay on Stable.

## Report a problem

Tell us on Discord, https://discord.gg/rift, or write to
bonjour@rift.example. Say what computer you have, what you did, what you
expected and what happened. A photo of the screen helps.

Rift OS is based on Ubuntu. It is not affiliated with or endorsed by
Canonical Ltd.
