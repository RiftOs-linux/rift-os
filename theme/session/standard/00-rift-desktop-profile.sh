# Rift's Plasma after KDE Plasma (standard): this account's Rift taskbar,
# colours and shortcuts come back before Plasma reads a file. Sourced by
# every Plasma session from /etc/xdg; the standard one never sees it (its
# /etc/xdg leaves Rift's look out) and has switched the files itself.
if [ "${RIFT_PROFILE:-}" != standard ]; then
    "${RIFT_DESKTOP_PROFILE:-/usr/libexec/rift-desktop-profile}" use rift > /dev/null 2>&1
    # a value left in the user manager by a standard session goes too
    export RIFT_PROFILE=rift
fi
