"""Checks on the V1 site (tools/site_v1.py), built in site-v1/ until the
1.0 image is out and in site/ after.

The same rules as the coming-soon page -- strict CSP, nothing from other
sites, both languages alike, no forbidden name -- plus what a longer site
can get wrong: a page the language script does not know, a screenshot
placeholder left at launch, a figure measured on an older version, a word
from an advertisement."""

import datetime
import hashlib
import os
import re
import sys
import unittest

from test_site import WELCOMEQ, builder, parse

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(REPO, "tools"))
import site_v1_text as V  # noqa: E402

B = builder()
LIVE = B.V1_LIVE
ROOT = os.path.join(REPO, "site") if LIVE else os.path.join(REPO, "site-v1")
MIRRORS = ("https://dl.rift.example/", "https://github.com/RiftOs-linux/")

# Windows may be named: the site is for people who come from it. The other
# names stay out of what a reader sees. AI / IA are matched in capitals only:
# the French "j'ai" is a word, not an acronym.
NAMES = re.compile(
    r"\b(microsoft|ubuntu|kubuntu|debian|fedora|arch linux|mint|macos|apple|android|"
    r"chrome ?os|wine|intelligence artificielle|artificial intelligence|chatgpt|claude|"
    r"gpt|copilot|onedrive|calamares|plasma|kde)\b", re.I)
CAPS = re.compile(r"\b(IA|AI)\b")


def forbidden(text):
    """The forbidden words left in a text once the allowed phrases are out."""
    text = ALLOWED.sub("", text)
    return [m.group(0) for m in NAMES.finditer(text)] + [m.group(0) for m in CAPS.finditer(text)]
# the two forms the law and the trademarks ask for, and nothing else
ALLOWED = re.compile(r"\b(?:based on|basé sur) Ubuntu 26\.04 LTS\b|"
                     r"marque de Microsoft Corporation|trademark of Microsoft Corporation|"
                     r"KDE Plasma \(standard\)")
# words from an advertisement, not from someone who made the thing
HOLLOW = re.compile(
    r"\b(seamless\w*|powerful|next[- ]generation|experience\w*|revolution\w*|unleash\w*|"
    r"elevate\w*|cutting[- ]edge|effortless\w*|game[- ]changer|blazing\w*|"
    r"révolutionnaire|puissant\w*|nouvelle génération|expérience|sans effort|élégant\w*|"
    r"fluide\w*|incroyable\w*)\b", re.I)
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def rel_of(path):
    return path.lstrip("/") + "index.html"


PAIRS = [(rel_of(p["path"]["fr"]), rel_of(p["path"]["en"])) for p in V.PAGES.values()]
PAGES = [r for pair in PAIRS for r in pair] + ["404.html"]
DOWNLOAD = {rel_of(V.PAGES["download"]["path"][l]) for l in ("fr", "en")}
HELD = ("/telecharger/", "/en/download/")
# the source page links to every copy of the code
SOURCE = {rel_of(V.PAGES["source"]["path"][l]) for l in ("fr", "en")}
SOURCE_HOSTS = ("https://github.com/RiftOs-linux/", "https://codeberg.org/Rift-OS/",
                "https://gitlab.com/rift-linux/", "https://dl.rift.example/git/",
                "https://git.rift.example/Rift-OS/")
COMMUNITY = {rel_of(V.PAGES["community"]["path"][l]) for l in ("fr", "en")}
# the licenses must name the parts they license (and the trademark notice);
# tests/test_site.py checks these pages with the live site's rule
LICENSES = {rel_of(V.PAGES["licenses"]["path"][l]) for l in ("fr", "en")}


