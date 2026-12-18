"""Rift Proton is its own package now (packages/rift-proton: GE-Proton
built by Rift, with Steam's bridge); rift-gaming brings it and no longer
ships the first Rift Proton, a launcher on rift-wine."""
import pathlib
import re

import pytest

BASE = pathlib.Path(__file__).resolve().parents[3]


def gaming_stanza():
    control = (BASE / "debian/control").read_text()
    return re.search(r"^Package: rift-gaming\n(.*?)(?=^Package: )", control, re.S | re.M).group(1)


def test_rift_gaming_brings_rift_proton():
    depends = re.search(r"^Depends:(.*?)(?=^\S)", gaming_stanza(), re.S | re.M).group(1)
    assert re.search(r"(^|[\s,])rift-proton\s*,", depends)


def test_rift_gaming_no_longer_ships_the_launcher():
    paths = (BASE / "debian/rift-release-paths").read_text()
    lines = [l for l in paths.splitlines() if l.startswith("rift-gaming ")]
    assert not [l for l in lines if "compatibilitytools.d/rift-proton" in l or "rift-proton-setup" in l]
    assert not (BASE / "release/proton/proton").exists()


def test_rift_proton_takes_over_the_launcher_s_files():
    # rift-base is built alone (the image copies one package per build dir):
    # the sibling package is only there in the full source tree, where
    # tests/test_proton_in_image.sh and this test run together.
    sibling = BASE.parent / "rift-proton/debian/control"
    if not sibling.exists():
        pytest.skip("packages/rift-proton is not beside rift-base in this build tree")
    control = sibling.read_text()
    assert "\nReplaces: rift-gaming\n" in control and "Breaks:" not in control
