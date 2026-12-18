// Sizes and places the window of the notification centre. The centre is
// laid out for the room of the clock's screen before the window shows, and
// the window is given its size here: a Plasma dialog does not follow its
// main item while hidden, and once resized it stops following it at all, so
// a centre last opened on a taller screen came up at the old size.
import QtQuick
import org.rift.shell

import "clocklogic.js" as Logic

QtObject {
    property var window
    // the window's main item, the centre's parent
    property Item holder
    property Item centre
    // from the screen's right edge and from the taskbar
    readonly property int edge: 12
    // the screen edge the taskbar is on, and how thick it is
    property string barEdge: "bottom"
    property int thickness: ShellTokens.taskbarHeight

    function open(screenRect, panelTop, area) {
        if (barEdge !== "bottom") {
            // the room is the whole screen beside or under the bar
            const f = BarEdge.free(barEdge, screenRect, thickness)
            centre.prepare(Logic.centreRoom(f, f.y + f.height, area, edge))
        } else {
            centre.prepare(Logic.centreRoom(screenRect, panelTop, area, edge))
        }
        fit(screenRect, panelTop)
    }

    // the centre changed height while open (a notification came or went)
    function fit(screenRect, panelTop) {
        if (barEdge !== "bottom") {
            const m = centre.margin
            const w = Math.ceil(centre.width), h = Math.ceil(centre.height)
            const at = BarEdge.place(barEdge, screenRect, thickness, edge, w - 2 * m, h - 2 * m, "end", null, edge)
            holder.width = w
            holder.height = h
            window.width = w
            window.height = h
            window.x = at.x - m
            window.y = at.y - m
            return
        }
        const g = Logic.centreGeometry(screenRect, panelTop, centre.width, centre.height, centre.margin, edge)
        holder.width = g.width
        holder.height = g.height
        window.width = g.width
        window.height = g.height
        window.x = g.x
        window.y = g.y
    }
}
