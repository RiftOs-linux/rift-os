# Tests of the calendar's logic: no display, no session, no systemd.
#
# Every file here must be named below (cmake/tests/test_registration.cmake).

rift_add_qtest(ical SOURCES test_ical.cpp LIBRARIES rift-calendar-logic)
rift_add_qtest(recurrence SOURCES test_recurrence.cpp LIBRARIES rift-calendar-logic)
rift_add_qtest(reminders SOURCES test_reminders.cpp LIBRARIES rift-calendar-logic)
rift_add_qtest(store SOURCES test_store.cpp LIBRARIES rift-calendar-logic)
# the zone the expected local times are written in
set_property(TEST rift-calendar/ical rift-calendar/recurrence rift-calendar/reminders rift-calendar/store
             APPEND PROPERTY ENVIRONMENT "TZ=America/Toronto")

find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_test(NAME rift-calendar/dates
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_dates.py)
add_test(NAME rift-calendar/french
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_french.py)
