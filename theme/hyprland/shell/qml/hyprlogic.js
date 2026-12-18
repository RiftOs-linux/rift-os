// What the Rift shell decides on Hyprland, kept apart from the windows so
// tests can run it: the taskbar rows made from Hyprland's client list, the
// requests sent back to it, and where Win+arrows puts a window.
.pragma library

// Minimized windows wait on a special workspace: Hyprland has no
// minimized state of its own.
var MINIMIZED = "special:rift-minimized"

function isMinimized(client) {
    return !!(client && client.workspace && client.workspace.name === MINIMIZED)
}

// Windows the taskbar shows: mapped, on a real or the minimized workspace.
// Other special workspaces (a scratchpad) are not "open apps".
function isShown(client) {
    if (!client || client.mapped === false || client.hidden === true)
        return false
    const ws = client.workspace || {}
    if (isMinimized(client))
        return true
    return typeof ws.id === "number" ? ws.id > 0 : true
}

// One taskbar and one wallpaper per output: Qt can list the same output
// twice for a moment while Hyprland sets the screens up, and a panel made
// for each entry gave two taskbars stacked on one screen.
function uniqueScreens(screens) {
    const out = []
    const seen = {}
    for (let i = 0; i < (screens ? screens.length : 0); ++i) {
        const s = screens[i]
        const key = s && s.name ? s.name : "#" + i
        if (seen[key])
            continue
        seen[key] = true
        out.push(s)
    }
    return out
}

function stripDesktop(id) {
    id = String(id || "")
    return id.length > 8 && id.substring(id.length - 8) === ".desktop" ? id.substring(0, id.length - 8) : id
}

// app: { id, name, icon } from the desktop entry of the window, or null
function keyFor(client, app) {
    if (app && app.id)
        return stripDesktop(app.id).toLowerCase()
    return String(client.class || client.initialClass || client.address || "").toLowerCase()
}

// One row per app (grouped) or per window, pinned apps first and in their
// order, then the others in the order they opened. Each row has the roles
// TaskBar.qml reads from Plasma's tasks model, plus `windows`.
//   clients  hyprctl -j clients
//   apps     { address: { id, name, icon } }
//   pinned   desktop ids, "org.kde.dolphin.desktop"
//   seen     { address: n }, the order the shell first saw each window in;
//            Hyprland's own list moves with focus, buttons must not
function taskRows(clients, activeAddress, pinned, apps, grouped, seen) {
    clients = (clients || []).filter(isShown)
    seen = seen || {}
    const place = c => (c.address in seen ? seen[c.address] : Number.MAX_SAFE_INTEGER)
    clients = clients.map((c, i) => ({ c: c, i: i }))
                     .sort((a, b) => (place(a.c) - place(b.c)) || (a.i - b.i))
                     .map(e => e.c)
    apps = apps || {}
    const groups = []
    const byKey = {}
    function groupFor(key, app, client) {
        if (!byKey[key]) {
            byKey[key] = { key: key, app: app, client: client, windows: [], pinned: false }
            groups.push(byKey[key])
        }
        return byKey[key]
    }
    const pins = []
    for (let i = 0; i < (pinned || []).length; ++i) {
        const id = String(pinned[i])
        const key = stripDesktop(id).toLowerCase()
        if (key === "" || byKey[key])
            continue
        const g = groupFor(key, { id: id, name: "", icon: "" }, null)
        g.pinned = true
        pins.push(g)
    }
    for (let i = 0; i < clients.length; ++i) {
        const c = clients[i]
        const app = apps[c.address] || null
        const g = groupFor(keyFor(c, app), app, c)
        if (app && app.id) {
            g.app = { id: app.id, name: app.name || g.app.name, icon: app.icon || g.app.icon }
        }
        g.windows.push({
            address: c.address,
            title: String(c.title || ""),
            active: c.address === activeAddress,
            minimized: isMinimized(c),
            urgent: !!c.urgent,
            pid: c.pid || 0
        })
    }
    const rows = []
    for (let i = 0; i < groups.length; ++i) {
        const g = groups[i]
        if (g.windows.length === 0) {
            rows.push(row(g, [], true))
        } else if (grouped) {
            rows.push(row(g, g.windows, false))
        } else {
            for (let w = 0; w < g.windows.length; ++w)
                rows.push(row(g, [g.windows[w]], false))
        }
    }
    return rows
}

