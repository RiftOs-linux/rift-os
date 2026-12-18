// org.rift.HyprShell on the session bus: what the keys bound in
// hyprland.conf ask the running shell for (rift-hypr-shell --toggle start).
//
// SPDX-License-Identifier: GPL-3.0-or-later

#pragma once

#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QObject>
#include <qqmlregistration.h>

class ShellBus : public QObject
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.rift.HyprShell")
    QML_ELEMENT
    QML_SINGLETON

public:
    static constexpr const char *service = "org.rift.HyprShell";
    static constexpr const char *path = "/Shell";

    // made by the shell's QML the first time it is used: only then is
    // anything there to answer the keys
    explicit ShellBus(QObject *parent = nullptr)
        : QObject(parent)
    {
        QDBusConnection session = QDBusConnection::sessionBus();
        session.registerObject(QString::fromLatin1(path), this, QDBusConnection::ExportAllSlots);
        // main() already holds the name (a second shell stops there); a
        // preview that loads the QML by itself takes it here
        if (session.interface() && !session.interface()->isServiceRegistered(QString::fromLatin1(service))
            && !session.registerService(QString::fromLatin1(service)))
            qWarning("rift-hypr-shell: org.rift.HyprShell is taken");
    }

public Q_SLOTS:
    void Toggle(const QString &what) { Q_EMIT toggle(what); }
    void Snap(const QString &direction) { Q_EMIT snap(direction); }
    void Desktop() { Q_EMIT desktop(); }
    void Task(int number) { Q_EMIT task(number); }
    void CloseDesktop() { Q_EMIT closeDesktop(); }
    // the Minimize button of a Rift title bar (Hyprland ignores the
    // client's own minimize request)
    void Minimize(qlonglong pid, const QString &title) { Q_EMIT minimize(pid, title); }
    // the volume, microphone and brightness keys: show the level
    void Osd(const QString &what) { Q_EMIT osd(what); }

Q_SIGNALS:
    void toggle(const QString &what);
    void snap(const QString &direction);
    void desktop();
    void task(int number);
    void closeDesktop();
    void minimize(qlonglong pid, const QString &title);
    void osd(const QString &what);
};
