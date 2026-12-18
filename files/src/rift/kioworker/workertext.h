/*
 * SPDX-FileCopyrightText: 2026 riftos
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#pragma once

#include "archive/archiveexport.h"

#include <QString>

// The words of the riftarchive worker. In a .cpp of their own so the
// catalog script, which reads src/rift/**/*.cpp, finds them (the worker's
// entry file is .cc).
namespace Rift::Archive::WorkerText
{
RIFT_ARCHIVE_EXPORT QString passwordCaption();
RIFT_ARCHIVE_EXPORT QString passwordCommentLabel();
RIFT_ARCHIVE_EXPORT QString cannotChangeProtected();
}
