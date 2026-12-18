# org.rift.shell: what every part of the shell builds on. The options
# (ShellSettings over riftshellrc), the shell's tokens and easing curves,
# global shortcuts, starting apps and Settings pages, Rift Update's state,
# "Recently added", the unread counts applications publish about
# themselves (com.canonical.Unity.LauncherEntry, the taskbar badges), and
# the QML pieces drawn the Rift way (acrylic surfaces, panel buttons,
# menus, tooltips, sliders, toggle tiles).
# Colours and type come from org.rift.ui (theme/qml, in rift-style).

find_package(PlasmaActivities ${PLASMA_MIN_VERSION} REQUIRED)
find_package(KF6 ${KF6_MIN_VERSION} REQUIRED COMPONENTS JobWidgets)

# The C++ part. The plugin and the tests each build it: Qt cannot make
# a shared plugin out of a static library, and the tests need the classes
# without loading a plugin.
set(_rift_shell_lib_sources
    src/shellsettings.cpp
    src/updatestate.cpp
    src/recentlyadded.cpp
    src/launcher.cpp
    src/globalshortcut.cpp
    src/motion.cpp
    src/blurbehind.cpp
    src/appjumplist.cpp
    src/activeoutput.cpp
    src/launcherentry.cpp
    src/volumechime.cpp)
set(_rift_shell_lib_libs
    Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::DBus
    KF6::ConfigCore KF6::GlobalAccel KF6::KIOGui KF6::JobWidgets KF6::Service KF6::WindowSystem
    Plasma::Activities Plasma::ActivitiesStats)

# Every file sits at the root of the module.
set(_rift_shell_lib_qml
    ShellTokens.qml
    AcrylicSurface.qml
    PanelButton.qml
    EdgeReach.qml
    RiftMenu.qml
    RiftMenuItem.qml
    RiftMenuSeparator.qml
    RiftSlider.qml
    RiftToggleTile.qml
    RiftTooltip.qml
    TooltipWarmth.qml
    PanelMenu.qml
    BarEdge.js)
set(_rift_shell_lib_qml_files "")
foreach(_file IN LISTS _rift_shell_lib_qml)
    set_source_files_properties(qml/${_file} PROPERTIES QT_RESOURCE_ALIAS ${_file})
    list(APPEND _rift_shell_lib_qml_files qml/${_file})
endforeach()
set_source_files_properties(qml/ShellTokens.qml qml/TooltipWarmth.qml PROPERTIES QT_QML_SINGLETON_TYPE TRUE)

qt_add_library(riftshellplugin MODULE)
# QML looks for lib<name>.so; KDE's settings drop the prefix of modules
set_target_properties(riftshellplugin PROPERTIES PREFIX "lib")
target_include_directories(riftshellplugin PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_link_libraries(riftshellplugin PRIVATE ${_rift_shell_lib_libs})

qt_add_qml_module(riftshellplugin
    URI org.rift.shell
    VERSION 1.0
    PLUGIN_TARGET riftshellplugin
    CLASS_NAME RiftShellPlugin
    DEPENDENCIES QtQuick
    OPTIONAL_IMPORTS org.rift.ui org.kde.kirigami
    SOURCES ${_rift_shell_lib_sources}
    QML_FILES ${_rift_shell_lib_qml_files})

install(TARGETS riftshellplugin DESTINATION ${KDE_INSTALL_QMLDIR}/org/rift/shell)
install(FILES
    ${CMAKE_BINARY_DIR}/qml/org/rift/shell/qmldir
    ${CMAKE_BINARY_DIR}/qml/org/rift/shell/riftshellplugin.qmltypes
    DESTINATION ${KDE_INSTALL_QMLDIR}/org/rift/shell)

install(FILES riftshellrc DESTINATION ${KDE_INSTALL_CONFDIR})
# once per user: pin Rift Community next to Settings after the update
install(FILES data/rift-taskbar-community-pin.upd DESTINATION ${KDE_INSTALL_KCONFUPDATEDIR})
install(PROGRAMS data/rift-taskbar-community-pin.sh DESTINATION ${KDE_INSTALL_KCONFUPDATEDIR})

if(BUILD_TESTING)
    add_library(riftshell_logic STATIC ${_rift_shell_lib_sources})
    set_target_properties(riftshell_logic PROPERTIES AUTOMOC ON)
    target_include_directories(riftshell_logic PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
    target_link_libraries(riftshell_logic PUBLIC ${_rift_shell_lib_libs})
    add_subdirectory(tests)
endif()
