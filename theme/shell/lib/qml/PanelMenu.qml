// A menu of the taskbar (an app's right-click menu, the taskbar's own,
// the clock's): the rows of a RiftMenu on the Rift acrylic, in a window
// of its own placed above the bar, centred over a point, the flyout gap
// above the taskbar, as Windows draws them. (A RiftMenu opened from the
// panel's window lands on the bar itself.)
//
//   PanelMenu {
//       id: menu
//       RiftMenuItem { text: i18nd("rift_shell_x", "Task Manager"); onTriggered: ... }
//       RiftMenuSeparator {}
//   }
//   ... menu.open(button, button.width / 2)
//
// Rows made later go in with addItem(); clear() takes them all away.
// Up, Down, Home, End, Return and Escape work as in a menu.
import QtQuick
import QtQuick.Templates as T
import org.kde.plasma.core as PlasmaCore
import org.rift.ui
import org.rift.shell

Item {
    id: panelMenu

    default property alias rows: column.data
    readonly property bool opened: window.visible
    // the height of the rows on their surface, which the window takes
    readonly property real contentHeight: frame.implicitHeight
    readonly property real contentWidth: frame.implicitWidth
    property int currentIndex: -1
    // rows already set up (width, highlight, closing on a click)
    property var known: []

    signal closed()

    Component.onDestruction: window.visible = false

    function addItem(item) {
        item.parent = column
    }

    // destroy() only happens later: out of the column now, or the rows of
    // the last opening still count when the new ones are measured and the
    // menu opens twice as tall as what it shows
    function clear() {
        for (let i = column.children.length - 1; i >= 0; --i) {
            const r = column.children[i]
            r.parent = null
            r.destroy()
        }
        known = []
        currentIndex = -1
    }

    // where the menu goes: the centre of its bottom edge, and the screen
    property point bottomCentre
    property rect screenRect
    // the point given to open() is the menu's left edge, not its centre
    // (the quick link menu lines up with the Start button)
    property bool fromLeft: false
    // the edge of the taskbar the menu opens from, and the item it opens
    // over (screen coordinates), for a taskbar that is not at the bottom
    property string edge: ShellTokens.barEdge
    property var anchorRect: ({ x: 0, y: 0, width: 0, height: 0 })

    function open(item, at) {
        currentIndex = -1
        const xAt = at === undefined ? item.width / 2 : at
        const p = item.mapToGlobal(xAt, 0)
        bottomCentre = Qt.point(p.x, p.y - (ShellTokens.taskbarHeight - item.height) / 2 - ShellTokens.flyoutGap)
        const top = item.mapToGlobal(0, 0)
        anchorRect = BarEdge.vertical(edge) ? { x: top.x, y: top.y, width: item.width, height: item.height }
                                            : { x: p.x, y: top.y, width: 0, height: item.height }
        // the part of the screen panels leave free, so the menu never runs
        // past an edge or under the taskbar
        const area = ActiveOutput.availableArea(item)
        const w = item.Window.window
        screenRect = area.width > 0 ? Qt.rect(area.x, area.y, area.width, area.height)
                   : w && w.screen ? Qt.rect(w.screen.virtualX, w.screen.virtualY, w.screen.width, w.screen.height)
                   : Qt.rect(0, 0, 0, 0)
        // the window keeps the size of a longer menu shown before
        column.measure()
        window.width = frame.width
        window.height = frame.height
        place()
        window.visible = true
        window.requestActivate()
        frame.forceActiveFocus()
        entrance.restart()
    }

    // the rows are laid out a moment after they are made: placed again
    // when the size is known
    function place() {
        if (BarEdge.normal(edge) !== "bottom" && screenRect.width > 0) {
            const at = BarEdge.place(edge, screenRect, ShellTokens.taskbarHeight, ShellTokens.flyoutGap,
                                     frame.width, frame.height, fromLeft ? "anchorStart" : "anchor", anchorRect, 8)
            window.x = Math.round(BarEdge.clamp(at.x, screenRect.x + 8, screenRect.x + screenRect.width - frame.width - 8))
            window.y = Math.round(BarEdge.clamp(at.y, screenRect.y + 8, screenRect.y + screenRect.height - frame.height - 8))
            return
        }
        let x = Math.round(fromLeft ? bottomCentre.x : bottomCentre.x - frame.width / 2)
        let y = Math.round(bottomCentre.y - frame.height)
        if (screenRect.width > 0)
            x = Math.round(BarEdge.clamp(x, screenRect.x + 8, screenRect.x + screenRect.width - frame.width - 8))
        if (screenRect.height > 0)
            y = Math.round(BarEdge.clamp(y, screenRect.y + 8, screenRect.y + screenRect.height - frame.height - 8))
        window.x = x
        window.y = y
    }

    function close() {
        if (window.visible) {
            window.visible = false
            closed()
        }
    }

    function rowsThatTakeFocus() {
        const out = []
        for (let i = 0; i < column.children.length; ++i) {
            const r = column.children[i]
            if (r.visible && r.enabled && r instanceof T.MenuItem)
                out.push(r)
        }
        return out
    }

    function move(step) {
        const rows = rowsThatTakeFocus()
        if (rows.length === 0)
            return
        let at = rows.indexOf(column.children[currentIndex])
        at = at < 0 ? (step > 0 ? 0 : rows.length - 1) : (at + step + rows.length) % rows.length
        currentIndex = Array.prototype.indexOf.call(column.children, rows[at])
    }

    PlasmaCore.Dialog {
        id: window

        location: PlasmaCore.Types.Floating
        // AppletPopup: on Wayland a PopupMenu dialog does not keep the x it
        // is given, and the menu ran past the screen edge
        type: PlasmaCore.Dialog.AppletPopup
        backgroundHints: PlasmaCore.Dialog.NoBackground
        hideOnWindowDeactivate: true
        visible: false
        onVisibleChanged: if (!visible) panelMenu.closed()
        onActiveChanged: if (!active && visible) panelMenu.close()

        mainItem: FocusScope {
            id: frame
            readonly property int padding: Tokens.sizeMenuPadding
            implicitWidth: Math.max(200, Math.ceil(column.widest) + 2 * padding)
            implicitHeight: Math.ceil(column.implicitHeight) + 2 * padding
            width: implicitWidth
            height: implicitHeight
            onActiveFocusChanged: if (!activeFocus && window.visible) panelMenu.close()
            onWidthChanged: {
                if (window.visible) {
                    window.width = width
                    panelMenu.place()
                }
            }
            onHeightChanged: {
                if (window.visible) {
                    window.height = height
                    panelMenu.place()
                }
            }

            Keys.onPressed: event => {
                switch (event.key) {
                case Qt.Key_Down: panelMenu.move(1); break
                case Qt.Key_Up: panelMenu.move(-1); break
                case Qt.Key_Home: panelMenu.currentIndex = -1; panelMenu.move(1); break
                case Qt.Key_End: panelMenu.currentIndex = -1; panelMenu.move(-1); break
                case Qt.Key_Return:
                case Qt.Key_Enter:
                case Qt.Key_Space: {
                    const r = column.children[panelMenu.currentIndex]
                    if (r && r.enabled)
                        r.clicked()
                    break
                }
                case Qt.Key_Escape: panelMenu.close(); break
                default: return
                }
                event.accepted = true
            }

            AcrylicSurface {
                anchors.fill: parent
                radius: ShellTokens.radiusFlyout
                focused: true
            }

            Column {
                id: column
                x: frame.padding
                y: frame.padding
                width: frame.width - 2 * frame.padding
                // the widest row as it would like to be
                property real widest: 0

                // a row's label is measured after the row is added
                function measure() {
                    let w = 0
                    for (let i = 0; i < children.length; ++i)
                        w = Math.max(w, children[i].implicitWidth)
                    widest = w
                }

                onChildrenChanged: {
                    measure()
                    for (let i = 0; i < children.length; ++i) {
                        const r = children[i]
                        if (panelMenu.known.indexOf(r) >= 0)
                            continue
                        panelMenu.known.push(r)
                        r.implicitWidthChanged.connect(column.measure)
                        r.width = Qt.binding(() => column.width)
                        if (r instanceof T.MenuItem) {
                            r.highlighted = Qt.binding(() => column.children[panelMenu.currentIndex] === r)
                            r.triggered.connect(panelMenu.close)
                        }
                    }
                }
            }

            ParallelAnimation {
                id: entrance
                NumberAnimation { target: frame; property: "opacity"; from: 0; to: 1; duration: ShellTokens.durationFaster }
                NumberAnimation { target: column; property: "y"; from: frame.padding + ShellTokens.menuSlide; to: frame.padding; duration: ShellTokens.durationFast; easing: Motion.entrance }
            }
        }
    }
}
