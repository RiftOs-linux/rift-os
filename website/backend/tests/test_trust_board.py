"""The Trust Score board's buttons, answered by Rift Assistant: pages and
search from board.json, shown only to the person who clicks."""

import json
import unittest

from rift_site import trust_board as tb

from helpers import TempDir


class TrustBoardTests(unittest.TestCase):
    def setUp(self):
        self.tmpctx = TempDir()
        tmp = self.tmpctx.__enter__()
        self.file = tmp + "/board.json"
        rows = [{"name": "m%d" % i, "score": 100 - i, "level": 1, "frozen": False} for i in range(32)]
        json.dump({"updated": 1, "per_page": 15, "rows": rows}, open(self.file, "w"))
        self.board = tb.load(self.file)

    def tearDown(self):
        self.tmpctx.__exit__(None, None, None)

    def test_a_page_starts_at_the_right_rank_and_its_arrows_stop_at_the_ends(self):
        page = tb.page(self.board, 1)
        self.assertTrue(page["description"].startswith("`16.` **m15**"))
        self.assertEqual(page["description"].count("\n") + 1, 15)
        last = tb.page(self.board, 9)
        self.assertEqual(last["footer"], "Page 3/3 · only you see this")
        self.assertEqual([(b["custom_id"], b["disabled"]) for b in last["buttons"][:2]],
                         [("trustboard:p:1", False), ("trustboard:p:3", True)])

    def test_search_finds_names_with_their_rank(self):
        found = tb.search(self.board, " M3 ")
        self.assertIn("` 4.` **m3**", found["description"])
        self.assertIn("`31.` **m30**", found["description"])
        self.assertIn("3 found", found["footer"])
        self.assertEqual(tb.search(self.board, "zzz")["description"], "Nobody matches.")

    def test_page_numbers_come_from_the_button(self):
        self.assertEqual(tb.page_of("trustboard:p:2"), 2)
        self.assertEqual(tb.page_of("trustboard:p:x"), 0)
        self.assertIsNone(tb.page_of("other:p:1"))

    def test_a_missing_file_is_none(self):
        self.assertIsNone(tb.load(self.file + ".nope"))


if __name__ == "__main__":
    unittest.main()