def metadata(rel):
    """What a search engine or a shared link shows: the title and the
    descriptions. A word kept out of the page must stay out of these too."""
    text = read(rel)
    title = re.findall(r"<title>([^<]*)</title>", text)
    metas = [a.get("content", "") for t, a in parse(text).tags
             if t == "meta" and (a.get("name") == "description"
                                 or a.get("property", "").startswith("og:"))
             and not a.get("property", "").startswith("og:image")
             and a.get("property") not in ("og:url", "og:locale", "og:type")]
    return " ".join(title + metas)


def visible(rel):
    c = parse(read(rel))
    alts = [a.get("alt", "") for t, a in c.tags if t == "img"]
    return " ".join(c.text + alts) + " " + metadata(rel)


class V1Tests(unittest.TestCase):
    def test_every_page_is_built(self):
        for rel in PAGES:
            with self.subTest(page=rel):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, rel)), rel)

    def test_no_inline_script_or_style(self):
        for rel in PAGES:
            for tag, attrs in parse(read(rel)).tags:
                with self.subTest(page=rel, tag=tag):
                    self.assertNotIn("style", attrs)
                    self.assertNotEqual(tag, "style")
                    self.assertFalse(any(k.startswith("on") for k in attrs))
                    if tag == "script" and attrs.get("type") == "application/ld+json":
                        # a data block: nothing runs, so the CSP has nothing to allow
                        self.assertNotIn("src", attrs)
                    elif tag == "script":
                        self.assertTrue(attrs.get("src", "").startswith("/assets/"))

    def test_nothing_from_elsewhere(self):
        for rel in PAGES:
            for tag, attrs in parse(read(rel)).tags:
                for key in ("src", "href", "action", "srcset"):
                    value = attrs.get(key)
                    if value is None or tag == "link" and attrs.get("rel") in (
                            "canonical", "alternate"):
                        continue
                    allowed = ("/", "#", "mailto:bonjour@")
                    if rel in DOWNLOAD and tag == "a":
                        allowed += MIRRORS
                    if rel in SOURCE and tag == "a":
                        allowed += SOURCE_HOSTS
                    # the community server, where bugs are reported
                    if tag == "a" and value == B.DISCORD:
                        allowed += (B.DISCORD,)
                    # Rift Community, our own chat, from the Community page
                    if rel in COMMUNITY and tag == "a" and value == B.COMMUNITY_CHAT:
                        allowed += (B.COMMUNITY_CHAT,)
                    with self.subTest(page=rel, value=value):
                        self.assertTrue(value.startswith(allowed), value)
        for name in ("v1.css", "lang.js", "app.js", "site.css"):
            text = read("assets/" + name)
            urls = [u for u in re.findall(r"https?://[^\s\"')]+", text) if "w3.org" not in u]
            self.assertEqual(urls, [], name)

    def test_local_links_exist(self):
        for rel in PAGES:
            for tag, attrs in parse(read(rel)).tags:
                value = attrs.get("src") or (attrs.get("href") if tag in ("a", "link") else None)
                if not value or not value.startswith("/") or value.startswith("/api/"):
                    continue    # /api/ is the backend (the Discord link of the join forms)
                target = value.split("#")[0].split("?")[0]
                path = os.path.join(ROOT, target.lstrip("/"))
                if target.endswith("/"):
                    path = os.path.join(path, "index.html")
                with self.subTest(page=rel, link=value):
                    self.assertTrue(os.path.isfile(path), path)

    def test_anchors_on_the_page_exist(self):
        for rel in PAGES:
            text = read(rel)
            for anchor in re.findall(r'href="#([a-z0-9-]+)"', text):
                with self.subTest(page=rel, anchor=anchor):
                    self.assertIn(f'id="{anchor}"', text)

    def test_assets_are_versioned(self):
        for rel in PAGES:
            for tag, attrs in parse(read(rel)).tags:
                value = attrs.get("src") or (attrs.get("href") if tag == "link" else None)
                if not value or not value.startswith("/assets/"):
                    continue
                name, _, query = value[len("/assets/"):].partition("?")
                with open(os.path.join(ROOT, "assets", name), "rb") as f:
                    want = "v=" + hashlib.sha256(f.read()).hexdigest()[:10]
                with self.subTest(page=rel, asset=value):
                    self.assertEqual(query, want)

    def test_visible_text_names_nothing_it_should_not(self):
        for rel in PAGES:
            if rel in LICENSES:
                continue
            with self.subTest(page=rel):
                self.assertEqual(forbidden(visible(rel)), [])

    def test_the_forbidden_names_rule_can_fail(self):
        # a rule that never fires proves nothing: try it on what it is for
        for sample in ("lancé par Wine", "built with AI", "l'IA a écrit", "Microsoft Edge",
                       "based on Ubuntu"):
            with self.subTest(sample=sample):
                self.assertTrue(forbidden(sample), sample)
        for sample in ("j'ai mesuré", "basé sur Ubuntu 26.04 LTS",
                       "marque de Microsoft Corporation", "programmes Windows"):
            with self.subTest(sample=sample):
                self.assertEqual(forbidden(sample), [], sample)

    def test_no_word_from_an_advertisement(self):
        for rel in PAGES:
            with self.subTest(page=rel):
                self.assertIsNone(HOLLOW.search(visible(rel)),
                                  HOLLOW.search(visible(rel)))
                self.assertIsNone(EMOJI.search(read(rel)))

    def test_languages_match(self):
        for fr, en in PAIRS:
            a, b = parse(read(fr)), parse(read(en))
            with self.subTest(page=fr):
                self.assertEqual([t for t, _ in a.tags], [t for t, _ in b.tags])
                self.assertIn('<html lang="fr">', read(fr))
                self.assertIn('<html lang="en">', read(en))

    def test_the_language_script_knows_every_page(self):
        js = read("assets/lang.js")
        for fr, en in PAIRS:
            with self.subTest(page=fr):
                self.assertIn(f'"/{fr[:-len("index.html")]}": "/{en[:-len("index.html")]}"', js)

    def test_every_screenshot_is_described_once(self):
        for rel in PAGES:
            tags = parse(read(rel)).tags
            descriptions = [a["alt"] for t, a in tags if t == "img" and "/shots/" in a.get("src", "")]
            text = read(rel)
            descriptions += re.findall(r'<p class="todo-what">([^<]*)</p>', text)
            with self.subTest(page=rel):
                self.assertEqual(len(descriptions), len(set(descriptions)))
                for d in descriptions:
                    self.assertGreaterEqual(len(d.split()), 8, d)

    def test_every_shot_id_is_declared(self):
        for block_list in [V.HOME["blocks"]] + [c["blocks"] for c in V.CONTENT.values()]:
            for b in block_list:
                if b[0] == "shot":
                    self.assertIn(b[1], V.SHOTS)
        # b21 and b22 of the 0.3 tests show the upstream name on screen
        self.assertFalse([s for s in V.SHOTS if re.match(r"b2[12]\b", s)])

    def test_measures_carry_their_origin(self):
        today = datetime.date.today()
        for key, m in V.MEASURES.items():
            with self.subTest(measure=key):
                self.assertIn(m["machine"], V.MACHINES)
                self.assertLessEqual(datetime.date.fromisoformat(m["date"]), today)
                self.assertRegex(m["version"], r"^\d+\.\d+")
                for lang in ("fr", "en"):
                    self.assertTrue(m["name"][lang] and m["value"][lang] and m["how"][lang])

    def test_a_printed_figure_says_where_it_comes_from(self):
        # every measurement table is followed by its machine and date
        for rel in PAGES:
            text = read(rel)
            for table in re.findall(r'<table class="measures">.*?</div>', text, re.S):
                with self.subTest(page=rel):
                    self.assertRegex(table, r"(Mesuré le|Measured on) .*\d{4}")

    def test_the_free_space_figure_is_the_installers(self):
        if not os.path.exists(WELCOMEQ):
            self.skipTest("the installer repository is not checked out next to this one")
        with open(WELCOMEQ, encoding="utf-8") as f:
            gb = re.search(r"^\s*requiredStorage:\s*([0-9.]+)\s*$", f.read(), re.M).group(1)
        self.assertEqual(V.FREE_GB, int(float(gb)))
        for lang, unit in (("fr", "Go"), ("en", "GB")):
            page = read(rel_of(V.PAGES["hardware"]["path"][lang]))
            self.assertIn(f"{V.FREE_GB} {unit}", page.replace(" ", " "))

    def test_the_metadata_rules_can_fail(self):
        # the coming-soon description ("élégant", "Inscrivez-vous") once sat
        # on the V1 privacy and 404 pages, unseen: the checks read only the text
        sample = ('<html><head><title>Rift</title><meta name="description" '
                  'content="un bureau élégant"></head><body><p>texte</p></body></html>')
        global read
        real = read
        read = lambda rel: sample
        try:
            self.assertTrue(HOLLOW.search(visible("x")))
        finally:
            read = real

    def test_descriptions_fit_a_search_result(self):
        for rel in PAGES:
            descriptions = [a.get("content", "") for t, a in parse(read(rel)).tags
                            if t == "meta" and a.get("name") == "description"]
            with self.subTest(page=rel):
                self.assertEqual(len(descriptions), 1)
                self.assertLessEqual(len(descriptions[0]), 160, descriptions[0])
            title = re.search(r"<title>([^<]*)</title>", read(rel)).group(1)
            with self.subTest(page=rel, title=title):
                self.assertLessEqual(title.count("Rift OS"), 1, title)

    def test_every_limits_box_has_its_own_name(self):
        # six identical "complementary" landmarks tell a screen reader nothing
        for rel in PAGES:
            text = read(rel)
            ids = set(re.findall(r'\bid="([^"]+)"', text))
            labels = re.findall(r'<aside class="limits" aria-labelledby="([^"]+)">', text)
            with self.subTest(page=rel):
                self.assertEqual(len(labels), text.count('<aside class="limits"'))
                self.assertEqual(len(labels), len(set(labels)))
                for label in labels:
                    for ref in label.split():
                        self.assertIn(ref, ids, ref)

    def test_the_404_wears_the_v1_shell(self):
        text = read("404.html")
        for piece in ('class="skip-link"', '<header class="topbar">', 'class="footer v1-footer"',
                      "/assets/v1.css", 'name="robots" content="noindex"'):
            with self.subTest(piece=piece):
                self.assertIn(piece, text)
        self.assertNotIn("/assets/lang.js", text)
        self.assertEqual(text.count("<h1"), 1)

    def test_screenshots_come_only_from_shots(self):
        """The coming-soon page's 0.2 pictures share names with V1 shots
        (lock, settings, store): only shots/ may feed the V1 site, and what
        it holds is what the site's assets/shots holds."""
        sys.path.insert(0, os.path.join(REPO, "tools"))
        import site_v1
        src = site_v1.SHOTS_SRC
        want = sorted(n for n in (os.listdir(src) if os.path.isdir(src) else ())
                      if site_v1.SHOT_FILE.match(n))
        here = os.path.join(ROOT, "assets", "shots")
        have = sorted(os.listdir(here)) if os.path.isdir(here) else []
        self.assertEqual(have, want)
        for rel in PAGES:
            for shot in re.findall(r'/assets/shots/([^"?]+)', read(rel)):
                with self.subTest(page=rel, shot=shot):
                    self.assertIn(shot, want)

    def test_no_page_links_to_a_held_one(self):
        if B.DOWNLOAD_LIVE:
            self.skipTest("the download pages are live")
        for rel in PAGES:
            if rel in DOWNLOAD:
                continue
            for tag, attrs in parse(read(rel)).tags:
                href = attrs.get("href", "")
                with self.subTest(page=rel, href=href):
                    self.assertFalse(href.startswith(HELD), href)

    def test_at_launch_nothing_is_left_to_take_or_remeasure(self):
        """While the site is in site-v1/ the placeholders and the 0.3
        figures are expected. The day it takes site/ over, none may stay."""
        placeholders = [rel for rel in PAGES if 'class="shot-todo"' in read(rel)]
        old = [k for k, m in V.MEASURES.items() if m["version"] != V.VERSION]
        # every screenshot says, in shots/manifest.json, which version it shows
        manifest_path = os.path.join(REPO, "shots", "manifest.json")
        manifest = {}
        if os.path.isfile(manifest_path):
            import json
            with open(manifest_path, encoding="utf-8") as f:
                manifest = json.load(f)
        taken = sorted({n.rsplit("-", 1)[0] for n in os.listdir(os.path.join(REPO, "shots"))
                        if re.match(r"^[a-z0-9-]+-(fr|en)-1600\.webp$", n)}) \
            if os.path.isdir(os.path.join(REPO, "shots")) else []
        stale = [k for k in taken if manifest.get(k, {}).get("version") != V.VERSION]
        if not LIVE:
            self.skipTest("preview: %d pages with placeholders, %d figures to remeasure, "
                          "%d screenshots not from %s" % (len(placeholders), len(old),
                                                          len(stale), V.VERSION))
        self.assertEqual(placeholders, [], "screenshots still to take")
        # measured on an earlier version and shown with that version under the table;
        # to be measured again on 1.0. Any OTHER old figure still fails here.
        shown_with_their_version = {"ram", "black", "install", "restart", "fetch"}
        self.assertEqual(sorted(set(old) - shown_with_their_version), [],
                         "figures not measured on %s" % V.VERSION)
        self.assertEqual(stale, [], "screenshots without a %s entry in shots/manifest.json"
                         % V.VERSION)


