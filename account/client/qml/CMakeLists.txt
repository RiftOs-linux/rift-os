cmake_minimum_required(VERSION 3.24)
project(rift-account-qml LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 6.6 REQUIRED COMPONENTS Core Qml DBus Test)

qt_standard_project_setup(REQUIRES 6.6)

# org.rift.account: the RiftAccount singleton that Settings and the Store
# use to talk to rift-accountd. Loading it starts nothing; the service
# starts on the first call.
qt_add_qml_module(riftaccount
    URI org.rift.account
    VERSION 1.0
    PLUGIN_TARGET riftaccountplugin
    OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/qml/org/rift/account
    SOURCES riftaccount.cpp riftaccount.h
)
target_link_libraries(riftaccount PUBLIC Qt6::Core Qt6::Qml PRIVATE Qt6::DBus)

include(GNUInstallDirs)
install(TARGETS riftaccount riftaccountplugin
    LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
    ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(DIRECTORY ${CMAKE_BINARY_DIR}/qml/org/rift/account
    DESTINATION ${CMAKE_INSTALL_LIBDIR}/qt6/qml/org/rift)

enable_testing()
qt_add_executable(test_riftaccount tests/test_riftaccount.cpp)
target_link_libraries(test_riftaccount PRIVATE riftaccount Qt6::Test Qt6::DBus)
target_include_directories(test_riftaccount PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
add_test(NAME test_riftaccount COMMAND dbus-run-session -- $<TARGET_FILE:test_riftaccount>)
