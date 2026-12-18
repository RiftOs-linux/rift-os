# The logic is linked against Qt::Core and dconf alone, and the helper
# that runs as root uses nothing else.
add_library(rift-regedit-logic STATIC
    settingsfile.cpp settingsfile.h
    edits.cpp edits.h
    locations.cpp locations.h
    dconfstore.cpp dconfstore.h
    regfile.cpp regfile.h
    helperargs.cpp helperargs.h)
target_include_directories(rift-regedit-logic PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(rift-regedit-logic PUBLIC Qt6::Core PkgConfig::DCONF)

add_executable(rift-regedit-helper helper.cpp)
target_link_libraries(rift-regedit-helper PRIVATE rift-regedit-logic)
# pkexec and the policy name /usr/libexec/rift-regedit-helper
install(TARGETS rift-regedit-helper DESTINATION libexec)
install(FILES org.rift.regedit.policy DESTINATION ${KDE_INSTALL_DATADIR}/polkit-1/actions)

# the window's model, apart so tests reach it without loading any QML
add_library(rift-regedit-model STATIC registry.cpp registry.h)
target_include_directories(rift-regedit-model PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_compile_definitions(rift-regedit-model PRIVATE
    TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}"
    RIFT_REGEDIT_HELPER="${CMAKE_INSTALL_PREFIX}/libexec/rift-regedit-helper")
target_link_libraries(rift-regedit-model PUBLIC rift-regedit-logic Qt6::Core Qt6::Qml KF6::I18n)

add_executable(rift-regedit)
qt_add_qml_module(rift-regedit
    URI org.rift.regedit
    VERSION 1.0
    SOURCES
        main.cpp
        registry.h
    QML_FILES
        Main.qml
        Glyph.qml
        MenuButton.qml
        ContextMenu.qml
        Sheet.qml
        TextBox.qml
        CheckRow.qml
        TreeRow.qml
        ValueRow.qml)
target_compile_definitions(rift-regedit PRIVATE TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}")
target_link_libraries(rift-regedit PRIVATE
    Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2
    KF6::I18n KF6::DBusAddons Rift::Version rift-regedit-model)

install(TARGETS rift-regedit ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
install(FILES org.rift.regedit.desktop DESTINATION ${KDE_INSTALL_APPDIR})
install(FILES org.rift.regedit.mime.xml DESTINATION ${KDE_INSTALL_MIMEDIR})
install(FILES org.rift.regedit.svg DESTINATION ${KDE_INSTALL_ICONDIR}/hicolor/scalable/apps)
