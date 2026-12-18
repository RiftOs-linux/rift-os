/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

// The QML pages of a window (Home in every tab, This PC, the dialogs) share
// one engine, and it goes with the last of them.

#include "rift/jobs/quickhost.h"

#include <QPointer>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWidget>
#include <QTest>

class RiftQuickHostTest : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void pagesShareOneEngine();
    void engineGoesWithTheLastPage();
};

void RiftQuickHostTest::pagesShareOneEngine()
{
    QQuickWidget *home = Rift::Jobs::quickPage(QStringLiteral("HomePage"));
    QQuickWidget *errors = Rift::Jobs::quickPage(QStringLiteral("ErrorPage"));
    QVERIFY(home->rootObject());
    QVERIFY(errors->rootObject());
    QCOMPARE(home->engine(), errors->engine());
    delete home;
    delete errors;
}

void RiftQuickHostTest::engineGoesWithTheLastPage()
{
    QQuickWidget *first = Rift::Jobs::quickPage(QStringLiteral("HomePage"));
    QQuickWidget *second = Rift::Jobs::quickPage(QStringLiteral("HomePage"));
    QPointer<QQmlEngine> engine = first->engine();
    delete first;
    QCoreApplication::sendPostedEvents(nullptr, QEvent::DeferredDelete);
    QVERIFY(engine);
    QVERIFY(second->rootObject());
    delete second;
    QTRY_VERIFY(!engine);

    // and the next page has an engine of its own again
    QQuickWidget *again = Rift::Jobs::quickPage(QStringLiteral("HomePage"));
    QVERIFY(again->rootObject());
    delete again;
}

QTEST_MAIN(RiftQuickHostTest)

#include "test_quickhost.moc"
