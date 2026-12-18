// BarEdge.js: flyouts, toasts and displays against a taskbar on any edge.
import QtQuick
import QtTest

import "../qml/BarEdge.js" as BarEdge

TestCase {
    name: "BarEdge"

    readonly property var screenRect: ({ x: 0, y: 0, width: 1920, height: 1080 })
    // a second screen to the right of the first
    readonly property var second: ({ x: 1920, y: 0, width: 1280, height: 1024 })
    readonly property var button: ({ x: 940, y: 1036, width: 40, height: 40 })

    function test_unknown_edges_are_the_bottom() {
        compare(BarEdge.normal("left"), "left")
        compare(BarEdge.normal(""), "bottom")
        compare(BarEdge.normal("middle"), "bottom")
        compare(BarEdge.normal(undefined), "bottom")
        verify(BarEdge.vertical("left"))
        verify(BarEdge.vertical("right"))
        verify(!BarEdge.vertical("top"))
        verify(!BarEdge.vertical("bottom"))
    }

    function test_plasma_locations() {
        compare(BarEdge.fromPlasma(3), "top")
        compare(BarEdge.fromPlasma(4), "bottom")
        compare(BarEdge.fromPlasma(5), "left")
        compare(BarEdge.fromPlasma(6), "right")
        compare(BarEdge.fromPlasma(0), "")
        // a floating applet follows the setting
        compare(BarEdge.of(0, "top"), "top")
        compare(BarEdge.of(5, "top"), "left")
    }

    function test_free_screen() {
        compare(BarEdge.free("bottom", screenRect, 48), { x: 0, y: 0, width: 1920, height: 1032 })
        compare(BarEdge.free("top", screenRect, 48), { x: 0, y: 48, width: 1920, height: 1032 })
        compare(BarEdge.free("left", screenRect, 48), { x: 48, y: 0, width: 1872, height: 1080 })
        compare(BarEdge.free("right", second, 48), { x: 1920, y: 0, width: 1232, height: 1024 })
    }

    // the bottom keeps the place every flyout had before the setting
    function test_bottom_is_above_the_bar() {
        const p = BarEdge.place("bottom", screenRect, 48, 12, 360, 400, "end", null, 12)
        compare(p.x, 1920 - 360 - 12)
        compare(p.y, 1080 - 48 - 12 - 400)
    }

    function test_each_edge_keeps_off_the_bar() {
        const top = BarEdge.place("top", screenRect, 48, 12, 360, 400, "end", null, 12)
        compare(top, { x: 1548, y: 60 })
        const left = BarEdge.place("left", screenRect, 48, 12, 360, 400, "start", null, 12)
        compare(left, { x: 60, y: 12 })
        const right = BarEdge.place("right", screenRect, 48, 12, 360, 400, "end", null, 12)
        compare(right, { x: 1920 - 48 - 12 - 360, y: 1080 - 400 - 12 })
    }

    function test_centred_on_a_button_and_kept_on_screen() {
        const p = BarEdge.place("bottom", screenRect, 48, 12, 200, 100, "anchor", button, 8)
        compare(p.x, 960 - 100)
        // a button at the far end: the flyout stays on the screen
        const edgeButton = { x: 1900, y: 1036, width: 20, height: 40 }
        compare(BarEdge.place("bottom", screenRect, 48, 12, 200, 100, "anchor", edgeButton, 8).x, 1920 - 200 - 8)
        // on a side the button's centre is along y
        const sideButton = { x: 4, y: 500, width: 40, height: 40 }
        const s = BarEdge.place("left", screenRect, 48, 12, 200, 100, "anchor", sideButton, 8)
        compare(s, { x: 60, y: 520 - 50 })
    }

    function test_on_a_second_screen() {
        const p = BarEdge.place("right", second, 48, 12, 300, 200, "start", null, 10)
        compare(p, { x: 1920 + 1280 - 48 - 12 - 300, y: 10 })
    }

    function test_flyouts_come_out_of_the_bar() {
        compare(BarEdge.slide("bottom", 40), { x: 0, y: 40 })
        compare(BarEdge.slide("top", 40), { x: 0, y: -40 })
        compare(BarEdge.slide("left", 40), { x: -40, y: 0 })
        compare(BarEdge.slide("right", 40), { x: 40, y: 0 })
    }

    function test_toasts_and_displays_stay_off_the_bar() {
        compare(BarEdge.corner("bottom", screenRect, 48, 12, 360, 100), { x: 1548, y: 1080 - 48 - 12 - 100 })
        compare(BarEdge.corner("top", screenRect, 48, 12, 360, 100), { x: 1548, y: 1080 - 12 - 100 })
        compare(BarEdge.corner("right", screenRect, 48, 12, 360, 100), { x: 1920 - 48 - 12 - 360, y: 968 })
        compare(BarEdge.osd("bottom", screenRect, 48, 24, 200, 48), { x: 860, y: 1080 - 48 - 24 - 48 })
        compare(BarEdge.osd("left", screenRect, 48, 24, 200, 48), { x: 48 + Math.round((1872 - 200) / 2), y: 1080 - 24 - 48 })
    }
}
