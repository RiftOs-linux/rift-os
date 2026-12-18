#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 riftos
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests for check_names.py on small made-up trees."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_names  # noqa: E402

GOOD = {
    "kstyle/rift.json": '{ "Keys": [ "Rift" ] }',
    "kstyle/rift.kcfg": '<kcfgfile name="riftrc"/>\n<group name="Common"/>\n<group name="Style"/>',
    "kstyle/rift.themerc": "[KDE]\nWidgetStyle=Rift\nConfigPage=kstyle_config/riftstyleconfig\n",
    "kstyle/riftpropertynames.cpp": 'const char forceFrame[] = "_breeze_force_frame";',
    "kstyle/config/CMakeLists.txt": 'add_definitions(-DTRANSLATION_DOMAIN=\\"rift_style_config\\")',
    "kdecoration/CMakeLists.txt": 'add_definitions(-DTRANSLATION_DOMAIN="rift_decoration")\n'
                                  "    OUTPUT_NAME org.rift.decoration\n",
    "kdecoration/rift.json": '{"KPlugin": {"Name": "Rift"}, "X-KDE-ConfigModule": "kcm_riftdecoration"}',
    "kdecoration/riftsettingsdata.kcfg": '<kcfgfile name="riftrc"/>\n<group name="Common"/>\n<group name="Windeco"/>',
    "kdecoration/riftsettingsprovider.cpp": 'openConfig(QStringLiteral("riftrc"))',
    "kdecoration/config/riftconfigwidget.cpp": 'openConfig(QStringLiteral("riftrc"))',
    "kdecoration/config/kcm_riftdecoration.json": '{"KPlugin": {"Name": "Rift Window Decoration"}}',
    "librift-common/riftboxshadowrenderer.h": "namespace Rift {}",
    "po/fr/rift_decoration.po": 'msgid "x"',
    "po/fr/rift_style_config.po": 'msgid "x"',
    # documentation may name the base it comes from
    "README.md": "Forked from Breeze.",
    "UPSTREAM": "Imported from KDE Breeze 6.6.5",
    "cmake/import_upstream.py": "breeze",
}


class CheckNames(unittest.TestCase):
    def tree(self, files):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        for rel, text in files.items():
            path = os.path.join(d.name, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        return d.name

    def test_good_tree_passes(self):
        self.assertEqual(check_names.problems(self.tree(GOOD)), [])

    def test_leftover_word_in_code(self):
        files = dict(GOOD)
        files["kstyle/riftstyle.cpp"] = "namespace Breeze {}"
        found = check_names.problems(self.tree(files))
        self.assertEqual(len(found), 1)
        self.assertIn("kstyle/riftstyle.cpp:1", found[0])

    def test_leftover_word_in_file_name(self):
        files = dict(GOOD)
        files["kstyle/breezehelper.h"] = "namespace Rift {}"
        found = check_names.problems(self.tree(files))
        self.assertTrue(any("kstyle/breezehelper.h" in p for p in found))

    def test_unquoted_property_prefix_is_not_allowed(self):
        files = dict(GOOD)
        files["kstyle/x.cpp"] = "int _breeze_thing = 0;"
        self.assertEqual(len(check_names.problems(self.tree(files))), 1)

    def test_style_key_must_be_rift(self):
        files = dict(GOOD)
        files["kstyle/rift.json"] = '{ "Keys": [ "Fusion" ] }'
        self.assertTrue(any("style key" in p for p in check_names.problems(self.tree(files))))

    def test_decoration_reads_the_shared_config_file(self):
        files = dict(GOOD)
        files["kdecoration/riftsettingsprovider.cpp"] = 'openConfig(QStringLiteral("riftdecorationrc"))'
        self.assertTrue(any("decoration reads riftrc" in p for p in check_names.problems(self.tree(files))))

    def test_a_group_split_over_two_files_is_found(self):
        # the style would read shadow settings nobody ever writes
        files = dict(GOOD)
        files["kdecoration/riftsettingsdata.kcfg"] = (
            '<kcfgfile name="riftdecorationrc"/>\n<group name="Common"/>\n<group name="Windeco"/>')
        found = check_names.problems(self.tree(files))
        self.assertTrue(any(p.startswith("group [Common]") for p in found), found)
        self.assertFalse(any(p.startswith("group [Windeco]") for p in found), found)

    def test_missing_plugin_id(self):
        files = dict(GOOD)
        files["kdecoration/CMakeLists.txt"] = 'add_definitions(-DTRANSLATION_DOMAIN="rift_decoration")\n'
        self.assertTrue(any("org.rift.decoration" in p for p in check_names.problems(self.tree(files))))

    def test_comments_may_say_where_the_code_comes_from(self):
        files = dict(GOOD)
        files["kstyle/riftstyle.cpp"] = ("/* started from Breeze */\n"
                                         "namespace Rift {} // was Breeze\n")
        files["kstyle/CMakeLists.txt"] = "# Breeze builds this too\nadd_library(rift6)\n"
        files["kdecoration/config/ui/x.ui"] = "<!-- Breeze --><ui/>\n"
        self.assertEqual(check_names.problems(self.tree(files)), [])

    def test_code_after_a_comment_marker_is_still_checked(self):
        files = dict(GOOD)
        files["kstyle/riftstyle.cpp"] = "// note\nnamespace Breeze {}\n"
        found = check_names.problems(self.tree(files))
        self.assertEqual(len(found), 1)
        # the line number is the one in the file, comments included
        self.assertIn("kstyle/riftstyle.cpp:2", found[0])

    def test_a_marker_inside_a_string_does_not_hide_the_rest(self):
        files = dict(GOOD)
        files["kstyle/rifthelper.cpp"] = 'icon("a//b"); open("breezerc");\n'
        self.assertEqual(len(check_names.problems(self.tree(files))), 1)

    def test_the_word_in_a_file_name_is_found_even_in_a_comment_only_file(self):
        files = dict(GOOD)
        files["kstyle/breeze.cpp"] = "// nothing\n"
        self.assertTrue(any("kstyle/breeze.cpp" in p for p in check_names.problems(self.tree(files))))

    def test_a_cmake_build_folder_in_the_tree_is_left_out(self):
        # cmake -B build inside style/: the binaries keep the widget
        # property names, which is right, and must not fail the check.
        files = dict(GOOD)
        files["build/CMakeCache.txt"] = "CMAKE_PROJECT_NAME:STATIC=rift\n"
        files["build/bin/breeze-leftover.txt"] = "namespace Breeze {}"
        files["kstyle/out/CMakeCache.txt"] = ""
        files["kstyle/out/x.cpp"] = "namespace Breeze {}"
        self.assertEqual(check_names.problems(self.tree(files)), [])

    def test_a_folder_named_build_without_a_cmake_cache_is_still_checked(self):
        files = dict(GOOD)
        files["build/x.cpp"] = "namespace Breeze {}"
        found = check_names.problems(self.tree(files))
        self.assertEqual(len(found), 1)
        self.assertIn("build/x.cpp:1", found[0])


if __name__ == "__main__":
    unittest.main()
