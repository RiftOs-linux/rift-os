# Tests of the share picker, and a harness to look at it (not installed).

set(picker_test_defines
    RIFT_THEME_QML_DIR="${PROJECT_SOURCE_DIR}/../theme/qml"
    RIFT_UI_STUB_DIR="${CMAKE_CURRENT_SOURCE_DIR}/stub"
    RIFT_PICKER_TESTS_DIR="${CMAKE_CURRENT_SOURCE_DIR}"
    RIFT_PICKER_MO="${CMAKE_BINARY_DIR}/portal/po/po/fr/${RIFT_APP_DOMAIN}.mo")

add_library(rift-portal-picker-testlib STATIC
    fakesources.cpp fakesources.h
    pickerloader.cpp pickerloader.h)
target_compile_definitions(rift-portal-picker-testlib PUBLIC ${picker_test_defines})
target_link_libraries(rift-portal-picker-testlib PUBLIC
    Qt::Core Qt::Gui Qt::Qml Qt::Quick KF6::I18n rift-portal-pickerplugin)

rift_add_qtest(sharepicker SOURCES test_sharepicker.cpp LIBRARIES rift-portal-picker-testlib)
if(TARGET ${RIFT_APP_DOMAIN}-translations)
    add_dependencies(${RIFT_APP_PACKAGE}-test-sharepicker ${RIFT_APP_DOMAIN}-translations)
endif()
set_tests_properties(${RIFT_APP_PACKAGE}/sharepicker PROPERTIES
    ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_QUICK_BACKEND=software;LC_ALL=C.UTF-8")

add_executable(rift-portal-picker-harness picker-harness.cpp)
target_link_libraries(rift-portal-picker-harness PRIVATE rift-portal-picker-testlib)
