// Where things go against the taskbar, on whichever screen edge it sits
// ([Taskbar] Position: bottom, top, left, right). Pure functions over plain
// rectangles ({ x, y, width, height }, in the screen's own coordinates), so
// the Plasma applets and the Hyprland shell place their flyouts, toasts and
// on-screen displays the same way, and the tests can check them without a
// window. "Along" is the bar's own direction (x on the bottom or the top, y
// on a side); "across" goes away from the bar, into the screen.
//
//   import org.rift.shell
//   const p = BarEdge.place(ShellTokens.barEdge, screenRect, ShellTokens.taskbarHeight,
//                           ShellTokens.flyoutGap, w, h, "anchor", buttonRect, 8)
.pragma library

var edges = ["bottom", "top", "left", "right"]

// a known edge, else the bottom
function normal(edge) {
    return edges.indexOf(edge) >= 0 ? edge : "bottom"
}

function vertical(edge) {
    edge = normal(edge)
    return edge === "left" || edge === "right"
}

// Plasma's location of a panel (PlasmaCore.Types: TopEdge 3, BottomEdge 4,
// LeftEdge 5, RightEdge 6) as an edge, or "" for anything else
function fromPlasma(location) {
    switch (location) {
    case 3: return "top"
    case 4: return "bottom"
    case 5: return "left"
    case 6: return "right"
    }
    return ""
}

// the edge an applet is on: its panel's, when the panel says one, else
// the shell's setting
function of(location, setting) {
    return fromPlasma(location) || normal(setting)
}

// the screen without the bar
function free(edge, area, thickness) {
    edge = normal(edge)
    const t = Math.max(0, thickness || 0)
    switch (edge) {
    case "top": return { x: area.x, y: area.y + t, width: area.width, height: area.height - t }
    case "left": return { x: area.x + t, y: area.y, width: area.width - t, height: area.height }
    case "right": return { x: area.x, y: area.y, width: area.width - t, height: area.height }
    }
    return { x: area.x, y: area.y, width: area.width, height: area.height - t }
}

function clamp(v, low, high) {
    return high < low ? low : Math.max(low, Math.min(high, v))
}

// Where a flyout of w x h goes: `gap` off the bar (which is `thickness`
// thick), and along the bar per `align`:
//   "start" "end"     at that end of the screen, `margin` in
//   "centre"          in the middle of the screen
//   "anchor"          centred on `anchor` (a rectangle, the button)
//   "anchorStart"     starting where `anchor` starts
// then kept on the screen, `margin` from its ends.
function place(edge, area, thickness, gap, w, h, align, anchor, margin) {
    edge = normal(edge)
    const t = Math.max(0, thickness || 0)
    const g = gap || 0
    const m = margin || 0
    const v = vertical(edge)
    const start = v ? area.y : area.x
    const length = v ? area.height : area.width
    const size = v ? h : w
    let a
    switch (align) {
    case "start": a = start + m; break
    case "end": a = start + length - size - m; break
    case "anchor":
        a = anchor ? (v ? anchor.y + anchor.height / 2 : anchor.x + anchor.width / 2) - size / 2
                   : start + (length - size) / 2
        break
    case "anchorStart":
        a = anchor ? (v ? anchor.y : anchor.x) : start + m
        break
    default: a = start + (length - size) / 2
    }
    a = Math.round(clamp(a, start + m, start + length - size - m))
    switch (edge) {
    case "top": return { x: a, y: area.y + t + g }
    case "left": return { x: area.x + t + g, y: a }
    case "right": return { x: area.x + area.width - t - g - w, y: a }
    }
    return { x: a, y: area.y + area.height - t - g - h }
}

// The way a flyout comes in: a unit step towards the bar, so a flyout
// drawn `distance` that way and eased to 0 rises out of the bar
//   bottom (0, 1)  top (0, -1)  left (-1, 0)  right (1, 0)
function slide(edge, distance) {
    const d = distance === undefined ? 1 : distance
    switch (normal(edge)) {
    case "top": return { x: 0, y: -d }
    case "left": return { x: -d, y: 0 }
    case "right": return { x: d, y: 0 }
    }
    return { x: 0, y: d }
}

// A toast or a notification card: the corner of the free screen away from
// the start of the screen and nearest the bar's end (bottom right, except
// that a bar on the right pushes it left, and a bar at the bottom up)
function corner(edge, area, thickness, gap, w, h) {
    const f = free(edge, area, thickness)
    return { x: f.x + f.width - gap - w, y: f.y + f.height - gap - h }
}

// An on-screen display (volume, brightness): low and centred on the free
// screen, `lift` above its bottom
function osd(edge, area, thickness, lift, w, h) {
    const f = free(edge, area, thickness)
    return { x: Math.round(f.x + (f.width - w) / 2), y: Math.round(f.y + f.height - lift - h) }
}
