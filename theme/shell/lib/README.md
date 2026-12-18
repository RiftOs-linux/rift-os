# org.rift.shell

The QML module every part of the shell builds on. Colours, radii and type
come from `org.rift.ui` (theme/qml, in rift-style); this module adds what
is the shell's own.

    import org.rift.ui      // Tokens, Acrylic, Pill, FocusRing...
    import org.rift.shell   // what is below

The shell's tokens are `ShellTokens`, not `Tokens`: two modules giving the
same type name cannot be imported together.

## Types

| Type | What it is |
|---|---|
| `ShellSettings` (singleton) | every key of `riftshellrc`, checked, followed live; setters for what the shell writes (pins, recent searches, jump lists, focus end, tile order) |
| `ShellTokens` (singleton) | taskbar and flyout sizes, the shell's colours (also `taskbar*` colours for what sits on the taskbar, which keeps its own shade in Day), durations |
| `Motion` (singleton) | Windows' curves as `QEasingCurve` values: `easing: Motion.entrance`, `.exit`, `.pointToPoint` |
| `Launcher` (singleton) | `launch(desktopId)`, `openUrl(url)`, `openSettings(page)` (`rift-settings --page <id>`), `invokeShortcut(component, name)` |
| `UpdateState` (singleton) | Rift Update's `state.json` (docs/state.md of the update repo); `updateAndRestart()`, `updateAndShutdown()`, `armFailed(reason)` |
| `RecentlyAddedModel` | apps new in the last 7 days and not opened since (roles `desktopId`, `name`, `iconName`, `added`) |
| `GlobalShortcut` | a kglobalaccel action of `plasmashell`: `name`, `text`, `sequence`, `onActivated` |
| `BlurBehind` | blur behind a window, cut to an item's rounded shape; `active` says whether to draw see-through |
| `AcrylicSurface` | the Rift acrylic of a flyout: tint, inner line, gray rim when `focused`, opaque without blur |
| `PanelButton` | taskbar button: 40 x 40 backplate, press scale 0.9, `selected`, `toolTipText`, `onTaskbar` |
| `ActiveOutput` (singleton) | the screen in use (KWin's active output, where the pointer is): `screen()`, `geometry()` |
| `AppJumpList` | an app's tasks (.desktop actions) and recent files, for the taskbar's right-click menu |
| `PanelMenu` | a taskbar menu: RiftMenu rows in a window of its own above the bar, `open(item, x)`, `addItem()`, `clear()` |
| `RiftMenu`, `RiftMenuItem`, `RiftMenuSeparator` | the shell's menus (radius 8, rows 32, keys on the right), in a window of their own |
| `RiftSlider` | quick settings slider |
| `RiftToggleTile` | quick settings tile, 96 x 48, `split` for the "›" part |
| `RiftTooltip` | 4 px corners, 500 ms delay |

## riftshellrc

`riftshellrc` here is installed to `/etc/xdg` and lists every key with
its default; the key table in `src/shellsettings.cpp` must say the same
(a test checks it). The names are those of shell.md 3.21. A value that
is not allowed falls back to the default; a few values of Rift Settings'
first plan are read too (`iconLabel`, `whenFull`, `mainAndOpen`,
`morePins`, `moreRecommended`), but writers use the names in the file.

`[Appearance] Look` is `windows11` or `windows10`: in the Windows 10 look
`alignment` answers `left` unless `[Taskbar] AlignIcons` is `center` (it is
`auto` as shipped: follow the look; `left` and `center` are the person's own
choice and hold for either look), and the shell's corners are square.
`[Taskbar] IconSize` (16-40, 24) and `BarHeight` (40-72, 48) size the icons
and the bar; `ShellTokens` derives the button size and pitch from them.
`[Taskbar] Position` (`bottom` as shipped, `top`, `left`, `right`) is the
screen edge the bar sits on; `BarEdge` (BarEdge.js, `import org.rift.shell`)
places every flyout, toast and on-screen display against that edge, and the
rows stack their buttons when the bar stands on a side.
On Hyprland, `AutoHide` slides the bar away (the surface shrinks to a
2 px strip that still takes the pointer).
The window decoration of the style reads the same key.

Keys added for other parts: `[Start] Tiles` and `[Start] TileColumns` (the
tiles of the Windows 10 Start, written by it), `[Start] PinnedFolders` (folders of pins,
written by the Start menu), `[Start] RestartNeeded` (a reason id; a dot
on the power button while it is set), `[Notifications] LockBadges`.

## Tests

`ctest -R lib-` runs `shellsettings`, `updatestate`, `recentlyadded` and
`components`. `tests/gallery.qml` shows every piece:

    QML_IMPORT_PATH=<build>/qml:theme/qml qml6 shell/lib/tests/gallery.qml [-- --day]
