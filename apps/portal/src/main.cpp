/*
 * SPDX-FileCopyrightText: 2016 Red Hat Inc
 *
 * SPDX-License-Identifier: LGPL-2.0-or-later
 *
 * SPDX-FileCopyrightText: 2016 Jan Grulich <jgrulich@redhat.com>
 */

#include <QApplication>
#include <QCommandLineParser>
#include <QDBusConnection>
#include <QDBusConnectionInterface>

#include <KAboutData>
#include <KCrash>
#include <KLocalizedString>

#include "debug.h"
#include "desktopportal.h"
#include "rift/sharesessions.h"

#include <rift-apps-version.h>

#include <signal.h>

#if RIFT_PORTAL_PICKER
#include <QtQml/QQmlExtensionPlugin>
// Rift: the share picker is a static QML module linked in
Q_IMPORT_QML_PLUGIN(org_rift_portal_pickerPlugin)
#endif

using namespace Qt::StringLiterals;

int main(int argc, char *argv[])
{
    // Do not try to reconnect to the compositor as KWayland can't handle that
    // Reconsider enabling when we do not use KWayland anymore
    qunsetenv("QT_WAYLAND_RECONNECT");
    QCoreApplication::setAttribute(Qt::AA_DisableSessionManager);
    QApplication a(argc, argv);
    a.setQuitOnLastWindowClosed(false);
    a.setQuitLockEnabled(false);

    // Guard against an app closing the reading end when the clipboard portal writes current clipboard contents
    signal(SIGPIPE, SIG_IGN);

    QCommandLineParser parser;
    QCommandLineOption replaceOption(u"replace"_s, u"Replace running instance"_s);
    parser.addOption(replaceOption);

    // Rift: its own name, so it runs next to the desktop's backend
    KAboutData about(QStringLiteral("xdg-desktop-portal-rift"),
                     i18nc("@title the part of the system that shares the screen", "Screen sharing"),
                     QStringLiteral(RIFT_APPS_VERSION));
    about.setDesktopFileName(QStringLiteral("org.freedesktop.impl.portal.desktop.rift"));
    about.setupCommandLine(&parser);
    KAboutData::setApplicationData(about);

    parser.process(a);
    about.processCommandLine(&parser);

    KCrash::initialize();

    const auto dbusQueueOption = parser.isSet(replaceOption) ? QDBusConnectionInterface::ReplaceExistingService : QDBusConnectionInterface::DontQueueService;

    QDBusConnection sessionBus = QDBusConnection::sessionBus();
    if (sessionBus.interface()->registerService(u"org.freedesktop.impl.portal.desktop.rift"_s, dbusQueueOption, QDBusConnectionInterface::AllowReplacement)) {
        DesktopPortal *desktopPortal = new DesktopPortal(&a);
        if (sessionBus.registerObject(QStringLiteral("/org/freedesktop/portal/desktop"), desktopPortal, QDBusConnection::ExportAdaptors)) {
            qCDebug(XdgDesktopPortalKde) << "Desktop portal registered successfully";
        } else {
            qCDebug(XdgDesktopPortalKde) << "Failed to register desktop portal";
        }
        // Rift: what is shared, for the sharing indicator
        if (!Rift::ShareSessions::instance()->exportOn(sessionBus)) {
            qCWarning(XdgDesktopPortalKde) << "Failed to export the list of shared screens";
        }
    } else {
        qCDebug(XdgDesktopPortalKde) << "Failed to register org.freedesktop.impl.portal.desktop.rift service";
        return 1;
    }

    return a.exec();
}
