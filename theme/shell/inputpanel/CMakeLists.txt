# rift-inputpanel: emoji, kaomoji, symbols and clipboard history (Win+. and Win+V).

# the protocol code generated for fake input is C
enable_language(C)

find_package(LayerShellQt REQUIRED)
find_package(PlasmaWaylandProtocols REQUIRED)
find_package(Qt6 REQUIRED COMPONENTS WaylandClient)

# Everything that needs no window: shared with the tests.
add_library(rift-inputpanel-core STATIC
    src/emojidict.cpp
    src/chargroups.cpp
    src/clipboardstore.cpp
    src/placement.cpp)
target_include_directories(rift-inputpanel-core PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_link_libraries(rift-inputpanel-core PUBLIC Qt6::Core KF6::ConfigCore)

add_executable(rift-inputpanel
    src/main.cpp
    src/panel.cpp
    src/emojimodel.cpp
    src/klipperbackend.cpp
    src/fakeinput.cpp)
qt6_generate_wayland_protocol_client_sources(rift-inputpanel
    FILES ${PLASMA_WAYLAND_PROTOCOLS_DIR}/fake-input.xml)
target_link_libraries(rift-inputpanel PRIVATE
    rift-inputpanel-core
    Qt6::Gui Qt6::Quick Qt6::DBus Qt6::WaylandClient
    KF6::I18n KF6::I18nQml
    LayerShellQt::Interface)

qt_add_resources(rift-inputpanel inputpanel_data
    PREFIX /rift-inputpanel
    BASE data
    FILES data/kaomoji.txt data/symbols.txt)

# Every file sits at the root of the module, so they see each other.
set(_rift_inputpanel_qml Main.qml PanelButton.qml SearchField.qml EmojiPage.qml CharPage.qml ClipboardPage.qml)
set(_rift_inputpanel_qml_files "")
foreach(_file IN LISTS _rift_inputpanel_qml)
    set_source_files_properties(qml/${_file} PROPERTIES QT_RESOURCE_ALIAS ${_file})
    list(APPEND _rift_inputpanel_qml_files qml/${_file})
endforeach()
# The theme's design tokens, compiled in until org.rift.ui is installed.
set_source_files_properties(${RIFT_THEME_QML_DIR}/org/rift/ui/Tokens.qml PROPERTIES
    QT_RESOURCE_ALIAS Tokens.qml
    QT_QML_SINGLETON_TYPE TRUE)

qt_add_qml_module(rift-inputpanel
    URI org.rift.shell.inputpanel
    NO_PLUGIN
    QML_FILES ${_rift_inputpanel_qml_files} ${RIFT_THEME_QML_DIR}/org/rift/ui/Tokens.qml)

install(TARGETS rift-inputpanel ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
configure_file(org.rift.inputpanel.desktop.in ${CMAKE_CURRENT_BINARY_DIR}/org.rift.inputpanel.desktop @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.rift.inputpanel.desktop DESTINATION ${KDE_INSTALL_APPDIR})

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
