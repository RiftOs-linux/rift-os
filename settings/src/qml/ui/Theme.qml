// SPDX-License-Identifier: GPL-3.0-or-later
// The look of Rift Settings in one place: colours, type, sizes and
// motion. Every component under ui/ and every page reads from here and
// never writes a colour of its own.
//
// Colours are the Rift tokens (theme/tokens/rift-tokens.json, the same
// values as org.rift.ui Tokens): Night or Day follows the colour scheme
// in use (Rift Night, Rift Day, Plasma's day/night switch) and the
// accent follows the user's accent colour. Values with alpha are drawn
// over the window backdrop; the *Solid ones are what they look like on
// an opaque window. Sizes are logical pixels, the metrics of a Windows
// Settings row with Rift's few changes (radius 6, rows of 64 without a
// description). Durations are the Fluent ones, scaled by the user's
// animation speed and 0 when animations are off.
pragma Singleton

import QtQuick
import org.kde.kirigami as Kirigami

QtObject {
    id: theme

    // The colour scheme of the application window. Kirigami.Theme sits on
    // this object itself: read through a child item it answers black.
    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false

    readonly property var _scheme: readScheme(Kirigami.Theme.backgroundColor,
                                              Kirigami.Theme.textColor,
                                              Kirigami.Theme.highlightColor)
    // "night" or "day" pins the mode (the gallery, a preview card),
    // "" follows the colour scheme
    property string forceMode: ""
    readonly property bool night: forceMode === "night" ? true
                                : forceMode === "day" ? false : _scheme.night
    readonly property bool day: !night
    // A colour picked by hand for a preview; "" follows the scheme.
    property color forceAccent: "transparent"

    // --- accent -------------------------------------------------------
    readonly property color accent: forceAccent.a > 0 ? forceAccent : _scheme.accent
    readonly property bool defaultAccent: Qt.colorEqual(accent, "#6b6b6b")
    readonly property var _accent: defaultAccent ? (night ? _nightAccent : _dayAccent)
                                                 : deriveAccent(accent, night)
    readonly property var _nightAccent: ({ hover: "#767676", pressed: "#5c5c5c", text: "#a1a1a1", disabled: "#333333", onAccent: "#ffffff" })
    readonly property var _dayAccent: ({ hover: "#5f5f5f", pressed: "#535353", text: "#5c5c5c", disabled: "#c1c1c1", onAccent: "#ffffff" })
    readonly property color accentHover: _accent.hover
    readonly property color accentPressed: _accent.pressed
    // links and accent text on the page
    readonly property color accentText: _accent.text
    readonly property color accentDisabled: _accent.disabled
    readonly property color textOnAccent: _accent.onAccent
    // The far end of the accent gradient (nav pill, toggles, focus glow):
    // the accent itself, so those read as one flat colour
    readonly property color accentGlowEnd: accent
    // the soft light around focused and primary things
    readonly property color glow: Qt.alpha(accent, night ? 0.22 : 0.14)

    // --- surfaces ------------------------------------------------------
    // The window: bg.base, see-through over the blurred wallpaper when
    // the window gets blur (90 % Night, 88 % Day), opaque otherwise.
    readonly property color backdrop: night ? "#e6141414" : "#e0f4f4f4"
    readonly property color backdropSolid: night ? "#141414" : "#f4f4f4"
    // nav pane and side areas
    readonly property color paneSolid: night ? "#101010" : "#eeeeee"
    // the content area beside the nav pane (bg.layer)
    readonly property color layer: night ? "#08ffffff" : "#99ffffff"
    readonly property color layerSolid: night ? "#1b1b1b" : "#fbfbfb"
    // settings cards (bg.card, bg.card.hover; pressed one step back)
    readonly property color card: night ? "#0dffffff" : "#d9ffffff"
    readonly property color cardSolid: night ? "#212121" : "#ffffff"
    readonly property color cardHover: night ? "#14ffffff" : "#f7f7f7"
    readonly property color cardPressed: night ? "#09ffffff" : "#f1f1f1"
    readonly property color cardBorder: night ? "#33000000" : "#12161616"
    // the 1 px lit top edge of a card, Night only (Day has its shadow)
    readonly property color cardTopEdge: night ? "#0fffffff" : "transparent"
    // popups, combo lists, dialogs: the highest solid layer
    readonly property color flyout: night ? "#202020" : "#ffffff"
    readonly property color flyoutFooter: night ? "#1a1a1a" : "#f4f4f4"
    // behind a dialog
    readonly property color smoke: night ? "#66000000" : "#4c161616"

    // --- controls ------------------------------------------------------
    readonly property color control: night ? "#12ffffff" : "#d9ffffff"
    readonly property color controlHover: night ? "#1affffff" : "#f7f7f7"
    readonly property color controlPressed: night ? "#0affffff" : "#f1f1f1"
    readonly property color controlDisabled: night ? "#1c1c1c" : "#f1f1f1"
    readonly property color inputActive: night ? "#101010" : "#ffffff"
    readonly property color subtleHover: night ? "#0fffffff" : "#0a161616"
    readonly property color subtlePressed: night ? "#0affffff" : "#06161616"
    readonly property color subtleSelected: night ? "#17ffffff" : "#0f161616"
    readonly property color strokeControl: night ? "#12ffffff" : "#14161616"
    readonly property color strokeControlBottom: night ? "#0affffff" : "#29161616"
    // checkbox, radio, toggle and slider rails at rest: 3:1 on any layer
    readonly property color strokeStrong: night ? "#898989" : "#838383"
    readonly property color strokeSurface: night ? "#17ffffff" : "#1a161616"
    readonly property color divider: night ? "#14ffffff" : "#14161616"

    // --- text ----------------------------------------------------------
    readonly property color text: night ? "#f1f1f1" : "#161616"
    readonly property color textSecondary: night ? "#b4b4b4" : "#535353"
    readonly property color textTertiary: night ? "#959595" : "#6b6b6b"
    readonly property color textDisabled: night ? "#797979" : "#8a8a8a"

    // --- focus (keyboard only) -----------------------------------------
    readonly property color focusOuter: night ? "#f1f1f1" : "#161616"
    readonly property color focusInner: night ? "#b2000000" : "#b2ffffff"

    // --- status ----------------------------------------------------------
    readonly property color critical: night ? "#ff6b85" : "#c4264b"
    readonly property color caution: night ? "#ffc857" : "#9a6200"
    readonly property color success: night ? "#5fe0a1" : "#0e7c48"
    readonly property color info: night ? "#8fb8ff" : "#2f5fc9"
    readonly property color shadow: night ? "#000000" : "#161616"

    // --- brand, the same in both modes ----------------------------------
    readonly property color brandGray: "#6b6b6b"
    readonly property color brandLightGray: "#818181"

    // --- type (Inter; Rift's body is 10 pt, Segoe's 14 px optically) ----
    readonly property font caption: Qt.font({ family: "Inter", pointSize: 9, weight: Font.Normal })
    readonly property font captionStrong: Qt.font({ family: "Inter", pointSize: 9, weight: Font.DemiBold })
    readonly property font body: Qt.font({ family: "Inter", pointSize: 10, weight: Font.Normal })
    readonly property font bodyStrong: Qt.font({ family: "Inter", pointSize: 10, weight: Font.DemiBold })
    readonly property font bodyLarge: Qt.font({ family: "Inter", pointSize: 12.75, weight: Font.Normal })
    readonly property font tileTitle: Qt.font({ family: "Inter", pointSize: 11.25, weight: Font.DemiBold })
    readonly property font subtitle: Qt.font({ family: "Inter", pointSize: 14.25, weight: Font.DemiBold })
    readonly property font title: Qt.font({ family: "Inter Display", pointSize: 20.25, weight: Font.DemiBold })
    readonly property font titleLarge: Qt.font({ family: "Inter Display", pointSize: 28.5, weight: Font.DemiBold })
    readonly property int captionLineHeight: 16
    readonly property int bodyLineHeight: 20
    readonly property int subtitleLineHeight: 26
    readonly property int titleLineHeight: 34

    // --- geometry ------------------------------------------------------
    readonly property int s1: 2
    readonly property int s2: 4
    readonly property int s3: 8
    readonly property int s4: 12
    readonly property int s5: 16
    readonly property int s6: 20
    readonly property int s7: 24
    readonly property int s8: 32

    readonly property real radiusControl: 6        // buttons, fields, cards, info bars
    readonly property real radiusOverlay: 8        // popups, dialogs, tiles
    readonly property real radiusSmall: 2          // progress, slider rails

    readonly property int controlHeight: 32
    readonly property int controlMinWidth: 120     // the right side of a card
    readonly property int iconSize: 20             // card and nav icons
    readonly property int actionIconSize: 13       // chevron, open-elsewhere
    readonly property int cardPadding: 16
    readonly property int cardMinHeight: 68        // a row with a description
    readonly property int cardMinHeightCompact: 64 // a row without one
    readonly property int cardIconLeft: 18         // padding 16 + 2
    readonly property int cardTextLeft: 58         // where every row's text starts
    readonly property int cardHeaderGap: 24        // header block to its control
    readonly property int cardActionGap: 14        // control to chevron
    readonly property int cardWrapWidth: 476       // below this the control goes under
    readonly property int cardWrapWidthNoIcon: 286
    readonly property int cardSpacing: 4
    readonly property int expanderRowHeight: 52
    readonly property int sectionHeaderTop: 28
    readonly property int sectionHeaderBottom: 8
    readonly property int toggleWidth: 40
    readonly property int toggleHeight: 20
    readonly property int toggleKnob: 12
    readonly property int toggleKnobHover: 14
    readonly property int sliderWidth: 240
    readonly property int sliderTrack: 4
    readonly property int sliderThumb: 20
    readonly property int progressHeight: 3
    readonly property int pillWidth: 3
    readonly property int pillHeight: 18
    readonly property int contentMaxWidth: 1000
    readonly property int contentPadding: 32
    readonly property int tileMinWidth: 260
    readonly property int tileMinHeight: 96
    readonly property int tileIconSize: 40
    readonly property int dialogMinWidth: 320
    readonly property int dialogMaxWidth: 548
    readonly property int popupItemHeight: 32
    readonly property int focusRingOffset: 3       // outer 2 + inner 1, outside the control

    // --- motion ------------------------------------------------------
    // Plasma's animation speed (kdeglobals AnimationDurationFactor) as
    // Kirigami reads it: 200 ms at speed 1. Writable for the tests.
    property real motionFactor: Kirigami.Units.longDuration / 200
    // "no animations" leaves Kirigami 1 ms: that is off
    readonly property bool animationsOff: motionFactor * 200 <= 1
    readonly property int durationFaster: animationsOff ? 0 : Math.round(83 * motionFactor)
    readonly property int durationFast: animationsOff ? 0 : Math.round(167 * motionFactor)
    readonly property int durationNormal: animationsOff ? 0 : Math.round(250 * motionFactor)
    readonly property int durationSlow: animationsOff ? 0 : Math.round(333 * motionFactor)
    readonly property int durationFlash: animationsOff ? 0 : Math.round(1200 * motionFactor)
    // enter: decelerate, like cubic-bezier(0, 0, 0, 1); exit: accelerate
    readonly property int easingEnter: Easing.OutQuint
    readonly property int easingFast: Easing.OutCubic
    readonly property int easingExit: Easing.InCubic

    // --- helpers ------------------------------------------------------

    // Night or Day and the accent, from a window background, its text
    // and the highlight. Before the platform theme is loaded every role
    // is black; Qt's own palette and Plasma's built-in one are what a
    // program gets with no colour scheme at all. Rift never ships those,
    // so all three paint Rift Night with the Rift accent.
    function readScheme(background, text, highlight) {
        if (contrast(background, text) <= 1.5 || isFallbackPalette(background, highlight))
            return { night: true, accent: Qt.color("#6b6b6b") }
        return { night: luminance(background) < 0.5, accent: Qt.color(highlight) }
    }

    function isFallbackPalette(background, highlight) {
        const windows = ["#efefef", "#eff0f1"]
        const highlights = ["#308cc6", "#3daee9"]
        return windows.some(c => Qt.colorEqual(background, c))
            && highlights.some(c => Qt.colorEqual(highlight, c))
    }

    // WCAG 2 relative luminance
    function luminance(c) {
        c = Qt.color(c)
        function lin(v) { return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4) }
        return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b)
    }

    function contrast(a, b) {
        const la = luminance(a), lb = luminance(b)
        return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)
    }

    // a moved toward b by t (0..1), opaque, kept on 8 bits
    function mix(a, b, t) {
        a = Qt.color(a); b = Qt.color(b)
        function ch(x, y) { return Math.round((x + (y - x) * t) * 255) / 255 }
        return Qt.rgba(ch(a.r, b.r), ch(a.g, b.g), ch(a.b, b.b), 1)
    }

    // The shades of any accent: hover and pressed a step lighter or
    // darker, text on it white or Rift ink (whichever reads), and an
    // accent text colour lightened (Night) or darkened (Day) until it
    // reads on the window. The Qt style derives them the same way.
    function deriveAccent(accent, isNight) {
        accent = Qt.color(accent)
        const base = Qt.color(isNight ? "#141414" : "#f4f4f4")
        const light = Qt.color("#ffffff"), dark = Qt.color("#161616")
        const onAccent = contrast(light, accent) >= 4.5 ? light
                       : contrast(dark, accent) >= 4.5 ? dark
                       : contrast(light, accent) >= contrast(dark, accent) ? light : dark
        const lighter = Qt.colorEqual(onAccent, dark)
        const toward = isNight ? "#ffffff" : "#000000"
        let text = accent
        let t = 0
        while (contrast(text, base) < 4.5 && t < 1) {
            t = Math.min(1, t + 0.02)
            text = mix(accent, toward, t)
        }
        const disabled = mix(base, accent, 0.35)
        return {
            hover: mix(accent, isNight || lighter ? "#ffffff" : "#000000", 0.12),
            pressed: mix(accent, lighter ? "#ffffff" : "#000000", isNight ? 0.12 : 0.24),
            text: text,
            disabled: disabled,
            onAccent: onAccent
        }
    }

    // A status name ("success", "caution", "critical", "info") as a colour
    function statusColor(status) {
        switch (status) {
        case "success": return success
        case "caution": case "warning": return caution
        case "critical": case "error": return critical
        case "info": case "informational": return info
        }
        return textSecondary
    }
}
