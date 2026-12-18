// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

// rift-graphics, the graphics card panel. --performance and --fan open
// that page.

#include "rift-apps-version.h"

#include <KDBusService>
#include <KLocalizedContext>
#include <KLocalizedString>

#include <QGuiApplication>
#include <QIcon>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QWindow>

namespace
{
void deliver(QQmlApplicationEngine &engine, const QStringList &args)
{
    QObject *root = engine.rootObjects().value(0);
    if (!root)
        return;
    static const QStringList pages{QStringLiteral("--overview"), QStringLiteral("--performance"), QStringLiteral("--fan")};
    for (const QString &arg : args.mid(1)) {
        const int page = int(pages.indexOf(arg));
        if (page >= 0)
            QMetaObject::invokeMethod(root, "showPage", Q_ARG(QVariant, page));
    }
}
} // namespace

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(QStringLiteral("rift-graphics"));
    QGuiApplication::setOrganizationName(QStringLiteral("rift"));
    QGuiApplication::setOrganizationDomain(QStringLiteral("rift.org"));
    QGuiApplication::setApplicationVersion(QStringLiteral(RIFT_APPS_VERSION));
    KLocalizedString::setApplicationDomain(QByteArrayLiteral(TRANSLATION_DOMAIN));
    QGuiApplication::setApplicationDisplayName(i18n("Graphics Card"));
    QGuiApplication::setDesktopFileName(QStringLiteral("org.rift.graphics"));
    QGuiApplication::setWindowIcon(QIcon::fromTheme(QStringLiteral("org.rift.graphics")));

    KDBusService service(KDBusService::Unique | KDBusService::NoExitOnFailure);

    QQmlApplicationEngine engine;
    engine.rootContext()->setContextObject(new KLocalizedContext(&engine));
    engine.loadFromModule("org.rift.graphics", "Main");
    if (engine.rootObjects().isEmpty())
        return 1;
    deliver(engine, app.arguments());

    QObject::connect(&service, &KDBusService::activateRequested, &engine, [&engine](const QStringList &args, const QString &) {
        if (auto *window = qobject_cast<QWindow *>(engine.rootObjects().constFirst())) {
            window->show();
            window->raise();
            window->requestActivate();
        }
        deliver(engine, args);
    });

    return QGuiApplication::exec();
}
