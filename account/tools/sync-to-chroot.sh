#!/bin/sh
# Copies the working tree into the agents' build chroot (build output stays there).
set -e
dst=/var/tmp/rift/agents/build/account/src
mkdir -p "$dst"
tar -C /srv/rift/account -cf - --exclude=.git --exclude=target . | tar -C "$dst" -xf -
