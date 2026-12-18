// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

// What the window drives: the scanners SANE sees, a preview, a scan that
// adds a page, and saving the pages. scanimage does the scanning; it is
// run with the C locale so what it says can be read.
#pragma once

#include "scandocument.h"
#include "scanlogic.h"

#include <QObject>
#include <QProcess>
#include <QUrl>
#include <QVariantList>

#include <functional>

class ScanController : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QVariantList devices READ devices NOTIFY devicesChanged)
    Q_PROPERTY(bool searching READ searching NOTIFY devicesChanged)
    Q_PROPERTY(QString device READ device WRITE setDevice NOTIFY deviceChanged)
    Q_PROPERTY(bool color READ color WRITE setColor NOTIFY settingsChanged)
    Q_PROPERTY(int resolution READ resolution WRITE setResolution NOTIFY settingsChanged)
    Q_PROPERTY(QString format READ format WRITE setFormat NOTIFY settingsChanged)
    Q_PROPERTY(bool canGray READ canGray NOTIFY deviceChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(QString task READ task NOTIFY busyChanged)
    Q_PROPERTY(QString message READ message NOTIFY messageChanged)
    Q_PROPERTY(bool messageIsError READ messageIsError NOTIFY messageChanged)
    // what the big area shows: the last preview, or a page the person picked
    Q_PROPERTY(QUrl shown READ shown NOTIFY shownChanged)
    Q_PROPERTY(ScanDocument *document READ document CONSTANT)

public:
    explicit ScanController(QObject *parent = nullptr);

    QVariantList devices() const { return m_devices; }
    bool searching() const { return m_searching; }
    QString device() const { return m_device; }
    void setDevice(const QString &device);
    bool color() const { return m_color; }
    void setColor(bool color);
    int resolution() const { return m_resolution; }
    void setResolution(int resolution);
    QString format() const { return m_format; }
    void setFormat(const QString &format);
    bool canGray() const;
    bool busy() const { return m_process != nullptr; }
    QString task() const { return m_task; }
    QString message() const { return m_message; }
    bool messageIsError() const { return m_error; }
    QUrl shown() const { return m_shown; }
    ScanDocument *document() { return &m_document; }

    Q_INVOKABLE void refresh();
    Q_INVOKABLE void preview();
    Q_INVOKABLE void scan();
    Q_INVOKABLE void cancel();
    Q_INVOKABLE void showPage(int index);
    // saves to the chosen file (a file: URL from the dialog) in the format
    // the file name ends with; false when it failed (message says why)
    Q_INVOKABLE bool saveTo(const QUrl &file);
    Q_INVOKABLE QString suggestedName() const;
    Q_INVOKABLE void dismissMessage();

Q_SIGNALS:
    void devicesChanged();
    void deviceChanged();
    void settingsChanged();
    void busyChanged();
    void messageChanged();
    void shownChanged();
    void saved(const QStringList &files);

private:
    using Done = std::function<void(int code, const QByteArray &out, const QString &err)>;
    // a scan or a preview is the task: busy, and Cancel ends it; the
    // list of scanners is not (searching says it)
    enum class Task { None, Picture };
    void run(const QStringList &arguments, Done done, Task task = Task::None);
    void say(const QString &text, bool error);
    void loadCapabilities();
    void takePicture(bool forPreview);

    ScanDocument m_document;
    QVariantList m_devices;
    bool m_searching = false;
    QString m_device;
    ScanLogic::Capabilities m_capabilities;
    bool m_color = true;
    int m_resolution = 300;
    QString m_format = QStringLiteral("pdf");
    QProcess *m_process = nullptr;
    QString m_task;
    QString m_message;
    bool m_error = false;
    QUrl m_shown;
    int m_previewSerial = 0;
    QString m_previewDir;
};
