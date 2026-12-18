// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

#include "scanlogic.h"

#include <KLocalizedString>
#include <QRegularExpression>

#include <algorithm>
#include <cstdlib>

namespace ScanLogic
{
QList<Device> parseDevices(const QString &output)
{
    QList<Device> devices;
    static const QRegularExpression line(QStringLiteral("^device `([^']+)' is a (.+)$"));
    const QStringList lines = output.split(QLatin1Char('\n'), Qt::SkipEmptyParts);
    for (const QString &text : lines) {
        const auto match = line.match(text.trimmed());
        if (match.hasMatch())
            devices.append({match.captured(1), match.captured(2).trimmed()});
    }
    return devices;
}

Capabilities parseCapabilities(const QString &helpText)
{
    Capabilities capabilities;
    // "    --mode Color|Gray|Lineart [Color]"
    static const QRegularExpression mode(QStringLiteral("^\\s*--mode\\s+([^\\s\\[]+)"), QRegularExpression::MultilineOption);
    const auto modeMatch = mode.match(helpText);
    if (modeMatch.hasMatch())
        capabilities.modes = modeMatch.captured(1).split(QLatin1Char('|'), Qt::SkipEmptyParts);

    // "    --resolution 75..1200dpi (in steps of 1) [75]" or "--resolution 100|200|300dpi [200]"
    static const QRegularExpression resolution(QStringLiteral("^\\s*--resolution\\s+([^\\s\\[]+)"), QRegularExpression::MultilineOption);
    const auto resolutionMatch = resolution.match(helpText);
    if (resolutionMatch.hasMatch()) {
        QString spec = resolutionMatch.captured(1);
        spec.remove(QStringLiteral("dpi"));
        if (spec.contains(QLatin1String(".."))) {
            const QStringList ends = spec.split(QStringLiteral(".."));
            const int low = ends.value(0).toInt();
            const int high = ends.value(1).toInt();
            if (low > 0 && high >= low) {
                // a range is a free choice: the usual steps inside it, and its ends
                capabilities.resolutions.append(low);
                for (const int usual : {75, 100, 150, 200, 300, 400, 600, 1200}) {
                    if (usual > low && usual < high)
                        capabilities.resolutions.append(usual);
                }
                if (high != low)
                    capabilities.resolutions.append(high);
            }
        } else {
            for (const QString &value : spec.split(QLatin1Char('|'), Qt::SkipEmptyParts)) {
                if (value.toInt() > 0)
                    capabilities.resolutions.append(value.toInt());
            }
        }
        std::sort(capabilities.resolutions.begin(), capabilities.resolutions.end());
    }
    return capabilities;
}

QString pickMode(const Capabilities &capabilities, bool color)
{
    const QStringList wanted = color ? QStringList{QStringLiteral("color")}
                                     : QStringList{QStringLiteral("gray"), QStringLiteral("grey"), QStringLiteral("grayscale")};
    for (const QString &mode : capabilities.modes) {
        if (wanted.contains(mode.toLower()))
            return mode;
    }
    return {};
}

int pickResolution(const Capabilities &capabilities, int wanted)
{
    if (capabilities.resolutions.isEmpty())
        return 0;
    int best = capabilities.resolutions.first();
    for (const int dpi : capabilities.resolutions) {
        if (std::abs(dpi - wanted) < std::abs(best - wanted))
            best = dpi;
    }
    return best;
}

QStringList scanArguments(const QString &device, int resolution, const QString &mode)
{
    QStringList arguments{QStringLiteral("-d"), device};
    if (resolution > 0)
        arguments << QStringLiteral("--resolution") << QString::number(resolution);
    if (!mode.isEmpty())
        arguments << QStringLiteral("--mode") << mode;
    arguments << QStringLiteral("--format=png");
    return arguments;
}

QString friendlyError(const QString &output)
{
    const QString text = output.toLower();
    if (text.contains(QLatin1String("device busy")))
        return i18nc("@info", "The scanner is busy. Try again in a moment.");
    if (text.contains(QLatin1String("out of documents")) || text.contains(QLatin1String("feeder")))
        return i18nc("@info", "Put a page in the scanner, then try again.");
    if (text.contains(QLatin1String("cancelled")) || text.contains(QLatin1String("canceled")))
        return i18nc("@info", "The scan was canceled.");
    if (text.contains(QLatin1String("invalid argument")))
        return i18nc("@info", "The scanner didn't accept those settings. Try another resolution.");
    if (text.contains(QLatin1String("i/o error")) || text.contains(QLatin1String("error during device i/o"))
        || text.contains(QLatin1String("no such file")) || text.contains(QLatin1String("unable to open")))
        return i18nc("@info", "The scanner stopped answering. Check that it is on and connected.");
    if (text.contains(QLatin1String("no scanner")))
        return i18nc("@info", "No scanner found.");
    return i18nc("@info", "The scan didn't work.");
}
}
