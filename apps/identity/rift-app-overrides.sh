# Read by the session at login: the renamed .desktop files come before the
# stock ones. Sourced, so no exit and nothing printed.
rift_overrides=/usr/share/rift/app-overrides
case ":${XDG_DATA_DIRS:=/usr/local/share:/usr/share}:" in
    *":$rift_overrides:"*) ;;
    *) XDG_DATA_DIRS="$rift_overrides:$XDG_DATA_DIRS" ;;
esac
export XDG_DATA_DIRS
unset rift_overrides
