// SPDX-License-Identifier: GPL-3.0-or-later
// org.rift.touchkeyboard: the keyboard button of the tray. It is there
// while the on-screen keyboard is on (Settings > Personalization > Text
// input) and opens or closes it with a click, touch screen or not.
import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.workspace.keyboardlayout as Keyboards

PlasmoidItem {
    id: root

    readonly property bool shown: Keyboards.KWinVirtualKeyboard.visible
    // A press on the taskbar moves KWin's text focus there, and KWin hides
    // the keyboard before the button hears the press: a keyboard that went
    // away just now counts as still on screen
    property bool justHidden: false
    onShownChanged: {
        if (!shown) {
            justHidden = true
            hiddenTimer.restart()
        }
    }
    Timer {
        id: hiddenTimer
        interval: 400
        onTriggered: root.justHidden = false
    }

    Plasmoid.status: Keyboards.KWinVirtualKeyboard.available ? PlasmaCore.Types.ActiveStatus : PlasmaCore.Types.HiddenStatus
    Plasmoid.hasConfigurationInterface: false
    Plasmoid.icon: "input-keyboard-virtual"
    Plasmoid.title: i18nd("rift_shell_touchkeyboard", "On-screen keyboard")
    toolTipMainText: Plasmoid.title
    toolTipSubText: shown ? i18nd("rift_shell_touchkeyboard", "Click to close it")
                          : i18nd("rift_shell_touchkeyboard", "Click to open it")
    preferredRepresentation: compactRepresentation

    function toggle(wasShown) {
        if (wasShown) {
            Keyboards.KWinVirtualKeyboard.active = false
            return
        }
        // a keyboard turned off from elsewhere stays off for KWin
        Keyboards.KWinVirtualKeyboard.enabled = true
        Keyboards.KWinVirtualKeyboard.forceActivate()
    }

    // A click reaches the button as "activated" (Rift's taskbar) or as
    // "expanded" (Plasma's own icon in KDE Plasma standard): no popup either
    // way, and one click never counts twice
    activationTogglesExpanded: false
    property double lastToggle: 0
    function clicked() {
        const now = Date.now()
        if (now - lastToggle < 300)
            return
        lastToggle = now
        toggle(shown || justHidden)
    }
    onExpandedChanged: {
        if (root.expanded) {
            root.expanded = false
            root.clicked()
        }
    }
    Connections {
        target: root.Plasmoid
        function onActivated() {
            root.clicked()
        }
    }
    fullRepresentation: Item {}
}
