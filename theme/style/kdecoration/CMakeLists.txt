add_definitions(-DTRANSLATION_DOMAIN="rift_decoration")

################# includes #################
include_directories(${CMAKE_SOURCE_DIR}/librift-common)
include_directories(${CMAKE_BINARY_DIR}/librift-common)

################# newt target #################
### plugin classes
set(riftdecoration_SRCS
    riftbutton.cpp
    riftdecoration.cpp
    riftsettingsprovider.cpp
    riftexceptionlist.cpp
    riftdecorationmetrics.cpp
)

### build library
kconfig_add_kcfg_files(riftdecoration_SRCS riftsettings.kcfgc)
add_library(riftdecoration MODULE
    ${riftdecoration_SRCS}
    ${riftdecoration_config_PART_FORMS_HEADERS})

set_target_properties(riftdecoration PROPERTIES
    OUTPUT_NAME org.rift.decoration
)

target_link_libraries(riftdecoration
    PRIVATE
        riftcommon6
        Qt6::DBus
        KF6::CoreAddons
        KF6::ConfigGui
        KF6::GuiAddons
        KF6::I18n
        KF6::IconThemes
        KDecoration3::KDecoration
        KF6::ColorScheme
)

install(TARGETS riftdecoration DESTINATION ${KDE_INSTALL_PLUGINDIR}/${KDECORATION_PLUGIN_DIR})

add_subdirectory(config)

if(BUILD_TESTING)
    add_subdirectory(autotests)
endif()

