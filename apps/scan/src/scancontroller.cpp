// SPDX-FileCopyrightText: 2026 Rift OS
// SPDX-License-Identifier: GPL-3.0-or-later

#include "scancontroller.h"

#include <KLocalizedString>
#include <QDateTime>
#include <QFileInfo>
#include <QDir>
#include <QImage>
#include <QStandardPaths>
#include <QTemporaryDir>

namespace
{
constexpr int previewDpi = 75;
// the program is looked up in PATH; the tests put a stand-in first
const QString scanimage = QStringLiteral("scanimage");
}

ScanController::ScanController(QObject *parent)
    : QObject(parent)
{
    connect(&m_document, &ScanDocument::pagesChanged, this, [this] {
        // a page taken or removed: the area shows the last page, or nothing
        if (m_document.count() == 0 && m_shown.isLocalFile() && m_shown.fileName().startsWith(QLatin1String("page-"))) {
            m_shown.clear();
            Q_EMIT shownChanged();
        }
    });
}

void ScanController::say(const QString &text, bool error)
{
    m_message = text;
    m_error = error;
    Q_EMIT messageChanged();
}

void ScanController::dismissMessage()
{
    if (!m_message.isEmpty())
        say({}, false);
}

void ScanController::run(const QStringList &arguments, Done done, Task task)
{
    auto *process = new QProcess(this);
    if (task == Task::Picture) {
        m_process = process;
        Q_EMIT busyChanged();
    }
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.insert(QStringLiteral("LC_ALL"), QStringLiteral("C"));
    env.insert(QStringLiteral("LANGUAGE"), QStringLiteral("C"));
    process->setProcessEnvironment(env);
    process->setStandardInputFile(QProcess::nullDevice());
    connect(process, &QProcess::finished, this, [this, process, done](int code, QProcess::ExitStatus status) {
        const QByteArray out = process->readAllStandardOutput();
        const QString err = QString::fromUtf8(process->readAllStandardError());
        const bool mine = process == m_process;
        if (mine) {
            m_process = nullptr;
            m_task.clear();
        }
        process->deleteLater();
        if (mine)
            Q_EMIT busyChanged();
        done(status == QProcess::NormalExit ? code : -1, out, err);
    });
    connect(process, &QProcess::errorOccurred, this, [this, process, done](QProcess::ProcessError error) {
        if (error != QProcess::FailedToStart)
            return;
        const bool mine = process == m_process;
        if (mine) {
            m_process = nullptr;
            m_task.clear();
        }
        process->deleteLater();
        if (mine)
            Q_EMIT busyChanged();
        done(-2, {}, QStringLiteral("no scanner: scanimage is missing"));
    });
    process->start(scanimage, arguments);
}

void ScanController::refresh()
{
    if (m_searching)
        return;
    m_searching = true;
    Q_EMIT devicesChanged();
    run({QStringLiteral("-L")}, [this](int, const QByteArray &out, const QString &) {
        m_devices.clear();
        const QList<ScanLogic::Device> found = ScanLogic::parseDevices(QString::fromUtf8(out));
        for (const ScanLogic::Device &device : found)
            m_devices << QVariantMap{{QStringLiteral("id"), device.id}, {QStringLiteral("label"), device.label}};
        m_searching = false;
        Q_EMIT devicesChanged();
        // keep the scanner in use while it is still there; else take the first
        bool stillThere = false;
        for (const ScanLogic::Device &device : found)
            stillThere = stillThere || device.id == m_device;
        if (!stillThere)
            setDevice(found.isEmpty() ? QString() : found.first().id);
    });
}

void ScanController::setDevice(const QString &device)
{
    if (device == m_device)
        return;
    m_device = device;
    m_capabilities = {};
    Q_EMIT deviceChanged();
    loadCapabilities();
}

void ScanController::loadCapabilities()
{
    if (m_device.isEmpty())
        return;
    // the scanner's own options: which colour words and resolutions it takes
    const QString asked = m_device;
    auto *process = new QProcess(this);
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.insert(QStringLiteral("LC_ALL"), QStringLiteral("C"));
    process->setProcessEnvironment(env);
    process->setStandardInputFile(QProcess::nullDevice());
    connect(process, &QProcess::finished, this, [this, process, asked] {
        if (asked == m_device) {
            m_capabilities = ScanLogic::parseCapabilities(QString::fromUtf8(process->readAllStandardOutput()));
            Q_EMIT deviceChanged();
        }
        process->deleteLater();
    });
    connect(process, &QProcess::errorOccurred, process, &QObject::deleteLater);
    process->start(scanimage, {QStringLiteral("-d"), asked, QStringLiteral("--help")});
}

