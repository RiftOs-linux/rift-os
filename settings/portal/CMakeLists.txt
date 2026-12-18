# Device Portal: a small HTTPS service in Python (standard library
# only), off until it is turned on in System > Advanced. Its tests run
# from tests/test_device_portal.sh.
set(portal_dir ${KDE_INSTALL_DATADIR}/rift-settings/device-portal)
install(DIRECTORY riftportal static DESTINATION ${portal_dir}
        PATTERN __pycache__ EXCLUDE)
install(PROGRAMS device-portal DESTINATION ${RIFT_LIBEXECDIR})
install(FILES units/rift-device-portal.socket units/rift-device-portal.service
              units/rift-device-portal-discovery.service
              units/rift-device-portal-expire.timer units/rift-device-portal-expire.service
        DESTINATION ${KDE_INSTALL_SYSTEMDUSERUNITDIR})
install(FILES ufw/rift-device-portal DESTINATION ${KDE_INSTALL_FULL_SYSCONFDIR}/ufw/applications.d)
