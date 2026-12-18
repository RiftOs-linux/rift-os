#!/bin/bash
#
# Secure Boot chain of the live image:
#  - build.sh pulls the Microsoft-signed shim and MokManager from the build
#    host (/usr/lib/shim), generates/reuses one reusable RSA-2048 MOK, builds
#    a standalone UEFI GRUB from the image's own x86_64-efi modules, embeds
#    SBAT and a squashfs memdisk with unicode.pf2 (Secure Boot refuses fonts
#    read from the disc), signs GRUB and the live kernel with the MOK, and
#    puts MOK.der on both the ISO root and the FAT ESP root;
#  - no prebuilt signed GRUB package image (gcdx64.efi.signed) is copied;
#  - ensure_mok() generates a valid keypair once, reuses a complete valid
#    set, refuses a partial set or a mismatched/unsuitable certificate and
#    never overwrites it, and keeps the module-signing-only EKU
#    1.3.6.1.4.1.2312.16.1.2 out of the MOK certificate.
#
#   tests/test_secure_boot.sh              build.sh checks and MOK behavior
#   tests/test_secure_boot.sh --iso FILE   also question a built ISO: shim
#                                           signature, MOK.der, signed GRUB
#                                           and kernel, embedded modules/SBAT
#                                           and font memdisk, grub.cfg font
#                                           name and the ESP contents
#
# Exit 0 when everything holds, 1 otherwise.

set -uo pipefail

here=$(cd "$(dirname "$0")/.." && pwd)
BUILD=$here/build.sh
ISO=
TMP=
bad=0

err() { echo "FAIL: $*"; bad=1; }
note() { echo "note: $*"; }
ok() { echo "ok: $*"; }

cleanup() { [ -n "$TMP" ] && rm -rf "$TMP"; }
trap cleanup EXIT

while [ $# -gt 0 ]; do
    case $1 in
        --iso) ISO=${2:?--iso needs a file}; shift ;;
        *) sed -n '3,/^# Exit 0/p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
    esac
    shift
done

TMP=$(mktemp -d) || { echo "FAIL: cannot create a temporary directory"; exit 1; }

# The module names baked into a standalone UEFI GRUB image: each module is
# an ELF object with a .modname section.
builtin_modules() {
    python3 - "$1" <<'EOF'
import struct, sys
data = open(sys.argv[1], 'rb').read()
names = set()
at = data.find(b'\x7fELF\x02\x01')
while at >= 0:
    try:
        shoff = struct.unpack_from('<Q', data, at + 0x28)[0]
        size, count, strndx = struct.unpack_from('<HHH', data, at + 0x3a)
        def sec(k):
            return struct.unpack_from('<IIQQQQIIQQ', data, at + shoff + k * size)
        if strndx < count:
            strtab = sec(strndx)[4]
            for k in range(count):
                s = sec(k)
                if data[at + strtab + s[0]:].split(b'\0', 1)[0] == b'.modname':
                    names.add(data[at + s[4]:at + s[4] + s[5]].split(b'\0', 1)[0].decode())
    except (struct.error, UnicodeDecodeError):
        pass
    at = data.find(b'\x7fELF\x02\x01', at + 4)
print('\n'.join(sorted(names)))
EOF
}

# build.sh lists the modules it bakes in; read that one definition rather
# than repeating the list here.
build_modules() {
    env PROXY= bash -c '. "$1" >/dev/null 2>&1; printf "%s\n" "${grub_efi_modules[@]}"' _ "$BUILD"
}

# Run ensure_mok() from build.sh in an isolated subshell with MOK_DIR=$1.
run_ensure() {
    (
        export MOK_DIR=$1 PROXY=
        unset GNUPGHOME
        . "$BUILD" >/dev/null 2>&1 || exit 90
        ensure_mok
    ) 2>&1
}

