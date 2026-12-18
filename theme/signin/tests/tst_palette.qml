import QtQuick
import QtTest
import org.rift.signin
import "Setup.js" as Setup

TestCase {
    id: test
    name: "Palette"
    width: 640
    height: 360
    when: windowShown
    // a TestCase is hidden by default, and so is everything made in it
    visible: true

    function initTestCase() {
        Setup.assets(RiftPalette)
    }

    function cleanup() {
        RiftPalette.highContrast = false
        RiftPalette.largerText = false
    }

    function test_colours() {
        verify(Qt.colorEqual(RiftPalette.text, "#f1f0f4"))
        verify(Qt.colorEqual(RiftPalette.textSecondary, "#b5b3bc"))
        verify(Qt.colorEqual(RiftPalette.accent, "#7b3cff"))
        verify(Qt.colorEqual(RiftPalette.glow, RiftPalette.accent))
        verify(Qt.colorEqual(RiftPalette.error, "#ff7a9a"))
        compare(RiftPalette.lockTint, 0.45)
        compare(RiftPalette.signInTint, 0.62)
    }

    function test_high_contrast() {
        RiftPalette.highContrast = true
        verify(Qt.colorEqual(RiftPalette.text, "#ffffff"))
        verify(Qt.colorEqual(RiftPalette.focus, "#ffd400"))
        compare(RiftPalette.focusWidth, 3)
    }

    function test_larger_text() {
        compare(RiftPalette.textScale, 1.0)
        RiftPalette.largerText = true
        compare(RiftPalette.textScale, 1.25)
    }

    function test_pictures() {
        verify(RiftPalette.icon("power").toString().match(/assets\/signin\/icons\/power\.svg$/))
        verify(RiftPalette.defaultPicture(1080).toString().match(/1920x1080\.png$/))
        verify(RiftPalette.defaultPicture(2160).toString().match(/3840x2160\.png$/))
        verify(RiftPalette.defaultBlurred(1080).toString().match(/rift-night-blur-1920\.jpg$/))
        verify(RiftPalette.isDefaultPicture(RiftPalette.defaultPicture(1080)))
        verify(!RiftPalette.isDefaultPicture("file:///tmp/other.png"))
    }

    Component {
        id: backdropComponent
        Backdrop {
            width: 640
            height: 360
        }
    }

    // the software scene graph draws no blur: the pre-blurred picture of
    // the default wallpaper stands in, or a stronger tint
    function test_backdrop_software_fallback() {
        var b = createTemporaryObject(backdropComponent, test)
        verify(b)
        if (!b.software) {
            // with a GPU the blur is drawn live
            verify(!b.usesBlurEffect)
            b.blurred = true
            verify(b.usesBlurEffect)
            verify(!b.usesPreblurred)
            return
        }
        verify(!b.usesPreblurred)
        b.blurred = true
        tryCompare(b, "usesPreblurred", true)
        b.source = Qt.resolvedUrl("../../assets/signin/face-512.png")
        compare(b.blurredSource.toString(), "")
        verify(!b.usesPreblurred)
    }

    Component {
        id: pictureComponent
        UserPicture {}
    }

    function test_user_picture_fallback() {
        var p = createTemporaryObject(pictureComponent, test)
        compare(p.shown, RiftPalette.defaultFace)
        p.source = "file:///nonexistent/face.png"
        tryCompare(p, "shown", RiftPalette.defaultFace)
        var other = Qt.resolvedUrl("../../assets/signin/face-256.png")
        p.source = other
        tryVerify(function () { return p.shown.toString() === other.toString() })
        compare(p.ring, true)
        p.size = 40
        compare(p.ring, false)
        compare(p.glow, false)
    }
}
