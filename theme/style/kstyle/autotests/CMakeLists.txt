# SPDX-FileCopyrightText: 2026 riftos
# SPDX-License-Identifier: GPL-2.0-or-later

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Test)

# the colour roles are plain functions of a palette: built straight from
# the source, no plugin needed
add_executable(tst_rifttokens tst_rifttokens.cpp ../rifttokens.cpp)
target_include_directories(tst_rifttokens PRIVATE ..)
target_link_libraries(tst_rifttokens Qt6::Test Qt6::Gui)
add_test(NAME rifttokens COMMAND tst_rifttokens)

# sizes and pictures of the built style
add_executable(tst_riftstyle tst_riftstyle.cpp)
target_link_libraries(tst_riftstyle Qt6::Test Qt6::Widgets)
add_dependencies(tst_riftstyle rift6)
set(RIFT_STYLE_TEST_PLUGIN_PATH ${CMAKE_CURRENT_BINARY_DIR}/plugins)
add_custom_command(TARGET tst_riftstyle POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E make_directory ${RIFT_STYLE_TEST_PLUGIN_PATH}/styles
    COMMAND ${CMAKE_COMMAND} -E copy_if_different $<TARGET_FILE:rift6> ${RIFT_STYLE_TEST_PLUGIN_PATH}/styles/)
add_test(NAME riftstyle COMMAND tst_riftstyle)
# an empty configuration folder: the user's riftrc never changes the result
set_tests_properties(riftstyle PROPERTIES ENVIRONMENT
    "QT_QPA_PLATFORM=offscreen;QT_PLUGIN_PATH=${RIFT_STYLE_TEST_PLUGIN_PATH};XDG_CONFIG_HOME=${CMAKE_CURRENT_BINARY_DIR}/config;XDG_CONFIG_DIRS=${CMAKE_CURRENT_BINARY_DIR}/config")
