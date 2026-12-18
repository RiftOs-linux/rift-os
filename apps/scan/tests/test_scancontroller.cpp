// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

#include "scancontroller.h"

#include <QtTest>

namespace
{
void write(const QString &path, const QByteArray &text)
{
    QFile file(path);
    QVERIFY(file.open(QIODevice::WriteOnly));
    file.write(text);
    file.close();
    file.setPermissions(QFile::permissions(path) | QFileDevice::ExeUser);
}
}

class TestScanController : public QObject
{
    Q_OBJECT
    QByteArray m_path;

private Q_SLOTS:
    void initTestCase() { m_path = qgetenv("PATH"); }
    void cleanup() { qputenv("PATH", m_path); }

    void aScanAddsAPageAndAPdfComesOut()
    {
        QTemporaryDir bin;
        const QString log = bin.filePath("log");
        // a PNG of 30x40 pixels made by the shell is not worth it: the
        // stand-in prints one it has been given
        QImage image(30, 40, QImage::Format_RGB32);
        image.fill(Qt::darkGreen);
        image.save(bin.filePath("page.png"), "PNG");
        write(bin.filePath("scanimage"), QString(R"(#!/bin/sh
case "$1" in
-L) echo "device \`test:0' is a Noname frontend-tester virtual device" ;;
-d) if [ "$3" = "--help" ]; then
      echo "    --mode Gray|Color [Gray]"; echo "    --resolution 1..1200dpi [50]"
    else echo "$*" >> '%1'; cat '%2'; fi ;;
esac
)").arg(log, bin.filePath("page.png")).toUtf8());
        qputenv("PATH", QByteArray(bin.path().toLocal8Bit() + ":" + m_path));

        ScanController scan;
        scan.refresh();
        QTRY_COMPARE_WITH_TIMEOUT(scan.devices().size(), 1, 3000);
        QCOMPARE(scan.device(), QString("test:0"));
        scan.setResolution(150);
        scan.setColor(true);
        // the options are read a moment later: wait for the colour word
        QTRY_VERIFY_WITH_TIMEOUT(scan.canGray(), 3000);
        QTest::qWait(300);
        scan.scan();
        QVERIFY(scan.busy());
        QTRY_VERIFY_WITH_TIMEOUT(!scan.busy(), 3000);
        QCOMPARE(scan.document()->count(), 1);
        QVERIFY(scan.shown().isLocalFile());
        scan.scan();
        QTRY_COMPARE_WITH_TIMEOUT(scan.document()->count(), 2, 3000);

        QFile logged(log);
        QVERIFY(logged.open(QIODevice::ReadOnly));
        QVERIFY(QString::fromUtf8(logged.readAll()).contains("-d test:0 --resolution 150 --mode Color --format=png"));

        QTemporaryDir out;
        QSignalSpy saved(&scan, &ScanController::saved);
        QVERIFY(scan.saveTo(QUrl::fromLocalFile(out.filePath("two.pdf"))));
        QCOMPARE(saved.count(), 1);
        QVERIFY(QFileInfo(out.filePath("two.pdf")).size() > 500);
    }

    void aBusyScannerIsSaidAndKeepsNoPage()
    {
        QTemporaryDir bin;
        write(bin.filePath("scanimage"), R"(#!/bin/sh
case "$1" in
-L) echo "device \`test:0' is a Noname virtual" ;;
-d) [ "$3" = "--help" ] || { echo "scanimage: open of device test:0 failed: Device busy" >&2; exit 1; } ;;
esac
)");
        qputenv("PATH", QByteArray(bin.path().toLocal8Bit() + ":" + m_path));
        ScanController scan;
        scan.refresh();
        QTRY_COMPARE_WITH_TIMEOUT(scan.devices().size(), 1, 3000);
        scan.scan();
        QTRY_VERIFY_WITH_TIMEOUT(!scan.message().isEmpty(), 3000);
        QVERIFY(scan.messageIsError());
        QVERIFY(scan.message().contains("busy"));
        QCOMPARE(scan.document()->count(), 0);
    }

    void cancelEndsTheScanAndSaysNoError()
    {
        QTemporaryDir bin;
        write(bin.filePath("scanimage"), R"(#!/bin/sh
case "$1" in
-L) echo "device \`test:0' is a Noname virtual" ;;
-d) [ "$3" = "--help" ] || exec sleep 30 ;;
esac
)");
        qputenv("PATH", QByteArray(bin.path().toLocal8Bit() + ":" + m_path));
        ScanController scan;
        scan.refresh();
        QTRY_COMPARE_WITH_TIMEOUT(scan.devices().size(), 1, 3000);
        scan.scan();
        QVERIFY(scan.busy());
        scan.cancel();
        QTRY_VERIFY_WITH_TIMEOUT(!scan.busy(), 3000);
        QVERIFY(!scan.messageIsError());
        QCOMPARE(scan.document()->count(), 0);
    }

    void noScannerAndNoProgramAreBothSaid()
    {
        qputenv("PATH", "/nonexistent");
        ScanController scan;
        scan.refresh();
        QTRY_VERIFY_WITH_TIMEOUT(!scan.searching(), 3000);
        QVERIFY(scan.devices().isEmpty());
        scan.scan();
        QVERIFY(scan.messageIsError());
        QVERIFY(!scan.busy());
    }
};

QTEST_MAIN(TestScanController)
#include "test_scancontroller.moc"
