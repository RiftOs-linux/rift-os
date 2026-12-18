################# includes #################
include_directories(
  animations
  debug
)

include_directories(${CMAKE_SOURCE_DIR}/librift-common)
include_directories(${CMAKE_BINARY_DIR}/librift-common)

################# configuration #################
configure_file(config-rift.h.cmake ${CMAKE_CURRENT_BINARY_DIR}/config-rift.h )

########### next target ###############
set(rift_PART_SRCS
    animations/riftanimation.cpp
    animations/riftanimations.cpp
    animations/riftanimationdata.cpp
    animations/riftbaseengine.cpp
    animations/riftbusyindicatordata.cpp
    animations/riftbusyindicatorengine.cpp
    animations/riftdialdata.cpp
    animations/riftdialengine.cpp
    animations/riftenabledata.cpp
    animations/riftgenericdata.cpp
    animations/riftheaderviewdata.cpp
    animations/riftheaderviewengine.cpp
    animations/riftscrollbardata.cpp
    animations/riftscrollbarengine.cpp
    animations/riftspinboxengine.cpp
    animations/riftspinboxdata.cpp
    animations/riftstackedwidgetdata.cpp
    animations/riftstackedwidgetengine.cpp
    animations/rifttabbarengine.cpp
    animations/rifttabbardata.cpp
    animations/rifttoolboxengine.cpp
    animations/rifttransitiondata.cpp
    animations/rifttransitionwidget.cpp
    animations/riftwidgetstateengine.cpp
    animations/riftwidgetstatedata.cpp
    debug/riftwidgetexplorer.cpp
    riftaddeventfilter.cpp
    riftblurhelper.cpp
    riftframeshadow.cpp
    rifthelper.cpp
    riftmdiwindowshadow.cpp
    riftmnemonics.cpp
    riftpropertynames.cpp
    riftshadowhelper.cpp
    riftsplitterproxy.cpp
    riftstyle.cpp
    riftstyleplugin.cpp
    rifttileset.cpp
    rifttokens.cpp
    riftwindowmanager.cpp
    rifttoolsareamanager.cpp
)

kconfig_add_kcfg_files(rift_PART_SRCS ../kdecoration/riftsettings.kcfgc)
kconfig_add_kcfg_files(rift_PART_SRCS riftstyleconfigdata.kcfgc)


add_library(rift${QT_MAJOR_VERSION} MODULE ${rift_PART_SRCS})

ecm_qt_declare_logging_category(rift${QT_MAJOR_VERSION}
    HEADER
        rift_logging.h
    IDENTIFIER
        RIFT
    CATEGORY_NAME
        rift${QT_MAJOR_VERSION}
    DEFAULT_SEVERITY
        Warning
)

target_link_libraries(rift${QT_MAJOR_VERSION}
    Qt${QT_MAJOR_VERSION}::Core
    Qt${QT_MAJOR_VERSION}::Gui
    Qt${QT_MAJOR_VERSION}::Widgets
)

if(HAVE_QTDBUS)
    target_link_libraries(rift${QT_MAJOR_VERSION}
        Qt${QT_MAJOR_VERSION}::DBus
    )
endif()

if( RIFT_HAVE_QTQUICK )
    target_link_libraries(rift${QT_MAJOR_VERSION} 
        Qt${QT_MAJOR_VERSION}::Quick
        KF${QT_MAJOR_VERSION}::CoreAddons
    )
endif()

target_link_libraries(rift${QT_MAJOR_VERSION}
    KF${QT_MAJOR_VERSION}::CoreAddons
    KF${QT_MAJOR_VERSION}::ConfigCore
    KF${QT_MAJOR_VERSION}::ConfigGui
    KF${QT_MAJOR_VERSION}::GuiAddons
    KF${QT_MAJOR_VERSION}::IconThemes
    KF${QT_MAJOR_VERSION}::WindowSystem
)

if(QT_MAJOR_VERSION STREQUAL "5")
    target_link_libraries(rift5 KF5::ConfigWidgets)
    if (RIFT_HAVE_QTQUICK)
        target_link_libraries(rift5 KF5::Kirigami2)
    endif()
else()
    target_link_libraries(rift6 KF6::ColorScheme)
    if (RIFT_HAVE_QTQUICK)
        target_link_libraries(rift6 KF6::KirigamiPlatform)
    endif()
endif()

target_link_libraries(rift${QT_MAJOR_VERSION} riftcommon${QT_MAJOR_VERSION})

if(KF${QT_MAJOR_VERSION}FrameworkIntegration_FOUND)
    target_link_libraries(rift${QT_MAJOR_VERSION}  KF${QT_MAJOR_VERSION}::Style)
endif()


if (WIN32)
    # As stated in https://docs.microsoft.com/en-us/cpp/c-runtime-library/math-constants M_PI only gets defined
    # when if _USE_MATH_DEFINES is defined
    target_compile_definitions(rift${QT_MAJOR_VERSION}  PRIVATE _USE_MATH_DEFINES _BSD_SOURCE)
endif()


########### install files ###############
install(TARGETS rift${QT_MAJOR_VERSION}  DESTINATION ${KDE_INSTALL_QTPLUGINDIR}/styles/)
install(FILES rift.themerc  DESTINATION  ${KDE_INSTALL_DATADIR}/kstyle/themes)
# system defaults of the style (and the decoration), /etc/xdg/riftrc
install(FILES riftrc DESTINATION ${KDE_INSTALL_CONFDIR})

########### subdirectories ###############

if(BUILD_TESTING)
    add_subdirectory(autotests)
endif()

if (QT_MAJOR_VERSION EQUAL "6" AND TARGET "KF6::KCMUtils")
    add_subdirectory(config)
endif()