bool ScanController::canGray() const
{
    // unknown options: offer it, the scanner will say if it cannot
    return !m_capabilities.known() || !ScanLogic::pickMode(m_capabilities, false).isEmpty();
}

void ScanController::setColor(bool color)
{
    if (color == m_color)
        return;
    m_color = color;
    Q_EMIT settingsChanged();
}

void ScanController::setResolution(int resolution)
{
    if (resolution == m_resolution || resolution <= 0)
        return;
    m_resolution = resolution;
    Q_EMIT settingsChanged();
}

void ScanController::setFormat(const QString &format)
{
    const QString kind = ScanDocument::normalizedFormat(format);
    if (kind == m_format)
        return;
    m_format = kind;
    Q_EMIT settingsChanged();
}

void ScanController::preview()
{
    takePicture(true);
}

void ScanController::scan()
{
    takePicture(false);
}

void ScanController::takePicture(bool forPreview)
{
    if (busy())
        return;
    if (m_device.isEmpty()) {
        say(i18nc("@info", "No scanner found. Turn it on, then look again."), true);
        return;
    }
    say({}, false);
    const int dpi = ScanLogic::pickResolution(m_capabilities, forPreview ? previewDpi : m_resolution);
    const QStringList arguments = ScanLogic::scanArguments(m_device, dpi, ScanLogic::pickMode(m_capabilities, m_color));
    m_task = forPreview ? i18nc("@info", "Previewing…") : i18nc("@info", "Scanning…");
    const int usedDpi = dpi > 0 ? dpi : (forPreview ? previewDpi : m_resolution);
    run(arguments, [this, forPreview, usedDpi](int code, const QByteArray &out, const QString &err) {
        if (code != 0) {
            // -1: the program was ended (Cancel), which is not a failure
            if (code == -1)
                say(i18nc("@info", "The scan was canceled."), false);
            else
                say(ScanLogic::friendlyError(err), true);
            return;
        }
        const QImage image = QImage::fromData(out, "PNG");
        if (image.isNull()) {
            say(i18nc("@info", "The scanner sent nothing readable. Try again."), true);
            return;
        }
        if (forPreview) {
            if (m_previewDir.isEmpty()) {
                static QTemporaryDir dir;
                m_previewDir = dir.path();
            }
            const QString file = QDir(m_previewDir).filePath(QStringLiteral("preview-%1.png").arg(++m_previewSerial));
            if (image.save(file, "PNG")) {
                m_shown = QUrl::fromLocalFile(file);
                Q_EMIT shownChanged();
            }
            return;
        }
        if (!m_document.addPage(image, usedDpi)) {
            say(i18nc("@info", "The page could not be kept. Is the disk full?"), true);
            return;
        }
        showPage(m_document.count() - 1);
    }, Task::Picture);
}

void ScanController::cancel()
{
    if (m_process)
        m_process->terminate();
}

void ScanController::showPage(int index)
{
    const QStringList pages = m_document.pages();
    if (index < 0 || index >= pages.size())
        return;
    m_shown = QUrl::fromLocalFile(pages.at(index));
    Q_EMIT shownChanged();
}

QString ScanController::suggestedName() const
{
    return ScanDocument::suggestedName(m_format, QDateTime::currentDateTime());
}

bool ScanController::saveTo(const QUrl &file)
{
    QString path = file.toLocalFile();
    if (path.isEmpty()) {
        say(i18nc("@info", "Pick a folder on this computer."), true);
        return false;
    }
    // the file name's ending says the format, whatever the list said
    const QString suffix = QFileInfo(path).suffix().toLower();
    QString format = m_format;
    if (suffix == QLatin1String("pdf") || suffix == QLatin1String("png") || suffix == QLatin1String("jpg") || suffix == QLatin1String("jpeg"))
        format = suffix;
    else
        path += QLatin1Char('.') + ScanDocument::normalizedFormat(format);
    const QStringList written = m_document.save(path, format);
    if (written.isEmpty()) {
        say(m_document.error(), true);
        return false;
    }
    say(i18nc("@info %1 is a file name", "Saved as %1.", QFileInfo(written.first()).fileName()), false);
    Q_EMIT saved(written);
    return true;
}
