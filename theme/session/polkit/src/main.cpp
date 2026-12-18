// rift-polkit-agent: answers polkit for the signed-in session with the
// Rift admin prompt. Started by rift-polkit-agent.service.
#include "listener.h"

#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QGuiApplication>

#include <cstdio>

int main(int argc, char **argv)
{
    QGuiApplication::setDesktopSettingsAware(true);
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("rift-polkit-agent"));
    app.setQuitOnLastWindowClosed(false);

    // polkit takes one agent per session; the bus name keeps a second copy
    // of this one from even trying
    QDBusConnection bus = QDBusConnection::sessionBus();
    if (!bus.registerService(QStringLiteral("org.rift.PolkitAgent"))) {
        std::fprintf(stderr, "rift-polkit-agent: already running\n");
        return 0;
    }

    Listener listener;
    QString error;
    if (!listener.registerAgent(&error)) {
        std::fprintf(stderr, "rift-polkit-agent: polkit refused the agent: %s\n", qPrintable(error));
        return 1;
    }
    return app.exec();
}