check_build_source() {
    local src modules m
    [ -f "$BUILD" ] || { err "build.sh is missing"; return; }
    src=$(cat "$BUILD")

    # Microsoft-signed shim and MokManager from the build host, with a clear
    # package hint when shim-signed is absent.
    grep -q 'host_shim=/usr/lib/shim/shimx64.efi.signed' <<<"$src" ||
        err "build.sh does not take shimx64.efi.signed from /usr/lib/shim on the build host"
    grep -q 'host_mmx64=/usr/lib/shim/mmx64.efi' <<<"$src" ||
        err "build.sh does not take mmx64.efi from /usr/lib/shim on the build host"
    grep -q 'apt install shim-signed' <<<"$src" ||
        err "build.sh does not tell the builder to apt install shim-signed when the shim is missing"
    grep -q 'cp -L "$host_shim" "$iso/EFI/BOOT/BOOTX64.EFI"' <<<"$src" ||
        err "build.sh does not copy the shim to EFI/BOOT/BOOTX64.EFI"
    grep -q 'cp "$host_mmx64" "$iso/EFI/BOOT/mmx64.efi"' <<<"$src" ||
        err "build.sh does not copy MokManager to EFI/BOOT/mmx64.efi"
    grep -q 'gcdx64' "$BUILD" &&
        err "build.sh still uses the prebuilt signed GRUB package image (gcdx64)"

    # Standalone MOK-signed GRUB with baked-in modules and SBAT metadata.
    grep -q 'grub-mkimage -O x86_64-efi' <<<"$src" ||
        err "build.sh does not build a standalone x86_64-efi GRUB image"
    grep -q -- '-p /boot/grub -s /tmp/rift-sbat.csv' <<<"$src" ||
        err "build.sh does not embed SBAT metadata in the standalone UEFI GRUB"
    grep -q -- '-m /tmp/rift-memdisk.squashfs' <<<"$src" ||
        err "build.sh does not embed the unicode.pf2 font memdisk in the standalone UEFI GRUB"
    grep -q 'mksquashfs "$root/tmp/rift-memdisk"' <<<"$src" ||
        err "build.sh does not build the unicode.pf2 squashfs font memdisk"
    grep -q 'sbat,1,SBAT Version,sbat,1,https://github.com/rhboot/shim/blob/main/SBAT.md' <<<"$src" ||
        err "build.sh's SBAT metadata has no SBAT header row"
    grep -q 'grub,5,Free Software Foundation,grub,' <<<"$src" ||
        err "build.sh's SBAT metadata has no GRUB 2.14 FSF row"
    grep -q 'grub.ubuntu,2,Ubuntu,grub2,' <<<"$src" ||
        err "build.sh's SBAT metadata has no Ubuntu GRUB row"
    grep -q 'grub.ubuntu26,1,Ubuntu,grub2,' <<<"$src" ||
        err "build.sh's SBAT metadata has no Ubuntu 26 GRUB row"
    grep -q 'grub.peimage,2,Canonical,grub2,' <<<"$src" ||
        err "build.sh's SBAT metadata has no Ubuntu peimage row"
    grep -q 'grub.rift,1,Rift OS,grub2,' <<<"$src" ||
        err "build.sh's SBAT metadata has no grub.rift row"
    grep -q -- '--output "$iso/EFI/BOOT/grubx64.efi"' <<<"$src" ||
        err "build.sh does not sign/save the standalone GRUB as EFI/BOOT/grubx64.efi"
    grep -q -- '--output "$iso/casper/vmlinuz.signed"' <<<"$src" ||
        err "build.sh does not add the MOK signature to casper/vmlinuz"
    grep -q 'sbverify --cert "$mok_cert" "$iso/EFI/BOOT/grubx64.efi"' <<<"$src" ||
        err "build.sh does not verify the signed GRUB with MOK.pem at build time"
    grep -q 'sbverify --cert "$mok_cert" "$iso/casper/vmlinuz"' <<<"$src" ||
        err "build.sh does not verify the signed vmlinuz with MOK.pem at build time"
    grep -q 'Microsoft Corporation UEFI CA 2011' <<<"$src" &&
        grep -q 'Microsoft Windows UEFI Driver Publisher' <<<"$src" ||
        err "build.sh does not check that BOOTX64.EFI carries Microsoft's shim signature"
    grep -q 'missing embedded GRUB modules' <<<"$src" ||
        err "build.sh does not check the embedded GRUB module list at build time"

    # MOK.der on the ISO root and ESP root.
    grep -q 'cp "$mok_der" "$iso/MOK.der"' <<<"$src" ||
        err "build.sh does not put MOK.der at the ISO root"
    grep -q 'mcopy -i "$efi" "$iso/MOK.der" ::/MOK.der' <<<"$src" ||
        err "build.sh does not put MOK.der at the ESP root"

    # MOK key location and generation config.
    grep -q 'MOK_DIR=${MOK_DIR:-/root/rift-secrets}' <<<"$src" ||
        err "build.sh does not default MOK_DIR to /root/rift-secrets"
    grep -q 'extendedKeyUsage = codeSigning' <<<"$src" ||
        err "build.sh's MOK certificate config lacks codeSigning EKU"
    grep -q 'basicConstraints = critical,CA:FALSE' <<<"$src" &&
        grep -q 'keyUsage = critical,digitalSignature' <<<"$src" &&
        grep -q 'subjectKeyIdentifier = hash' <<<"$src" ||
        err "build.sh's MOK certificate config does not mirror boot-ext.cnf"
    grep -q 'rsa_keygen_bits:2048' <<<"$src" ||
        err "build.sh does not generate an RSA-2048 MOK key"
    grep -q 'incomplete MOK key set' <<<"$src" ||
        err "build.sh does not refuse a partial MOK key set"

    # Existing BIOS chain and ISO signing logic stay put.
    grep -q 'grub-mkimage -O i386-pc-eltorito' <<<"$src" ||
        err "build.sh lost the BIOS El Torito GRUB image"
    grep -q 'sha256sum "$name.iso" > "$name.iso.sha256"' <<<"$src" &&
        grep -q -- '--armor --detach-sign "$OUT/$name.iso.sha256"' <<<"$src" ||
        err "build.sh lost ISO SHA-256/GPG signing"

    # The module list itself: required loaders, menu, theme, search and fs.
    modules=$(build_modules)
    if [ -z "$modules" ]; then
        err "could not read grub_efi_modules from build.sh"
        return
    fi
    for m in normal configfile test echo true sleep reboot halt efifwsetup \
             linux peimage boot video font gfxterm gfxmenu png jpeg efi_gop \
             all_video video_fb bitmap bitmap_scale minicmd regexp gettext \
             terminfo search search_fs_file search_fs_uuid search_label \
             memdisk squash4 gzio xzio \
             iso9660 fat ext2 exfat ntfs udf part_gpt part_msdos; do
        grep -qx "$m" <<<"$modules" ||
            err "build.sh does not bake the $m module into the standalone UEFI GRUB"
    done
    [ "$bad" = 0 ] && ok "build.sh: Microsoft-signed shim, MOK-signed standalone GRUB + kernel, MOK.der on ISO/ESP"
}

