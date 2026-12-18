// rift-hypr-shell: the Rift taskbar, Start, quick settings, notifications
// and wallpaper on Hyprland. Plasma's own shell cannot run there, so this
// host loads the same Rift views (from the installed applets) into
// layer-shell windows and feeds them from Hyprland instead of KWin.
//
//   rift-hypr-shell                     run the shell
//   rift-hypr-shell --toggle WHAT       start, search, quick, centre, quicklinks
//   rift-hypr-shell --snap DIR          left, right, up, down (Win+arrows)
//   rift-hypr-shell --desktop           Win+D
//   rift-hypr-shell --task N            Win+1...9
//   rift-hypr-shell --launch ID         start an app by its desktop id
//   rift-hypr-shell --close-desktop     Win+Ctrl+F4
//   rift-hypr-shell --osd WHAT          volume, microphone, brightness
//
// SPDX-License-Identifier: GPL-3.0-or-later

#include "shellbus.h"
#include "stdioguard.h"

#include <KIO/ApplicationLauncherJob>
#include <KLocalizedQmlContext>
#include <KService>

#include <notificationmanager/server.h>

#include <QCommandLineParser>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusMessage>
#include <QDBusReply>
#include <QDir>
#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QStandardPaths>
#include <QUrl>

namespace
{
int callShell(const QString &method, const QVariantList &args)
{
    QDBusMessage call = QDBusMessage::createMethodCall(QString::fromLatin1(ShellBus::service),
                                                       QString::fromLatin1(ShellBus::path),
                                                       QStringLiteral("org.rift.HyprShell"), method);
    call.setArguments(args);
    const QDBusMessage reply = QDBusConnection::sessionBus().call(call, QDBus::Block, 2000);
    if (reply.type() == QDBusMessage::ErrorMessage) {
        qWarning("rift-hypr-shell: the shell is not running (%s)", qPrintable(reply.errorMessage()));
        return 1;
    }
    return 0;
}

int launch(QGuiApplication &app, const QString &desktopId)
{
    QString name = desktopId;
    if (name.endsWith(QLatin1String(".desktop")))
        name.chop(8);
    const KService::Ptr service = KService::serviceByDesktopName(name);
    if (!service) {
        qWarning("rift-hypr-shell: no app %s", qPrintable(desktopId));
        return 1;
    }
    auto *job = new KIO::ApplicationLauncherJob(service);
    int code = 0;
    QObject::connect(job, &KJob::result, &app, [&code, &app](KJob *j) {
        code = j->error() ? 1 : 0;
        app.quit();
    });
    job->start();
    app.exec();
    return code;
}
}

int main(int argc, char **argv)
{
    // apps started from here inherit these; a closed one stops Electron apps
    RiftStdio::mend();
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("rift-hypr-shell"));
    app.setDesktopFileName(QStringLiteral("org.rift.hyprshell"));
    app.setQuitOnLastWindowClosed(false);

    QCommandLineParser parser;
    parser.addHelpOption();
    const QCommandLineOption toggle(QStringLiteral("toggle"), QStringLiteral("Open or close a part of the shell."), QStringLiteral("what"));
    const QCommandLineOption snap(QStringLiteral("snap"), QStringLiteral("Snap the active window."), QStringLiteral("direction"));
    const QCommandLineOption desktop(QStringLiteral("desktop"), QStringLiteral("Show the desktop, or the windows again."));
    const QCommandLineOption task(QStringLiteral("task"), QStringLiteral("Open the app at this place on the taskbar."), QStringLiteral("number"));
    const QCommandLineOption launchOption(QStringLiteral("launch"), QStringLiteral("Start an app."), QStringLiteral("desktop id"));
    const QCommandLineOption closeDesktop(QStringLiteral("close-desktop"), QStringLiteral("Close the desktop in use."));
    const QCommandLineOption osd(QStringLiteral("osd"), QStringLiteral("Show the level of the volume, microphone or brightness."), QStringLiteral("what"));
    // the shell's QML from another folder (tests, previews)
    const QCommandLineOption qml(QStringLiteral("qml"), QStringLiteral("Load this file instead of the shell."), QStringLiteral("file"));
    parser.addOptions({toggle, snap, desktop, task, launchOption, closeDesktop, osd, qml});
    parser.process(app);

    if (parser.isSet(toggle))
        return callShell(QStringLiteral("Toggle"), {parser.value(toggle)});
    if (parser.isSet(snap))
        return callShell(QStringLiteral("Snap"), {parser.value(snap)});
    if (parser.isSet(desktop))
        return callShell(QStringLiteral("Desktop"), {});
    if (parser.isSet(task))
        return callShell(QStringLiteral("Task"), {parser.value(task).toInt()});
    if (parser.isSet(closeDesktop))
        return callShell(QStringLiteral("CloseDesktop"), {});
    if (parser.isSet(osd))
        return callShell(QStringLiteral("Osd"), {parser.value(osd)});
    if (parser.isSet(launchOption))
        return launch(app, parser.value(launchOption));

    // One shell per session. The name is taken here, before anything is
    // drawn: asking "is it taken?" and taking it a second later, once the
    // QML had loaded, let two shells started together both pass, and the
    // screen then had two taskbars stacked at the bottom.
    QDBusConnection session = QDBusConnection::sessionBus();
    if (session.isConnected()) {
        const QDBusReply<QDBusConnectionInterface::RegisterServiceReply> taken = session.interface()->registerService(
            QString::fromLatin1(ShellBus::service), QDBusConnectionInterface::DontQueueService,
            QDBusConnectionInterface::DontAllowReplacement);
        if (!taken.isValid() || taken.value() != QDBusConnectionInterface::ServiceRegistered) {
            qWarning("rift-hypr-shell: already running");
            return 0;
        }
    }

    // the notifications of every app come to this shell
    NotificationManager::Server::self().init();

    QQmlApplicationEngine engine;
    KLocalization::setupLocalizedContext(&engine);
    QObject::connect(&engine, &QQmlApplicationEngine::objectCreationFailed, &app, [] {
        QCoreApplication::exit(1);
    }, Qt::QueuedConnection);
    if (parser.isSet(qml))
        engine.load(QUrl::fromUserInput(parser.value(qml), QDir::currentPath()));
    else
        engine.loadFromModule("org.rift.hypr", "Shell");
    return app.exec();
}
