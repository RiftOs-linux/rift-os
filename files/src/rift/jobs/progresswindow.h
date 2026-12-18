/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#pragma once

#include "dolphin_export.h"

#include <QWidget>

class QQuickWidget;
namespace Rift::Title
{
class TitleBar;
}

namespace Rift::Jobs
{

class JobsModel;

// The Rift progress window (explorer spec 3.13): 480 wide, on the window
// colour, the operations as stacked cards. Its title is the overall
// progress ("37% complete"), like Windows, so the taskbar says it too.
// "Fewer details" is remembered.
class DOLPHIN_EXPORT ProgressWindow : public QWidget
{
    Q_OBJECT
public:
    explicit ProgressWindow(JobsModel *model, QWidget *parent = nullptr);

    // Shows the window (raised, not stealing focus from the file window).
    void showOperations();
    bool details() const;
    // The row this window draws for itself when the decoration hides its own
    // (the Rift decoration hides it for every window of Files). Null when the
    // window manager's title bar is the one in use.
    Title::TitleBar *titleBar() const
    {
        return m_title;
    }

private Q_SLOTS:
    void updateTitle();

private:

    JobsModel *m_model;
    QQuickWidget *m_view;
    Title::TitleBar *m_title = nullptr;
};

}
