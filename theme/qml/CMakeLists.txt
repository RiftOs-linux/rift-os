# org.rift.ui: the Rift building blocks for QML (Tokens and the
# primitives), plus a small C++ plugin for what QML cannot do itself
# (blur behind a window). Installed with rift-style.
#
# The QML files are copied into build/qml/org/rift/ui and the plugin is
# built into build/qml/org/rift/ui/effects, so the tests (and anyone with
# QML_IMPORT_PATH=build/qml) use the module exactly as it is installed.
# The plugin is a module of its own (org.rift.ui.effects): the QML part of
# org.rift.ui also loads straight from the source tree, where no plugin
# is built (the shell's load tests do that); only MicaWindow needs it.

cmake_minimum_required(VERSION 3.22)
project(rift-ui LANGUAGES CXX)

set(QT_MIN_VERSION 6.6)
set(KF_MIN_VERSION 6.0)

find_package(ECM ${KF_MIN_VERSION} REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)
include(FeatureSummary)

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Core Gui Qml Quick)
find_package(KF6 ${KF_MIN_VERSION} REQUIRED COMPONENTS Config WindowSystem)

set(RIFT_UI_SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/org/rift/ui")
set(RIFT_UI_BUILD_DIR "${CMAKE_BINARY_DIR}/qml/org/rift/ui")
set(RIFT_UI_EFFECTS_BUILD_DIR "${RIFT_UI_BUILD_DIR}/effects")

# The module's files: qmldir and every QML file, nothing else (no C++
# sources, no tests). Sorted so the order never depends on the disk.
file(GLOB _rift_ui_qml CONFIGURE_DEPENDS LIST_DIRECTORIES false
    RELATIVE "${RIFT_UI_SOURCE_DIR}" "${RIFT_UI_SOURCE_DIR}/*.qml")
list(SORT _rift_ui_qml)
set(RIFT_UI_FILES qmldir ${_rift_ui_qml})
foreach(_f IN LISTS RIFT_UI_FILES)
    configure_file("${RIFT_UI_SOURCE_DIR}/${_f}" "${RIFT_UI_BUILD_DIR}/${_f}" COPYONLY)
endforeach()

add_library(riftuiplugin MODULE
    org/rift/ui/plugin/riftuiplugin.cpp
    org/rift/ui/plugin/windoweffects.cpp
    org/rift/ui/plugin/windoweffects.h)
set_target_properties(riftuiplugin PROPERTIES
    LIBRARY_OUTPUT_DIRECTORY "${RIFT_UI_EFFECTS_BUILD_DIR}"
    PREFIX "lib")
file(WRITE "${RIFT_UI_EFFECTS_BUILD_DIR}/qmldir"
    "module org.rift.ui.effects\nplugin riftuiplugin\n")
target_link_libraries(riftuiplugin PRIVATE
    Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick
    KF6::ConfigCore KF6::WindowSystem)

set(RIFT_UI_INSTALL_DIR "${KDE_INSTALL_QMLDIR}/org/rift/ui")
install(TARGETS riftuiplugin DESTINATION "${RIFT_UI_INSTALL_DIR}/effects")
install(FILES "${RIFT_UI_EFFECTS_BUILD_DIR}/qmldir" DESTINATION "${RIFT_UI_INSTALL_DIR}/effects")
foreach(_f IN LISTS RIFT_UI_FILES)
    install(FILES "${RIFT_UI_SOURCE_DIR}/${_f}" DESTINATION "${RIFT_UI_INSTALL_DIR}")
endforeach()

if(BUILD_TESTING)
    find_program(QMLTESTRUNNER qmltestrunner
        HINTS "${QT6_INSTALL_PREFIX}/${QT6_INSTALL_BINS}" /usr/lib/qt6/bin REQUIRED)
    set(_rift_ui_test_env
        QT_QPA_PLATFORM=offscreen
        QT_QUICK_BACKEND=software
        # no Plasma colours: Tokens paints Rift Night, as on a login screen
        QT_QPA_PLATFORMTHEME=
        LANG=en_US.UTF-8
        XDG_CONFIG_HOME=${CMAKE_BINARY_DIR}/test-config)
    set(_rift_ui_tests "${CMAKE_CURRENT_SOURCE_DIR}/../tests/qml")

    # the module as installed, with its plugin
    add_test(NAME rift-ui
        COMMAND ${QMLTESTRUNNER} -input "${_rift_ui_tests}" -import "${CMAKE_BINARY_DIR}/qml")
    set_tests_properties(rift-ui PROPERTIES
        ENVIRONMENT "${_rift_ui_test_env}"
        # the plugin must load here: a skip for it is a failure
        FAIL_REGULAR_EXPRESSION "plugin not loaded")

    # straight from the source tree, without the plugin: what the shell's
    # load tests do. Everything but MicaWindow must still work.
    add_test(NAME rift-ui-source
        COMMAND ${QMLTESTRUNNER} -input "${_rift_ui_tests}" -import "${CMAKE_CURRENT_SOURCE_DIR}")
    set_tests_properties(rift-ui-source PROPERTIES ENVIRONMENT "${_rift_ui_test_env}")
endif()

feature_summary(WHAT ALL INCLUDE_QUIET_PACKAGES FATAL_ON_MISSING_REQUIRED_PACKAGES)
