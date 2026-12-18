# rift-scan: scan a page or a whole document to a PDF or a picture.
#
# src/      the window, and the logic it and the tests share
# tests/    QtTests of that logic, with a stand-in scanimage (no scanner)
# po/       the French words

find_package(Qt6 6.7 REQUIRED COMPONENTS Core Gui Qml Quick QuickControls2 Widgets)
find_package(KF6 6.0 REQUIRED COMPONENTS I18n DBusAddons)

add_subdirectory(src)
add_subdirectory(po)

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