test_mok_generation() {
    local d=$TMP/mok-fresh rc out f text subj ext
    mkdir -m 700 "$d"
    out=$(run_ensure "$d"); rc=$?
    if [ "$rc" != 0 ]; then
        err "ensure_mok failed on an empty MOK_DIR: $out"
        return
    fi
    for f in MOK.priv MOK.pem MOK.der; do
        [ -s "$d/$f" ] || err "ensure_mok did not create MOK.$f"
    done
    [ -s "$d/MOK.priv" ] && [ -s "$d/MOK.pem" ] && [ -s "$d/MOK.der" ] || return
    [ "$(stat -c %a "$d/MOK.priv")" = 600 ] ||
        err "MOK.priv mode is $(stat -c %a "$d/MOK.priv"), not 600"
    for f in MOK.pem MOK.der; do
        [ "$(stat -c %a "$d/$f")" = 644 ] ||
            err "MOK.$f mode is $(stat -c %a "$d/$f"), not 644"
    done

    text=$(openssl x509 -in "$d/MOK.pem" -noout -text 2>/dev/null) || {
        err "generated MOK.pem is not a valid certificate"; return; }
    subj=$(openssl x509 -in "$d/MOK.pem" -noout -subject 2>/dev/null) || subj=
    grep -q 'O=Rift OS' <<<"$subj" ||
        err "generated MOK subject lacks O=Rift OS: $subj"
    grep -q 'CN=Rift OS ISO Secure Boot MOK' <<<"$subj" ||
        err "generated MOK subject lacks the Rift OS ISO Secure Boot MOK CN: $subj"
    grep -q 'Public Key Algorithm: rsaEncryption' <<<"$text" ||
        err "generated MOK is not RSA"
    grep -q 'Public-Key: (2048 bit)' <<<"$text" ||
        err "generated MOK is not RSA-2048"
    grep -q '1\.3\.6\.1\.4\.1\.2312\.16\.1\.2' <<<"$text" &&
        err "generated MOK carries the module-signing-only EKU 1.3.6.1.4.1.2312.16.1.2"

    ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext basicConstraints 2>/dev/null) || ext=
    grep -q 'CA:FALSE' <<<"$ext" || err "generated MOK is not CA:FALSE"
    ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext keyUsage 2>/dev/null) || ext=
    grep -q 'critical' <<<"$ext" && grep -q 'Digital Signature' <<<"$ext" ||
        err "generated MOK lacks critical digitalSignature key usage"
    ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext extendedKeyUsage 2>/dev/null) || ext=
    grep -q 'Code Signing' <<<"$ext" ||
        err "generated MOK lacks the codeSigning extended key usage"
    ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext subjectKeyIdentifier 2>/dev/null) || ext=
    [ -n "$ext" ] || err "generated MOK lacks a subject key identifier"

    [ "$(openssl pkey -in "$d/MOK.priv" -pubout 2>/dev/null)" = \
      "$(openssl x509 -in "$d/MOK.pem" -pubkey -noout 2>/dev/null)" ] ||
        err "generated MOK.priv does not match MOK.pem"
    openssl x509 -in "$d/MOK.pem" -outform DER 2>/dev/null | cmp -s - "$d/MOK.der" ||
        err "generated MOK.der does not match MOK.pem"
    [ "$bad" = 0 ] && ok "ensure_mok generates a valid reusable RSA-2048 MOK and MOK.der"
}

