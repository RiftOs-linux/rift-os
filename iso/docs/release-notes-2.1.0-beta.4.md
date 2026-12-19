# Rift OS 2.1.0-beta.4

This Beta supersedes 2.1.0-beta.3 and fixes the start-up OTA install on
installed Rift OS systems using apt 3.2. It is offered only on the Beta
channel; Stable remains unchanged while the update path is tested. The
earlier 2.1.0-beta.1, 2.1.0-beta.2 and 2.1.0-beta.3 releases stay published
and untouched.

## What changed

- **Start-up OTA packages install through apt's archive cache.** With
  `--no-download`, apt 3.2 only accepts packages that are already in its
  archive cache under the name derived from the Debian version; bare local
  `.deb` paths are rejected with `Pathname to install is not absolute`. The
  start-up installer now hard-links every verified staged file into a
  private cache folder under the name apt expects (epochs as `%3a`,
  GitHub-safe names mapped back), passes
  `-o Dir::Cache::archives=<folder>` to apt, and removes the folder after
  the attempt. Every file is checked against the manifest SHA-256 first,
  and a failure in the transaction is retried after `dpkg --configure -a`
  as before.
- **Includes `rift-update 1.0.8+rift4`.** Packages already installed at the
  same or a newer version are still skipped; the earlier beta releases are
  unchanged.

## About this Beta

- Everything else from 2.1.0-beta.3 is unchanged: signed OTA bundle,
  GitHub-safe package asset names, live-only installer packages skipped,
  full manifest checksum validation, download while you work and start-up
  installation with Snapper restore points.
- The Rift OS version reported by `/etc/os-release` stays 2.0 until a full
  2.1 image is released, so after installing this Beta the updater reports
  no further packages to install.
- If an installed update does not work, boot **Rift OS, earlier states**
  from the boot menu and choose the **Before updates of …** Snapper
  restore point to roll the system back.

## Report a problem

Tell us on Discord, https://discord.gg/rift, or write to
bonjour@rift.example. Say what computer you have, what you did, what you
expected and what happened. A photo of the screen helps.

Rift OS is based on Ubuntu. It is not affiliated with or endorsed by
Canonical Ltd.
