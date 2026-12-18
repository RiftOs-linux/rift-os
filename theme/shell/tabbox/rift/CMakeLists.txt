# The Rift window switcher (Alt+Tab): a KWin tabbox package, installed to
# share/kwin-wayland/tabbox/rift and picked by [TabBox] LayoutName=rift.

install(DIRECTORY package/
    DESTINATION ${KDE_INSTALL_DATADIR}/kwin-wayland/tabbox/rift)

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
