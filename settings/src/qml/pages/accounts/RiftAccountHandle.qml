// SPDX-License-Identifier: GPL-3.0-or-later
// The Rift account for the parts of Settings that must load without it
// (the header, Your info): they load this file and read `account`.
import QtQml
import org.rift.account

QtObject {
    readonly property var account: RiftAccount
    Component.onCompleted: RiftAccount.refresh()
}
