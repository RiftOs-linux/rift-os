# What makes the system use rift-files-portal: the portal backend, its D-Bus
# and systemd entries, the portal preference, the session setting that sends
# Qt and GTK apps to the portal, and the app started for a file no app opens.
set(RIFT_PORTAL_BINARY "${CMAKE_INSTALL_PREFIX}/libexec/rift-files-portal")

install(FILES rift-files.portal DESTINATION ${KDE_INSTALL_DATADIR}/xdg-desktop-portal/portals)

configure_file(org.freedesktop.impl.portal.desktop.riftfiles.service.in org.freedesktop.impl.portal.desktop.riftfiles.service @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.freedesktop.impl.portal.desktop.riftfiles.service DESTINATION ${KDE_INSTALL_DBUSSERVICEDIR})

configure_file(rift-files-portal.service.in rift-files-portal.service @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/rift-files-portal.service DESTINATION lib/systemd/user)

configure_file(org.rift.files.openwith.desktop.in org.rift.files.openwith.desktop @ONLY)
configure_file(org.rift.files.dialogs.desktop.in org.rift.files.dialogs.desktop @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.rift.files.openwith.desktop
              ${CMAKE_CURRENT_BINARY_DIR}/org.rift.files.dialogs.desktop
        DESTINATION ${KDE_INSTALL_APPDIR})

install(FILES 60-rift-file-dialogs.conf DESTINATION lib/environment.d)
install(FILES portals.conf DESTINATION ${KDE_INSTALL_CONFDIR}/xdg-desktop-portal)
