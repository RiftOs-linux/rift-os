# SPDX-FileCopyrightText: 2026 riftos
# SPDX-License-Identifier: GPL-2.0-or-later

find_package(Qt6 ${QT_MIN_VERSION} REQUIRED COMPONENTS Test)

add_executable(tst_riftdecorationmetrics tst_riftdecorationmetrics.cpp ../riftdecorationmetrics.cpp)
target_include_directories(tst_riftdecorationmetrics PRIVATE ..)
target_link_libraries(tst_riftdecorationmetrics Qt6::Test Qt6::Gui)
add_test(NAME riftdecorationmetrics COMMAND tst_riftdecorationmetrics)

# the built plugin, painted through a stand-in for KWin
add_executable(tst_riftdecorationrender tst_riftdecorationrender.cpp)
target_link_libraries(tst_riftdecorationrender Qt6::Test Qt6::Widgets KF6::CoreAddons KDecoration3::KDecoration KDecoration3::KDecoration3Private)
add_dependencies(tst_riftdecorationrender riftdecoration)
target_compile_definitions(tst_riftdecorationrender PRIVATE DECORATION_PLUGIN="$<TARGET_FILE:riftdecoration>")
add_test(NAME riftdecorationrender COMMAND tst_riftdecorationrender)
set_tests_properties(riftdecorationrender PROPERTIES ENVIRONMENT
    "QT_QPA_PLATFORM=offscreen;XDG_CONFIG_HOME=${CMAKE_CURRENT_BINARY_DIR}/config;XDG_CONFIG_DIRS=${CMAKE_CURRENT_BINARY_DIR}/config")
