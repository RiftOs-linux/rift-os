# SPDX-License-Identifier: GPL-3.0-or-later
"""Kernel security updates go in with the rest: Ubuntu's through its meta
package, the Rift kernel by name (each of its versions is a new package),
and the old ones left to apt's own rule, which keeps the newest two."""
from conftest import ru


def test_ubuntu_kernel_comes_with_the_upgrade():
    # the meta package pulls the new ABI in: --with-new-pkgs is what lets it
    assert ru.upgrade_args([]) == ["upgrade", "--with-new-pkgs"]
    out = ("Inst linux-generic-hwe-26.04 [7.0.0-42.42] (7.0.0-43.43 Ubuntu:26.04/resolute-security [amd64])\n"
           "Inst linux-image-7.0.0-43-generic (7.0.0-43.43 Ubuntu:26.04/resolute-security [amd64])\n")
    kinds = {p["name"]: p["kind"] for p in ru.parse_simulation(out)}
    assert kinds == {"linux-generic-hwe-26.04": "kernel", "linux-image-7.0.0-43-generic": "kernel"}
    assert all(ru.OFFLINE_PACKAGES.match(n) for n in kinds)


def test_newer_rift_kernel_is_added():
    images = ["linux-image-7.0.14-rift"]
    available = ["linux-image-7.0.14-rift", "linux-image-7.0.15-rift", "linux-image-7.0.9-rift",
                 "linux-image-7.0.15-rift-dbg", "linux-headers-7.0.15-rift"]
    assert ru.kernel_followups(images, [], available) == ["linux-image-7.0.15-rift"]
    # its headers too when the old ones are there (DKMS needs them)
    assert ru.kernel_followups(images, ["linux-headers-7.0.14-rift"], available) == \
        ["linux-image-7.0.15-rift", "linux-headers-7.0.15-rift"]
    assert ru.upgrade_args(["linux-image-7.0.15-rift"]) == \
        ["upgrade", "--with-new-pkgs", "linux-image-7.0.15-rift"]


def test_nothing_without_a_rift_kernel_or_a_newer_one():
    assert ru.kernel_followups([], [], ["linux-image-7.0.15-rift"]) == []
    assert ru.kernel_followups(["linux-image-7.0.15-rift"], [], ["linux-image-7.0.15-rift"]) == []
    # numbers, not letters: 7.0.9 is older than 7.0.14
    assert ru.kernel_followups(["linux-image-7.0.14-rift"], [], ["linux-image-7.0.9-rift"]) == []


class Apt:
    def __init__(self, installed, available, installable=True):
        self.installed, self.available, self.calls = installed, available, []
        self.installable = installable

    def run(self, cmd, timeout=0):
        self.calls.append(cmd)
        if cmd[0] == "dpkg-query":
            import fnmatch
            names = [n for n in self.installed if fnmatch.fnmatch(n, cmd[-1])]
            return 0, "".join("%s install ok installed\n" % n for n in names), ""
        if cmd[:2] == ["apt-cache", "show"]:
            return (0 if cmd[2] in self.available else 100), "", ""
        if cmd[:2] == ["apt-cache", "pkgnames"]:
            return 0, "".join(n + "\n" for n in self.available if n.startswith(cmd[2])), ""
        if cmd[0] == "apt-get" and "install" in cmd:
            return (0 if self.installable else 100), "", ""
        return 0, "", ""


def test_reads_the_system(monkeypatch):
    apt = Apt(["linux-image-7.0.14-rift", "linux-image-7.0.0-43-generic"],
              ["linux-image-7.0.14-rift", "linux-image-7.0.16-rift"])
    monkeypatch.setattr(ru, "run", apt.run)
    monkeypatch.setattr(ru, "FOLLOW_RIFT_KERNEL", True)
    assert ru.rift_kernel_followups() == ["linux-image-7.0.16-rift"]
    # published but not installable yet: the upgrade goes on without it
    apt.installable = False
    assert ru.rift_kernel_followups() == []


def test_old_rift_kernels_left_to_apt(monkeypatch):
    # named on the command line they would stay "manual" forever; marked
    # automatic, apt's kernel rule keeps the running one and the newest two
    apt = Apt(["linux-image-7.0.14-rift", "linux-image-7.0.16-rift", "linux-headers-7.0.16-rift"], [])
    monkeypatch.setattr(ru, "run", apt.run)
    ru.settle_rift_kernels(["linux-image-7.0.16-rift"])
    marks = [c for c in apt.calls if c[:2] == ["apt-mark", "auto"]]
    assert marks == [["apt-mark", "auto", "linux-image-7.0.14-rift", "linux-image-7.0.16-rift",
                      "linux-headers-7.0.16-rift"]]
    apt.calls.clear()
    ru.settle_rift_kernels([])
    assert apt.calls == []


def test_unattended_removes_old_kernels():
    import pathlib
    conf = pathlib.Path(__file__).resolve().parents[2] / "iso/packages/rift-base/release/updates/52rift-unattended-upgrades"
    if conf.exists():
        assert 'Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";' in conf.read_text()
