# The logic is a library linked against Qt::Core alone, so the tests reach
# it without a display or a session bus. It says no word to the user.
add_library(rift-calendar-logic STATIC
    ical.cpp ical.h
    recurrence.cpp recurrence.h
    reminders.cpp reminders.h
    holidays.cpp holidays.h
    calstore.cpp calstore.h)
target_include_directories(rift-calendar-logic PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(rift-calendar-logic PUBLIC Qt6::Core)

# The words of the holidays, shared by the window and the tool
add_library(rift-calendar-names STATIC holidaynames.cpp holidaynames.h)
target_compile_definitions(rift-calendar-names PRIVATE TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}")
target_link_libraries(rift-calendar-names PUBLIC Qt6::Core KF6::I18n)

set(RIFT_CALENDAR_TOOL_PATH "${KDE_INSTALL_FULL_LIBEXECDIR}/rift-calendar-tool")

# Reminders, the agenda of the clock's calendar, and the timer: no window,
# so no Qt Gui. It is what runs at the time of a reminder.
add_executable(rift-calendar-tool tool.cpp)
target_compile_definitions(rift-calendar-tool PRIVATE
    TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}"
    RIFT_CALENDAR_APP="${KDE_INSTALL_FULL_BINDIR}/rift-calendar")
target_link_libraries(rift-calendar-tool PRIVATE Qt6::Core Qt6::DBus KF6::I18n rift-calendar-logic rift-calendar-names)
install(TARGETS rift-calendar-tool DESTINATION ${KDE_INSTALL_LIBEXECDIR})

configure_file(rift-calendar-reminder.service.in ${CMAKE_CURRENT_BINARY_DIR}/rift-calendar-reminder.service @ONLY)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/rift-calendar-reminder.service DESTINATION ${KDE_INSTALL_SYSTEMDUSERUNITDIR})

add_executable(rift-calendar)
qt_add_qml_module(rift-calendar
    URI org.rift.calendar
    VERSION 1.0
    SOURCES
        main.cpp
        calendarmodel.cpp calendarmodel.h
    QML_FILES
        qml/Main.qml
        qml/datelogic.js
        qml/Glyph.qml
        qml/FlatButton.qml
        qml/ViewSwitch.qml
        qml/MiniMonth.qml
        qml/MonthView.qml
        qml/TimeGrid.qml
        qml/AgendaView.qml
        qml/EventChip.qml
        qml/EventSheet.qml
        qml/ChoiceBox.qml
        qml/DateField.qml
        qml/TimeField.qml
        qml/MenuPopup.qml)
target_compile_definitions(rift-calendar PRIVATE
    TRANSLATION_DOMAIN="${RIFT_APP_DOMAIN}"
    RIFT_CALENDAR_TOOL="${RIFT_CALENDAR_TOOL_PATH}")
target_link_libraries(rift-calendar PRIVATE
    Qt6::Core Qt6::Gui Qt6::Qml Qt6::Quick Qt6::QuickControls2
    KF6::I18n KF6::DBusAddons Rift::Version rift-calendar-logic rift-calendar-names)

install(TARGETS rift-calendar ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
install(FILES org.rift.calendar.desktop DESTINATION ${KDE_INSTALL_APPDIR})
install(FILES org.rift.calendar.svg DESTINATION ${KDE_INSTALL_ICONDIR}/hicolor/scalable/apps)
