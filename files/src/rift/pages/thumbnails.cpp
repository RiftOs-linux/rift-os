/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#include "thumbnails.h"

#include <KConfigGroup>
#include <KFileItem>
#include <KIO/PreviewJob>
#include <KIO/UDSEntry>
#include <KSharedConfig>

#include <QCoreApplication>
#include <QMimeDatabase>
#include <QPointer>

#include <sys/stat.h>

namespace Rift::Pages
{
namespace
{
class Response : public QQuickImageResponse
{
public:
    Response(const QUrl &url, const QSize &size)
    {
        // KIO jobs live on the GUI thread, and so does the answer: the
        // loader thread that made it may run no event loop of its own.
        moveToThread(qApp->thread());
        QMetaObject::invokeMethod(qApp, [this, url, size, guard = QPointer<Response>(this)] {
            if (!guard) {
                return;
            }
            const KConfigGroup g(KSharedConfig::openConfig(QStringLiteral("dolphinrc")), QStringLiteral("PreviewSettings"));
            const QStringList plugins = g.readEntry("Plugins", KIO::PreviewJob::defaultPlugins());
            auto *job = new KIO::PreviewJob(KFileItemList{ThumbnailProvider::itemFor(url)}, size.isValid() ? size : QSize(256, 256), &plugins);
            job->setScaleType(KIO::PreviewJob::Scaled);
            QObject::connect(job, &KIO::PreviewJob::gotPreview, this, [this](const KFileItem &, const QPixmap &pixmap) {
                m_image = pixmap.toImage();
            });
            QObject::connect(job, &KJob::result, this, [this] {
                Q_EMIT finished();
            });
        });
    }

    QQuickTextureFactory *textureFactory() const override
    {
        return QQuickTextureFactory::textureFactoryForImage(m_image);
    }

private:
    QImage m_image;
};
}

KFileItem ThumbnailProvider::itemFor(const QUrl &url)
{
    KIO::UDSEntry entry;
    entry.reserve(4);
    entry.fastInsert(KIO::UDSEntry::UDS_NAME, url.fileName());
    entry.fastInsert(KIO::UDSEntry::UDS_FILE_TYPE, S_IFREG);
    entry.fastInsert(KIO::UDSEntry::UDS_ACCESS, 0644);
    entry.fastInsert(KIO::UDSEntry::UDS_MIME_TYPE, QMimeDatabase().mimeTypeForFile(url.fileName(), QMimeDatabase::MatchExtension).name());
    return KFileItem(entry, url);
}

QQuickImageResponse *ThumbnailProvider::requestImageResponse(const QString &id, const QSize &requestedSize)
{
    return new Response(QUrl(id), requestedSize);
}
}
