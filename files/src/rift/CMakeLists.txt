# Rift code. Nothing in this file names a package: every FX package drops a
# folder here and the globs below pick it up, so nobody has to edit it.
#
#   src/rift/*.cpp, src/rift/<folder>/*.cpp    C++ widgets, models and jobs
#   src/rift/<folder>/*.ui                      Designer forms, if a page needs one
#   src/rift/qml/<folder>/*.qml    pages of the QML module org.rift.files
#
# The C++ is compiled into one object library and folded into the private
# library, so the application, the KParts plugin, the configuration modules
# and the tests all see it. Strings here use the rift-files catalog, not
# Dolphin's: keep it that way, the two are merged separately.

# Dolphin's headers are built with the implicit QString conversions on, so
# anything that includes them needs the same relaxation src/ uses.
remove_definitions(
    -DQT_NO_CAST_FROM_BYTEARRAY
    -DQT_NO_CAST_FROM_ASCII
    -DQT_NO_CAST_TO_ASCII
)

remove_definitions(-DTRANSLATION_DOMAIN=\"dolphin\")
add_definitions(-DTRANSLATION_DOMAIN=\"rift-files\")

# Qt Quick is looked up in the top CMakeLists.txt: the targets below are
# linked into the private library, which lives one directory up.
include(ECMQmlModule)

file(GLOB_RECURSE rift_sources CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/*.cpp"
    "${CMAKE_CURRENT_SOURCE_DIR}/*.ui"
)
list(FILTER rift_sources EXCLUDE REGEX "/qml/")
# The entry point of rift-files-portal, built below.
list(FILTER rift_sources EXCLUDE REGEX "/portal/main\\.cpp$")
# The network drive helper (runs as root, links nothing of Files) and the
# reconnect tool have their own entry points, built below.
list(FILTER rift_sources EXCLUDE REGEX "/netdrive/(helper|reconnect)/")

# The archive engine (rift-archive): every format is read and written by it.
find_package(PkgConfig REQUIRED)
pkg_check_modules(RiftArchive REQUIRED IMPORTED_TARGET GLOBAL rift-archive)

if(rift_sources)
    add_library(riftfiles OBJECT ${rift_sources})

    # An object library, not a static one: every symbol reaches the private
    # library, so a widget registered in a constructor is never dropped.
    set_target_properties(riftfiles PROPERTIES
        POSITION_INDEPENDENT_CODE ON
        AUTOMOC ON
        AUTOUIC ON
        AUTORCC ON
    )

    # the archive engine reports errors with exceptions
    kde_target_enable_exceptions(riftfiles PRIVATE)

    target_include_directories(riftfiles PUBLIC
        "${CMAKE_CURRENT_SOURCE_DIR}"
        "${CMAKE_SOURCE_DIR}/src"
        "${CMAKE_BINARY_DIR}/src"
    )

    target_link_libraries(riftfiles PUBLIC
        Qt6::Widgets
        Qt6::Gui
        Qt6::DBus
        Qt6::Qml
        Qt6::Quick
        Qt6::QuickWidgets
        KF6::I18n
        KF6::KIOCore
        KF6::KIOWidgets
        KF6::ConfigCore
        KF6::ConfigGui
        KF6::IconThemes
        KF6::WidgetsAddons
        KF6::WindowSystem
        KF6::ColorScheme
        KF6::Parts
        Qt6::Concurrent
        KF6::FileMetaData
        KF6::Wallet
        PkgConfig::RiftArchive
    )

    target_sources(dolphinprivate PRIVATE $<TARGET_OBJECTS:riftfiles>)
    target_link_libraries(dolphinprivate PUBLIC
        PkgConfig::RiftArchive
        KF6::Wallet
        Qt6::Qml
        Qt6::Quick
        Qt6::QuickWidgets
        KF6::ConfigGui
    )
    target_include_directories(dolphinprivate PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
endif()

file(GLOB_RECURSE rift_qml_sources CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/qml/*.qml"
)

if(rift_qml_sources)
    # One module for the whole application: org.rift.files. A page is reached
    # as org.rift.files.<Type>, whichever folder of qml/ it sits in.
    ecm_add_qml_module(riftfilesqml URI "org.rift.files" GENERATE_PLUGIN_SOURCE)
    foreach(qml_file ${rift_qml_sources})
        ecm_target_qml_sources(riftfilesqml SOURCES "${qml_file}")
    endforeach()
    ecm_finalize_qml_module(riftfilesqml DESTINATION ${KDE_INSTALL_QMLDIR})
endif()

# The Open, Save and "Open with" dialogs of every app (data/portal has the
# files that make the system start it).
add_executable(rift-files-portal portal/main.cpp)
target_include_directories(rift-files-portal PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}" "${CMAKE_CURRENT_SOURCE_DIR}/portal")
target_compile_definitions(rift-files-portal PRIVATE RIFT_FILES_VERSION="${RELEASE_SERVICE_VERSION}")
target_link_libraries(rift-files-portal PRIVATE dolphinprivate KF6::CoreAddons KF6::I18n KF6::KIOGui KF6::Service)
set_target_properties(rift-files-portal PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
install(TARGETS rift-files-portal DESTINATION ${CMAKE_INSTALL_PREFIX}/libexec)

# riftarchive:/ opens an archive like a folder (browse, drag out, add, delete).
kcoreaddons_add_plugin(kio_riftarchive SOURCES kioworker/kio_riftarchive.cc INSTALL_NAMESPACE "kf6/kio")
target_include_directories(kio_riftarchive PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(kio_riftarchive dolphinprivate KF6::KIOCore KF6::I18n)

# Map network drive: the root helper pkexec starts, and what reconnects the
# drives at sign-in.
add_executable(rift-files-netdrive-helper netdrive/helper/main.cpp netdrive/helperrules.cpp)
target_include_directories(rift-files-netdrive-helper PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/netdrive")
target_compile_definitions(rift-files-netdrive-helper PRIVATE RIFT_NETDRIVE_HELPER)
set_target_properties(rift-files-netdrive-helper PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
install(TARGETS rift-files-netdrive-helper DESTINATION ${CMAKE_INSTALL_PREFIX}/libexec)

add_executable(rift-files-netdrives netdrive/reconnect/main.cpp)
target_include_directories(rift-files-netdrives PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(rift-files-netdrives PRIVATE dolphinprivate KF6::I18n KF6::Notifications Qt6::Widgets)
set_target_properties(rift-files-netdrives PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
install(TARGETS rift-files-netdrives DESTINATION ${CMAKE_INSTALL_PREFIX}/libexec)
