# SPDX-License-Identifier: GPL-3.0-or-later
"""The disk unlock screen, BitLocker style: how many tries failed, how many
characters are typed (a recovery key is 48 digits), the password shown on
request (F2), and never the wrong text."""
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("PIL")
from plyscript import Plymouth  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
THEME = REPO / "plymouth" / "rift"
HOOK = REPO / "initramfs" / "rift-plymouth"
FPS = 60
ASK = "Please unlock disk sda3_crypt:"
F2 = "\x1b[[B"


def render(tmp_path_factory, lang):
    root = tmp_path_factory.mktemp("root")
    themes = root / "usr/share/plymouth/themes"
    themes.mkdir(parents=True)
    (themes / "rift").symlink_to(THEME)
    r = subprocess.run(["sh", str(HOOK), "render", lang, ""],
                       env={"PATH": "/usr/bin:/bin", "RIFT_PLYMOUTH_ROOT": str(root)},
                       capture_output=True, text=True, check=True)
    return r.stdout


@pytest.fixture(scope="module")
def script(tmp_path_factory):
    return render(tmp_path_factory, "en")


@pytest.fixture(scope="module")
def script_fr(tmp_path_factory):
    return render(tmp_path_factory, "fr")


def screen(script):
    p = Plymouth(script, THEME, [(1366, 768)])
    p.frames(3)
    p.callback("DisplayPassword", ASK, 0.0)
    p.frames(3)
    return p


def type_text(p, text, count=None):
    """plymouth raises the count, then tells the script the key."""
    n = int(p.globals["last_count"])
    for ch in text:
        n += 1
        p.callback("DisplayPassword", ASK, float(n))
        p.callback("KeyboardInput", ch)
    p.frames(2)


def wrong_once(p, text="x"):
    type_text(p, text)
    p.callback("DisplayNormal")
    p.frames(2)
    p.callback("DisplayPassword", ASK, 0.0)
    p.frames(2)


def test_wrong_password_counts_the_tries(script):
    p = screen(script)
    wrong_once(p)
    assert p.globals["wrong"] and p.globals["tries"] == 1
    assert p.globals["note_text"] == "That password didn't work. Try again."
    wrong_once(p)
    assert p.globals["tries"] == 2
    assert "2 tries" in p.globals["note_text"]
    wrong_once(p)
    assert "3 tries" in p.globals["note_text"]


def test_tries_start_over_when_the_disk_opens(script):
    p = screen(script)
    wrong_once(p)
    wrong_once(p)
    p.message("rift:disk-open")
    p.frames(FPS)
    assert p.globals["tries"] == 0


def test_count_of_typed_characters_is_shown(script):
    p = screen(script)
    type_text(p, "abc")
    assert p.globals["note_text"] == "Characters typed: 3"


def test_a_recovery_key_counts_past_the_bullets(script):
    p = screen(script)
    type_text(p, "1" * 48)
    assert p.globals["shown"] == 23
    assert p.globals["note_text"] == "Characters typed: 48"


def test_french_words(script_fr):
    p = screen(script_fr)
    type_text(p, "abc")
    assert p.globals["note_text"] == "Caractères tapés\u00a0: 3"
    wrong_once(p)
    wrong_once(p)
    assert "2 essais" in p.globals["note_text"]


def test_f2_shows_and_hides_the_password(script):
    p = screen(script)
    type_text(p, "hunter2")
    assert not p.globals["reveal"]
    p.callback("KeyboardInput", F2)
    p.frames(2)
    assert p.globals["reveal"]
    assert p.globals["reveal_shown"] == "hunter2"
    p.callback("KeyboardInput", F2)
    p.frames(2)
    assert not p.globals["reveal"]


def test_shown_digits_are_grouped_like_the_recovery_key(script):
    p = screen(script)
    type_text(p, "123456789012")
    p.callback("KeyboardInput", F2)
    p.frames(2)
    assert p.globals["reveal_shown"] == "123456-789012"


def test_a_long_key_shows_its_end(script):
    p = screen(script)
    type_text(p, "7" * 48)
    p.callback("KeyboardInput", F2)
    p.frames(2)
    shown = p.globals["reveal_shown"]
    assert shown.startswith("...") and len(shown) == 26


def test_backspace_takes_the_last_character_off_the_shown_text(script):
    p = screen(script)
    type_text(p, "abc")
    p.callback("DisplayPassword", ASK, 2.0)
    p.callback("KeyboardInput", "\x7f")
    p.callback("KeyboardInput", F2)
    p.frames(2)
    assert p.globals["reveal_shown"] == "ab"


def test_a_text_that_does_not_match_the_count_is_never_shown(script):
    p = screen(script)
    type_text(p, "abc")
    # the count moved (a paste, a key the script never saw): bullets only
    p.callback("DisplayPassword", ASK, 5.0)
    p.callback("KeyboardInput", F2)
    p.frames(2)
    assert p.globals["reveal_shown"] in ("", None)


def test_f2_does_nothing_without_the_field(script):
    p = Plymouth(script, THEME, [(1366, 768)])
    p.frames(3)
    p.callback("KeyboardInput", F2)
    p.frames(2)
    assert not p.globals["reveal"]


def test_a_wrong_password_hides_it_again_and_forgets_the_text(script):
    p = screen(script)
    type_text(p, "oops")
    wrong_once(p, "")
    assert p.globals["buf"] == ""


def test_a_slow_disk_still_says_the_password_was_wrong(script):
    # every key slot costs a second or more of key derivation: the same
    # question coming back 12 s later is still the wrong password
    p = screen(script)
    type_text(p, "nope")
    p.callback("DisplayNormal")
    p.frames(12 * FPS)
    p.callback("DisplayPassword", ASK, 0.0)
    p.frames(2)
    assert p.globals["wrong"] and p.globals["tries"] == 1


def test_the_next_disk_is_not_a_wrong_password(script):
    p = screen(script)
    type_text(p, "right")
    p.callback("DisplayNormal")
    p.frames(12 * FPS)
    p.callback("DisplayPassword", "Please unlock disk sda4_crypt:", 0.0)
    p.frames(2)
    assert not p.globals["wrong"] and p.globals["tries"] == 0


def test_tries_keep_counting_after_the_eye_went_home(script):
    # the eye goes home 4 s after an answer; that must not forget the tries
    p = screen(script)
    type_text(p, "a")
    p.callback("DisplayNormal")
    p.frames(12 * FPS)
    p.callback("DisplayPassword", ASK, 0.0)
    p.frames(2)
    type_text(p, "b")
    p.callback("DisplayNormal")
    p.frames(12 * FPS)
    p.callback("DisplayPassword", ASK, 0.0)
    p.frames(2)
    assert p.globals["tries"] == 2 and "2 tries" in p.globals["note_text"]


def test_the_hint_asks_for_the_key_as_it_is_written(script, script_fr):
    # a disk made before the key slot without dashes opens only with them:
    # the hint asks for the key the way the installer wrote it down
    assert "dashes included" in script
    assert "tirets compris" in script_fr
