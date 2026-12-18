set(riftdecoration_config_SRCS
    ../riftexceptionlist.cpp
    riftconfigwidget.cpp
    riftdetectwidget.cpp
    riftexceptiondialog.cpp
    riftexceptionlistwidget.cpp
    riftexceptionmodel.cpp
    riftitemmodel.cpp
)
ki18n_wrap_ui(riftdecoration_config_SRCS
   ui/riftconfigurationui.ui
   ui/riftexceptiondialog.ui
   ui/riftexceptionlistwidget.ui
)

kcoreaddons_add_plugin(kcm_riftdecoration SOURCES kcm_riftdecoration.cpp ${riftdecoration_config_SRCS} INSTALL_NAMESPACE "${KDECORATION_KCM_PLUGIN_DIR}")
kconfig_add_kcfg_files(kcm_riftdecoration ../riftsettings.kcfgc)
target_include_directories(kcm_riftdecoration PRIVATE ${CMAKE_SOURCE_DIR}/kdecoration ${CMAKE_BINARY_DIR}/kdecoration/)
target_link_libraries(kcm_riftdecoration
    PUBLIC
        Qt6::Core
        Qt6::Gui
        Qt6::DBus
    PRIVATE
        KF6::ConfigCore
        KF6::CoreAddons
        KF6::GuiAddons
        KF6::I18n
        KF6::IconThemes
        KF6::KCMUtils
)
kcmutils_generate_desktop_file(kcm_riftdecoration)
