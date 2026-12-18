// SPDX-License-Identifier: GPL-3.0-or-later
// RiftAccount against a stand-in for rift-accountd on a private session
// bus (the test runs under dbus-run-session).
#include <QDBusConnection>
#include <QSignalSpy>
#include <QTest>

#include "riftaccount.h"

class FakeService : public QObject
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.rift.Account1")

public:
    QString state = QStringLiteral(
        R"({"signedIn":true,"busy":false,"email":"ana@example.com","displayName":"Ana",)"
        R"("picture":"file:///tmp/p.png","deviceName":"Bureau","profileMode":"both",)"
        R"("sync":{"personalization":true,"apps":false},"lastSync":"2026-11-02T10:00:00Z","error":"",)"
        R"("badges":["beta-tester"]})");
    QStringList calls;

public Q_SLOTS:
    QString State() { return state; }
    QString Devices() { return QStringLiteral(R"([{"id":"a","name":"Bureau","this_device":true}])"); }
    void SetSync(const QString &category, bool on) { calls << QStringLiteral("SetSync %1 %2").arg(category).arg(on); }
    void SetProfileMode(const QString &mode) { calls << QStringLiteral("SetProfileMode ") + mode; }
    void KeepSettings(const QString &from) { calls << QStringLiteral("KeepSettings ") + from; }
    QString CommunityTicket(const QString &state)
    {
        calls << QStringLiteral("CommunityTicket ") + state;
        return QStringLiteral("rc1.payload.sig");
    }

Q_SIGNALS:
    void Changed();
};

class TestRiftAccount : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void initTestCase()
    {
        qputenv("RIFT_ACCOUNT_PREVIEW", "1");
        auto bus = QDBusConnection::sessionBus();
        QVERIFY(bus.registerService(QStringLiteral("org.rift.Account1")));
        QVERIFY(bus.registerObject(QStringLiteral("/org/rift/Account1"), &m_fake,
                                   QDBusConnection::ExportAllSlots | QDBusConnection::ExportAllSignals));
    }

    void parsesState()
    {
        const QVariantMap s = RiftAccount::parseState(m_fake.state);
        QCOMPARE(s.value(QStringLiteral("email")).toString(), QStringLiteral("ana@example.com"));
        QVERIFY(RiftAccount::parseState(QStringLiteral("not json")).isEmpty());
    }

    void loadsStateOnlyWhenAsked()
    {
        RiftAccount account;
        QVERIFY(account.available());
        QVERIFY(!account.loaded());
        QSignalSpy changed(&account, &RiftAccount::stateChanged);
        account.refresh();
        QVERIFY(changed.wait(2000));
        QVERIFY(account.signedIn());
        QCOMPARE(account.displayName(), QStringLiteral("Ana"));
        QCOMPARE(account.sync().value(QStringLiteral("apps")).toBool(), false);
        QCOMPARE(account.picture(), QUrl(QStringLiteral("file:///tmp/p.png")));
        // Rift Insider reads them to open the Beta and Dev channels
        QCOMPARE(account.badges(), QStringList{QStringLiteral("beta-tester")});
    }

    void followsTheChangedSignal()
    {
        RiftAccount account;
        QSignalSpy changed(&account, &RiftAccount::stateChanged);
        account.refresh();
        QVERIFY(changed.wait(2000));
        m_fake.state.replace(QStringLiteral("\"Ana\""), QStringLiteral("\"Ana T.\""));
        Q_EMIT m_fake.Changed();
        QVERIFY(changed.wait(2000));
        QCOMPARE(account.displayName(), QStringLiteral("Ana T."));
    }

    void sendsChoices()
    {
        RiftAccount account;
        account.setSync(QStringLiteral("apps"), true);
        account.setProfileMode(QStringLiteral("name"));
        QTRY_COMPARE(m_fake.calls.size(), 2);
        QCOMPARE(m_fake.calls.at(0), QStringLiteral("SetSync apps 1"));
        QCOMPARE(m_fake.calls.at(1), QStringLiteral("SetProfileMode name"));
    }

    void reportsFailures()
    {
        RiftAccount account;
        QSignalSpy failed(&account, &RiftAccount::actionFailed);
        account.syncNow();
        QVERIFY(account.syncing());
        QVERIFY(failed.wait(2000));
        QCOMPARE(failed.first().at(0).toString(), QStringLiteral("SyncNow"));
        QTRY_VERIFY(!account.syncing());
    }

    void saysWhenTheConnectionIsDone()
    {
        RiftAccount account;
        QSignalSpy changed(&account, &RiftAccount::stateChanged);
        m_fake.state = QStringLiteral(R"({"signedIn":true,"stage":"syncing","choose":false})");
        account.refresh();
        QVERIFY(changed.wait(2000));
        QCOMPARE(account.stage(), QStringLiteral("syncing"));
        QVERIFY(!account.justConnected());
        m_fake.state = QStringLiteral(R"({"signedIn":true,"stage":"","choose":true,"chooseDiffer":4})");
        Q_EMIT m_fake.Changed();
        QVERIFY(changed.wait(2000));
        QVERIFY(account.choosePending());
        QCOMPARE(account.chooseDiffer(), 4);
        QVERIFY2(!account.justConnected(), "still has to choose");
        account.keepSettings(QStringLiteral("pc"));
        QTRY_VERIFY(m_fake.calls.contains(QStringLiteral("KeepSettings pc")));
        m_fake.state = QStringLiteral(R"({"signedIn":true,"stage":"syncing","choose":false})");
        Q_EMIT m_fake.Changed();
        QVERIFY(changed.wait(2000));
        m_fake.state = QStringLiteral(R"({"signedIn":true,"stage":"","choose":false})");
        Q_EMIT m_fake.Changed();
        QVERIFY(changed.wait(2000));
        QVERIFY(account.justConnected());
        account.dismissConnected();
        QVERIFY(!account.justConnected());
    }

    void loadsDevices()
    {
        RiftAccount account;
        QSignalSpy spy(&account, &RiftAccount::devicesChanged);
        account.loadDevices();
        QTRY_COMPARE(account.devices().size(), 1);
        QVERIFY(!account.devicesLoading());
    }

    void requestsCommunityTicket()
    {
        RiftAccount account;
        QSignalSpy spy(&account, &RiftAccount::communityTicketReady);
        account.requestCommunityTicket(QStringLiteral("state-0123456789abcdef"));
        QVERIFY(spy.wait(2000));
        QCOMPARE(spy.first().at(0).toString(), QStringLiteral("rc1.payload.sig"));
        QVERIFY(m_fake.calls.contains(QStringLiteral("CommunityTicket state-0123456789abcdef")));
    }

private:
    FakeService m_fake;
};

QTEST_GUILESS_MAIN(TestRiftAccount)
#include "test_riftaccount.moc"