test_mok_reuse() {
    local d=$TMP/mok-fresh rc out before after
    [ -s "$d/MOK.pem" ] || { err "no generated MOK to reuse"; return; }
    before=$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" = 0 ] || { err "ensure_mok rejected its own complete valid MOK: $out"; return; }
    after=$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")
    [ "$before" = "$after" ] ||
        err "ensure_mok regenerated or modified a complete valid MOK set"
    grep -q 'Reusing' <<<"$out" ||
        err "ensure_mok did not report reusing the complete MOK set"
}

test_mok_partial() {
    local d=$TMP/mok-partial-one rc out before
    [ -s "$TMP/mok-fresh/MOK.priv" ] || return
    mkdir -m 700 "$d"
    cp "$TMP/mok-fresh/MOK.priv" "$d/MOK.priv"
    chmod 600 "$d/MOK.priv"
    before=$(sha256sum "$d/MOK.priv")
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" != 0 ] || err "ensure_mok accepted a partial MOK set (only MOK.priv)"
    [ ! -e "$d/MOK.pem" ] && [ ! -e "$d/MOK.der" ] ||
        err "ensure_mok created missing key files beside a partial MOK set"
    [ "$(sha256sum "$d/MOK.priv")" = "$before" ] ||
        err "ensure_mok overwrote MOK.priv of a partial MOK set"
    grep -qi 'incomplete' <<<"$out" ||
        err "partial MOK refusal did not say incomplete: $out"

    d=$TMP/mok-partial-two
    mkdir -m 700 "$d"
    cp "$TMP/mok-fresh/MOK.priv" "$TMP/mok-fresh/MOK.pem" "$d/"
    chmod 600 "$d/MOK.priv"
    chmod 644 "$d/MOK.pem"
    before=$(sha256sum "$d/MOK.priv" "$d/MOK.pem")
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" != 0 ] || err "ensure_mok accepted a partial MOK set (MOK.priv + MOK.pem, no MOK.der)"
    [ ! -e "$d/MOK.der" ] ||
        err "ensure_mok created MOK.der beside a partial MOK set"
    [ "$(sha256sum "$d/MOK.priv" "$d/MOK.pem")" = "$before" ] ||
        err "ensure_mok overwrote files of a partial MOK set"
    [ "$bad" = 0 ] && ok "ensure_mok refuses partial MOK key sets without touching them"
}

