/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#include "progresswindow.h"

#include "askuserlogic.h"
#include "jobsmodel.h"
#include "quickhost.h"
#include "titlebar/titlebar.h"
#include "ui/showcase.h"

#include <KConfigGroup>
#include <KLocalizedString>
#include <KSharedConfig>

#include <QQuickItem>
#include <QQuickWidget>
#include <QTabBar>
#include <QVBoxLayout>

#include <cmath>

namespace Rift::Jobs
{

namespace
{
constexpr int windowWidth = 480;

KConfigGroup stateGroup()
{
    return KSharedConfig::openStateConfig()->group(QStringLiteral("Rift Progress"));
}
}

ProgressWindow::ProgressWindow(JobsModel *model, QWidget *parent)
    // a window like any other: a title, minimize and close (the card of a copy
    // to a USB stick had neither)
    : QWidget(parent, Qt::Window | Qt::WindowTitleHint | Qt::WindowSystemMenuHint | Qt::WindowMinimizeButtonHint | Qt::WindowCloseButtonHint)
    , m_model(model)
{
    setObjectName(QStringLiteral("RiftProgressWindow"));
    setAttribute(Qt::WA_ShowWithoutActivating);
    auto *layout = new QVBoxLayout(this);
    layout->setContentsMargins(0, 0, 0, 0);
    layout->setSpacing(0);
    // A window whose size is the size of its cards: the window manager neither
    // tiles nor maximizes a fixed window (Super+arrow used to stretch it into a
    // see-through sheet with the cards in a corner), and the window colour is
    // painted under everything, so no size can ever show the desktop through.
    layout->setSizeConstraint(QLayout::SetFixedSize);
    setAutoFillBackground(true);
    setBackgroundRole(QPalette::Window);
    // The decoration hides its title bar for every window of Files, because the
    // main window draws its own row. This window has no row, so without one it
    // could not be moved, minimized or closed. Under another decoration (or
    // Hyprland's plugin) the window manager draws the bar and this stays out.
    if (Title::TitleBar::decorationHidesTitleBar()) {
        m_title = new Title::TitleBar(this);
        m_title->setOwnTitleBar(true);
        m_title->setMaximizeAllowed(false);
        layout->addWidget(m_title);
    }
    m_view = quickPage(QStringLiteral("ProgressPage"),
                       {{QStringLiteral("model"), QVariant::fromValue<QObject *>(model)},
                        {QStringLiteral("details"), stateGroup().readEntry("Details", true)}},
                       this);
    layout->addWidget(m_view);
    fitToPage(m_view, windowWidth, this);
    if (QQuickItem *root = m_view->rootObject()) {
        // updateTitle() also remembers the details choice.
        connect(root, SIGNAL(detailsToggled(bool)), this, SLOT(updateTitle()));
    }
    connect(model, &JobsModel::overallChanged, this, &ProgressWindow::updateTitle);
    updateTitle();
}

bool ProgressWindow::details() const
{
    QQuickItem *root = m_view->rootObject();
    return root ? root->property("details").toBool() : true;
}

void ProgressWindow::updateTitle()
{
    stateGroup().writeEntry("Details", details());
    const QString title = i18nc("@title:window progress of file operations", "%1% complete", m_model->overallPercent());
    setWindowTitle(title);
    if (m_title) {
        m_title->setCaption(title);
    }
}

void ProgressWindow::showOperations()
{
    if (!isVisible()) {
        show();
    }
    raise();
}

}

RIFT_SHOWCASE(progressWindow, "ProgressWindow", "Copy progress with two stacked operations")
{
    using Rift::Jobs::JobsModel;
    auto *model = new JobsModel;
    JobsModel::Row copy;
    copy.op = Rift::Jobs::Operation::Copy;
    copy.from = QUrl::fromLocalFile(QStringLiteral("/home/ann/Downloads"));
    copy.to = QUrl::fromLocalFile(QStringLiteral("/media/ann/USB Drive"));
    copy.itemsTotal = 1204;
    copy.itemsDone = 446;
    copy.bytesTotal = 4718592000ULL;
    copy.bytesDone = 1745879040ULL;
    copy.percent = 37;
    copy.canPause = true;
    copy.currentName = QStringLiteral("Holiday 2026 - 0418.jpg");
    for (int i = 0; i < 120; ++i) {
        const double wave = 100.0 + 18.0 * std::sin(i / 6.0) + 9.0 * std::sin(i / 2.3);
        copy.fixedHistory.append(wave * 1024 * 1024 * qMin(1.0, i / 12.0));
    }
    copy.fixedSpeed = 112.0 * 1024 * 1024;
    copy.fixedRemaining = 27000;
    model->addRow(copy);
    JobsModel::Row move;
    move.op = Rift::Jobs::Operation::Move;
    move.from = QUrl::fromLocalFile(QStringLiteral("/home/ann/Pictures"));
    move.to = QUrl::fromLocalFile(QStringLiteral("/home/ann/Documents"));
    move.itemsTotal = 3;
    move.percent = 12;
    move.canPause = true;
    move.currentName = QStringLiteral("report.pdf");
    move.error = QStringLiteral("You don't have permission to copy to this folder.");
    move.errorMultiple = true;
    move.errorAnswer = [](const Rift::Jobs::SkipAnswer &) { };
    model->addRow(move);
    auto *window = new Rift::Jobs::ProgressWindow(model, nullptr);
    model->setParent(window);
    // In the harness the window is the content of its frame.
    window->setWindowFlags(Qt::Widget);
    window->setParent(parent);
    return window;
}

RIFT_SHOWCASE(progressFinishing, "ProgressWindowFinishing", "A copy to a USB drive waiting for the drive")
{
    using Rift::Jobs::JobsModel;
    auto *model = new JobsModel;
    JobsModel::Row copy;
    copy.op = Rift::Jobs::Operation::Copy;
    copy.from = QUrl::fromLocalFile(QStringLiteral("/home/ann/Videos"));
    copy.to = QUrl::fromLocalFile(QStringLiteral("/media/ann/USB Drive"));
    copy.itemsTotal = 3;
    copy.itemsDone = 3;
    copy.bytesTotal = 2147483648ULL;
    copy.bytesDone = 2147483648ULL;
    copy.percent = 96;
    copy.flushes = true;
    copy.finishing = true;
    copy.currentName = QStringLiteral("Wedding.mp4");
    for (int i = 0; i < 120; ++i) {
        copy.fixedHistory.append((i < 100 ? 38.0 : 21.0) * 1024 * 1024 * qMin(1.0, i / 12.0));
    }
    copy.fixedSpeed = 21.0 * 1024 * 1024;
    model->addRow(copy);
    auto *window = new Rift::Jobs::ProgressWindow(model, nullptr);
    model->setParent(window);
    window->setWindowFlags(Qt::Widget);
    window->setParent(parent);
    return window;
}
