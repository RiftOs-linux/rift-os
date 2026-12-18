#!/bin/sh
# rift-taskbar-community-pin.sh: inserts rift-community.desktop right after
# org.rift.settings.desktop for existing users with a custom [Taskbar] Pinned,
# appends when Settings is absent, leaves accounts without a Pinned override
# alone so they inherit /etc/xdg/riftshellrc, and never duplicates it.
#   tst_community_pin_update.sh <path to rift-taskbar-community-pin.sh>
set -eu
script=$1
command -v kreadconfig6 >/dev/null && command -v kwriteconfig6 >/dev/null || exit 77
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
export XDG_CONFIG_HOME="$dir"
file="$dir/riftshellrc"
fail() { echo "FAIL: $1"; [ -f "$file" ] && cat "$file"; exit 1; }
read_pinned() { kreadconfig6 --file "$file" --group Taskbar --key Pinned --default __unset__; }

# 1. No user riftshellrc: do not create one (inherits /etc/xdg/riftshellrc)
sh "$script"
[ ! -e "$file" ] || fail "created riftshellrc when none existed"

# 2. User riftshellrc without [Taskbar] Pinned: leave untouched
printf '[Appearance]\nLook=windows10\n' > "$file"
sh "$script"
[ "$(read_pinned)" = "__unset__" ] || fail "added Pinned when user had no override"

# 3. Existing default pins: Rift Community goes right after Settings
printf '[Taskbar]\nPinned=org.kde.dolphin.desktop,firefox.desktop,org.rift.store.desktop,org.rift.settings.desktop\n' > "$file"
sh "$script"
want="org.kde.dolphin.desktop,firefox.desktop,org.rift.store.desktop,org.rift.settings.desktop,rift-community.desktop"
[ "$(read_pinned)" = "$want" ] || fail "expected $want, got $(read_pinned)"

# 4. Customized pins with extra apps after Settings: insert right after Settings
printf '[Taskbar]\nPinned=org.kde.dolphin.desktop,org.rift.settings.desktop,steam.desktop\n' > "$file"
sh "$script"
want="org.kde.dolphin.desktop,org.rift.settings.desktop,rift-community.desktop,steam.desktop"
[ "$(read_pinned)" = "$want" ] || fail "expected $want, got $(read_pinned)"

# 5. Idempotent: running again does not duplicate or move Rift Community
sh "$script"
[ "$(read_pinned)" = "$want" ] || fail "second run changed pins to $(read_pinned)"

# 6. User already pinned Rift Community elsewhere: keep their position
printf '[Taskbar]\nPinned=rift-community.desktop,org.kde.dolphin.desktop,org.rift.settings.desktop\n' > "$file"
sh "$script"
want="rift-community.desktop,org.kde.dolphin.desktop,org.rift.settings.desktop"
[ "$(read_pinned)" = "$want" ] || fail "moved existing rift-community pin to $(read_pinned)"

# 7. Settings not pinned: append Rift Community at the end
printf '[Taskbar]\nPinned=org.kde.dolphin.desktop,firefox.desktop\n' > "$file"
sh "$script"
want="org.kde.dolphin.desktop,firefox.desktop,rift-community.desktop"
[ "$(read_pinned)" = "$want" ] || fail "expected $want, got $(read_pinned)"

# 8. Explicitly empty Pinned=: add Rift Community once
printf '[Taskbar]\nPinned=\n' > "$file"
sh "$script"
[ "$(read_pinned)" = "rift-community.desktop" ] || fail "expected rift-community.desktop, got $(read_pinned)"

echo PASS
