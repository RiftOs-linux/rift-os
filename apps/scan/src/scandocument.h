// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

// The pages scanned so far, kept as pictures in a folder of their own, and
// what becomes of them: one PDF with every page, or one picture a page.
#pragma once

#include <QImage>
#include <QObject>
#include <QStringList>
#include <QTemporaryDir>

class ScanDocument : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QStringList pages READ pages NOTIFY pagesChanged)
    Q_PROPERTY(int count READ count NOTIFY pagesChanged)

public:
    explicit ScanDocument(QObject *parent = nullptr);

    QStringList pages() const { return m_pages; }
    int count() const { return int(m_pages.size()); }

    // keeps the picture as the next page; its dots per inch go with it
    bool addPage(const QImage &image, int dpi);
    Q_INVOKABLE void removePage(int index);
    Q_INVOKABLE void movePage(int from, int to);
    Q_INVOKABLE void clear();

    // "pdf", "jpg" or "png". A PDF holds every page; a picture format
    // writes one file a page, "name-1.jpg", "name-2.jpg", and the plain
    // name when there is a single page. Returns the files written, empty
    // when it failed (see error()).
    QStringList save(const QString &path, const QString &format);
    QString error() const { return m_error; }

    // "scan-2026-11-25-1432.pdf"
    static QString suggestedName(const QString &format, const QDateTime &when);
    static QString normalizedFormat(const QString &format);

Q_SIGNALS:
    void pagesChanged();

private:
    bool writePdf(const QString &path);

    QTemporaryDir m_dir;
    QStringList m_pages;
    QString m_error;
    int m_serial = 0;
};
