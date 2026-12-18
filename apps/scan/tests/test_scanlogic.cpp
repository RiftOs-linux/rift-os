// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

#include "scanlogic.h"

#include <QtTest>

class TestScanLogic : public QObject
{
    Q_OBJECT
private Q_SLOTS:
    void devicesAreRead()
    {
        const auto devices = ScanLogic::parseDevices(
            "device `airscan:e0:HP LaserJet MFP' is a eSCL HP LaserJet MFP ip=192.168.1.9\n"
            "device `test:0' is a Noname frontend-tester virtual device\n"
            "No scanners were identified.\n");
        QCOMPARE(devices.size(), 2);
        QCOMPARE(devices.at(0).id, QString("airscan:e0:HP LaserJet MFP"));
        QCOMPARE(devices.at(1).label, QString("Noname frontend-tester virtual device"));
        QVERIFY(ScanLogic::parseDevices("\n").isEmpty());
    }

    void aRangeOfResolutionsAndTheModes()
    {
        const auto capabilities = ScanLogic::parseCapabilities(
            "Options specific to device `test:0':\n"
            "  Scan Mode:\n"
            "    --mode Gray|Color [Gray]\n"
            "        Selects the scan mode (e.g., lineart, monochrome, or color).\n"
            "    --resolution 1..1200dpi (in steps of 1) [50]\n");
        QCOMPARE(capabilities.modes, QStringList({"Gray", "Color"}));
        QCOMPARE(capabilities.resolutions.first(), 1);
        QCOMPARE(capabilities.resolutions.last(), 1200);
        QVERIFY(capabilities.resolutions.contains(300));
        QCOMPARE(ScanLogic::pickMode(capabilities, true), QString("Color"));
        QCOMPARE(ScanLogic::pickMode(capabilities, false), QString("Gray"));
        QCOMPARE(ScanLogic::pickResolution(capabilities, 300), 300);
    }

    void aListOfResolutionsGivesTheNearest()
    {
        const auto capabilities = ScanLogic::parseCapabilities(
            "    --mode Color|Lineart [Color]\n"
            "    --resolution 100|200|300dpi [200]\n");
        QCOMPARE(capabilities.resolutions, QList<int>({100, 200, 300}));
        // 75 asked, the scanner has 100; 600 asked, it has 300
        QCOMPARE(ScanLogic::pickResolution(capabilities, 75), 100);
        QCOMPARE(ScanLogic::pickResolution(capabilities, 600), 300);
        // no grey on this one: it is not made up
        QCOMPARE(ScanLogic::pickMode(capabilities, false), QString());
    }

    void unknownOptionsLeaveTheChoiceToTheScanner()
    {
        const auto capabilities = ScanLogic::parseCapabilities("nothing useful here\n");
        QVERIFY(!capabilities.known());
        QCOMPARE(ScanLogic::pickResolution(capabilities, 300), 0);
        QCOMPARE(ScanLogic::scanArguments("test:0", 0, QString()), QStringList({"-d", "test:0", "--format=png"}));
        QCOMPARE(ScanLogic::scanArguments("test:0", 300, "Color"),
                 QStringList({"-d", "test:0", "--resolution", "300", "--mode", "Color", "--format=png"}));
    }

    void failuresAreSaidInPlainWords()
    {
        QVERIFY(ScanLogic::friendlyError("scanimage: open of device x failed: Device busy").contains("busy"));
        QVERIFY(ScanLogic::friendlyError("scanimage: sane_start: Document feeder out of documents").contains("Put a page"));
        QVERIFY(ScanLogic::friendlyError("scanimage: sane_read: Error during device I/O").contains("stopped answering"));
        QVERIFY(ScanLogic::friendlyError("scanimage: sane_start: Invalid argument").contains("settings"));
        QCOMPARE(ScanLogic::friendlyError("unheard of"), QString("The scan didn't work."));
    }
};

QTEST_MAIN(TestScanLogic)
#include "test_scanlogic.moc"
