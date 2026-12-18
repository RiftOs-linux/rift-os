"""The bar's screen edge ([Taskbar] Position): what ships, and that every
piece that opens from the bar or sits against it follows the edge.

The bottom stays the default, so nothing moves for someone who never
touches the setting. Each flyout, toast and on-screen display places
itself through BarEdge.js (shell/lib/qml), whose own test is lib-baredge;
this file checks that none of them still assumes a bar at the bottom.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


UI = ("shell", "plasmoids")


def test_bottom_is_the_shipped_edge():
    assert re.search(r"^Position=bottom$", read("shell", "lib", "riftshellrc"), re.M)
    tokens = read("shell", "lib", "qml", "ShellTokens.qml")
    assert re.search(r"barEdge:\s*BarEdge\.normal\(ShellSettings\.position\)", tokens)
    assert "barVertical" in tokens
    cmake = read("shell", "lib", "CMakeLists.txt")
    assert "BarEdge.js" in cmake


# every piece that opens from the bar, with what proves it reads the edge
PLACED = {
    ("org.rift.start", "main.qml"): "BarEdge.place",
    ("org.rift.start", "StartFrame.qml"): "BarEdge.slide",
    ("org.rift.quicksettings", "main.qml"): "BarEdge.place",
    ("org.rift.quicksettings", "QuickPanel.qml"): "BarEdge.slide",
    ("org.rift.clock", "CentrePlacement.qml"): "BarEdge.place",
    ("org.rift.clock", "Centre.qml"): "BarEdge.slide",
    ("org.rift.clock", "toasts/ToastStack.qml"): "BarEdge.free",
    ("org.rift.taskbar", "ThumbnailFlyout.qml"): "BarEdge.place",
    ("org.rift.taskbar", "OverflowFlyout.qml"): 'edge === "left"',
}


def test_every_flyout_follows_the_edge():
    for (applet, name), needle in PLACED.items():
        text = read(*UI, applet, "contents", "ui", *name.split("/"))
        assert needle in text, f"{applet}/{name} does not place itself against the bar's edge"
    assert "BarEdge.place" in read("shell", "lib", "qml", "PanelMenu.qml")
    # the on-screen display: plasmashell places it against the panel (Rift's
    # plasma-workspace, 0007), the look only gives its clear room; on
    # Hyprland it is a layer on the bar's edge
    osd = read("shell", "osd", "Osd.qml")
    assert "shadowMargin" in osd
    assert not re.search(r"^\s*[xy]:", osd, re.M), "Osd.qml must leave its place to plasmashell"
    assert "Logic.osdLayer(ShellTokens.barEdge" in read("hyprland", "shell", "qml", "OsdPopup.qml")
    # the input panel (Win+.) reads the edge and the bar's height
    panel = read("shell", "inputpanel", "src", "panel.cpp")
    assert "Placement::freeArea" in panel and '"Position"' in panel and '"BarHeight"' in panel


def test_rows_stack_on_a_side():
    for applet, name in (("org.rift.start", "StartRow.qml"), ("org.rift.quicksettings", "QuickPill.qml"),
                         ("org.rift.clock", "ClockButton.qml")):
        text = read(*UI, applet, "contents", "ui", name)
        assert re.search(r"property bool vertical", text), name
        assert re.search(r"columns:\s*\w+\.vertical \? 1", text), name
    assert re.search(r"property string edge", read(*UI, "org.rift.taskbar", "contents", "ui", "TaskBar.qml"))
    # on Plasma the applets read their panel's own location
    for applet in ("org.rift.start", "org.rift.taskbar", "org.rift.quicksettings", "org.rift.clock"):
        assert "BarEdge.of(Plasmoid.location" in read(*UI, applet, "contents", "ui", "main.qml"), applet


def test_hyprland_panel_goes_to_the_edge():
    panel = read("hyprland", "shell", "qml", "Panel.qml")
    assert "ShellTokens.barEdge" in panel
    for anchor in ("AnchorTop", "AnchorBottom", "AnchorLeft", "AnchorRight"):
        assert anchor in panel
    assert re.search(r'edge === "left"', panel) and re.search(r'edge === "right"', panel)
    for name in ("StartPopup.qml", "QuickPopup.qml"):
        assert "BarEdge.place" in read("hyprland", "shell", "qml", name), name
    assert 'barEdge === "top"' in read("hyprland", "shell", "qml", "CentrePopup.qml")


def test_hyprland_start_row_resizes_on_a_live_move():
    # a Loader size left undefined keeps the item's size from the other edge
    panel = read("hyprland", "shell", "qml", "Panel.qml")
    block = panel[panel.index("id: startRow"):panel.index('Views.url("org.rift.start", "StartRow.qml")')]
    block = "\n".join(line.split("//")[0] for line in block.splitlines())
    assert "undefined" not in block
    assert "item.implicitHeight" in block and "item.implicitWidth" in block
