// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

#include "scandocument.h"

#include <QtTest>

namespace
{
QImage sheet(int w, int h, const QColor &color)
{
    QImage image(w, h, QImage::Format_RGB32);
    image.fill(color);
    return image;
}
}

class TestScanDocument : public QObject
{
    Q_OBJECT
private Q_SLOTS:
    void pagesAreKeptMovedAndRemoved()
    {
        ScanDocument doc;
        QSignalSpy changed(&doc, &ScanDocument::pagesChanged);
        QVERIFY(doc.addPage(sheet(100, 140, Qt::red), 150));
        QVERIFY(doc.addPage(sheet(100, 140, Qt::blue), 150));
        QCOMPARE(doc.count(), 2);
        const QString first = doc.pages().at(0);
        doc.movePage(0, 1);
        QCOMPARE(doc.pages().at(1), first);
        doc.removePage(1);
        QVERIFY(!QFile::exists(first));
        QCOMPARE(doc.count(), 1);
        doc.clear();
        QCOMPARE(doc.count(), 0);
        QVERIFY(changed.count() >= 5);
        QVERIFY(!doc.addPage(QImage(), 150));
    }

    void oneFileHoldsEveryPageOfAPdf()
    {
        QTemporaryDir dir;
        ScanDocument doc;
        doc.addPage(sheet(300, 400, Qt::white), 150);
        doc.addPage(sheet(300, 400, Qt::lightGray), 150);
        doc.addPage(sheet(300, 400, Qt::gray), 150);
        const QString path = dir.filePath("out.pdf");
        const QStringList written = doc.save(path, "pdf");
        QCOMPARE(written, QStringList({path}));
        QFile pdf(path);
        QVERIFY(pdf.open(QIODevice::ReadOnly));
        const QByteArray bytes = pdf.readAll();
        QVERIFY(bytes.startsWith("%PDF-"));
        // one /Type /Page object a page (the tree is /Type /Pages)
        QCOMPARE(bytes.count("/Type /Page\n"), 3);
        QVERIFY(!QFile::exists(path + ".part"));
        // 300 px at 150 dpi is 2 in: 144 pt wide, 192 pt high
        // Qt writes the box with decimals: "/MediaBox [0 0 144.000000 192.000000]"
        static const QRegularExpression box(QStringLiteral("/MediaBox \\[0 0 ([0-9.]+) ([0-9.]+)\\]"));
        const auto match = box.match(QString::fromLatin1(bytes));
        QVERIFY2(match.hasMatch(), "a page box");
        QCOMPARE(qRound(match.captured(1).toDouble()), 144);
        QCOMPARE(qRound(match.captured(2).toDouble()), 192);
    }

    void picturesGetANumberOnlyWhenThereAreSeveral()
    {
        QTemporaryDir dir;
        ScanDocument doc;
        doc.addPage(sheet(60, 80, Qt::red), 75);
        QCOMPARE(doc.save(dir.filePath("a.jpg"), "jpg"), QStringList({dir.filePath("a.jpg")}));
        doc.addPage(sheet(60, 80, Qt::green), 75);
        const QStringList many = doc.save(dir.filePath("b.png"), "png");
        QCOMPARE(many, QStringList({dir.filePath("b-1.png"), dir.filePath("b-2.png")}));
        QVERIFY(QImage(many.at(1)).width() == 60);
    }

    void savingNothingSaysSo()
    {
        ScanDocument doc;
        QVERIFY(doc.save("/tmp/never.pdf", "pdf").isEmpty());
        QVERIFY(!doc.error().isEmpty());
        doc.addPage(sheet(10, 10, Qt::red), 75);
        QVERIFY(doc.save("/nonexistent-folder/x.pdf", "pdf").isEmpty());
        QVERIFY(!doc.error().isEmpty());
    }

    void namesAndFormats()
    {
        const QDateTime when(QDate(2026, 11, 25), QTime(14, 32));
        QCOMPARE(ScanDocument::suggestedName("jpeg", when), QString("scan-2026-11-25-1432.jpg"));
        QCOMPARE(ScanDocument::suggestedName("nonsense", when), QString("scan-2026-11-25-1432.pdf"));
    }
};

QTEST_MAIN(TestScanDocument)
#include "test_scandocument.moc"
