#!/bin/sh
# Once per account after the update: pin Rift Community right after Rift
# Settings on the taskbar when the user has a custom [Taskbar] Pinned list
# in ~/.config/riftshellrc. Accounts without a user override inherit the
# updated /etc/xdg/riftshellrc default automatically. If Rift Community is
# already pinned, nothing is changed.
set -eu
set -f

config_dir="${XDG_CONFIG_HOME:-$HOME/.config}"
file="$config_dir/riftshellrc"
[ -f "$file" ] || exit 0

current=$(kreadconfig6 --file "$file" --group Taskbar --key Pinned --default __unset__)
[ "$current" = "__unset__" ] && exit 0

community="rift-community.desktop"
settings="org.rift.settings.desktop"

out=""
found_community=0
inserted=0
old_ifs=$IFS
IFS=,
for raw in $current; do
    item=$(printf '%s' "$raw" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
    [ -n "$item" ] || continue
    if [ "$item" = "$community" ]; then
        found_community=1
    fi
    out="${out:+$out,}$item"
    if [ "$item" = "$settings" ] && [ "$inserted" -eq 0 ]; then
        out="$out,$community"
        inserted=1
    fi
done
IFS=$old_ifs

[ "$found_community" -eq 1 ] && exit 0

if [ "$inserted" -eq 0 ]; then
    out="${out:+$out,}$community"
fi

kwriteconfig6 --file riftshellrc --group Taskbar --key Pinned --notify "$out"
