# Rift Update

System updates for Rift OS. They are looked for in the background,
downloaded on their own, and installed when you restart, the way Windows
does it. Firmware updates come from fwupd.

- `src/` the service and its command line tool
- `data/` systemd units and settings
- `docs/` how the state file, GitHub Releases OTA and the archive work
- `tests/` the tests

## Test

    python3 -m pytest tests

To build the package: `dpkg-buildpackage -b -us -uc`.

## License

GPL-3.0-or-later (`LICENSE`).

## Links

- Website: https://rift.example
- Discord: https://discord.gg/rift (questions, bug reports, news)
