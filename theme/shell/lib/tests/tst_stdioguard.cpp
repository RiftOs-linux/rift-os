// SPDX-License-Identifier: GPL-3.0-or-later
//
// An app started with a closed standard stream stops at launch when it is
// an Electron app ("Error: open EBADF ... process.getStderr"). The guard
// mends descriptors 0, 1 and 2 of the shell, and starts apps with all three
// on /dev/null. Each case runs in a process of its own that has closed them.

#include <QtTest>

#include "stdioguard.h"

#include <sys/wait.h>

class StdioGuardTest : public QObject
{
    Q_OBJECT

private:
    // Run body() in a forked process with 0, 1 and 2 closed; its return value is its exit code.
    template<typename F>
    static int inClosedProcess(F body)
    {
        const pid_t pid = ::fork();
        if (pid == 0) {
            ::close(0);
            ::close(1);
            ::close(2);
            ::_exit(body());
        }
        int status = 0;
        ::waitpid(pid, &status, 0);
        return WIFEXITED(status) ? WEXITSTATUS(status) : 99;
    }

    static bool allOpen()
    {
        for (int fd = 0; fd <= 2; ++fd) {
            if (::fcntl(fd, F_GETFD) == -1)
                return false;
        }
        return true;
    }

private Q_SLOTS:
    void mendOpensTheClosedStreams()
    {
        QCOMPARE(inClosedProcess([] { return RiftStdio::mend() == 3 && allOpen() ? 0 : 1; }), 0);
    }

    void mendLeavesOpenStreamsAlone()
    {
        QCOMPARE(inClosedProcess([] {
                     const int fd = ::open("/dev/null", O_RDONLY); // takes 0
                     return (fd == 0 && RiftStdio::mend() == 2 && allOpen()) ? 0 : 1;
                 }),
                 0);
    }

    void mendedStreamsAreDevNull()
    {
        QCOMPARE(inClosedProcess([] {
                     RiftStdio::mend();
                     char buf[8];
                     return (::read(0, buf, sizeof buf) == 0 && ::write(1, "x", 1) == 1 && ::write(2, "x", 1) == 1) ? 0 : 1;
                 }),
                 0);
    }

    void aStartedProgramGetsOpenStreamsFromAParentWithNone()
    {
        QTemporaryDir dir;
        QVERIFY(dir.isValid());
        const QString out = dir.filePath(QStringLiteral("seen"));
        const QString script = QStringLiteral("r=; for f in 0 1 2; do [ -e /proc/$$/fd/$f ] && r=${r}open || r=${r}CLOSED; r=${r}-; done; echo $r > %1").arg(out);
        // the parent is a process whose own streams are closed and not mended
        const int rc = inClosedProcess([&] {
            char name[] = "tst";
            char *argv[] = {name, nullptr};
            int argc = 1;
            QCoreApplication app(argc, argv);
            return RiftStdio::startDetached(QStringLiteral("/bin/sh"), {QStringLiteral("-c"), script}) ? 0 : 1;
        });
        QCOMPARE(rc, 0);
        QTRY_VERIFY_WITH_TIMEOUT(QFileInfo::exists(out) && QFileInfo(out).size() > 0, 5000);
        QFile f(out);
        QVERIFY(f.open(QIODevice::ReadOnly));
        QCOMPARE(QString::fromUtf8(f.readAll()).trimmed(), QStringLiteral("open-open-open-"));
    }
};

QTEST_GUILESS_MAIN(StdioGuardTest)
#include "tst_stdioguard.moc"
