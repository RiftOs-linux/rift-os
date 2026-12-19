# Rift OS ISO

The build of the Rift OS live image, and the packages that turn a plain
Ubuntu base into Rift (`packages/`): the archive keyring, the base system
settings, the desktop, gaming and Windows-apps sets, and the tuning.

- `build.sh` builds the packages and the image
- `config/` what goes into the image
- `boot/` the boot menu
- `packages/` the Rift base packages
- `tools/` release and test tools
- `VERSION` the release number, which every other repo mirrors

## Build

On a Debian or Ubuntu machine (a VM is fine; the build needs real mounts):

    sudo apt install --no-install-recommends mmdebstrap ubuntu-keyring aptly \
        squashfs-tools xorriso mtools dosfstools debhelper build-essential \
        apt-cacher-ng nginx-light shim-signed sbsigntool \
        grub-efi-amd64-bin openssl
    git clone https://github.com/RiftOs-linux/rift-os
    cd rift-os/iso && sudo ./build.sh

The sibling `theme/` and `installer/` directories from the same checkout are
used by the build.

`./build.sh packages` rebuilds only the Rift packages, `./build.sh iso`
redoes the image. The image boots on UEFI, with Secure Boot on or off.

## Secure Boot

The ISO carries the Microsoft-signed shim (`EFI/BOOT/BOOTX64.EFI`), MokManager
(`EFI/BOOT/mmx64.efi`), a Rift-MOK-signed standalone UEFI GRUB
(`EFI/BOOT/grubx64.efi`) with all its modules, SBAT metadata and the
`unicode.pf2` font baked in (a squashfs memdisk, because Secure Boot refuses
fonts read from the disc), a live kernel signed with the same MOK, and
`MOK.der` at the ISO root and on the ESP root.

On first boot with Secure Boot on, MokManager asks to enroll the Rift OS key:
choose **Enroll key from disk**, select `MOK.der` (on the ISO or the ESP),
continue and confirm, then reboot. Later builds reuse the same RSA-2048 MOK in
`/root/rift-secrets/MOK.{priv,pem,der}` (override the folder with `MOK_DIR`),
so each PC enrolls it only once. `build.sh` refuses a partial or mismatched key
set instead of overwriting it; keep that folder secret and backed up.

## Test

    tools/rift-tests              # every test suite of the repos found next to this one
    tools/rift-tests list         # what it would run

## Publishing

`tools/publishing.md` explains the release tools. Settings are in
`tools/release.conf`; the values for one machine go in
`tools/release.local.conf`, which is not in git.

## License

GPL-3.0-or-later (`LICENSE`).

## Links

- Website: https://rift.example
- Discord: https://discord.gg/rift (questions, bug reports, news)