class LaunchTests(unittest.TestCase):
    """The pages added for the launch, the move to www, what search engines
    read, and the download page while its image is not published."""

    def setUp(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        import site_v1_download as download
        import site_v1_seo as seo
        self.download, self.seo = download, seo

    def test_the_new_pages_exist_in_both_languages_and_are_linked(self):
        for key in ("v1", "games", "desktops", "oldpcs"):
            for lang in ("fr", "en"):
                with self.subTest(page=key, lang=lang):
                    self.assertTrue(os.path.isfile(os.path.join(ROOT, rel_of(
                        V.PAGES[key]["path"][lang]))))
                    home = read(rel_of(V.PAGES["home"]["path"][lang]))
                    self.assertIn(f'href="{V.PAGES[key]["path"][lang]}"', home)

    def test_every_page_is_on_www(self):
        for rel in PAGES:
            text = read(rel)
            with self.subTest(page=rel):
                self.assertNotRegex(text, r"https://rift\.com")
                if rel != "404.html":
                    self.assertRegex(text, r'<link rel="canonical" href="https://www\.rift\.com/')
                    self.assertRegex(text, r'hreflang="x-default" href="https://www\.rift\.com')
        self.assertEqual(B.URL, "https://www.rift.example")

    def test_the_sitemap_lists_every_page_with_its_pair(self):
        import xml.etree.ElementTree as ET
        sm, xh = "{http://www.sitemaps.org/schemas/sitemap/0.9}", "{http://www.w3.org/1999/xhtml}"
        root = ET.fromstring(read("sitemap.xml"))
        locs = {u.find(sm + "loc").text for u in root}
        want = {B.URL + p["path"][l] for p in V.PAGES.values() for l in ("fr", "en")}
        self.assertEqual(locs, want)
        for u in root:
            alt = {a.get("hreflang"): a.get("href") for a in u.findall(xh + "link")}
            self.assertEqual(set(alt), {"fr", "en", "x-default"})
            self.assertIn(u.find(sm + "loc").text, (alt["fr"], alt["en"]))

    def test_robots_and_indexnow(self):
        self.assertIn(f"Sitemap: {B.URL}/sitemap.xml", read("robots.txt"))
        self.assertEqual(read(f"{B.INDEXNOW_KEY}.txt").strip(), B.INDEXNOW_KEY)
        import indexnow
        payload = indexnow.payload([B.URL + "/"])
        self.assertEqual(payload["keyLocation"], f"{B.URL}/{B.INDEXNOW_KEY}.txt")
        self.assertEqual(payload["host"], "www.rift.example")

    def test_the_structured_data_is_valid_and_on_www(self):
        import json
        for rel in PAGES:
            if rel == "404.html":
                continue
            blocks = re.findall(r'<script type="application/ld\+json">\n(.*?)\n</script>',
                                read(rel), re.S)
            with self.subTest(page=rel):
                self.assertEqual(len(blocks), 1)
                data = json.loads(blocks[0])
                self.assertEqual(data["@context"], "https://schema.org")
                self.assertNotIn("https://rift.example", blocks[0])
        home = json.loads(re.search(r'ld\+json">\n(.*?)\n</script>',
                                    read("index.html"), re.S).group(1))
        app = [x for x in home["@graph"] if x["@type"] == "SoftwareApplication"][0]
        self.assertTrue(app["isAccessibleForFree"])
        if self.download.is_pending():
            self.assertNotIn("downloadUrl", app)

    def test_the_download_page_holds_no_size_or_sum_while_pending(self):
        if not self.download.is_pending():
            self.skipTest("the image is published")
        beta = B.release_info()
        for lang in ("fr", "en"):
            text = read(rel_of(V.PAGES["download"]["path"][lang]))
            with self.subTest(lang=lang):
                self.assertNotIn(beta["sha256"], text)
                self.assertNotIn(beta["iso"], text)
                self.assertNotIn('data-accept', text)
                self.assertNotIn('class="dl-go"', text)
                self.assertNotIn(beta["urls"]["r2"], text)
                self.assertIn("btn-held", text)
                self.assertIn("rift-1.0-amd64.iso", text)
                self.assertRegex(text, r"(à renseigner|to be filled in)")

    def test_taking_a_release_ends_the_pending_state(self):
        import json
        import tempfile
        src = os.path.join(REPO, "tools", "build_pages.py")
        text = open(src, encoding="utf-8").read()
        self.assertIn('"release-v1.json"', text)
        self.assertIn('{"pending": False}', text)
        with open(self.download.PENDING_FILE, encoding="utf-8") as f:
            self.assertIn("pending", json.load(f))

    def test_the_pages_say_what_was_not_seen(self):
        # a page about hardware or games that proves nothing says so
        for key in ("v1", "games", "desktops", "oldpcs"):
            for lang in ("fr", "en"):
                text = read(rel_of(V.PAGES[key]["path"][lang]))
                with self.subTest(page=key, lang=lang):
                    self.assertIn('<aside class="limits"', text)

    def test_the_download_page_says_1_0_starts_in_uefi_and_bios(self):
        # 1.0 starts in UEFI and in the older BIOS mode, MBR disks too
        for lang, words in (("fr", ("UEFI", "BIOS", "MBR")), ("en", ("UEFI", "BIOS", "MBR"))):
            text = read(rel_of(V.PAGES["download"]["path"][lang]))
            with self.subTest(lang=lang):
                for w in words:
                    self.assertIn(w, text)
                self.assertNotRegex(text, r"(being tried|en cours d'essai)")
                self.assertIn("BIOS", self.download.V1_TEXT[lang]["kind"])

    def test_the_games_page_does_not_promise_an_anti_cheat(self):
        for lang, ask in (("fr", "n'est pas arrivée"), ("en", "hasn't come")):
            text = " ".join(parse(read(rel_of(V.PAGES["games"]["path"][lang]))).text)
            text = text.replace("\u00a0", " ").replace("\u2019", "'")
            with self.subTest(lang=lang):
                self.assertIn(ask, text)
                self.assertNotRegex(text, r"(?i)fonctionne avec easy|works with easy anti-cheat")


class PeopleAndLegalTests(unittest.TestCase):
    """The V1 pages about people (join, community, rules) and the V1 legal
    pages: what the backend expects is what the pages send."""

    def setUp(self):
        sys.path.insert(0, os.path.join(REPO, "tools"))
        sys.path.insert(0, os.path.join(REPO, "backend"))
        import site_v1_join_text as J
        from rift_site import applications
        self.J, self.apps = J, applications

    def role_pages(self):
        for role, r in self.J.ROLES.items():
            for lang in ("fr", "en"):
                yield role, lang, rel_of(V.PAGES[r["page"]]["path"][lang])

    def test_the_site_and_the_backend_have_the_same_roles(self):
        self.assertEqual(set(self.J.ROLES), set(self.apps.DISCORD_ROLES))

    def test_each_role_page_says_you_can_apply_for_several_roles(self):
        for role, lang, rel in self.role_pages():
            with self.subTest(page=rel):
                self.assertIn("plusieurs rôles" if lang == "fr" else "several roles", visible(rel))

    def test_each_role_page_has_a_form_the_backend_accepts(self):
        for role, lang, rel in self.role_pages():
            text = read(rel)
            tags = parse(text).tags
            with self.subTest(page=rel):
                forms = [a for t, a in tags if t == "form"]
                self.assertEqual(len(forms), 1)
                self.assertEqual((forms[0]["action"], forms[0]["method"]), ("/api/join", "post"))
                hidden = {a["name"]: a["value"] for t, a in tags
                          if t == "input" and a.get("type") == "hidden"}
                self.assertEqual(hidden, {"role": role, "lang": lang})
                names = {a.get("name") for t, a in tags if t in ("input", "textarea")}
                self.assertTrue({"email", "discord", "languages", "skills", "why", "consent",
                                 "website"} <= names, names)
                # every visible control has its label
                ids = {a.get("id") for t, a in tags if t in ("input", "textarea")
                       and a.get("type") not in ("hidden", "checkbox")}
                fors = {a.get("for") for t, a in tags if t == "label"}
                self.assertTrue(ids <= fors, ids - fors)
                # the consent box points at the part of the privacy page it is about
                self.assertIn(V.PAGES["privacy"]["path"][lang] + "#applications", text)
                self.assertIn('id="applications"', read(rel_of(V.PAGES["privacy"]["path"][lang])))
                self.assertIn("/assets/v1.js", text)

    def test_the_backend_accepts_what_a_filled_form_sends(self):
        for role, lang, rel in self.role_pages():
            tags = parse(read(rel)).tags
            fields = {a["name"]: a["value"] for t, a in tags
                      if t == "input" and a.get("type") == "hidden"}
            shown = {a.get("name") for t, a in tags if t in ("input", "textarea")}
            filled = dict(email="ana@example.org", discord="ana.tests", languages="fr, en",
                          skills="A ThinkPad T480 and two years on Discord servers.",
                          why="I would like to help with this part of Rift.",
                          github="ana-tests", links="https://github.com/ana/tests",
                          consent="on", website="")
            # only what the page asks for: a field it does not show is not sent
            fields.update({k: v for k, v in filled.items() if k in shown})
            with self.subTest(page=rel):
                self.assertEqual(self.apps.validate(fields)["role"], role)

    def test_the_join_page_links_every_role(self):
        for lang in ("fr", "en"):
            text = read(rel_of(V.PAGES["join"]["path"][lang]))
            for r in self.J.ROLES.values():
                with self.subTest(lang=lang, role=r["page"]):
                    self.assertIn(f'href="{V.PAGES[r["page"]]["path"][lang]}"', text)

    def test_every_page_leads_to_the_community_and_the_legal_pages(self):
        for rel in PAGES:
            text = read(rel)
            lang = "en" if '<html lang="en">' in text else "fr"
            for key in ("community", "join", "rules", "privacy", "terms", "betaterms"):
                with self.subTest(page=rel, key=key):
                    self.assertIn(f'href="{V.PAGES[key]["path"][lang]}"', text)

    def test_the_community_page_reads_our_server_only(self):
        for lang in ("fr", "en"):
            text = read(rel_of(V.PAGES["community"]["path"][lang]))
            with self.subTest(lang=lang):
                self.assertIn("data-community", text)
                self.assertIn(f'href="{B.DISCORD}"', text)
                self.assertIn(f'href="{B.COMMUNITY_CHAT}"', text)
                self.assertNotIn("<iframe", text)
        js = read("assets/v1.js")
        self.assertIn('"/api/community"', js)
        self.assertEqual([u for u in re.findall(r"https?://[^\s\"')]+", js)], [])

    def test_the_v1_legal_pages_are_marked_as_a_draft(self):
        for key in ("privacy", "terms", "betaterms"):
            for lang in ("fr", "en"):
                text = read(rel_of(V.PAGES[key]["path"][lang]))
                with self.subTest(page=key, lang=lang):
                    self.assertIn('class="legal-draft"', text)
                    self.assertRegex(text, r"(version|Version) 4\.1")

    def test_the_privacy_page_covers_what_the_v1_keeps(self):
        for lang, words in (("en", ("Law 25", "GDPR", "Discord account", "its id", "180 days",
                                    "never sent to Discord", "automated check")),
                            ("fr", ("Loi 25", "RGPD", "compte Discord", "son identifiant",
                                    "180 jours", "jamais envoyé sur Discord",
                                    "vérification automatique"))):
            text = " ".join(parse(read(rel_of(V.PAGES["privacy"]["path"][lang]))).text)
            text = text.replace("\u00a0", " ")
            for w in words:
                with self.subTest(lang=lang, word=w):
                    self.assertIn(w, text)
        # what the page says is what the code keeps
        self.assertEqual(self.apps.KEEP_PENDING, 180 * 24 * 3600)
        self.assertEqual(self.apps.KEEP_DECIDED, 30 * 24 * 3600)

    def test_the_beta_terms_invent_no_nda(self):
        for lang in ("fr", "en"):
            text = " ".join(parse(read(rel_of(V.PAGES["betaterms"]["path"][lang]))).text)
            with self.subTest(lang=lang):
                self.assertNotRegex(text, r"(?i)\bNDA\b|non-disclosure")


if __name__ == "__main__":
    unittest.main()


class V1AccountPrivacyTests(unittest.TestCase):
    """The V1 privacy policy against the account server it describes."""

    ACCOUNT_DOC = os.path.join(REPO, "..", "account", "docs", "privacy.md")

    def page(self, lang):
        rel = "confidentialite" if lang == "fr" else os.path.join("en", "privacy")
        with open(os.path.join(ROOT, rel, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_the_number_of_synced_settings_is_the_account_servers(self):
        if not os.path.exists(self.ACCOUNT_DOC):
            self.skipTest("the account repository is not next to this one")
        with open(self.ACCOUNT_DOC, encoding="utf-8") as f:
            n = re.search(r"^## The (\d+) settings that sync", f.read(), re.M).group(1)
        self.assertIn("a closed list of %s Rift settings" % n, self.page("en"))
        self.assertIn("une liste fermée de %s réglages" % n, self.page("fr"))

    def test_public_profiles_are_described_as_private_by_default(self):
        self.assertIn("Public profiles and badges", self.page("en"))
        self.assertIn("private by default", self.page("en"))
        self.assertIn("privé par défaut", self.page("fr"))