test_mok_mismatch() {
    local d=$TMP/mok-mismatch rc out before
    [ -s "$TMP/mok-fresh/MOK.pem" ] || return
    mkdir -m 700 "$d"
    cp "$TMP/mok-fresh/MOK.priv" "$TMP/mok-fresh/MOK.pem" "$TMP/mok-fresh/MOK.der" "$d/"
    chmod 600 "$d/MOK.priv"
    chmod 644 "$d/MOK.pem" "$d/MOK.der"
    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 \
        -out "$d/MOK.priv" >/dev/null 2>&1 ||
        { err "could not generate a mismatched test key"; return; }
    before=$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" != 0 ] || err "ensure_mok accepted a MOK.priv that does not match MOK.pem"
    [ "$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")" = "$before" ] ||
        err "ensure_mok overwrote a mismatched MOK set"
    grep -qi 'do not match' <<<"$out" ||
        err "mismatched MOK refusal did not explain the mismatch: $out"

    d=$TMP/mok-badder
    mkdir -m 700 "$d"
    cp "$TMP/mok-fresh/MOK.priv" "$TMP/mok-fresh/MOK.pem" "$TMP/mok-fresh/MOK.der" "$d/"
    chmod 600 "$d/MOK.priv"
    chmod 644 "$d/MOK.pem" "$d/MOK.der"
    printf '\0' >> "$d/MOK.der"
    before=$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" != 0 ] || err "ensure_mok accepted a MOK.der that does not match MOK.pem"
    [ "$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")" = "$before" ] ||
        err "ensure_mok overwrote a set with a bad MOK.der"
    [ "$bad" = 0 ] && ok "ensure_mok refuses mismatched MOK key/cert/DER files without touching them"
}

test_mok_bad_eku() {
    local d=$TMP/mok-eku rc out before
    mkdir -m 700 "$d"
    openssl req -new -x509 -newkey rsa:2048 -nodes -days 30 -sha256 \
        -keyout "$d/MOK.priv" -out "$d/MOK.pem" \
        -subj "/O=Rift OS/CN=Rift OS Kernel Module Signing Test" \
        -addext "basicConstraints=critical,CA:FALSE" \
        -addext "keyUsage=critical,digitalSignature" \
        -addext "extendedKeyUsage=codeSigning,1.3.6.1.4.1.2312.16.1.2" \
        >/dev/null 2>&1 ||
        { err "could not generate a module-signing test certificate"; return; }
    openssl x509 -in "$d/MOK.pem" -outform DER -out "$d/MOK.der" 2>/dev/null || {
        err "could not export the module-signing test certificate"; return; }
    chmod 600 "$d/MOK.priv"
    chmod 644 "$d/MOK.pem" "$d/MOK.der"
    before=$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" != 0 ] ||
        err "ensure_mok accepted a certificate with the module-signing-only EKU 1.3.6.1.4.1.2312.16.1.2"
    [ "$(sha256sum "$d/MOK.priv" "$d/MOK.pem" "$d/MOK.der")" = "$before" ] ||
        err "ensure_mok overwrote a refused module-signing certificate set"
    grep -q '2312\.16\.1\.2' <<<"$out" ||
        err "refusal of the module-signing EKU did not name it: $out"
    [ "$bad" = 0 ] && ok "ensure_mok refuses a certificate carrying the module-signing-only EKU"
}

test_mok_creates_dir() {
    local d=$TMP/created rc out
    out=$(run_ensure "$d"); rc=$?
    [ "$rc" = 0 ] || { err "ensure_mok did not create a missing MOK_DIR: $out"; return; }
    [ -d "$d" ] && [ -s "$d/MOK.priv" ] && [ -s "$d/MOK.pem" ] && [ -s "$d/MOK.der" ] ||
        err "ensure_mok did not fill a missing MOK_DIR"
    [ "$(stat -c %a "$d")" = 700 ] ||
        err "created MOK_DIR mode is $(stat -c %a "$d"), not 700"
    [ "$bad" = 0 ] && ok "ensure_mok creates a missing MOK_DIR with mode 700"
}

