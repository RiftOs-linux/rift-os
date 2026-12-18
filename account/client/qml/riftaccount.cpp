// SPDX-License-Identifier: GPL-3.0-or-later
#include "riftaccount.h"

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QFile>
#include <QJsonDocument>

namespace {
const QString service = QStringLiteral("org.rift.Account1");
const QString path = QStringLiteral("/org/rift/Account1");
const QString iface = QStringLiteral("org.rift.Account1");

// Sign-in waits on the browser for up to ten minutes; everything else is quick.
constexpr int signInTimeout = 31 * 60 * 1000;
constexpr int callTimeout = 60 * 1000;

bool previewEnabled()
{
    return qEnvironmentVariable("RIFT_ACCOUNT_PREVIEW") == QLatin1String("1")
        || QFile::exists(QStringLiteral("/etc/rift/account-preview"));
}

QVariantList parseList(const QString &json)
{
    return QJsonDocument::fromJson(json.toUtf8()).toVariant().toList();
}
}

RiftAccount::RiftAccount(QObject *parent)
    : QObject(parent)
    , m_available(previewEnabled())
{
}

QVariantMap RiftAccount::parseState(const QString &json)
{
    return QJsonDocument::fromJson(json.toUtf8()).toVariant().toMap();
}

QUrl RiftAccount::picture() const
{
    // The file name changes with each new picture, so caches never show an old one.
    return QUrl(m_state.value(QStringLiteral("picture")).toString());
}

void RiftAccount::connectSignal()
{
    if (m_connected)
        return;
    m_connected = QDBusConnection::sessionBus().connect(service, path, iface, QStringLiteral("Changed"), this,
                                                       SLOT(refresh()));
}

void RiftAccount::call(const QString &method, const QVariantList &args, Done done)
{
    if (!m_available)
        return;
    connectSignal();
    auto msg = QDBusMessage::createMethodCall(service, path, iface, method);
    msg.setArguments(args);
    const int timeout = method == QLatin1String("SignIn") || method == QLatin1String("KeepSettings") ? signInTimeout : callTimeout;
    auto *watcher = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(msg, timeout), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this, watcher, method, done] {
        watcher->deleteLater();
        const QDBusMessage reply = watcher->reply();
        if (reply.type() == QDBusMessage::ErrorMessage) {
            const QString code = reply.errorName() == QLatin1String("org.freedesktop.DBus.Error.ServiceUnknown")
                ? QStringLiteral("no_service")
                : reply.errorMessage();
            // RefreshProfile and CommunityTicket run in the background: offline/signed-out is not an error to show
            if (method != QLatin1String("RefreshProfile") && method != QLatin1String("CommunityTicket"))
                Q_EMIT actionFailed(method, code);
            if (done)
                done(QString());
            return;
        }
        if (done)
            done(reply.arguments().isEmpty() ? QString() : reply.arguments().constFirst().toString());
    });
}

void RiftAccount::refresh()
{
    call(QStringLiteral("State"), {}, [this](const QString &json) {
        if (json.isEmpty())
            return;
        const QVariantMap next = parseState(json);
        if (next == m_state && m_loaded)
            return;
        const bool wasConnecting = !m_state.value(QStringLiteral("stage")).toString().isEmpty()
            || m_state.value(QStringLiteral("choose")).toBool();
        m_state = next;
        if (wasConnecting && stage().isEmpty() && !choosePending() && signedIn() && error().isEmpty())
            m_justConnected = true;
        else if (!signedIn())
            m_justConnected = false;
        m_loaded = true;
        Q_EMIT stateChanged();
    });
}

void RiftAccount::refreshBadges()
{
    // the answer comes back through Changed, which calls refresh()
    call(QStringLiteral("RefreshProfile"), {});
}

QUrl RiftAccount::manageUrl() const
{
    const QString server = m_state.value(QStringLiteral("server")).toString();
    return QUrl(server.startsWith(QLatin1String("https://")) ? server : QStringLiteral("https://account.rift.example"));
}

void RiftAccount::keepSettings(const QString &from)
{
    call(QStringLiteral("KeepSettings"), {from});
}

void RiftAccount::dismissConnected()
{
    if (!m_justConnected)
        return;
    m_justConnected = false;
    Q_EMIT stateChanged();
}

void RiftAccount::signIn(bool createAccount)
{
    call(QStringLiteral("SignIn"), {createAccount});
}

void RiftAccount::cancelSignIn()
{
    call(QStringLiteral("CancelSignIn"), {});
}

void RiftAccount::signOut(bool restoreProfile)
{
    call(QStringLiteral("SignOut"), {restoreProfile});
}

void RiftAccount::syncNow()
{
    if (m_syncing)
        return;
    m_syncing = true;
    Q_EMIT syncingChanged();
    call(QStringLiteral("SyncNow"), {}, [this](const QString &) {
        m_syncing = false;
        Q_EMIT syncingChanged();
    });
}

void RiftAccount::loadDevices()
{
    m_devicesLoading = true;
    Q_EMIT devicesChanged();
    call(QStringLiteral("Devices"), {}, [this](const QString &json) {
        m_devicesLoading = false;
        if (!json.isEmpty())
            m_devices = parseList(json);
        Q_EMIT devicesChanged();
    });
}

void RiftAccount::removeDevice(const QString &id)
{
    call(QStringLiteral("RemoveDevice"), {id}, [this](const QString &) { loadDevices(); });
}

void RiftAccount::setSync(const QString &category, bool on)
{
    call(QStringLiteral("SetSync"), {category, on});
}

void RiftAccount::setProfileMode(const QString &mode)
{
    call(QStringLiteral("SetProfileMode"), {mode});
}

void RiftAccount::setDisplayName(const QString &name)
{
    call(QStringLiteral("SetDisplayName"), {name.trimmed()});
}

void RiftAccount::uploadPicture(const QUrl &file)
{
    call(QStringLiteral("UploadPicture"), {file.toLocalFile()});
}

void RiftAccount::loadLibrary()
{
    call(QStringLiteral("Library"), {}, [this](const QString &json) {
        if (json.isEmpty())
            return;
        m_library = parseList(json);
        Q_EMIT libraryChanged();
    });
}

void RiftAccount::requestCommunityTicket(const QString &state)
{
    if (!m_available || state.isEmpty()) {
        Q_EMIT communityTicketReady(QString());
        return;
    }
    call(QStringLiteral("CommunityTicket"), {state}, [this](const QString &ticket) {
        Q_EMIT communityTicketReady(ticket);
    });
}
