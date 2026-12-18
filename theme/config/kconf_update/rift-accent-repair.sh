#!/bin/sh
# Once per account: an AccentColor left in kdeglobals by an older Rift is
# turned into the whole colour scheme it stands for (Rift Night or Day
# for the default gray), so the selection and links get their tuned
# colours back. A picked accent written with older greys is written again.
exec /usr/libexec/rift-accent repair
