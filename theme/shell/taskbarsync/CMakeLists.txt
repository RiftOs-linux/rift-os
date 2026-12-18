# Rift taskbars on every screen: rift-taskbar-sync applies
# ~/.config/rift-taskbarrc to the panels (sync.js, a Plasma desktop
# script) and copies the main Start button's pinned apps to the others
# (rift-taskbar-pins); a KWin script starts it as a user service when
# screens change, and an env script gives every account the taskbar's
# Rift right-click menu. rift-taskbar-switch (switch.js) moves a stock
# taskbar over to Rift's own applets. No compiled code; the tests run
# sync.js and switch.js against a stand-in of Plasma's scripting API, and
# the pins helper's logic.

install(PROGRAMS rift-taskbar-sync rift-taskbar-pins rift-taskbar-switch DESTINATION ${CMAKE_INSTALL_PREFIX}/libexec)
install(FILES sync.js switch.js DESTINATION ${KDE_INSTALL_DATADIR}/rift/taskbar)
install(FILES rift-taskbar-sync.service DESTINATION ${KDE_INSTALL_SYSTEMDUSERUNITDIR})
install(DIRECTORY kwin/
    DESTINATION ${KDE_INSTALL_DATADIR}/kwin-wayland/scripts/org.rift.taskbarsync)

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
