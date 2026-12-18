// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

// What Scan reads from SANE's scanimage and what it asks of it. Pure
// functions on text, so the tests need neither a scanner nor a display.
#pragma once

#include <QList>
#include <QString>
#include <QStringList>

namespace ScanLogic
{
struct Device {
    QString id;    // "airscan:e0:HP LaserJet MFP"
    QString label; // "eSCL HP LaserJet MFP ip=192.168.1.9"
};

// scanimage -L: "device `NAME' is a VENDOR MODEL TYPE" one a line
QList<Device> parseDevices(const QString &output);

struct Capabilities {
    QStringList modes;      // as the scanner spells them: Color, Gray, Lineart
    QList<int> resolutions; // dpi, sorted; a range gives its two ends and the usual steps between
    bool known() const { return !modes.isEmpty() || !resolutions.isEmpty(); }
};

// scanimage -d DEVICE --help
Capabilities parseCapabilities(const QString &helpText);

// The scanner's own word for colour or grey, empty when it has none
QString pickMode(const Capabilities &capabilities, bool color);
// The resolution the scanner can do that is nearest to what was asked
int pickResolution(const Capabilities &capabilities, int wanted);

// The arguments of one scan, the picture coming out on standard output.
// A resolution or a mode of 0 / empty is left to the scanner.
QStringList scanArguments(const QString &device, int resolution, const QString &mode);

// What scanimage said when it failed, as a sentence for the person
QString friendlyError(const QString &scanimageOutput);
}
