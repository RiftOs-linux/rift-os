// SPDX-License-Identifier: GPL-3.0-or-later
// Who to show at the top of Settings: the Rift account when this PC is
// signed in to one (its name, email and picture, like a Microsoft account
// on Windows), else the account of this PC. The Rift account module ships
// on its own, so it is read through a Loader and its absence is fine.
pragma Singleton
import QtQuick
import org.rift.settings

Item {
    id: identity

    readonly property var rift: loader.status === Loader.Ready && loader.item ? loader.item.account : null
    readonly property bool signedIn: rift !== null && rift.signedIn
    readonly property bool usesAccountPicture: signedIn && rift.picture.toString() !== ""
        && (rift.profileMode === "both" || rift.profileMode === "picture")
    readonly property string name: signedIn && rift.displayName !== "" ? rift.displayName : CurrentUser.displayName
    readonly property string email: signedIn ? rift.email : ""
    readonly property url picture: usesAccountPicture ? rift.picture : CurrentUser.picture
    readonly property url manageUrl: signedIn ? rift.manageUrl : ""

    Loader {
        id: loader
        active: Router.isAvailable("accounts/rift-account")
        source: Qt.resolvedUrl("../pages/accounts/RiftAccountHandle.qml")
    }
}