function row(group, windows, launcher) {
    const app = group.app || {}
    const id = app.id ? String(app.id) : ""
    const one = windows.length === 1 ? windows[0] : null
    const appName = app.name || (group.client ? String(group.client.class || "") : "")
    return {
        display: one ? (one.title || appName) : appName,
        decoration: app.icon || (group.client ? String(group.client.class || "") : "") || "application-x-executable",
        AppName: appName,
        AppId: stripDesktop(id) || (group.client ? String(group.client.class || "") : ""),
        AppPid: one ? one.pid : (windows.length ? windows[0].pid : 0),
        LauncherUrlWithoutIcon: id ? "applications:" + id : "",
        desktopId: id,
        IsLauncher: launcher,
        IsStartup: false,
        IsActive: windows.some(w => w.active),
        IsMinimized: windows.length > 0 && windows.every(w => w.minimized),
        IsDemandingAttention: windows.some(w => w.urgent),
        HasLauncher: group.pinned,
        ChildCount: windows.length > 1 ? windows.length : 0,
        windows: windows
    }
}

// --- requests ------------------------------------------------------------

function addr(a) {
    return "address:" + String(a)
}

// Brings a window up: back from the minimized workspace onto the one in
// use first, then focused and on top of the other floating windows.
function activateCommands(window, workspaceId) {
    const out = []
    if (window.minimized)
        out.push("dispatch movetoworkspacesilent " + workspaceId + "," + addr(window.address))
    out.push("dispatch focuswindow " + addr(window.address))
    out.push("dispatch alterzorder top," + addr(window.address))
    return out
}

function minimizeCommands(window) {
    return ["dispatch movetoworkspacesilent " + MINIMIZED + "," + addr(window.address)]
}

// The window a title bar's Minimize button belongs to: the app is known
// by its process, the window by its title, else by the focus.
function windowOf(clients, pid, title, activeAddress) {
    const own = clients.filter(c => c.pid === pid && isShown(c) && !isMinimized(c))
    const named = own.filter(c => c.title === title)
    if (named.length === 1)
        return named[0]
    const pool = named.length > 1 ? named : own
    const active = pool.find(c => c.address === activeAddress)
    if (active)
        return active
    return named.length > 1 ? named[0] : null
}

function closeCommands(window) {
    return ["dispatch closewindow " + addr(window.address)]
}

// Several requests in one write, the way hyprctl --batch sends them.
function batch(commands) {
    return commands.length === 1 ? commands[0] : "[[BATCH]]" + commands.join(";")
}

// Win+D: every window of the workspace in use goes, and the same press
// brings exactly those back.
function showDesktop(clients, workspaceId, hidden) {
    if (hidden && hidden.length > 0) {
        return {
            hidden: [],
            commands: hidden.map(a => "dispatch movetoworkspacesilent " + workspaceId + "," + addr(a))
        }
    }
    const gone = (clients || []).filter(c => isShown(c) && !isMinimized(c)
                                         && c.workspace && c.workspace.id === workspaceId)
                                .map(c => c.address)
    return {
        hidden: gone,
        commands: gone.map(a => "dispatch movetoworkspacesilent " + MINIMIZED + "," + addr(a))
    }
}

// --- Win+arrows ----------------------------------------------------------

// The room windows may take on a monitor, in layout pixels:
// hyprctl -j monitors gives pixels and the panel's reserved edges.
function workArea(monitor) {
    const scale = monitor.scale > 0 ? monitor.scale : 1
    const r = monitor.reserved || [0, 0, 0, 0]  // left, top, right, bottom
    const transposed = monitor.transform % 2 === 1
    const w = Math.round((transposed ? monitor.height : monitor.width) / scale)
    const h = Math.round((transposed ? monitor.width : monitor.height) / scale)
    return { x: monitor.x + r[0], y: monitor.y + r[1], width: w - r[0] - r[2], height: h - r[1] - r[3] }
}

