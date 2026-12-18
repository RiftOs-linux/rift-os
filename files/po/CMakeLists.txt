# The rift-files catalog. Translations live next to Dolphin's, one file per
# language: po/<lang>/rift-files.po. ki18n_install(po) in the top
# CMakeLists.txt builds and installs them with Dolphin's own catalogs.
#
#   cmake --build build --target rift-files-pot     refreshes po/rift-files.pot
#   cmake --build build --target rift-files-po-merge merges it into every
#                                                    po/<lang>/rift-files.po

find_program(RIFT_MSGMERGE msgmerge)

add_custom_target(rift-files-pot
    COMMAND "${CMAKE_SOURCE_DIR}/Messages.sh"
    WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
    COMMENT "Extracting Rift strings into po/rift-files.pot"
    VERBATIM
)

if(RIFT_MSGMERGE)
    file(GLOB rift_po_files CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/*/rift-files.po")
    set(rift_merge_commands)
    foreach(po_file ${rift_po_files})
        list(APPEND rift_merge_commands
            COMMAND "${RIFT_MSGMERGE}" --quiet --update --backup=none
                    "${po_file}" "${CMAKE_CURRENT_SOURCE_DIR}/rift-files.pot")
    endforeach()
    add_custom_target(rift-files-po-merge
        ${rift_merge_commands}
        COMMENT "Merging po/rift-files.pot into the translations"
        VERBATIM
    )
    add_dependencies(rift-files-po-merge rift-files-pot)
endif()
