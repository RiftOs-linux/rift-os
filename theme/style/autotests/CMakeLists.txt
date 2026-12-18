# SPDX-FileCopyrightText: 2026 riftos
# SPDX-License-Identifier: GPL-2.0-or-later

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Test)

add_executable(tst_riftplugins tst_riftplugins.cpp)
target_link_libraries(tst_riftplugins Qt6::Test Qt6::Widgets KF6::CoreAddons)
# the test loads the plugins straight from the build tree
add_dependencies(tst_riftplugins rift6 riftdecoration kcm_riftdecoration riftstyleconfig)
target_compile_definitions(tst_riftplugins PRIVATE
    STYLE_PLUGIN="$<TARGET_FILE:rift6>"
    DECORATION_PLUGIN="$<TARGET_FILE:riftdecoration>"
    DECORATION_KCM="$<TARGET_FILE:kcm_riftdecoration>"
    STYLE_KCM="$<TARGET_FILE:riftstyleconfig>")
# Qt looks for widget styles in <plugin path>/styles/, so the test gets a
# plugin path of its own holding the style that was just built.
set(RIFT_TEST_PLUGIN_PATH ${CMAKE_CURRENT_BINARY_DIR}/plugins)
add_custom_command(TARGET tst_riftplugins POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E make_directory ${RIFT_TEST_PLUGIN_PATH}/styles
    COMMAND ${CMAKE_COMMAND} -E copy_if_different $<TARGET_FILE:rift6> ${RIFT_TEST_PLUGIN_PATH}/styles/)

add_test(NAME riftplugins COMMAND tst_riftplugins)
set_tests_properties(riftplugins PROPERTIES ENVIRONMENT
    "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${RIFT_TEST_PLUGIN_PATH}")
