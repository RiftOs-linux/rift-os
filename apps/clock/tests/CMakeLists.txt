# Tests of the clock's logic: no display, no session, no systemd. Times
# are read in named zones, so the machine's zone does not matter.
#
# Every file here must be named below (cmake/tests/test_registration.cmake).

# plain "text" literals read better in tests than QStringLiteral everywhere
remove_definitions(-DQT_NO_CAST_FROM_ASCII -DQT_NO_CAST_TO_ASCII -DQT_NO_CAST_FROM_BYTEARRAY)

rift_add_qtest(alarms SOURCES test_alarms.cpp LIBRARIES rift-clock-logic)
rift_add_qtest(rings SOURCES test_rings.cpp LIBRARIES rift-clock-logic)
rift_add_qtest(wake SOURCES test_wake.cpp LIBRARIES rift-clock-logic)
rift_add_qtest(countdown SOURCES test_countdown.cpp LIBRARIES rift-clock-logic)
rift_add_qtest(worldtime SOURCES test_worldtime.cpp LIBRARIES rift-clock-logic)
rift_add_qtest(rowmodel SOURCES test_rowmodel.cpp LIBRARIES rift-clock-logic)

find_package(Python3 REQUIRED COMPONENTS Interpreter)
add_test(NAME rift-clock/french
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_french.py)
add_test(NAME rift-clock/sounds
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_sounds.py
                 ${PROJECT_SOURCE_DIR}/clock/sounds/make-sounds.py)
add_test(NAME rift-clock/startup
         COMMAND ${Python3_EXECUTABLE} -B ${CMAKE_CURRENT_SOURCE_DIR}/test_startup.py)