function rectFor(mode, area) {
    const hw = Math.floor(area.width / 2)
    const hh = Math.floor(area.height / 2)
    switch (mode) {
    case "left": return { x: area.x, y: area.y, width: hw, height: area.height }
    case "right": return { x: area.x + hw, y: area.y, width: area.width - hw, height: area.height }
    case "top-left": return { x: area.x, y: area.y, width: hw, height: hh }
    case "top-right": return { x: area.x + hw, y: area.y, width: area.width - hw, height: hh }
    case "bottom-left": return { x: area.x, y: area.y + hh, width: hw, height: area.height - hh }
    case "bottom-right": return { x: area.x + hw, y: area.y + hh, width: area.width - hw, height: area.height - hh }
    }
    return null
}

// What a Win+arrow does to a window, the way Windows 11 does it:
//   mode    "" (where the user put it), "left", "right", "top-left",
//           "top-right", "bottom-left", "bottom-right" or "maximized"
//   key     "left", "right", "up", "down"
// Gives { mode, action }: action is "snap", "maximize", "restore" (back to
// the size it had before it was snapped) or "minimize".
var SNAP_STEPS = {
    "": { left: "left", right: "right", up: "maximized", down: "minimize" },
    "left": { left: "left", right: "", up: "top-left", down: "bottom-left" },
    "right": { left: "", right: "right", up: "top-right", down: "bottom-right" },
    "top-left": { left: "top-left", right: "top-right", up: "top-left", down: "left" },
    "top-right": { left: "top-left", right: "top-right", up: "top-right", down: "right" },
    "bottom-left": { left: "bottom-left", right: "bottom-right", up: "left", down: "minimize" },
    "bottom-right": { left: "bottom-left", right: "bottom-right", up: "right", down: "minimize" },
    "maximized": { left: "left", right: "right", up: "maximized", down: "" }
}

function snapStep(mode, key) {
    const steps = SNAP_STEPS[mode || ""] || SNAP_STEPS[""]
    const next = steps[key]
    if (next === undefined)
        return { mode: mode || "", action: "none" }
    if (next === "minimize")
        return { mode: mode || "", action: "minimize" }
    if (next === "maximized")
        return { mode: "maximized", action: mode === "maximized" ? "none" : "maximize" }
    if (next === "")
        return { mode: "", action: "restore" }
    return { mode: next, action: next === mode ? "none" : "snap" }
}

// The requests for a step. `restore` is the place the window had before
// its first snap ({x, y, width, height}), `wasMaximized` whether Hyprland
// has it maximized now.
function snapCommands(step, window, area, restore, wasMaximized) {
    const a = addr(window.address)
    const out = []
    if (step.action === "minimize")
        return minimizeCommands(window)
    if (step.action === "maximize")
        return ["dispatch fullscreenstate 1 -1"]
    if (wasMaximized)
        out.push("dispatch fullscreenstate 0 -1")
    let r = null
    if (step.action === "snap")
        r = rectFor(step.mode, area)
    else if (step.action === "restore")
        r = restore
    if (!r)
        return out
    out.push("dispatch setfloating " + a)
    out.push("dispatch resizewindowpixel exact " + r.width + " " + r.height + "," + a)
    out.push("dispatch movewindowpixel exact " + r.x + " " + r.y + "," + a)
    return out
}

// --- events --------------------------------------------------------------

// The events after which the client list has changed: anything else on
// socket2 (a layer opening, the keyboard layout...) needs no new list.
var CLIENT_EVENTS = ["openwindow", "closewindow", "movewindow", "movewindowv2", "windowtitle",
                     "windowtitlev2", "activewindowv2", "urgent", "workspacev2",
                     "fullscreen", "changefloatingmode", "minimized", "focusedmonv2"]

function parseEvent(line) {
    const i = String(line).indexOf(">>")
    if (i < 0)
        return null
    return { name: line.substring(0, i), data: line.substring(i + 2) }
}

function changesClients(name) {
    return CLIENT_EVENTS.indexOf(name) >= 0
}

