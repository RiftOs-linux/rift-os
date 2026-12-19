# Rift OS 2.1.0-beta.3

This Beta supersedes 2.1.0-beta.2 and fixes the start-up OTA install on
installed Rift OS systems. It is offered only on the Beta channel; Stable
remains unchanged while the Beta update path is tested. The earlier
2.1.0-beta.2 release stays published and untouched.

## What changed

- **Installer-only packages are no longer in the OTA bundle.** The live
  image's setup package (`calamares-settings-rift`) is removed by the
  installer from the new system and depends on live-only installer
  packages. It was listed in the 2.1.0-beta.2 manifest, so `rift-update`
  tried to install it and its dependencies during the start-up update on
  an installed PC, and apt refused the transaction. 2.1.0-beta.3 leaves
  live-only packages out of the manifest and bundle.
- **Publishing enforces the rule.** `iso/tools/publish-ota prepare` now
  skips live-only installer packages (`casper`, `calamares`,
  `calamares-data`, `calamares-settings-rift` and `libcalamares*`) so a
  future OTA release cannot offer them to installed systems by mistake.

## About this Beta

- Everything else from 2.1.0-beta.2 is unchanged: signed OTA bundle,
  GitHub-safe package asset names, full manifest checksum validation,
  download while you work and start-up installation with Snapper restore
  points.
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
