cmake_minimum_required(VERSION 3.20)
project(rift-archive VERSION 0.5 LANGUAGES CXX)

set(RIFT_ARCHIVE_VERSION_STRING "0.5~beta1")

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

include(GNUInstallDirs)

option(BUILD_TESTING "Build the tests" ON)
option(RIFT_ARCHIVE_SANITIZE "Build with AddressSanitizer and UBSan" OFF)
option(RIFT_ARCHIVE_FUZZ "Build libFuzzer targets (clang only)" OFF)

if(RIFT_ARCHIVE_SANITIZE)
    add_compile_options(-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=undefined)
    add_link_options(-fsanitize=address,undefined)
endif()

find_package(PkgConfig REQUIRED)
find_package(ZLIB REQUIRED)
find_package(BZip2 REQUIRED)
find_package(OpenSSL REQUIRED COMPONENTS Crypto)
find_package(Threads REQUIRED)
pkg_check_modules(LZMA REQUIRED IMPORTED_TARGET liblzma)
pkg_check_modules(ZSTD REQUIRED IMPORTED_TARGET libzstd)
pkg_check_modules(LZ4 REQUIRED IMPORTED_TARGET liblz4)
pkg_check_modules(BROTLI REQUIRED IMPORTED_TARGET libbrotlienc libbrotlidec)

add_library(rift-archive SHARED
    src/core/archive.cpp
    src/core/blake2sp.cpp
    src/core/checksum.cpp
    src/core/codec.cpp
    src/core/context.cpp
    src/core/crypto.cpp
    src/core/error.cpp
    src/core/extract.cpp
    src/core/format.cpp
    src/core/io.cpp
    src/core/registry.cpp
    src/core/threadpool.cpp
    src/core/walk.cpp
)
# Each format lists its own files: nobody edits this file to add one.
foreach(fmt zip 7z rar tar other)
    add_subdirectory(src/formats/${fmt})
endforeach()

set_target_properties(rift-archive PROPERTIES
    VERSION ${PROJECT_VERSION}
    SOVERSION 0
    OUTPUT_NAME rift-archive)
target_compile_definitions(rift-archive PRIVATE RIFT_ARCHIVE_VERSION="${RIFT_ARCHIVE_VERSION_STRING}")
# Symbols stay visible: the tests reach detail:: (codecs, extractor). Only
# include/rift is installed, so detail is not part of the public API.
target_include_directories(rift-archive
    PUBLIC $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include> $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
    PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_compile_options(rift-archive PRIVATE -Wall -Wextra -Wno-unused-parameter)
target_link_libraries(rift-archive PRIVATE
    ZLIB::ZLIB BZip2::BZip2 OpenSSL::Crypto Threads::Threads
    PkgConfig::LZMA PkgConfig::ZSTD PkgConfig::LZ4 PkgConfig::BROTLI)

add_executable(rift-archive-cli tools/rift-archive.cpp)
set_target_properties(rift-archive-cli PROPERTIES OUTPUT_NAME rift-archive)
target_link_libraries(rift-archive-cli PRIVATE rift-archive)

install(TARGETS rift-archive LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(TARGETS rift-archive-cli RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
install(DIRECTORY include/rift DESTINATION ${CMAKE_INSTALL_INCLUDEDIR})
configure_file(rift-archive.pc.in rift-archive.pc @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/rift-archive.pc DESTINATION ${CMAKE_INSTALL_LIBDIR}/pkgconfig)

if(BUILD_TESTING)
    enable_testing()
    add_subdirectory(tests)
endif()

if(RIFT_ARCHIVE_FUZZ)
    add_subdirectory(fuzz)
endif()