check_iso() {
    local iso=$1 d=$TMP/iso f sigs text subj ext sbout modules mods m esp cfg
    [ -f "$iso" ] || { err "no such ISO: $iso"; return; }
    command -v xorriso >/dev/null || { err "xorriso missing: cannot question $iso"; return; }
    mkdir -p "$d"

    if ! xorriso -osirrox on -indev "$iso" \
            -extract /EFI/BOOT/BOOTX64.EFI "$d/BOOTX64.EFI" \
            -extract /EFI/BOOT/mmx64.efi "$d/mmx64.efi" \
            -extract /EFI/BOOT/grubx64.efi "$d/grubx64.efi" \
            -extract /MOK.der "$d/MOK.der" \
            -extract /casper/vmlinuz "$d/vmlinuz" \
            -extract /boot/grub/grub.cfg "$d/grub.cfg" >/dev/null 2>&1; then
        err "xorriso could not extract the Secure Boot files from $iso"
        return
    fi
    for f in BOOTX64.EFI mmx64.efi grubx64.efi MOK.der vmlinuz grub.cfg; do
        [ -s "$d/$f" ] || err "could not extract $f from $iso"
    done
    [ -s "$d/BOOTX64.EFI" ] && [ -s "$d/mmx64.efi" ] &&
        [ -s "$d/grubx64.efi" ] && [ -s "$d/MOK.der" ] && [ -s "$d/vmlinuz" ] &&
        [ -s "$d/grub.cfg" ] || return

    # The shim is Microsoft-signed; MokManager is present beside it.
    sigs=$(sbverify --list "$d/BOOTX64.EFI" 2>/dev/null) ||
        err "sbverify cannot read EFI/BOOT/BOOTX64.EFI from the ISO"
    grep -q 'Microsoft Corporation UEFI CA 2011' <<<"$sigs" ||
        err "ISO EFI/BOOT/BOOTX64.EFI has no Microsoft UEFI CA 2011 signature"
    grep -q 'Microsoft Windows UEFI Driver Publisher' <<<"$sigs" ||
        err "ISO EFI/BOOT/BOOTX64.EFI is not the Microsoft Windows UEFI Driver Publisher shim"

    # /MOK.der is a valid DER certificate with the expected MOK profile.
    if ! openssl x509 -inform DER -in "$d/MOK.der" -out "$d/MOK.pem" >/dev/null 2>&1; then
        err "ISO /MOK.der is not a valid DER certificate"
    else
        text=$(openssl x509 -in "$d/MOK.pem" -noout -text 2>/dev/null) || text=
        subj=$(openssl x509 -in "$d/MOK.pem" -noout -subject 2>/dev/null) || subj=
        grep -q 'O=Rift OS' <<<"$subj" || err "ISO MOK subject lacks O=Rift OS: $subj"
        grep -q 'CN=Rift OS ISO Secure Boot MOK' <<<"$subj" ||
            err "ISO MOK subject lacks the Rift OS ISO Secure Boot MOK CN: $subj"
        grep -q 'Public Key Algorithm: rsaEncryption' <<<"$text" &&
            grep -q 'Public-Key: (2048 bit)' <<<"$text" ||
            err "ISO MOK is not an RSA-2048 certificate"
        grep -q '1\.3\.6\.1\.4\.1\.2312\.16\.1\.2' <<<"$text" &&
            err "ISO MOK carries the module-signing-only EKU 1.3.6.1.4.1.2312.16.1.2"
        ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext basicConstraints 2>/dev/null) || ext=
        grep -q 'CA:FALSE' <<<"$ext" || err "ISO MOK is not CA:FALSE"
        ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext keyUsage 2>/dev/null) || ext=
        grep -q 'Digital Signature' <<<"$ext" || err "ISO MOK lacks digitalSignature key usage"
        ext=$(openssl x509 -in "$d/MOK.pem" -noout -ext extendedKeyUsage 2>/dev/null) || ext=
        grep -q 'Code Signing' <<<"$ext" || err "ISO MOK lacks the codeSigning EKU"

        # MOK-signed standalone GRUB and MOK+Canonical-signed kernel.
        sbout=$(sbverify --cert "$d/MOK.pem" "$d/grubx64.efi" 2>&1) ||
            err "ISO EFI/BOOT/grubx64.efi does not verify with the ISO MOK.der: $sbout"
        sbout=$(sbverify --cert "$d/MOK.pem" "$d/vmlinuz" 2>&1) ||
            err "ISO casper/vmlinuz does not verify with the ISO MOK.der: $sbout"
        sigs=$(sbverify --list "$d/grubx64.efi" 2>/dev/null)
        grep -q 'Rift OS' <<<"$sigs" ||
            err "ISO EFI/BOOT/grubx64.efi carries no Rift OS MOK signature"
        sigs=$(sbverify --list "$d/vmlinuz" 2>/dev/null)
        grep -q 'Canonical Ltd' <<<"$sigs" ||
            err "ISO casper/vmlinuz lost its Canonical signature"
        grep -q 'Rift OS' <<<"$sigs" ||
            err "ISO casper/vmlinuz carries no Rift OS MOK signature"
    fi

    # Baked-in modules and SBAT metadata inside the signed GRUB.
    mods=$(builtin_modules "$d/grubx64.efi")
    modules=$(build_modules)
    while IFS= read -r m; do
        [ -n "$m" ] || continue
        grep -qx "$m" <<<"$mods" ||
            err "ISO EFI/BOOT/grubx64.efi is missing the baked-in $m module"
    done <<<"$modules"
    grep -qx peimage <<<"$mods" ||
        err "ISO EFI/BOOT/grubx64.efi is missing peimage: Secure Boot cannot load the signed kernel without it"
    grep -qx efi_gop <<<"$mods" ||
        err "ISO EFI/BOOT/grubx64.efi is missing efi_gop"
    grep -qx gfxterm <<<"$mods" && grep -qx gfxmenu <<<"$mods" &&
        grep -qx png <<<"$mods" && grep -qx font <<<"$mods" ||
        err "ISO EFI/BOOT/grubx64.efi is missing a theme module (gfxterm/gfxmenu/png/font)"
    grep -a -q 'sbat,1,SBAT Version,sbat,1,https://github.com/rhboot/shim/blob/main/SBAT.md' "$d/grubx64.efi" ||
        err "ISO EFI/BOOT/grubx64.efi has no SBAT header"
    grep -a -q 'grub,5,Free Software Foundation,grub,' "$d/grubx64.efi" ||
        err "ISO EFI/BOOT/grubx64.efi has no GRUB 2.14 FSF SBAT row"
    grep -a -q 'grub.ubuntu,2,Ubuntu,grub2,' "$d/grubx64.efi" ||
        err "ISO EFI/BOOT/grubx64.efi has no Ubuntu GRUB SBAT row"
    grep -a -q 'grub.ubuntu26,1,Ubuntu,grub2,' "$d/grubx64.efi" ||
        err "ISO EFI/BOOT/grubx64.efi has no Ubuntu 26 GRUB SBAT row"
    grep -a -q 'grub.peimage,2,Canonical,grub2,' "$d/grubx64.efi" ||
        err "ISO EFI/BOOT/grubx64.efi has no Ubuntu peimage SBAT row"
    grep -a -q 'grub.rift,1,Rift OS,grub2,' "$d/grubx64.efi" ||
        err "ISO EFI/BOOT/grubx64.efi has no grub.rift SBAT row"

    # Secure Boot refuses a font loaded from the disc, so the signed GRUB
    # must carry unicode.pf2 in its squashfs memdisk and grub.cfg must ask
    # for the bare name "unicode" that GRUB's font loader tries there first.
    grep -q '^if loadfont unicode ; then' "$d/grub.cfg" ||
        err "ISO boot/grub/grub.cfg does not load the font by bare name (loadfont unicode)"
    grep -q 'loadfont /boot/grub/fonts' "$d/grub.cfg" &&
        err "ISO boot/grub/grub.cfg loads the font from the disc: Secure Boot refuses that"
    if ! python3 - "$d/grubx64.efi" <<'PY'
