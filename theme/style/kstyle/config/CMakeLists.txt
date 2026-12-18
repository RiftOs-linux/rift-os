### configuration plugin
add_definitions(-DTRANSLATION_DOMAIN=\"rift_style_config\")
set(kstyle_rift_config_PART_SRCS riftstyleconfig.cpp)

set(kstyle_rift_config_PART_SRCS ${kstyle_rift_config_PART_SRCS} riftstyleconfigmodule.cpp)

kconfig_add_kcfg_files(kstyle_rift_config_PART_SRCS ../riftstyleconfigdata.kcfgc)
set(kstyle_rift_config_PART_FORMS ui/riftstyleconfig.ui)
ki18n_wrap_ui(kstyle_rift_config_PART_FORMS_HEADERS ${kstyle_rift_config_PART_FORMS})

kcoreaddons_add_plugin(riftstyleconfig SOURCES
    ${kstyle_rift_config_PART_SRCS}
    ${kstyle_rift_config_PART_FORMS_HEADERS}
    INSTALL_NAMESPACE "kstyle_config"
)

target_link_libraries(riftstyleconfig
    PUBLIC
        Qt6::Core
        Qt6::Gui
        Qt6::Widgets
)

if(HAVE_QTDBUS)
    target_link_libraries(riftstyleconfig
        PUBLIC
            Qt6::DBus
    )
endif()

target_link_libraries(riftstyleconfig
    PUBLIC
        KF6::CoreAddons
        KF6::ConfigCore
        KF6::ConfigWidgets
        KF6::I18n
)
if(QT_MAJOR_VERSION STREQUAL "6")
    target_link_libraries(riftstyleconfig
        PUBLIC
    KF6::KCMUtils
)
endif()
kcmutils_generate_desktop_file(riftstyleconfig)

set(rift_settings_SOURCES main.cpp)
add_executable(rift-style-settings ${rift_settings_SOURCES} )
target_link_libraries(rift-style-settings Qt6::Core Qt6::Gui Qt6::Widgets )
target_link_libraries(rift-style-settings KF6::I18n KF6::KCMUtils KF6::CoreAddons)

set_target_properties(rift-style-settings PROPERTIES OUTPUT_NAME rift-style-settings)

install(TARGETS rift-style-settings ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})

# icon
ecm_install_icons(ICONS sc-apps-rift-style-settings.svgz
    DESTINATION ${KDE_INSTALL_ICONDIR}
    THEME hicolor )
