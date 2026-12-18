cmake_minimum_required(VERSION 3.16)
project(rift-community-window LANGUAGES CXX)

find_package(Qt6 6.8 REQUIRED COMPONENTS DBus Qml Widgets WebEngineQuick)
set(CMAKE_AUTOMOC ON)
add_executable(rift-community-window main.cpp)
target_compile_features(rift-community-window PRIVATE cxx_std_17)
target_link_libraries(rift-community-window PRIVATE
    Qt6::DBus Qt6::Qml Qt6::Widgets Qt6::WebEngineQuick)
install(TARGETS rift-community-window RUNTIME DESTINATION bin)