import struct, sys

data = open(sys.argv[1], 'rb').read()
at = data.find(b'hsqs')
found = False
while at >= 0:
    if at + 32 <= len(data):
        inodes = struct.unpack_from('<I', data, at + 4)[0]
        major = struct.unpack_from('<H', data, at + 28)[0]
        if major == 4 and inodes >= 3 and b'unicode.pf2' in data[at:]:
            found = True
            break
    at = data.find(b'hsqs', at + 4)
if not found:
    sys.exit("no squashfs memdisk carrying unicode.pf2")
PY
    then
        err "ISO EFI/BOOT/grubx64.efi does not carry the embedded unicode.pf2 font memdisk"
    fi

    # The ESP (appended GPT partition) carries shim, MokManager, our signed
    # GRUB, MOK.der at its root and grub.cfg.
    esp=$d/esp.img
    if command -v mcopy >/dev/null && command -v mdir >/dev/null; then
        if python3 - "$iso" "$esp" <<'PY'
import struct, sys
iso, out = sys.argv[1], sys.argv[2]
esp_type = bytes.fromhex('28732ac11ff8d211ba4b00a0c93ec93b')
with open(iso, 'rb') as f:
    head = f.read(1024)
    if len(head) < 1024 or head[512:520] != b'EFI PART':
        sys.exit('no GPT header at LBA 1')
    entry_lba = struct.unpack_from('<Q', head, 512 + 72)[0]
    count = struct.unpack_from('<I', head, 512 + 80)[0]
    size = struct.unpack_from('<I', head, 512 + 84)[0]
    if size < 128 or count == 0 or count > 1024:
        sys.exit('odd GPT entry table')
    f.seek(entry_lba * 512)
    table = f.read(count * size)
    start = length = None
    for i in range(count):
        e = table[i * size:(i + 1) * size]
        if e[:16] == esp_type:
            first, last = struct.unpack_from('<QQ', e, 32)
            start, length = first, last - first + 1
            break
    if start is None:
        sys.exit('no EFI System Partition')
    f.seek(start * 512)
    remaining = length * 512
    with open(out, 'wb') as g:
        while remaining > 0:
            chunk = f.read(min(remaining, 1 << 20))
            if not chunk:
                sys.exit('short read of ESP')
            g.write(chunk)
            remaining -= len(chunk)
