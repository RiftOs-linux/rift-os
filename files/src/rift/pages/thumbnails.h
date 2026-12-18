/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#pragma once

#include "dolphin_export.h"

#include <KFileItem>
#include <QQuickAsyncImageProvider>

namespace Rift::Pages
{
// "image://riftthumb/<file url>": the thumbnail KIO makes for a file (a
// video's frame, a PDF's page), at the size the Image asks for. Every QML
// page of Files has it.
class DOLPHIN_EXPORT ThumbnailProvider : public QQuickAsyncImageProvider
{
public:
    static constexpr char16_t id[] = u"riftthumb";
    QQuickImageResponse *requestImageResponse(const QString &id, const QSize &requestedSize) override;

    // The item the preview job is given: its type from the file name and
    // its kind (a plain file) said up front. KFileItem(url) alone stats the
    // file and reads its first bytes to learn its type, on the thread that
    // draws the window; for a file on a network share or behind an
    // automount, that held Files for as long as the share took to answer.
    // The preview itself is made by KIO's own process.
    static KFileItem itemFor(const QUrl &url);
};
}