// --- clock -----------------------------------------------------------------

// 24 hours or 12: "auto" follows the language's own clock (localeFormat,
// the locale's short time format: "h:mm AP" or "HH:mm"), "true"/"false"
// force it. The clock applet's rule (clocklogic.js use24h), kept the same
// by tst_hyprlogic.qml.
function use24h(setting, localeFormat) {
    if (setting === "true" || setting === true)
        return true
    if (setting === "false" || setting === false)
        return false
    return !/a/i.test(String(localeFormat || "").replace(/'[^']*'/g, ""))
}

// --- notification centre ---------------------------------------------------

// Do not disturb is on: until a time still ahead, or an app asked for it.
// The clock applet's rule, for the centre on Hyprland.
function dndActive(inhibitedUntil, now, byApplication) {
    if (byApplication)
        return true
    return inhibitedUntil instanceof Date && !isNaN(inhibitedUntil.getTime()) && inhibitedUntil > now
}

// Seconds left of a focus session, 0 when over or off.
function focusRemaining(until, now) {
    if (!(until instanceof Date) || isNaN(until.getTime()))
        return 0
    return Math.max(0, Math.ceil((until.getTime() - now.getTime()) / 1000))
}

// Automatic hiding of the taskbar. Hidden, the layer surface shrinks to a
// thin strip along the screen edge that still gets the pointer, so moving
// the mouse there brings the bar back.
var HIDDEN_STRIP = 2

// Whether the bar is out of sight: only with the setting on, and never
// while the pointer is on it or a Start / quick settings / centre flyout is open.
function barHidden(autoHide, hovered, popupOpen) {
    return !!autoHide && !hovered && !popupOpen
}

// The surface's height: the whole bar, or the strip while it is hidden.
function surfaceHeight(barHeight, hidden) {
    return hidden ? HIDDEN_STRIP : barHeight
}

// What the bar keeps free of windows: nothing while it hides itself.
function exclusiveZone(barHeight, autoHide) {
    return autoHide ? 0 : barHeight
}

// --- the on-screen display -----------------------------------------------

// plasmashell's icons for a level (shell/osd.cpp), so both desktops agree
function volumeIcon(percent) {
    if (percent <= 25) return "audio-volume-low"
    if (percent <= 75) return "audio-volume-medium"
    if (percent <= 100) return "audio-volume-high"
    if (percent <= 125) return "audio-volume-high-warning"
    return "audio-volume-high-danger"
}

function microphoneIcon(percent) {
    if (percent <= 25) return "microphone-sensitivity-low"
    if (percent <= 75) return "microphone-sensitivity-medium"
    return "microphone-sensitivity-high"
}

// What OsdItem shows for a key ("volume", "microphone", "brightness"),
// from the session's state { volume, muted, micVolume, micMuted,
// brightness }: a level, or words when muted ("muted" and "micMuted",
// which the QML translates). null for anything else.
function osdFor(what, state) {
    const s = state || {}
    switch (what) {
    case "volume":
        if (s.muted || !(s.volume > 0))
            return { icon: "audio-volume-muted", progress: false, value: 0, text: "muted" }
        return { icon: volumeIcon(s.volume), progress: true, value: s.volume, text: "" }
    case "microphone":
        if (s.micMuted || !(s.micVolume > 0))
            return { icon: "microphone-sensitivity-muted", progress: false, value: 0, text: "micMuted" }
        return { icon: microphoneIcon(s.micVolume), progress: true, value: s.micVolume, text: "" }
    case "brightness":
        return { icon: "video-display-brightness", progress: true, value: s.brightness || 0, text: "" }
    }
    return null
}

// Where the display goes as a layer: anchored to the bar's edge only, so
// the compositor centres it along the bar, off the bar's own zone, and
// `gap` from it counted from what it draws (`inset`: its clear room)
function osdLayer(edge, gap, inset) {
    const e = ["top", "left", "right"].indexOf(edge) >= 0 ? edge : "bottom"
    return { edge: e, margin: Math.max(0, (gap || 0) - Math.max(0, inset || 0)) }
}
