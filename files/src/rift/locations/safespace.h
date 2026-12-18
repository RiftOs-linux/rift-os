/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#pragma once

#include "dolphin_export.h"

#include <QByteArray>
#include <QList>
#include <QString>

#include <functional>

// How full a drive is, without ever making the window wait for it.
//
// Asking a network share (cifs, nfs, sshfs...) for its free space blocks for as
// long as the server takes to answer, and a share kept in /etc/fstab with
// x-systemd.automount is worse: the question itself mounts it, and a server
// that does not answer holds the caller for the whole mount timeout (15 s on
// the laptop it was found on). Files asked on the thread that draws the window,
// at start-up, for every drive it was about to list.
//
//  - a place that is only an automount trigger (not mounted yet) is never
//    asked: it reads as unavailable, and nothing mounts it;
//  - a network file system is asked on a thread of its own and waited for a
//    moment; a slow answer reads as unavailable now and is kept for later;
//  - a local drive is asked directly: it answers at once.
namespace Rift::Locations
{

struct SpaceInfo {
    bool unavailable = false; // not asked, or no answer in time
    qint64 total = 0;
    qint64 free = 0;
};

enum class MountKind {
    Local,
    Remote, // a network file system
    Automount, // the placeholder of an automount, nothing mounted under it yet
};

// What is mounted at (or above) path, read from mountinfo text, never from the
// path itself. The last line that holds the path wins, as the kernel stacks
// a mount over its automount placeholder.
DOLPHIN_EXPORT MountKind mountKindOf(const QString &path, const QByteArray &mountinfo);

// Every mount of mountinfo with its kind, in file order. Parsing the text
// asks no file system anything.
struct MountEntry {
    QString mountPoint;
    QString type;
    MountKind kind = MountKind::Local;
    QString source; // "/dev/nvme0n1p2", "//nas/data", "systemd-1"
};
DOLPHIN_EXPORT QList<MountEntry> mountEntries(const QByteArray &mountinfo);
// the same, read from the running system (or from the test reader)
DOLPHIN_EXPORT QList<MountEntry> currentMountEntries();

// Whether a block device (the source of a mount, "/dev/sdb1") is a USB
// stick or disk, a card or anything else that is meant to be unplugged.
// Read from sysfs (sysRoot, "/sys" on the running system), never from where
// the drive is mounted: udisks mounts an internal disk opened from Files
// under /media/<user> too, and Files called every one of them "USB Drive".
// A partition asks its disk; a mapped device (LUKS, LVM) asks what it is
// made of.
DOLPHIN_EXPORT bool isRemovableDevice(const QString &source, const QString &sysRoot = QStringLiteral("/sys"));

// What holds path on the running system (or in the test reader), read from
// mountinfo only. Anything but Local must not be stat()ed, opened or read on
// the thread that draws a window: an automount placeholder mounts the share
// when touched and waits for it (15 s when the server does not answer), and
// a mounted network share answers as slowly as the server does.
DOLPHIN_EXPORT MountKind currentMountKindOf(const QString &path);

// The space of the drive holding path, as told above. wait is how long a
// network file system may take before it reads as unavailable.
DOLPHIN_EXPORT SpaceInfo readSpace(const QString &path, int waitMs = 250);

// For tests: where mountinfo comes from, and what asks the file system.
// Empty functions give back the real ones.
DOLPHIN_EXPORT void setMountInfoReader(const std::function<QByteArray()> &reader);
DOLPHIN_EXPORT void setSpaceProbe(const std::function<SpaceInfo(const QString &)> &probe);
DOLPHIN_EXPORT void forgetSpaceAnswers();

}
