add_library(riftcommon${QT_MAJOR_VERSION} OBJECT riftboxshadowrenderer.cpp)

set_target_properties(riftcommon${QT_MAJOR_VERSION} PROPERTIES POSITION_INDEPENDENT_CODE TRUE)

target_link_libraries(riftcommon${QT_MAJOR_VERSION}
    PUBLIC
        Qt${QT_MAJOR_VERSION}::Core
        Qt${QT_MAJOR_VERSION}::Gui)