PY
        then
            for f in /EFI/BOOT/BOOTX64.EFI /EFI/BOOT/mmx64.efi \
                     /EFI/BOOT/grubx64.efi /MOK.der /boot/grub/grub.cfg; do
                mdir -i "$esp" "::${f}" >/dev/null 2>&1 ||
                    err "the ESP is missing $f"
            done
            if mcopy -i "$esp" ::/MOK.der "$d/esp-MOK.der" >/dev/null 2>&1; then
                cmp -s "$d/MOK.der" "$d/esp-MOK.der" ||
                    err "the ESP's /MOK.der differs from the ISO's /MOK.der"
            else
                err "could not read /MOK.der from the ESP"
            fi
            if mcopy -i "$esp" ::/EFI/BOOT/grubx64.efi "$d/esp-grubx64.efi" >/dev/null 2>&1; then
                cmp -s "$d/grubx64.efi" "$d/esp-grubx64.efi" ||
                    err "the ESP's EFI/BOOT/grubx64.efi differs from the ISO's MOK-signed GRUB"
            else
                err "could not read EFI/BOOT/grubx64.efi from the ESP"
            fi
            if mcopy -i "$esp" ::/EFI/BOOT/BOOTX64.EFI "$d/esp-BOOTX64.EFI" >/dev/null 2>&1; then
                cmp -s "$d/BOOTX64.EFI" "$d/esp-BOOTX64.EFI" ||
                    err "the ESP's EFI/BOOT/BOOTX64.EFI differs from the ISO's shim"
            else
                err "could not read EFI/BOOT/BOOTX64.EFI from the ESP"
            fi
        else
            err "could not extract the ESP from the ISO's hybrid GPT"
        fi
    else
        note "mtools missing: the ESP contents were not read"
    fi
    [ "$bad" = 0 ] && ok "ISO: Microsoft-signed shim, ISO MOK.der, MOK-signed GRUB + kernel, embedded modules/SBAT/font memdisk, ESP contents"
}

check_build_source
test_mok_generation
test_mok_reuse
test_mok_partial
test_mok_mismatch
test_mok_bad_eku
test_mok_creates_dir
if [ -n "$ISO" ]; then
    check_iso "$ISO"
else
    note "no ISO questioned: the built shim, MOK-signed GRUB/kernel and ESP MOK.der were not inspected (give --iso FILE)"
fi

if [ "$bad" = 0 ]; then
    ok "Secure Boot chain of the live image"
fi
exit "$bad"
