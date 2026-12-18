# rift-snap-relay and its D-Bus activation file: org.rift.Snap for the
# window decoration, relayed to Rift Snap's shortcut.
#
# Always built; installed only with RIFT_SHELL_SNAP_RELAY=ON, which the
# package turns on together with its install lines for
# usr/lib/*/libexec/rift-snap-relay and usr/share/dbus-1/services/org.rift.Snap.service.
# Without it, Win+Z works, resting on Maximize does nothing and Win+arrows
# stay with KWin's quick tiling.

option(RIFT_SHELL_SNAP_RELAY "Install the org.rift.Snap relay of Rift Snap" OFF)

add_executable(rift-snap-relay main.cpp)
target_link_libraries(rift-snap-relay PRIVATE Qt6::Core Qt6::DBus)

if(RIFT_SHELL_SNAP_RELAY)
    install(TARGETS rift-snap-relay DESTINATION ${KDE_INSTALL_LIBEXECDIR})
    set(RIFT_SNAP_RELAY "${KDE_INSTALL_FULL_LIBEXECDIR}/rift-snap-relay")
    configure_file(org.rift.Snap.service.in ${CMAKE_CURRENT_BINARY_DIR}/org.rift.Snap.service @ONLY)
    install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.rift.Snap.service DESTINATION ${KDE_INSTALL_DBUSSERVICEDIR})
endif()
