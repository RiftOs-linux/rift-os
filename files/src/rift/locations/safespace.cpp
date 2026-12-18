/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#include "safespace.h"

#include <QDir>
#include <QElapsedTimer>
#include <QFileInfo>
#include <QFile>
#include <QHash>
#include <QMutex>
#include <QMutexLocker>
#include <QStorageInfo>
#include <QWaitCondition>

#include <memory>
#include <thread>

namespace Rift::Locations
{
namespace
{
// how long an answer from a network file system is kept
constexpr qint64 answerLifetimeMs = 30000;

QString unescapeField(const QByteArray &field)
{
    QByteArray out;
    for (int i = 0; i < field.size(); ++i) {
        if (field.at(i) == '\\' && i + 3 < field.size()) {
            bool ok = false;
            const int c = field.mid(i + 1, 3).toInt(&ok, 8);
            if (ok) {
                out.append(char(c));
                i += 3;
                continue;
            }
        }
        out.append(field.at(i));
    }
    return QString::fromUtf8(out);
}

bool isRemoteType(const QString &type)
{
    static const QStringList types = {QStringLiteral("cifs"),
                                      QStringLiteral("smb3"),
                                      QStringLiteral("smbfs"),
                                      QStringLiteral("nfs"),
                                      QStringLiteral("nfs4"),
                                      QStringLiteral("fuse.sshfs"),
                                      QStringLiteral("sshfs"),
                                      QStringLiteral("davfs"),
                                      QStringLiteral("fuse.davfs2"),
                                      QStringLiteral("9p"),
                                      QStringLiteral("ceph"),
                                      QStringLiteral("glusterfs"),
                                      QStringLiteral("fuse.rclone"),
                                      QStringLiteral("fuse.glusterfs"),
                                      QStringLiteral("afs")};
    return types.contains(type);
}

bool holds(const QString &mountPoint, const QString &path)
{
    if (mountPoint == QLatin1String("/")) {
        return true;
    }
    return path == mountPoint || path.startsWith(mountPoint + QLatin1Char('/'));
}

std::function<QByteArray()> &mountInfoReader()
{
    static std::function<QByteArray()> reader;
    return reader;
}

std::function<SpaceInfo(const QString &)> &spaceProbe()
{
    static std::function<SpaceInfo(const QString &)> probe;
    return probe;
}

QByteArray readMountInfo()
{
    if (mountInfoReader()) {
        return mountInfoReader()();
    }
    QFile file(QStringLiteral("/proc/self/mountinfo"));
    return file.open(QIODevice::ReadOnly) ? file.readAll() : QByteArray();
}

SpaceInfo ask(const QString &path)
{
    if (spaceProbe()) {
        return spaceProbe()(path);
    }
    const QStorageInfo info(path);
    SpaceInfo s;
    if (!info.isValid() || info.bytesTotal() <= 0) {
        s.unavailable = true;
        return s;
    }
    s.total = info.bytesTotal();
    s.free = info.bytesAvailable();
    return s;
}

// One question to a network file system, shared by whoever asks while it runs.
struct Question {
    QMutex mutex;
    QWaitCondition done;
    bool finished = false;
    SpaceInfo answer;
};

struct Remembered {
    std::shared_ptr<Question> running; // a question still waiting for its answer
    SpaceInfo answer;
    qint64 at = 0;
    bool known = false;
};

QMutex &memoryLock()
{
    static QMutex m;
    return m;
}

QHash<QString, Remembered> &memory()
{
    static QHash<QString, Remembered> h;
    return h;
}

QElapsedTimer &clock()
{
    static QElapsedTimer t = [] {
        QElapsedTimer e;
        e.start();
        return e;
    }();
    return t;
}

SpaceInfo unavailableSpace()
{
    SpaceInfo s;
    s.unavailable = true;
    return s;
}

SpaceInfo askRemote(const QString &path, int waitMs)
{
    std::shared_ptr<Question> question;
    {
        QMutexLocker lock(&memoryLock());
        Remembered &r = memory()[path];
        if (r.known && !r.running && clock().elapsed() - r.at < answerLifetimeMs) {
            return r.answer;
        }
        if (r.running) {
            // a question is already out: do not stack another, do not wait
            return r.known ? r.answer : unavailableSpace();
        }
        question = std::make_shared<Question>();
        r.running = question;
    }
    // The thread keeps the question alive and files the answer itself, so a
    // late answer is there for the next look. It is never joined: a share that
    // does not answer must not hold anything.
    std::thread([question, path] {
        const SpaceInfo a = ask(path);
        {
            QMutexLocker lock(&memoryLock());
            Remembered &r = memory()[path];
            r.answer = a;
            r.at = clock().elapsed();
            r.known = true;
            r.running.reset();
        }
        QMutexLocker lock(&question->mutex);
        question->answer = a;
        question->finished = true;
        question->done.wakeAll();
    }).detach();

    QMutexLocker lock(&question->mutex);
    if (!question->finished) {
        question->done.wait(&question->mutex, waitMs);
    }
    return question->finished ? question->answer : unavailableSpace();
}
}

QList<MountEntry> mountEntries(const QByteArray &mountinfo)
{
    QList<MountEntry> out;
    const QList<QByteArray> lines = mountinfo.split('\n');
    for (const QByteArray &line : lines) {
        const QList<QByteArray> f = line.split(' ');
        const int dash = f.indexOf("-");
        if (dash < 0 || f.size() < dash + 2 || f.size() < 5) {
            continue;
        }
        MountEntry e;
        e.mountPoint = QDir::cleanPath(unescapeField(f.at(4)));
        e.type = QString::fromLatin1(f.at(dash + 1));
        e.kind = e.type == QLatin1String("autofs") ? MountKind::Automount : isRemoteType(e.type) ? MountKind::Remote : MountKind::Local;
        if (f.size() > dash + 2) {
            e.source = unescapeField(f.at(dash + 2));
        }
        out.append(e);
    }
    return out;
}

namespace
{
QByteArray readSmallFile(const QString &path)
{
    QFile file(path);
    return file.open(QIODevice::ReadOnly) ? file.read(16).trimmed() : QByteArray();
}

bool removableBlock(const QString &sysRoot, const QString &name, int depth)
{
    if (name.isEmpty() || name.contains(QLatin1Char('/')) || depth > 8) {
        return false;
    }
    const QString real = QFileInfo(sysRoot + QStringLiteral("/class/block/") + name).canonicalFilePath();
    if (real.isEmpty()) {
        return false;
    }
    // .../usb2/2-2/2-2.1/.../block/sdb/sdb1: plugged in through USB
    if (real.contains(QLatin1String("/usb"))) {
        return true;
    }
    const QStringList parts = QDir(real + QStringLiteral("/slaves")).entryList(QDir::AllEntries | QDir::NoDotAndDotDot);
    for (const QString &part : parts) {
        if (removableBlock(sysRoot, part, depth + 1)) {
            return true;
        }
    }
    const QString disk = QFileInfo::exists(real + QStringLiteral("/partition")) ? QFileInfo(real).path() : real;
    return readSmallFile(disk + QStringLiteral("/removable")) == "1";
}
}

bool isRemovableDevice(const QString &source, const QString &sysRoot)
{
    if (!source.startsWith(QLatin1String("/dev/"))) {
        return false;
    }
    // /dev/mapper/x and /dev/disk/by-uuid/... are links to the kernel's name
    QString device = QFileInfo(source).canonicalFilePath();
    if (device.isEmpty()) {
        device = source;
    }
    return removableBlock(sysRoot, QFileInfo(device).fileName(), 0);
}

QList<MountEntry> currentMountEntries()
{
    return mountEntries(readMountInfo());
}

MountKind currentMountKindOf(const QString &path)
{
    return mountKindOf(path, readMountInfo());
}

MountKind mountKindOf(const QString &path, const QByteArray &mountinfo)
{
    const QString clean = QDir::cleanPath(path);
    MountKind kind = MountKind::Local;
    int best = -1;
    const QList<MountEntry> entries = mountEntries(mountinfo);
    for (const MountEntry &e : entries) {
        if (!holds(e.mountPoint, clean) || e.mountPoint.size() < best) {
            continue;
        }
        // an equal mount point later in the file is stacked above this one
        best = int(e.mountPoint.size());
        kind = e.kind;
    }
    return kind;
}

SpaceInfo readSpace(const QString &path, int waitMs)
{
    switch (mountKindOf(path, readMountInfo())) {
    case MountKind::Automount:
        return unavailableSpace();
    case MountKind::Remote:
        return askRemote(QDir::cleanPath(path), waitMs);
    case MountKind::Local:
        break;
    }
    return ask(path);
}

void setMountInfoReader(const std::function<QByteArray()> &reader)
{
    mountInfoReader() = reader;
}

void setSpaceProbe(const std::function<SpaceInfo(const QString &)> &probe)
{
    spaceProbe() = probe;
}

void forgetSpaceAnswers()
{
    QMutexLocker lock(&memoryLock());
    memory().clear();
}
}
