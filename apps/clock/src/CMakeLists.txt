# The logic is a library linked against Qt::Core alone, so the tests reach
# it without a display or a session bus. It says no word to the user.
add_library(rift-clock-logic STATIC
    alarms.cpp alarms.h
    countdown.cpp countdown.h
    rings.cpp rings.h
    clockstore.cpp clockstore.h
    wake.cpp wake.h
    worldtime.cpp worldtime.h
    rowmodel.cpp rowmodel.h)
target_include_directories(rift-clock-logic PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(rift-clock-logic PUBLIC Qt6::Core)

# Waking from sleep: a root helper, through pkexec, keeps a system timer
# with WakeSystem=true for the next alarm (wake.h).
set(RIFT_CLOCK_WAKE_HELPER_PATH "${KDE_INSTALL_FULL_LIBEXECDIR}/rift-clock-wake")
target_compile_definitions(rift-clock-logic PUBLIC RIFT_CLOCK_WAKE_HELPER="${RIFT_CLOCK_WAKE_HELPER_PATH}")
add_executable(rift-clock-wake wake-helper.cpp)
target_link_libraries(rift-clock-wake PRIVATE rift-clock-logic)
install(TARGETS rift-clock-wake DESTINATION ${KDE_INSTALL_LIBEXECDIR})
configure_file(org.rift.clock.wake.policy.in ${CMAKE_CURRENT_BINARY_DIR}/org.rift.clock.wake.policy @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/org.rift.clock.wake.policy DESTINATION ${KDE_INSTALL_DATADIR}/polkit-1/actions)
install(FILES rift-clock-wake.service DESTINATION ${KDE_INSTALL_SYSTEMDUNITDIR}/system)

set(RIFT_CLOCK_TOOL_PATH "${KDE_INSTALL_FULL_LIBEXECDIR}/rift-clock-tool")

# What rings: no window, so no Qt Gui of its own. Started by the user timer.
add_executable(rift-clock-tool tool.cpp)
target_compile_definitions(rift-clock-tool PRIVATE
    TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}"
    RIFT_CLOCK_APP="${KDE_INSTALL_FULL_BINDIR}/rift-clock")
target_link_libraries(rift-clock-tool PRIVATE Qt6::Core Qt6::DBus Qt6::Multimedia KF6::I18n rift-clock-logic)
install(TARGETS rift-clock-tool DESTINATION ${KDE_INSTALL_LIBEXECDIR})

configure_file(rift-clock-ring.service.in ${CMAKE_CURRENT_BINARY_DIR}/rift-clock-ring.service @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/rift-clock-ring.service DESTINATION ${KDE_INSTALL_SYSTEMDUSERUNITDIR})

add_executable(rift-clock)
qt_add_qml_module(rift-clock
    URI org.rift.clock
    VERSION 1.0
    SOURCES
        main.cpp
        clockmodel.cpp clockmodel.h
        cities.cpp cities.h
    QML_FILES
        qml/Main.qml
        qml/Glyph.qml
        qml/NavButton.qml
        qml/FlatButton.qml
        qml/RoundButton.qml
        qml/WheelScroll.qml
        qml/Scroller.qml
        qml/ProgressRing.qml
        qml/TimersPage.qml
        qml/TimerCard.qml
        qml/TimerSheet.qml
        qml/AlarmsPage.qml
        qml/AlarmCard.qml
        qml/AlarmSheet.qml
        qml/SoundPreview.qml
        qml/DayChips.qml
        qml/DigitWheel.qml
        qml/Sheet.qml
        qml/TextBox.qml
        qml/ChoiceBox.qml
        qml/MenuPopup.qml
        qml/StopwatchPage.qml
        qml/WorldPage.qml
        qml/CityCard.qml
        qml/CitySheet.qml)
target_compile_definitions(rift-clock PRIVATE
    TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}"
    RIFT_CLOCK_TOOL="${RIFT_CLOCK_TOOL_PATH}")
target_link_libraries(rift-clock PRIVATE
    Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2
    KF6::I18n KF6::I18nLocaleData KF6::DBusAddons Rift::Version rift-clock-logic)

install(TARGETS rift-clock ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
install(FILES org.rift.clock.desktop DESTINATION ${KDE_INSTALL_APPDIR})
install(FILES org.rift.clock.svg DESTINATION ${KDE_INSTALL_ICONDIR}/hicolor/scalable/apps)
