"""No roadmap on the site: plans are not published there, only what is done
(What's new, release notes). The roadmap and "what's next" pages are not
built, nothing links to them, and their old addresses lead to What's new."""

import glob
import os
import re
import unittest

from test_site import ROOT

GONE = ("/en/roadmap/", "/feuille-de-route/", "/fr/feuille-de-route/", "/en/whats-next/", "/ensuite/")
NGINX = os.path.join(os.path.dirname(__file__), "..", "..", "deploy", "nginx")


class NoRoadmapTests(unittest.TestCase):
    def test_the_pages_are_not_built(self):
        for path in GONE:
            self.assertFalse(os.path.exists(os.path.join(ROOT, path.strip("/"), "index.html")),
                             "%s is still built" % path)

    def test_no_page_links_to_them(self):
        pages = glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)
        self.assertTrue(pages, "build the site first")
        for page in pages:
            with open(page, encoding="utf-8") as f:
                text = f.read()
            for path in GONE:
                self.assertNotIn('href="%s"' % path, text, "%s links to %s" % (page, path))


    def test_old_addresses_lead_to_whats_new(self):
        with open(os.path.join(NGINX, "rift-site.conf"), encoding="utf-8") as f:
            conf = f.read()
        for path, target in (("en/roadmap", "/en/whats-new/"), ("feuille-de-route", "/nouveautes/"),
                             ("en/whats-next", "/en/whats-new/"), ("ensuite", "/nouveautes/"),
                             ("roadmap", "/en/whats-new/")):
            rule = re.search(r"location ~ \^/%s\(/\|/index\\\.html\)\?\$ \{ return 301 ([^$ ]+)" % re.escape(path), conf)
            self.assertTrue(rule, "no redirect for /%s/" % path)
            self.assertEqual(rule.group(1), target)

if __name__ == "__main__":
    unittest.main()
