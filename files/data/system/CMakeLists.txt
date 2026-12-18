# What hides the system's own partitions (This PC): a udev rule and the
# helper it calls.
install(FILES 90-rift-hide-system.rules DESTINATION lib/udev/rules.d)
install(PROGRAMS rift-is-system-dm DESTINATION lib/rift/udev)

# No /.hidden: every folder of the Rift drive stays visible (owner's choice).
