// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

#include "scandocument.h"

#include <KLocalizedString>
#include <QDateTime>
#include <QFile>
#include <QFileInfo>
#include <QPageSize>
#include <QPainter>
#include <QPdfWriter>

namespace
{
constexpr double mmPerInch = 25.4;
constexpr int jpegQuality = 90;
constexpr int defaultDpi = 150;
}

ScanDocument::ScanDocument(QObject *parent)
    : QObject(parent)
{
}

bool ScanDocument::addPage(const QImage &image, int dpi)
{
    if (image.isNull() || !m_dir.isValid())
        return false;
    QImage page = image;
    const int resolution = dpi > 0 ? dpi : defaultDpi;
    // dots per metre, what PNG and the PDF writer read the size from
    const int perMeter = qRound(resolution / mmPerInch * 1000.0);
    page.setDotsPerMeterX(perMeter);
    page.setDotsPerMeterY(perMeter);
    const QString file = m_dir.filePath(QStringLiteral("page-%1.png").arg(++m_serial));
    if (!page.save(file, "PNG"))
        return false;
    m_pages << file;
    Q_EMIT pagesChanged();
    return true;
}

void ScanDocument::removePage(int index)
{
    if (index < 0 || index >= m_pages.size())
        return;
    QFile::remove(m_pages.takeAt(index));
    Q_EMIT pagesChanged();
}

void ScanDocument::movePage(int from, int to)
{
    if (from < 0 || from >= m_pages.size() || to < 0 || to >= m_pages.size() || from == to)
        return;
    m_pages.move(from, to);
    Q_EMIT pagesChanged();
}

void ScanDocument::clear()
{
    if (m_pages.isEmpty())
        return;
    for (const QString &page : std::as_const(m_pages))
        QFile::remove(page);
    m_pages.clear();
    Q_EMIT pagesChanged();
}

QString ScanDocument::normalizedFormat(const QString &format)
{
    const QString lower = format.toLower();
    if (lower == QLatin1String("jpeg") || lower == QLatin1String("jpg"))
        return QStringLiteral("jpg");
    if (lower == QLatin1String("png"))
        return QStringLiteral("png");
    return QStringLiteral("pdf");
}

QString ScanDocument::suggestedName(const QString &format, const QDateTime &when)
{
    return QStringLiteral("scan-%1.%2").arg(when.toString(QStringLiteral("yyyy-MM-dd-HHmm")), normalizedFormat(format));
}

bool ScanDocument::writePdf(const QString &path)
{
    QPdfWriter writer(path);
    writer.setCreator(QStringLiteral("Rift Scan"));
    writer.setPdfVersion(QPagedPaintDevice::PdfVersion_1_6);
    QPainter painter;
    bool first = true;
    for (const QString &file : std::as_const(m_pages)) {
        const QImage image(file);
        if (image.isNull()) {
            m_error = i18nc("@info", "A scanned page could not be read back.");
            return false;
        }
        const double dpiX = image.dotsPerMeterX() > 0 ? image.dotsPerMeterX() * mmPerInch / 1000.0 : defaultDpi;
        const QSizeF sizeMm(image.width() / dpiX * mmPerInch, image.height() / dpiX * mmPerInch);
        writer.setResolution(qRound(dpiX));
        writer.setPageLayout(QPageLayout(QPageSize(sizeMm, QPageSize::Millimeter), QPageLayout::Portrait, QMarginsF(0, 0, 0, 0)));
        if (first) {
            if (!painter.begin(&writer)) {
                m_error = i18nc("@info", "The PDF could not be written.");
                return false;
            }
            first = false;
        } else {
            writer.newPage();
        }
        painter.drawImage(QRect(QPoint(0, 0), QSize(writer.width(), writer.height())), image);
    }
    painter.end();
    return !first;
}

QStringList ScanDocument::save(const QString &path, const QString &format)
{
    m_error.clear();
    if (m_pages.isEmpty()) {
        m_error = i18nc("@info", "There is nothing to save yet. Scan a page first.");
        return {};
    }
    const QString kind = normalizedFormat(format);
    QStringList written;
    if (kind == QLatin1String("pdf")) {
        // written beside, then renamed: a full disk leaves no half PDF behind
        const QString part = path + QStringLiteral(".part");
        if (!writePdf(part)) {
            QFile::remove(part);
            if (m_error.isEmpty())
                m_error = i18nc("@info", "The PDF could not be written.");
            return {};
        }
        QFile::remove(path);
        if (!QFile::rename(part, path)) {
            QFile::remove(part);
            m_error = i18nc("@info", "The file could not be saved there.");
            return {};
        }
        return {path};
    }
    const QFileInfo info(path);
    for (int i = 0; i < m_pages.size(); ++i) {
        const QString target = m_pages.size() == 1
            ? path
            : info.dir().filePath(info.completeBaseName() + QStringLiteral("-%1.").arg(i + 1) + info.suffix());
        QImage image(m_pages.at(i));
        const bool ok = kind == QLatin1String("jpg") ? image.convertToFormat(QImage::Format_RGB32).save(target, "JPG", jpegQuality)
                                                    : image.save(target, "PNG");
        if (!ok) {
            m_error = i18nc("@info", "The file could not be saved there.");
            return {};
        }
        written << target;
    }
    return written;
}
