# How xdg-desktop-portal finds this backend, and how it is started.

set(RIFT_PORTAL_INTERFACES
    org.freedesktop.impl.portal.ScreenCast
    org.freedesktop.impl.portal.RemoteDesktop
    org.freedesktop.impl.portal.Clipboard)
if(RIFT_PORTAL_ACCESS)
    list(APPEND RIFT_PORTAL_INTERFACES org.freedesktop.impl.portal.Access)
endif()
list(JOIN RIFT_PORTAL_INTERFACES ";" RIFT_PORTAL_INTERFACE_LIST)

configure_file(rift.portal.in rift.portal @ONLY)
configure_file(org.freedesktop.impl.portal.desktop.rift.service.in
               org.freedesktop.impl.portal.desktop.rift.service @ONLY)
configure_file(org.freedesktop.impl.portal.desktop.rift.desktop.in
               org.freedesktop.impl.portal.desktop.rift.desktop @ONLY)
configure_file(xdg-desktop-portal-rift.service.in xdg-desktop-portal-rift.service @ONLY)

install(FILES ${CMAKE_CURRENT_BINARY_DIR}/rift.portal
        DESTINATION ${KDE_INSTALL_DATADIR}/xdg-desktop-portal/portals)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.freedesktop.impl.portal.desktop.rift.service
        DESTINATION ${KDE_INSTALL_DBUSSERVICEDIR})
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.freedesktop.impl.portal.desktop.rift.desktop
        DESTINATION ${KDE_INSTALL_APPDIR})
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/xdg-desktop-portal-rift.service
        DESTINATION ${KDE_INSTALL_SYSTEMDUSERUNITDIR})
install(FILES xdg-desktop-portal-rift.notifyrc DESTINATION ${KDE_INSTALL_KNOTIFYRCDIR})
