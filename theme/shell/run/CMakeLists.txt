# rift-run: the Run box (Win+R).

find_package(LayerShellQt REQUIRED)

# The parsing and the history, without any window: shared with the tests.
add_library(rift-run-core STATIC src/runparser.cpp src/runhistory.cpp)
target_include_directories(rift-run-core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_link_libraries(rift-run-core PUBLIC Qt6::Core KF6::ConfigCore KF6::CoreAddons KF6::KIOCore KF6::Service)

add_executable(rift-run src/main.cpp src/runapp.cpp src/runbox.cpp)
target_link_libraries(rift-run PRIVATE
    rift-run-core
    Qt6::Widgets Qt6::Quick Qt6::DBus
    KF6::I18n KF6::I18nQml KF6::KIOGui KF6::KIOWidgets
    LayerShellQt::Interface)

# Every file sits at the root of the module, so they see each other.
set_source_files_properties(qml/Main.qml PROPERTIES QT_RESOURCE_ALIAS Main.qml)
set_source_files_properties(qml/RunButton.qml PROPERTIES QT_RESOURCE_ALIAS RunButton.qml)
# The theme's design tokens, compiled in until org.rift.ui is installed.
set_source_files_properties(${RIFT_THEME_QML_DIR}/org/rift/ui/Tokens.qml PROPERTIES
    QT_RESOURCE_ALIAS Tokens.qml
    QT_QML_SINGLETON_TYPE TRUE)

qt_add_qml_module(rift-run
    URI org.rift.shell.run
    NO_PLUGIN
    QML_FILES
        qml/Main.qml
        qml/RunButton.qml
        ${RIFT_THEME_QML_DIR}/org/rift/ui/Tokens.qml)

install(TARGETS rift-run ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
configure_file(org.rift.run.desktop.in ${CMAKE_CURRENT_BINARY_DIR}/org.rift.run.desktop @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.rift.run.desktop DESTINATION ${KDE_INSTALL_APPDIR})
# once per user: an empty Win+R left by an upgrade inside a session goes
install(FILES data/rift-run-shortcut.upd DESTINATION ${KDE_INSTALL_KCONFUPDATEDIR})
install(PROGRAMS data/rift-run-shortcut.sh DESTINATION ${KDE_INSTALL_KCONFUPDATEDIR})

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
