// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "../../core/driver.h"

namespace rift::archive::detail::sevenz {

std::unique_ptr<WriterImpl> make_writer();

} // namespace rift::archive::detail::sevenz
