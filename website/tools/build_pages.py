#!/usr/bin/env python3
"""Writes the static pages of rift.example, French and English, from one
template so the two languages never drift apart.

    python3 tools/build_pages.py

    python3 tools/build_pages.py --release /srv/publish/release/0.1-beta/release.json

Output: site/ (committed). Since the 1.0 launch (V1_LIVE) that is the V1
site of tools/site_v1.py: French at the root, English under /en/. Before
it, the coming-soon site: site/fr/... and site/en/..., plus site/index.html,
the bare name, which sent the visitor to /fr/ or /en/. The download pages take the
file name, size and checksum from tools/release.json; --release copies
them there from the release-files output of the iso repo first."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import legal_text  # noqa: E402
import roadmap_text  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
URL = "https://www.rift.example"
# the community server; a permanent invite to #welcome
DISCORD = "https://discord.gg/rift"
# Rift Community, Rift's own chat (open as a beta since 1.0)
COMMUNITY_CHAT = "https://community.rift.example/"
RELEASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "release.json")
# the same list as #roadmap on the Discord, copied here by roadmap/update.sh
ROADMAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "roadmap.json")

# The download pages are built and tested, but they go online with the image:
# their mirrors do not answer yet. Until then deploy/not-yet-public keeps them
# off the server and no other page links to them. Flip both together.
DOWNLOAD_LIVE = True

# The V1 site (tools/site_v1.py, text in tools/site_v1_text.py) is built
# next to the coming-soon page, in site-v1/, until the 1.0 image is out.
# At launch it takes site/ over: flip this with DOWNLOAD_LIVE, after the
# steps of the site plan (measures redone, screenshots taken).
V1_LIVE = True

# The GitHub mirror needs the RiftOs-linux/releases repository to be public.
# Until it is, the page offers dl.rift.example only, and no step mentions parts.
GITHUB_MIRROR = False

# IndexNow (Bing, Yandex, Seznam, Naver): this key is public by design, the
# site serves it at /<key>.txt and tools/indexnow.py sends it with the pages
INDEXNOW_KEY = "761e54fd28c384f5fe38aec2ab1de2b7"

PATHS = {
    "fr": {"home": "/fr/", "privacy": "/fr/confidentialite/", "download": "/fr/telecharger/",
           "terms": "/fr/conditions/", "notice": "/fr/mentions-legales/",
           "licenses": "/fr/licences/", "source": "/fr/code-source/",
           "roadmap": "/fr/feuille-de-route/"},
    "en": {"home": "/en/", "privacy": "/en/privacy/", "download": "/en/download/",
           "terms": "/en/terms/", "notice": "/en/legal/", "licenses": "/en/licenses/",
           "source": "/en/source/", "roadmap": "/en/roadmap/"},
}

GLOBE = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
         'aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"/>'
         '<path d="M3 12h18M12 3c-2.6 2.6-2.6 15.4 0 18M12 3c2.6 2.6 2.6 15.4 0 18"/></svg>')

T = {
    "fr": {
        "description": "Rift OS est un bureau Linux gratuit pour votre PC : la barre des tâches, "
                       "le menu Démarrer et les Paramètres là où vous les cherchez. "
                       "Téléchargez Rift OS 1.0 Bêta Sundog.",
        "skip": "Aller à l'inscription",
        "brand_label": "Rift OS, accueil",
        "switch": "English",
        "switch_lang": "en",
        "switch_label": "Read this page in English",
        "signup_title": "Soyez prévenu du lancement",
        "signup_hint": "Un courriel au lancement, rien de plus. Pas de publicité, et votre "
                       "adresse n'est jamais vendue ni partagée.",
        "email_label": "Adresse courriel",
        "email_placeholder": "vous@exemple.com",
        "button": "M'inscrire",
        "consent": "J'accepte de recevoir un courriel au lancement de Rift OS.",
        "required": "(obligatoire)",
        "hp": "Laissez ce champ vide",
        "small": "Vous recevrez d'abord un courriel pour confirmer votre adresse. Détails "
                 "dans la <a href=\"/fr/confidentialite/\">politique de confidentialité</a>.",
        "privacy": "Confidentialité",
        "download": "Télécharger",
        "rights": "© 2026 Rift OS",
        "privacy_title": "Politique de confidentialité",
    },
    "en": {
        "description": "Rift OS is a free Linux desktop for your PC: the taskbar, Start menu "
                       "and Settings where you expect them. Download Rift OS 1.0 Beta Sundog.",
        "skip": "Skip to signup",
        "brand_label": "Rift OS, home",
        "switch": "Français",
        "switch_lang": "fr",
        "switch_label": "Lire cette page en français",
        "signup_title": "Hear about the launch",
        "signup_hint": "One email at launch, nothing more. No ads, and your address is "
                       "never sold or shared.",
        "email_label": "Email address",
        "email_placeholder": "you@example.com",
        "button": "Sign me up",
        "consent": "I agree to get an email when Rift OS launches.",
        "required": "(required)",
        "hp": "Leave this field empty",
        "small": "You'll first get an email to confirm your address. Details in the "
                 "<a href=\"/en/privacy/\">privacy policy</a>.",
        "privacy": "Privacy",
        "download": "Download",
        "rights": "© 2026 Rift OS",
        "privacy_title": "Privacy policy",
    },
}

# the privacy policy lives in legal_text.py with the other legal pages
PRIVACY = {lang: legal_text.body("privacy", lang, PATHS[lang]) for lang in PATHS}


DOWNLOAD = {
    "fr": {
        "title": "Télécharger Rift OS",
        "description": "Téléchargez gratuitement Rift OS 1.0 Bêta Sundog : l'image ISO, sa "
                       "somme de contrôle, comment la vérifier et l'écrire sur une clé USB.",
        "accept_title": "Avant de télécharger : c'est une bêta publique",
        "accept_items": [
            "Rift OS 1.0 Bêta est une version bêta. Elle peut contenir beaucoup de bugs, planter "
            "et, dans de rares cas, faire perdre des données.",
            "L'installation peut effacer tout le disque choisi. Sauvegardez vos fichiers "
            "importants avant d'installer, et préférez un PC de test ou une machine virtuelle.",
            "Le logiciel est fourni « tel quel », sans aucune garantie, comme le prévoient ses "
            "licences libres. Dans toute la mesure permise par la loi, Rift OS et ses "
            "contributeurs ne sont pas responsables des dommages, pertes de données ou autres "
            "problèmes liés à son téléchargement, son installation ou son utilisation.",
            "Vous l'installez et l'utilisez à vos propres risques, et vous êtes responsable de "
            "l'ordinateur sur lequel vous le faites.",
            "D'autres bêtas suivront avant la version 1.0 finale.",
            "En téléchargeant, vous acceptez les "
            "<a href=\"/fr/conditions/\">conditions d'utilisation</a>.",
        ],
        "accept_check": "Je confirme avoir lu ces avertissements, avoir sauvegardé mes données "
                        "et accepter d'utiliser cette bêta à mes propres risques.",
        "accept_go": "J'accepte, télécharger l'ISO",
        "accept_close": "Annuler",
        "status": "Bêta publique",
        "get_title": "Télécharger",
        "lede": "L'image de Rift OS, à écrire sur une clé USB pour l'installer. "
                "Si quelque chose ne marche pas, écrivez-moi.",
        "file": "Image ISO",
        "kind": "ISO 64 bits, démarrage UEFI",
        "get": "Télécharger l'ISO",
        "mirror": "Miroir GitHub",
        "mirror_note": "Sur GitHub, l'image est coupée en deux morceaux (limite de 2 Go par "
                       "fichier). Recollez-les avant de la vérifier.",
        "sha": "SHA-256",
        "sums": "SHA256SUMS",
        "sig": "Signature",
        "key": "Clé publique",
        "fingerprint": "Empreinte de la clé",
        "notes": "Notes de version",
        "verify": "Vérifier le téléchargement",
        "verify_steps": [
            ("Recollez les morceaux, si vous avez pris le miroir GitHub :", "join"),
            ("Vérifiez que la liste des sommes vient bien de Rift OS. "
             "La commande doit afficher « Good signature » :", "gpg"),
            ("Vérifiez l'image. La commande doit afficher « OK » :", "sum"),
        ],
        "join_other": "Dans une invite de commandes :",
        "usb": "Créer une clé USB",
        "usb_items": [
            ("Rufus", "choisissez l'ISO et, quand il le demande, écrivez-la en <strong>mode "
                      "image DD</strong>. Le mode ISO donne une clé qui ne démarre pas."),
            ("balenaEtcher", "choisissez l'ISO, puis la clé, puis Flash."),
            ("dd", "remplacez <code>sdX</code> par votre clé et vérifiez deux fois avec "
                   "<code>lsblk</code> : tout ce qu'elle contient sera effacé."),
        ],
        "usb_boot": "Démarrez ensuite l'ordinateur sur la clé, souvent avec F12, F11, F8 ou "
                    "Échap à l'allumage.",
        "needs": "Configuration minimale",
        "needs_items": [
            "Un processeur Intel ou AMD 64 bits, démarrage en mode UEFI ou BIOS",
            "4 Go de mémoire, 8 Go conseillés",
            "25 Go d'espace disque libre",
            "Une clé USB de 8 Go ou plus",
            "Démarrage sécurisé (Secure Boot) et puce TPM pris en charge, sans être obligatoires",
        ],
        "known": "Problèmes connus de la bêta",
        "known_items": [
            "<strong>Anciennes cartes AMD</strong> (RX 400 et 500, comme la RX 550) : sur "
            "certains PC, elles démarrent encore en basse résolution, avec peu d'images par "
            "seconde. Nous y travaillons. Si l'écran reste noir, choisissez « Safe graphics » "
            "sur la clé ; une fois installé, Rift passe tout seul à un mode d'affichage plus "
            "simple si le bureau ne s'affiche pas deux fois de suite.",
            "<strong>Cartes NVIDIA</strong> : le correctif de vitesse des jeux n'a pas encore été "
            "essayé par nous sur une vraie carte NVIDIA. Si vos jeux restent lents, dites-le sur "
            "Discord.",
            "Le terminal, l'outil de capture et quelques boîtes de dialogue sont aux couleurs "
            "de Rift, mais pas encore redessinés en applis Rift.",
            "Les programmes .exe : le premier lancement prend quelques secondes et tous ne fonctionnent pas.",
            "Hors ligne, les Paramètres indiquent que les mises à jour n'ont pas pu être vérifiées.",
        ],
        "bug": "Signaler un problème",
        "bug_text": "Dites-moi quel ordinateur vous avez, ce que vous avez fait, ce que vous "
                    "attendiez et ce qui s'est passé. Une photo de l'écran aide beaucoup.",
        "bug_issue": "Le signaler sur Discord, dans #bugs",
        "bug_mail": "Ou écrivez à",
    },
    "en": {
        "title": "Download Rift OS",
        "description": "Download Rift OS 1.0 Beta Sundog for free: the ISO image, its "
                       "checksum, how to check it and write it to a USB stick.",
        "accept_title": "Before you download: this is a public beta",
        "accept_items": [
            "Rift OS 1.0 Beta is a beta. It can have many bugs, crash and, in rare cases, "
            "lose data.",
            "Installing can erase the whole disk you pick. Back up your important files "
            "before you install, and prefer a test PC or a virtual machine.",
            "The software is provided “as is”, without any warranty, as its free licenses "
            "say. To the fullest extent the law allows, Rift OS and its contributors are "
            "not liable for any damage, data loss or other problem that comes from "
            "downloading, installing or using it.",
            "You install and use it at your own risk, and you are responsible for the "
            "computer you do it on.",
            "More betas follow before the final 1.0.",
            "By downloading, you accept the "
            "<a href=\"/en/terms/\">terms of use</a>.",
        ],
        "accept_check": "I have read these warnings, backed up my data and agree to use this "
                        "beta at my own risk.",
        "accept_go": "I agree, download the ISO",
        "accept_close": "Cancel",
        "status": "Public beta",
        "get_title": "Download",
        "lede": "The Rift OS image, to write to a USB stick to install it. If "
                "something doesn't work, write to me.",
        "file": "ISO image",
        "kind": "64-bit ISO, UEFI start",
        "get": "Download the ISO",
        "mirror": "GitHub mirror",
        "mirror_note": "On GitHub the image comes in two parts (2 GB limit per file). Put "
                       "them back together before checking it.",
        "sha": "SHA-256",
        "sums": "SHA256SUMS",
        "sig": "Signature",
        "key": "Public key",
        "fingerprint": "Key fingerprint",
        "notes": "Release notes",
        "verify": "Check the download",
        "verify_steps": [
            ("Put the parts back together, if you took the GitHub mirror:", "join"),
            ("Check that the checksum list really comes from Rift OS. "
             "It must say “Good signature”:", "gpg"),
            ("Check the image. It must say “OK”:", "sum"),
        ],
        "join_other": "In a Command Prompt:",
        "usb": "Make a USB stick",
        "usb_items": [
            ("Rufus", "choose the ISO and, when asked, write it in <strong>DD image "
                      "mode</strong>. ISO mode gives a stick that doesn't start."),
            ("balenaEtcher", "choose the ISO, then the stick, then Flash."),
            ("dd", "replace <code>sdX</code> with your stick and check twice with "
                   "<code>lsblk</code>: everything on it will be erased."),
        ],
        "usb_boot": "Then start the computer from the stick, often with F12, F11, F8 or Esc "
                    "at power on.",
        "needs": "What you need",
        "needs_items": [
            "A 64-bit Intel or AMD processor, starting in UEFI or BIOS mode",
            "4 GB of memory, 8 GB recommended",
            "25 GB of free disk space",
            "A USB stick of 8 GB or more",
            "Secure Boot and the TPM chip are supported, not required",
        ],
        "known": "Known issues in the beta",
        "known_items": [
            "<strong>Older AMD cards</strong> (RX 400 and 500, like the RX 550): on some PCs they "
            "still start at a low resolution with low frame rates. We are working on it. If the "
            "screen stays black, pick \"Safe graphics\" on the USB stick; once installed, Rift "
            "switches to a simpler display mode by itself if the desktop fails to show twice "
            "in a row.",
            "<strong>NVIDIA cards</strong>: the game speed fix has not been tried by us on a "
            "real NVIDIA card yet. If your games are still slow, say so on Discord.",
            "The terminal, the screenshot tool and a few dialogs wear Rift's colors but are "
            "not redrawn as Rift apps yet.",
            ".exe programs: the first start takes a few seconds, and not all of them run.",
            "Offline, Settings says updates could not be checked.",
        ],
        "bug": "Report a problem",
        "bug_text": "Tell me what computer you have, what you did, what you expected and what "
                    "happened. A photo of the screen helps a lot.",
        "bug_issue": "Report it on Discord, in #bugs",
        "bug_mail": "Or write to",
    },
}

FINGERPRINT = "EA73 69D4 C3A3 10B2 DF3D  FC16 D3AA 2E62 5DDE 161E"
MONTHS = {
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
           "septembre", "octobre", "novembre", "décembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
}


def release_info():
    with open(RELEASE, encoding="utf-8") as f:
        return json.load(f)


def take_release(path):
    """Copies what the page needs from release-files' release.json."""
    with open(path, encoding="utf-8") as f:
        info = json.load(f)
    keep = {k: info[k] for k in ("release", "title", "date", "iso", "size", "sha256", "urls")}
    keep["parts"] = [p["name"] for p in info["parts"]]
    with open(RELEASE, "w", encoding="utf-8") as f:
        json.dump(keep, f, indent=2, ensure_ascii=False)
        f.write("\n")
    # the V1 download page holds no size and no checksum until this moment
    # next to RELEASE, so that a caller which redirects RELEASE (the tests)
    # never clears the real pending mark by accident
    with open(os.path.join(os.path.dirname(RELEASE), "release-v1.json"), "w",
              encoding="utf-8") as f:
        json.dump({"pending": False}, f)
        f.write("\n")


def size_text(lang, size):
    text = f"{size / 1e9:.1f}"
    return (text.replace(".", ",") + " Go") if lang == "fr" else text + " GB"


def date_text(lang, iso_date):
    y, m, d = (int(x) for x in iso_date.split("-"))
    if lang == "fr":
        return f"{'1er' if d == 1 else d} {MONTHS['fr'][m - 1]} {y}"
    return f"{MONTHS['en'][m - 1]} {d}, {y}"


def pre(text):
    return f'<pre class="code"><code>{text}</code></pre>'


def site_stats(lang):
    """Downloads and active PCs, from tools/stats.json (written by the lab's
    site-stats.py before a build). No file, no row: never a made-up number."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats.json")
    try:
        with open(path) as f:
            s = json.load(f)
    except (OSError, ValueError):
        return ""
    num = (lambda n: f"{n:,}".replace(",", "\u202f")) if lang == "fr" else (lambda n: f"{n:,}")
    labels = (("complete", "téléchargements"), ("machines", "PC")) if lang == "fr" else (
              ("complete", "downloads"), ("machines", "PCs"))
    items = "".join(f'<div><dt>{label}</dt><dd data-stat="{key}">{num(s[key])}</dd></div>' for key, label in labels)
    note = (f"Téléchargements : toutes les copies complètes de l'image servies par Cloudflare depuis le 14 novembre. PC : toutes "
            f"les adresses qui ont cherché des mises à jour Rift depuis le 12 novembre. Au <span data-stat='date'>{date_text(lang, s['date'])}</span>."
            if lang == "fr" else
            f"Downloads: every full copy of the image served by Cloudflare since November 14. PCs: every address "
            f"that has checked for Rift updates since November 12. As of <span data-stat='date'>{date_text(lang, s['date'])}</span>.")
    return f'<dl class="site-stats">{items}</dl>\n<p class="site-stats-note">{note}</p>'


def download(lang, shell=None):
    """The download page. `shell` is the V1 site, which brings its own
    head, top bar and footer; without it the page wears the coming-soon ones."""
    t, d = T[lang], DOWNLOAD[lang]
    page_head = (shell.head if shell else head)(lang, 'download', d['get_title'] + ' · Rift OS',
                                                 d['description'])
    page_top = shell.topbar(lang, 'download') if shell else topbar(lang, 'download')
    page_foot = shell.footer(lang) if shell else footer(lang)
    info = release_info()
    urls, iso = info["urls"], info["iso"]
    title = info["title"].replace("Beta", "Bêta") if lang == "fr" else info["title"]
    # the version and "Beta" stay on one line
    title = title.replace(" B", "\u00a0B")
    folder = urls["r2_folder"]
    parts = " ".join(info["parts"])
    commands = {
        "join": pre(f"cat {parts} &gt; {iso}")
                + f'<p class="small">{d["join_other"]}</p>'
                + pre(f"copy /b {' + '.join(info['parts'])} {iso}"),
        "gpg": pre("gpg --import rift-archive.asc\ngpg --verify SHA256SUMS.asc SHA256SUMS"),
        "sum": pre("sha256sum --check --ignore-missing SHA256SUMS"),
    }
    steps = "\n".join(f"<li><p>{text}</p>\n{commands[key]}</li>"
                      for text, key in d["verify_steps"]
                      if GITHUB_MIRROR or key != "join")
    mirror = (f'<a class="btn btn-quiet" href="{urls["github"]}">{d["mirror"]}</a>'
              if GITHUB_MIRROR else "")
    mirror_note = f'<p class="small">{d["mirror_note"]}</p>' if GITHUB_MIRROR else ""
    usb = "\n".join(f"<li><strong>{name}</strong> : {text}</li>" if lang == "fr"
                    else f"<li><strong>{name}</strong>: {text}</li>"
                    for name, text in d["usb_items"])
    needs = "\n".join(f"<li>{x}</li>" for x in d["needs_items"])
    known = "\n".join(f"<li>{x}</li>" for x in d["known_items"])
    accept_items = "\n".join(f"<li>{x}</li>" for x in d["accept_items"])
    notes = f"release-notes-{info['release']}{'.fr' if lang == 'fr' else ''}.md"
    return f"""{page_head}
<body{' class="v1"' if shell else ''}>
<a class="skip-link" href="#main">{'Aller au contenu' if lang == 'fr' else 'Skip to content'}</a>
{page_top}
<main id="main" class="download wrap">
<header class="dl-head">
<p class="status"><span class="dot" aria-hidden="true"></span>{d['status']}</p>
<h1>{d['get_title']} {title}</h1>
<p class="lede">{d['lede']}</p>
</header>

<section class="dl-file card" aria-labelledby="file-title">
<div class="dl-file-top">
<div>
<h2 id="file-title">{iso}</h2>
<p class="dl-meta">{size_text(lang, info['size'])} · {d['kind']} · {date_text(lang, info['date'])}</p>
{site_stats(lang)}
</div>
<div class="dl-actions">
<a class="btn btn-accent" href="#accept" data-accept>{d['get']}</a>
{mirror}
</div>
</div>
{mirror_note}
<dl class="dl-facts">
<div><dt>{d['sha']}</dt><dd><code class="hash">{info['sha256']}</code></dd></div>
<div><dt>{d['fingerprint']}</dt><dd><code>{FINGERPRINT}</code></dd></div>
</dl>
<ul class="dl-links">
<li><a href="{folder}SHA256SUMS">{d['sums']}</a></li>
<li><a href="{folder}SHA256SUMS.asc">{d['sig']}</a></li>
<li><a href="{folder}rift-archive.asc">{d['key']}</a></li>
<li><a href="{folder}{notes}">{d['notes']}</a></li>
</ul>
</section>

<section id="accept" class="card dl-card dl-accept" aria-labelledby="accept-title">
<h2 id="accept-title">{d['accept_title']}</h2>
<ul class="plain">
{accept_items}
</ul>
<label class="dl-check"><input type="checkbox" id="accept-check"> <span>{d['accept_check']}</span></label>
<p class="dl-accept-actions"><a class="btn btn-accent dl-go" href="{urls['r2']}">{d['accept_go']}</a>
<button type="button" class="btn btn-quiet dl-cancel" hidden>{d['accept_close']}</button></p>
</section>

<div class="dl-grid">
<section class="card dl-card" aria-labelledby="verify-title">
<h2 id="verify-title">{d['verify']}</h2>
<ol class="steps">
{steps}
</ol>
</section>

<section class="card dl-card" aria-labelledby="usb-title">
<h2 id="usb-title">{d['usb']}</h2>
<ul class="plain">
{usb}
</ul>
{pre(f"sudo dd if={iso} of=/dev/sdX bs=4M conv=fsync status=progress")}
<p>{d['usb_boot']}</p>
</section>

<section class="card dl-card" aria-labelledby="needs-title">
<h2 id="needs-title">{d['needs']}</h2>
<ul class="plain">
{needs}
</ul>
</section>

<section class="card dl-card" aria-labelledby="known-title">
<h2 id="known-title">{d['known']}</h2>
<ul class="plain">
{known}
</ul>
</section>

<section class="card dl-card dl-wide" aria-labelledby="bug-title">
<h2 id="bug-title">{d['bug']}</h2>
<p>{d['bug_text']}</p>
<p><a href="{DISCORD}" rel="noopener">{d['bug_issue']}</a> · {d['bug_mail']}
<a href="mailto:bonjour@rift.example">bonjour@rift.example</a></p>
</section>
</div>
</main>
{page_foot}
</body>
</html>
"""


def x_default(page):
    """The address for a browser in neither language: the bare name, which
    picks one, for the home page; the English page for the others."""
    return "/" if page == "home" else PATHS["en"][page]


def head(lang, page, title, description, extra=""):
    other = "en" if lang == "fr" else "fr"
    here, there = PATHS[lang][page], PATHS[other][page]
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#141318">
<link rel="canonical" href="{URL}{here}">
<link rel="alternate" hreflang="{lang}" href="{URL}{here}">
<link rel="alternate" hreflang="{other}" href="{URL}{there}">
<link rel="alternate" hreflang="x-default" href="{URL}{x_default(page)}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Rift OS">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{URL}{here}">
<meta property="og:locale" content="{'fr_CA' if lang == 'fr' else 'en_CA'}">
<meta property="og:image" content="{URL}/assets/shots/start-{lang}-944.jpg">
<meta property="og:image:width" content="944">
<meta property="og:image:height" content="450">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{URL}/assets/shots/start-{lang}-944.jpg">{extra}
<script src="/assets/app.js" defer></script>
<script src="/assets/support.js" defer></script>
</head>"""


def structured_data(lang):
    """schema.org data for the home page: what Rift OS is and who makes it,
    so a search for the name finds this site. A data block, not a script:
    the CSP does not apply to it and nothing runs."""
    info = release_info()
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "SoftwareApplication",
             "name": "Rift OS",
             "description": T[lang]["description"],
             "applicationCategory": "OperatingSystem",
             "operatingSystem": "Linux",
             "softwareVersion": info["title"].replace("Rift OS ", ""),
             "datePublished": info["date"],
             "isAccessibleForFree": True,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "CAD"},
             "downloadUrl": info["urls"]["r2"],
             "url": URL + PATHS[lang]["home"],
             "screenshot": f"{URL}/assets/shots/start-{lang}-944.jpg",
             "inLanguage": ["fr", "en"],
             "publisher": {"@id": URL + "/#organization"}},
            {"@type": "Organization",
             "@id": URL + "/#organization",
             "name": "Rift OS",
             "url": URL + "/",
             "logo": URL + "/assets/rift-eye.svg",
             "email": "bonjour@rift.example",
             "sameAs": ["https://github.com/RiftOs-linux", "https://codeberg.org/Rift-OS",
                        "https://gitlab.com/rift-linux", DISCORD]},
        ],
    }
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'\n<script type="application/ld+json">\n{text}\n</script>'


def public_pages():
    """(path, other-language path) of every page a search engine should see."""
    return [(PATHS[lang][page], PATHS[other][page], page)
            for lang, other in (("fr", "en"), ("en", "fr")) for page in PATHS[lang]]


def sitemap():
    day = release_info()["date"]
    rows = []
    for here, there, page in public_pages():
        fr, en = (here, there) if here.startswith("/fr/") else (there, here)
        rows.append(f"""<url>
<loc>{URL}{here}</loc>
<lastmod>{day}</lastmod>
<xhtml:link rel="alternate" hreflang="fr" href="{URL}{fr}"/>
<xhtml:link rel="alternate" hreflang="en" href="{URL}{en}"/>
<xhtml:link rel="alternate" hreflang="x-default" href="{URL}{x_default(page)}"/>
</url>""")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
            '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n"


def topbar(lang, page):
    t, h = T[lang], HOME[lang]
    other = t["switch_lang"]
    # on the home page the links stay on the page; elsewhere they lead back to it
    base = "" if page == "home" else PATHS[lang]["home"]
    links = "\n".join(f'<li><a href="{base}#{key}">{label}</a></li>'
                      for key, label in h["nav"])
    current = ' aria-current="page"' if page == "roadmap" else ""
    links += (f'\n<li><a href="{PATHS[lang]["roadmap"]}"{current}>'
              f'{roadmap_text.PAGE[lang]["nav"]}</a></li>')
    if DOWNLOAD_LIVE:
        cta = f'<a class="btn btn-accent btn-small" href="{PATHS[lang]["download"]}">{t["download"]}</a>'
    else:
        cta = f'<a class="btn btn-accent btn-small" href="{base}#signup">{h["nav_signup"]}</a>'
    return f"""<header class="topbar">
<div class="topbar-in">
<a class="brand" href="{PATHS[lang]['home']}" aria-label="{t['brand_label']}">
<img src="/assets/rift-mark.svg" alt="" width="28" height="28"><span>Rift OS</span></a>
<nav class="nav" aria-label="{h['nav_label']}">
<ul>
{links}
</ul>
</nav>
<div class="topbar-end">
<a class="lang-switch" href="{PATHS[other][page]}" hreflang="{other}" lang="{other}"
   data-set-lang="{other}" aria-label="{t['switch_label']}">{GLOBE}<span>{t['switch']}</span></a>
<a class="btn btn-quiet btn-small" href="{DISCORD}" rel="noopener">Discord</a>
{cta}
</div>
</div>
</header>"""


FOOTER = {
    "fr": {"made": "Fait au Québec par une seule personne.", "site": "Rift OS",
           "shots": "Captures", "inside": "Ce qu'il y a dedans", "questions": "Questions",
           "help": "Aide", "legal": "Légal", "licenses": "Licences"},
    "en": {"made": "Made in Québec by one person.", "site": "Rift OS",
           "shots": "Screenshots", "inside": "What's in it", "questions": "Questions",
           "help": "Help", "legal": "Legal", "licenses": "Licenses"},
}


def footer(lang, note=""):
    t, f, p = T[lang], FOOTER[lang], PATHS[lang]
    note = f'\n<p class="footer-note">{note}</p>' if note else ""
    download = (f'<li><a href="{p["download"]}">{t["download"]}</a></li>\n'
                if DOWNLOAD_LIVE else "")
    return f"""<footer class="footer">
<div class="wrap">
<div class="footer-cols">
<div class="footer-brand">
<img src="/assets/rift-mark.svg" alt="" width="28" height="28">
<p>{t['rights']}<br>{f['made']}</p>
</div>
<div>
<h2>{f['site']}</h2>
<ul>
{download}<li><a href="{p['home']}#captures">{f['shots']}</a></li>
<li><a href="{p['home']}#nouveautes">{f['inside']}</a></li>
<li><a href="{p['home']}#questions">{f['questions']}</a></li>
<li><a href="{p['roadmap']}">{roadmap_text.PAGE[lang]['nav']}</a></li>
</ul>
</div>
<div>
<h2>{f['help']}</h2>
<ul>
<li><a href="{DISCORD}" rel="noopener">Discord</a></li>
<li><a href="mailto:bonjour@rift.example">bonjour@rift.example</a></li>
</ul>
</div>
<div>
<h2>{f['legal']}</h2>
<ul>
<li><a href="{p['privacy']}">{t['privacy']}</a></li>
<li><a href="{p['terms']}">{legal_text.TITLES['terms'][lang]}</a></li>
<li><a href="{p['notice']}">{legal_text.TITLES['notice'][lang]}</a></li>
<li><a href="{p['licenses']}">{f['licenses']}</a></li>
<li><a href="{p['source']}">{SOURCE[lang]['title']}</a></li>
</ul>
</div>
</div>{note}
</div>
</footer>"""


# The screenshots were taken on the test PC (the test VM) with the beta of
# 2026-11-08, one session in English and one in French. Each one exists in
# assets/shots/ as <name>-<lang>-1600.webp, -800.webp and -1600.jpg; the hero
# is the French or English desktop cropped to the top of the Start menu
# (search box and pinned apps), 944x450 at actual size, nothing scaled up.
SHOT_DATE = {"fr": "8 novembre 2026", "en": "November 8, 2026"}

HOME = {
    "fr": {
        "title": "Rift OS — un bureau Linux gratuit que vous savez déjà utiliser",
        "nav_label": "Sur cette page",
        "nav": [("captures", "Captures"), ("nouveautes", "Dedans"),
                ("questions", "Questions")],
        "nav_signup": "M'inscrire",
        "status": "Bêta publique",
        "h1": "Un bureau que vous savez déjà utiliser.",
        "lede": "Rift OS est un système gratuit pour votre PC. La barre des tâches, le "
                "menu Démarrer et les Paramètres sont là où vous les cherchez, donc pas "
                "besoin de tout réapprendre. La bêta publique vient de sortir et dure une "
                "à deux semaines avant la 1.0. Il reste des bugs, c'est le but de la bêta.",
        "cta": "Télécharger la bêta",
        "cta_more": "Voir les captures",
        "facts": ["Gratuit", "En français et en anglais", "Prévu pour Secure Boot et TPM"],
        "byline": "Fait par une seule personne, au Québec. Bêta publiée le {date}.",
        "hero_alt": "Le haut du menu Démarrer de Rift : la barre de recherche, puis onze "
                    "applications épinglées, dont Fichiers, Firefox, Store, Paramètres, "
                    "Terminal et Calculatrice.",
        "hero_caption": "Le haut du menu Démarrer. Toutes les images de cette page "
                        "sont des captures de Rift, prises sur un PC de test le "
                        "{date}.",
        "shots_title": "Faites le tour",
        "shots_lede": "Quatre écrans de la version de test, sans retouche. Cliquez sur "
                      "une image pour l'ouvrir en grand.",
        "shots_label": "Écrans",
        "shots": [
            ("settings", "Paramètres",
             "Tout est dans une seule fenêtre, rangé comme vous le chercheriez : Système, "
             "Réseau, Personnalisation, Comptes. La recherche trouve un réglage par son nom.",
             "La fenêtre Paramètres : le compte en haut, une barre de recherche et douze "
             "catégories comme Système, Réseau et Internet, Personnalisation, et "
             "Confidentialité et sécurité."),
            ("files", "Fichiers",
             "Vos dossiers à gauche, la vue détaillée par défaut, et une vue scindée quand "
             "il faut déplacer des fichiers d'un endroit à l'autre.",
             "L'application Fichiers ouverte sur le dossier personnel : Bureau, Documents, "
             "Téléchargements, Musique, Images et Vidéos, avec la liste des emplacements à "
             "gauche."),
            ("store", "Store",
             "Les applications s'installent en un clic et se mettent à jour avec le "
             "système. Beaucoup d'applications courantes y sont déjà.",
             "L'application Store : une application mise en avant en haut et une rangée "
             "d'applications gratuites populaires en dessous."),
            ("lock", "Verrouillage",
             "Une touche, votre mot de passe, et vous retrouvez vos fenêtres comme vous "
             "les aviez laissées. Sur cette capture, la date est encore en anglais : "
             "c'est noté, et ce sera corrigé avant la sortie.",
             "L'écran de verrouillage : une grande horloge et la date sur le fond violet "
             "de Rift."),
        ],
        "coming_title": "Ce qu'il y a dedans",
        "coming_lede": "Ce qui marche déjà dans la bêta. Le reste se peaufine d'ici la 1.0.",
        "coming": [
            ("Les programmes .exe",
             "Les installateurs .exe s'ouvrent d'un double-clic et le programme arrive dans "
             "le menu Démarrer comme n'importe quelle application. Tous ne fonctionnent pas "
             "encore, et le premier lancement prend quelques secondes."),
            ("Des mises à jour sans interruption",
             "La plupart s'installent pendant que vous travaillez, sans redémarrage. "
             "Celles qui touchent au système lui-même, comme le noyau ou les pilotes, "
             "attendent que vous choisissiez de redémarrer."),
            ("Secure Boot et chiffrement",
             "Rift démarre sur un PC où Secure Boot est activé. Si vous chiffrez le disque, la puce "
             "TPM le déverrouille au démarrage sur votre PC ; branché sur un autre, il "
             "reste illisible."),
            ("En français et en anglais",
             "Démarrer, les Paramètres, Fichiers et le Store sont déjà traduits. Vous "
             "choisissez la langue à l'installation."),
        ],
        "faq_title": "Questions",
        # The download page is online only with DOWNLOAD_LIVE.
        "full_list": {False: "La liste complète sera sur la page de téléchargement, au lancement.",
                      True: "La liste complète est sur la page de téléchargement."},
        "faq": [
            ("Qui fait Rift OS ?",
             "Une seule personne, riftos, au Québec. Rift a commencé en 2026 parce que "
             "je voulais un Linux qu'on prend en main sans tout réapprendre. La bêta publique "
             "est sortie le 14 novembre 2026. Pour me parler, le plus simple est le serveur "
             "Discord, ou bonjour@rift.example."),
            ("C'est gratuit ?",
             "Oui. Rift OS ne coûte rien à télécharger ni à utiliser, et il n'y a "
             "aucune publicité dedans."),
            ("Sur quoi c'est basé ?",
             "Rift OS est basé sur Ubuntu 26.04 LTS. Cela lui donne des années de "
             "correctifs de sécurité et des pilotes pour la plupart des PC. Le bureau, les "
             "applications et les réglages par-dessus sont les nôtres."),
            ("Je peux l'essayer avant de l'installer ?",
             "Oui. Écrivez l'image sur une clé USB, démarrez dessus et choisissez « Essayer "
             "Rift OS sans l'installer » : Rift tourne depuis la clé et rien ne change sur "
             "votre PC. Pour l'installer ensuite, redémarrez et choisissez « Installer Rift "
             "Linux »."),
            ("Je peux garder mon système actuel et mes fichiers ?",
             "Oui. L'installation peut mettre Rift à côté de votre système, en le réduisant "
             "sans risque, et demande avant de toucher à quoi que ce soit. Si Rift le remplace, "
             "le choix « Remplacer … et garder mes fichiers » garde le Bureau, les Documents, les "
             "Téléchargements, la Musique, les Images et les Vidéos, avec le fond d'écran, les "
             "réseaux Wi-Fi et le profil du navigateur. Installé à côté, Rift propose de "
             "copier vos fichiers après la première connexion. Faites quand même une "
             "sauvegarde avant."),
            ("Mes programmes vont-ils fonctionner ?",
             "Beaucoup de programmes .exe s'installent et s'ouvrent d'un double-clic, et "
             "reçoivent seuls ce qu'il leur faut au premier lancement. Le Store a les "
             "applications gratuites habituelles et des programmes .exe essayés un par un. "
             "Certains programmes ne fonctionnent pas encore. S'il vous en manque un, "
             "écrivez-moi son nom : c'est comme ça que je décide quoi régler en premier."),
            ("Et mes jeux ?",
             "Steam et Heroic sont dans le Store, et le mode jeu s'active tout seul pendant "
             "que vous jouez. Roblox passe par Sober, dans le Store aussi. Les jeux qui ont un "
             "anti-triche dans le noyau, comme Valorant ou Fortnite, ne fonctionnent pas."),
            ("Quel PC faut-il ?",
             "Un PC Intel ou AMD 64 bits, qui démarre en mode UEFI ou dans l'ancien mode BIOS, "
             "avec au moins 4 Go de mémoire. Une fois démarré, sans rien d'ouvert, Rift en "
             "utilise environ 850 Mo (mesuré dans une machine virtuelle "
             "de test) : le reste est pour vos applis, et 8 Go valent mieux pour beaucoup "
             "d'onglets ou les jeux. {full_list}"),
            ("Et sur un vieux PC ?",
             "Rift démarre aussi dans l'ancien mode BIOS. Si le processeur est ancien, "
             "l'installation le dit dès sa première page : Rift fonctionne, mais certaines "
             "applis et certains jeux en demandent un plus récent. Nous l'avons essayé dans une "
             "machine virtuelle de test en mode BIOS, avec un processeur ancien, sans 3D et "
             "2 Go de mémoire : Rift démarre, s'installe et ouvre le bureau. 4 Go ou plus "
             "restent conseillés."),
            ("Et sur un Chromebook ?",
             "Beaucoup de Chromebooks à processeur Intel ou AMD peuvent faire tourner Rift, "
             "avec un micrologiciel communautaire appelé MrChromebox. Rift règle la rangée de "
             "touches du haut. C'est plus de travail que sur un PC : les étapes sont dans le "
             "manuel de Rift, sur la page <a href=\"/fr/code-source/\">code source</a>. Les "
             "Chromebooks à processeur ARM ne sont pas pris en charge."),
            ("L'écran reste noir, que faire ?",
             "Sur le menu de la clé USB, choisissez « Safe graphics ». Une fois Rift installé, "
             "si le bureau ne s'affiche pas deux fois de suite, Rift passe tout seul à un "
             "mode d'affichage plus simple. Certaines cartes AMD plus anciennes (RX 550…) "
             "posent encore problème : dites-le sur le serveur Discord, dans #bugs, avec le "
             "nom de votre carte."),
            ("Mon portable ne sort pas de la veille.",
             "Rift s'en rend compte : la première fois, il vous prévient, et la deuxième fois "
             "de suite, il désactive la veille. Fermer le capot verrouille alors le PC et "
             "éteint l'écran. Vous pouvez la réactiver dans Paramètres > Système > "
             "Alimentation et batterie."),
            ("C'est sûr ?",
             "Le pare-feu est actif dès le départ, chaque réseau Wi-Fi voit une adresse "
             "matérielle privée, Secure Boot peut rester activé, et si vous chiffrez le "
             "disque, la puce TPM ne le déverrouille que sur votre PC. Le DNS chiffré est à "
             "un clic dans les réglages du réseau. Les mises à jour arrivent toutes seules."),
            ("Comment marchent les mises à jour ?",
             "Rift Update les trouve et les installe tout seul ; celles qui touchent au "
             "système attendent que vous choisissiez de redémarrer. Celles du système de base "
             "viennent d'un serveur de votre pays quand il y en a un. La bêta n'expire pas : pas besoin "
             "de réinstaller pour avoir la suivante."),
            ("Je peux avoir la barre des tâches à gauche et des tuiles dans Démarrer ?",
             "Oui. Dans Paramètres > Personnalisation > Style du bureau, le style classique "
             "met la barre des tâches à gauche avec une zone de recherche, rend les coins "
             "carrés et donne à Démarrer une liste d'applis avec des tuiles."),
            ("Je peux avoir un autre bureau que KDE Plasma ?",
             "L'installation vous laisse choisir KDE Plasma (conseillé) ou Hyprland, un "
             "bureau en mosaïque. Les deux ont la barre des tâches et le menu Démarrer de "
             "Rift. Hyprland est plus récent et moins essayé."),
            ("Je peux aider à faire Rift ?",
             "Oui, l'équipe recrute : développeurs, modérateurs, aide aux utilisateurs, testeurs, "
             "traducteurs, designers et créateurs de vidéos. Rejoignez le serveur Discord et postulez "
             "dans le salon #join-the-team : quelques questions, puis l'équipe vous répond."),
            ("Et la version 1.0 ?",
             "Les bêtas de la 1.0 sortent l'une après l'autre, et vous téléchargez toujours "
             "la plus récente. Rift Update apporte chaque nouvelle bêta à un Rift déjà "
             "installé. Ce qui reste avant la 1.0 finale est dans la "
             "<a href=\"/fr/feuille-de-route/\">feuille de route</a>. Laissez votre courriel si "
             "vous voulez que je vous écrive le jour de sa sortie."),
        ],
        "join_title": "La suite, si vous vous inscrivez",
        "join_steps": [
            "Vous recevez un courriel pour confirmer votre adresse.",
            "Le jour de la sortie de la 1.0, vous recevez un deuxième courriel.",
            "C'est tout. Chaque courriel a un lien pour vous désinscrire.",
        ],
        "shots_note": "Captures : version de test du {date}, sur un PC de test.",
        "note_title": "Un mot",
        "note": [
            "Je fais Rift pour qu'on puisse changer de système sans réapprendre son "
            "ordinateur. La barre des tâches, Démarrer et les Paramètres doivent être là "
            "où la main va déjà, et quand ce n'est pas le cas, c'est un bogue.",
            "La bêta publique est sortie le 14 novembre. Elle a encore des défauts, et "
            "c'est justement pour ça qu'elle existe. Si quelque chose cloche chez vous, "
            "dites-le sur le Discord, je lis tout.",
        ],
        "log_title": "Derniers changements",
        "log_lede": "Les versions publiées, de la plus récente à la plus ancienne.",
        "log_next": "Et ensuite ? La feuille de route",
    },
    "en": {
        "title": "Rift OS — a free Linux desktop you already know how to use",
        "nav_label": "On this page",
        "nav": [("captures", "Screenshots"), ("nouveautes", "What's in it"),
                ("questions", "Questions")],
        "nav_signup": "Sign up",
        "status": "Public beta",
        "h1": "A desktop you already know how to use.",
        "lede": "Rift OS is a free system for your PC. The taskbar, the Start menu and "
                "Settings sit where you expect them, so there's nothing to relearn. The "
                "public beta just came out and runs for one to two weeks before 1.0. "
                "There are still bugs, that's what the beta is for.",
        "cta": "Download the beta",
        "cta_more": "See the screenshots",
        "facts": ["Free", "In English and French", "Made for Secure Boot and TPM"],
        "byline": "Made by one person in Québec. Beta out on {date}.",
        "hero_alt": "The top of the Rift Start menu: the search box, then eleven pinned "
                    "apps, among them Files, Firefox, Store, Settings, Terminal and "
                    "Calculator.",
        "hero_caption": "The top of the Start menu. Every picture on this page is a "
                        "screenshot of Rift, taken on a test PC on {date}.",
        "shots_title": "Have a look around",
        "shots_lede": "Four screens from the test version, not touched up. Click a picture "
                      "to open it full size.",
        "shots_label": "Screens",
        "shots": [
            ("settings", "Settings",
             "Everything in one window, sorted the way you'd look for it: System, Network, "
             "Personalization, Accounts. The search box finds a setting by name.",
             "The Settings window: the account at the top, a search box, and twelve "
             "categories such as System, Network & internet, Personalization and "
             "Privacy & security."),
            ("files", "Files",
             "Your folders on the left, a details view by default, and a split view when "
             "you need to move things from one place to another.",
             "The Files app open on the home folder: Desktop, Documents, Downloads, Music, "
             "Pictures and Videos, with the list of places on the left."),
            ("store", "Store",
             "Apps install in one click and update along with the system. Plenty of the "
             "usual apps are already there.",
             "The Store app: a featured app at the top and a row of popular free apps "
             "below it."),
            ("lock", "Lock screen",
             "Press a key, type your password, and every open app is where you left "
             "it.",
             "The lock screen: a large clock and the date over the purple Rift "
             "background."),
        ],
        "coming_title": "What's in it",
        "coming_lede": "What already works in the beta. The rest gets polished before 1.0.",
        "coming": [
            (".exe programs",
             ".exe installers open with a double-click, and the program lands in the Start "
             "menu like any other app. Not all of them run yet, and the first start takes "
             "a few seconds."),
            ("Updates that don't interrupt you",
             "Most install while you work, with no restart. The ones that touch the "
             "system itself, like the kernel or drivers, wait until you choose to "
             "restart."),
            ("Secure Boot and encryption",
             "Rift starts on a PC with Secure Boot turned on. If you encrypt the disk, the TPM chip "
             "unlocks it at startup on your PC; put it in another one and it can't be "
             "read."),
            ("In English and French",
             "Start, Settings, Files and the Store are already translated. You pick the "
             "language when you install."),
        ],
        "faq_title": "Questions",
        "full_list": {False: "The full list will be on the download page at launch.",
                      True: "The full list is on the download page."},
        "faq": [
            ("Who makes Rift OS?",
             "One person, riftos, in Québec. I started Rift in 2026 because I wanted a "
             "Linux you can pick up without relearning everything. The public beta came out "
             "on November 14, 2026. The easiest way to reach me is the Discord server, or "
             "bonjour@rift.example."),
            ("Is it free?",
             "Yes. Rift OS costs nothing to download or use, and there are no ads in "
             "it."),
            ("What is it built on?",
             "Rift OS is based on Ubuntu 26.04 LTS. That gives it years of security "
             "fixes and drivers for most PCs. The desktop, the apps and the settings on "
             "top are ours."),
            ("Can I try it before installing?",
             "Yes. Write the image to a USB stick, start from it and pick \"Try Rift OS "
             "without installing\": Rift runs from the stick and nothing changes on your PC. "
             "To install it later, restart and pick \"Install Rift OS\"."),
            ("Can I keep my current system and my files?",
             "Yes. Setup can put Rift next to the system you have, shrinking it safely, and "
             "asks before it changes anything. If Rift replaces it, the \"Replace … and keep "
             "my files\" choice keeps your Desktop, Documents, Downloads, Music, Pictures and Videos, "
             "with your wallpaper, Wi-Fi networks and browser profile. Installed next to it, "
             "Rift offers to copy your files over after the first sign-in. Back up first "
             "anyway."),
            ("Will my programs still work?",
             "Many .exe programs install and open with a double-click, and get what they "
             "need by themselves the first time they start. The Store has the usual free "
             "apps and .exe programs tried one by one. Some programs don't run yet. If one "
             "you need is missing, send me its name: that's how I decide what to fix first."),
            ("What about my games?",
             "Steam and Heroic are in the Store, and Game Mode turns on by itself while you "
             "play. Roblox runs through Sober, also in the Store. Games with a kernel "
             "anti-cheat, like Valorant or Fortnite, don't run."),
            ("What kind of PC do I need?",
             "A 64-bit Intel or AMD PC that starts in UEFI mode or the older BIOS mode, with "
             "at least 4 GB of memory. Once started, with nothing open, Rift uses about "
             "850 MB of it (measured in a test virtual machine): the rest is "
             "for your apps, and 8 GB is better for lots of tabs or games. {full_list}"),
            ("What about an older PC?",
             "Rift also starts in the older BIOS mode. If the processor is old, Setup says so "
             "on its first page: Rift runs, but some apps and games need a newer one. We tried "
             "it in a test virtual machine in BIOS mode, with an older processor, no 3D and "
             "2 GB of memory: Rift starts, installs and opens the desktop. 4 GB or more is "
             "still recommended."),
            ("What about a Chromebook?",
             "Many Chromebooks with an Intel or AMD processor can run Rift, with a community "
             "firmware called MrChromebox. Rift sets up the top row of keys. It takes more "
             "work than a PC: the steps are in the Rift handbook, on the "
             "<a href=\"/en/source/\">source code</a> page. Chromebooks with an ARM "
             "processor are not supported."),
            ("The screen stays black. What do I do?",
             "On the USB stick's menu, pick \"Safe graphics\". Once Rift is installed, if the "
             "desktop fails to show twice in a row, Rift switches to a simpler display mode "
             "by itself. Some older AMD cards (RX 550…) still have trouble: say so on the "
             "Discord server, in #bugs, with the name of your card."),
            ("My laptop doesn't wake up from sleep.",
             "Rift notices: the first time it warns you, and the second time in a row it "
             "turns sleep off. Closing the lid then locks the PC and turns the screen off. "
             "You can turn sleep back on in Settings > System > Power & battery."),
            ("Is it safe?",
             "The firewall is on from the start, each Wi-Fi network sees a private hardware "
             "address, Secure Boot can stay on, and if you encrypt the disk the TPM chip "
             "unlocks it on your PC only. Encrypted DNS is one click away in the network's "
             "settings. Updates come by themselves."),
            ("How do updates work?",
             "Rift Update finds and installs them by itself; the ones that touch the system "
             "wait until you choose to restart. Those of the base system come from a server in "
             "your country when there is one. The beta doesn't expire: you never need to reinstall to get the "
             "next one."),
            ("Can I have the taskbar on the left and tiles in Start?",
             "Yes. In Settings > Personalization > Desktop style, the classic style puts the "
             "taskbar on the left with a search box, makes the corners square and gives Start "
             "a list of apps with tiles."),
            ("Can I use another desktop than KDE Plasma?",
             "Setup lets you pick KDE Plasma (recommended) or Hyprland, a tiling desktop. "
             "Both get Rift's taskbar and Start menu. Hyprland is newer and less tested."),
            ("Can I help build Rift?",
             "Yes, the team is recruiting: developers, moderators, support helpers, testers, "
             "translators, designers and video creators. Join the Discord server and apply in "
             "the #join-the-team channel: a few questions, then the team replies to you."),
            ("What about 1.0?",
             "The 1.0 betas come out one after the other, and you always download the "
             "newest. Rift Update brings each new beta to Rift already installed. What's left "
             "before the final 1.0 is on the <a href=\"/en/roadmap/\">roadmap</a>. Leave your "
             "email if you want me to write you the day it's out."),
        ],
        "join_title": "What happens if you sign up",
        "join_steps": [
            "You get an email to confirm your address.",
            "When 1.0 comes out, you get a second email.",
            "That's it. Every email has a link to unsubscribe.",
        ],
        "shots_note": "Screenshots: test version of {date}, on a test PC.",
        "note_title": "A word",
        "note": [
            "I'm making Rift so that switching systems doesn't mean learning your "
            "computer all over again. The taskbar, Start and Settings should be where "
            "your hand already goes, and when they aren't, that's a bug.",
            "The public beta came out on November 14. It still has rough edges, and "
            "that's exactly why it exists. If something's off on your PC, say it on the "
            "Discord, I read everything.",
        ],
        "log_title": "Latest changes",
        "log_lede": "The versions we shipped, newest first.",
        "log_next": "What's next? See the roadmap",
    },
}

# The "latest changes" list on the home page: one line per published version,
# newest first; rewrite the old ones out rather than letting the list grow.
CHANGES = [
    ("2026-11-21", "1.0 Beta Sundog",
     {"fr": "Rift OS 1.0 Bêta Sundog : KDE Plasma ou Hyprland au choix, un style de bureau classique, vos "
            "fichiers de votre ancien système dans Paramètres, un mode jeu automatique, moins de mémoire et des mises à "
            "jour qui finissent toujours sur la dernière version. Nouveau téléchargement, et mise à jour par "
            "Rift Update.",
      "en": "Rift OS 1.0 Beta Sundog: pick KDE Plasma or Hyprland, a classic desktop style, your files "
            "from your old system in Settings, an automatic game mode, less memory, and updates that always end on the "
            "newest version. New download, and an update through Rift Update."}),
    ("2026-11-20", "Urgent fixes",
     {"fr": "Deux mises à jour urgentes : les jeux retrouvent leur pleine vitesse sur les cartes NVIDIA, et "
            "les mises à jour ne s'arrêtent plus à moitié (les PC bloqués se réparent seuls).",
      "en": "Two urgent updates: games run at full speed again on NVIDIA cards, and updates no longer stop "
            "halfway (stuck PCs repair themselves)."}),
    ("2026-11-19", "1.0 Beta",
     {"fr": "Rift OS 1.0 Bêta Brocken : les applis Horloge et Carte graphique, des avis dans le Rift Store, "
            "le mode Essayer Rift sans l'installer, et l'installation qui garde vos fichiers en remplaçant "
            "un autre système. Nouveau téléchargement, et mise à jour par Rift Update.",
      "en": "Rift OS 1.0 Beta Brocken: the Clock and Graphics Card apps, reviews in the Rift Store, "
            "Try Rift without installing, and Setup keeps your files when it replaces another system. "
            "New download, and an update through Rift Update."}),
    ("2026-11-18", "Graphics",
     {"fr": "Cartes graphiques plus anciennes : si le bureau ne s'affiche pas deux fois de suite, Rift passe "
            "tout seul à un mode d'affichage plus simple. Nouveau téléchargement disponible.",
      "en": "Older graphics cards: if the desktop fails to show twice in a row, Rift switches to a simpler "
            "display mode by itself. New download available."}),
    ("2026-11-16", "Rift Update",
     {"fr": "Mises à jour plus simples : plus d'étape « Install now », « Restart now » seulement à la toute fin, "
            "les applis Rift ouvertes se ferment et se rouvrent seules, et plus d'écran « 0 % » à la fin d'une installation.",
      "en": "Simpler updates: no more \"Install now\" step, \"Restart now\" only at the very end, open Rift apps "
            "close and reopen by themselves, and no more \"0%\" screen at the end of an install."}),
    ("2026-11-16", "Desktop",
     {"fr": "Les applis s'ouvrent à leur propre taille, la réduction s'anime vers la barre des tâches, les icônes "
            "glissées restent dans la barre, et brancher un 2e écran ne gèle plus le bureau.",
      "en": "Apps open at their own size, minimizing animates into the taskbar, dragged icons stay in the taskbar, "
            "and plugging in a second screen no longer freezes the desktop."}),
]


# hero: up to ~760 px wide on a large screen, the full width on a phone
HERO_SIZES = "(min-width: 64rem) 944px, 94vw"
SHOT_SIZES = "(min-width: 64rem) 68vw, 94vw"


def picture(name, lang, alt, sizes, eager=False, size=(1600, 900)):
    """A screenshot as WebP in two widths, with a JPEG for older browsers."""
    base = f"/assets/shots/{name}-{lang}"
    w, h = size
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<picture>\n<source type="image/webp" srcset="{base}-{w // 2}.webp {w // 2}w, '
            f'{base}-{w}.webp {w}w" sizes="{sizes}">\n'
            f'<img src="{base}-{w}.jpg" alt="{alt}" width="{w}" height="{h}" '
            f'{load} decoding="async">\n</picture>')


def home(lang):
    t, h = T[lang], HOME[lang]
    date = SHOT_DATE[lang]
    facts = "\n".join(f"<li>{x}</li>" for x in h["facts"])
    tabs = "\n".join(
        f'<li><a class="shot-tab" href="#shot-{key}" id="tab-{key}" data-tab>{title}</a></li>'
        for key, title, _, _ in h["shots"])
    panels = "\n".join(f"""<figure class="shot-panel" id="shot-{key}" data-panel>
<a class="shot-frame" href="/assets/shots/{key}-{lang}-1600.webp">
{picture(key, lang, alt, SHOT_SIZES)}
</a>
<figcaption>
<h3>{title}</h3>
<p>{text}</p>
</figcaption>
</figure>""" for key, title, text, alt in h["shots"])
    coming = "\n".join(f"""<li>
<h3>{title}</h3>
<p>{text}</p>
</li>""" for title, text in h["coming"])
    faq = "\n".join(f"""<details class="qa">
<summary>{q}</summary>
<p>{a.replace("{full_list}", h["full_list"][DOWNLOAD_LIVE])}</p>
</details>""" for q, a in h["faq"])
    steps = "\n".join(f"<li>{x}</li>" for x in h["join_steps"])
    note = "\n".join(f"<p>{x}</p>" for x in h["note"])
    log = "\n".join(f"""<li>
<time datetime="{day}">{date_text(lang, day)}</time>
<p>{text[lang]}</p>
</li>""" for day, _, text in CHANGES)
    return f"""{head(lang, 'home', h['title'], t['description'], structured_data(lang))}
<body class="home">
<a class="skip-link" href="#signup">{t['skip']}</a>
{topbar(lang, 'home')}
<main id="main">
<section class="hero wrap" aria-labelledby="title">
<div class="hero-text">
<h1 id="title">{h['h1']}</h1>
<p class="lede">{h['lede']}</p>
<div class="hero-actions">
<a class="btn btn-accent" href="{PATHS[lang]['download'] if DOWNLOAD_LIVE else '#signup'}">{h['cta']}</a>
<a class="more-link" href="#captures">{h['cta_more']}</a>
</div>
<p class="byline"><strong>{release_info()['title'].replace('Rift OS ', '')}</strong> · {h['byline'].format(date=date_text(lang, release_info()['date']))}</p>
{site_stats(lang)}
</div>
<figure class="hero-shot">
<div class="screen">
{picture('start', lang, h['hero_alt'], HERO_SIZES, eager=True, size=(944, 450))}
</div>
<figcaption>{h['hero_caption'].format(date=date)}</figcaption>
</figure>
</section>

<section id="captures" class="band shots-band" aria-labelledby="shots-title" tabindex="-1">
<div class="wrap">
<div class="band-head">
<h2 id="shots-title">{h['shots_title']}</h2>
<p>{h['shots_lede']}</p>
</div>
<div class="shots" data-tabs>
<ul class="shot-tabs" aria-label="{h['shots_label']}">
{tabs}
</ul>
{panels}
</div>
</div>
</section>

<section id="nouveautes" class="band wrap" aria-labelledby="coming-title" tabindex="-1">
<div class="band-head">
<h2 id="coming-title">{h['coming_title']}</h2>
<p>{h['coming_lede']}</p>
</div>
<ul class="coming">
{coming}
</ul>
</section>

<section id="journal" class="band wrap journal" aria-labelledby="note-title" tabindex="-1">
<div class="author-note">
<h2 id="note-title">{h['note_title']}</h2>
{note}
<p class="signature">riftos</p>
</div>
<div class="changes">
<h3 id="log-title">{h['log_title']}</h3>
<p class="changes-lede">{h['log_lede']}</p>
<ol class="changelog" aria-labelledby="log-title">
{log}
</ol>
<p class="changes-next"><a href="{PATHS[lang]['roadmap']}">{h['log_next']}</a></p>
</div>
</section>

<section id="questions" class="band wrap faq" aria-labelledby="faq-title" tabindex="-1">
<h2 id="faq-title">{h['faq_title']}</h2>
<div class="qa-list">
{faq}
</div>
</section>

<div class="band wrap join">
<section id="signup" class="signup card" aria-labelledby="signup-title" tabindex="-1">
<div class="signup-body">
<h2 id="signup-title">{t['signup_title']}</h2>
<p class="hint">{t['signup_hint']}</p>
<form id="signup-form" method="post" action="/api/subscribe" novalidate>
<input type="hidden" name="lang" value="{lang}">
<label class="field-label" for="email">{t['email_label']}</label>
<div class="row">
<input class="input" id="email" name="email" type="email" inputmode="email" autocomplete="email"
       required maxlength="254" spellcheck="false" autocapitalize="off"
       placeholder="{t['email_placeholder']}" aria-describedby="form-msg">
<button class="btn btn-accent" type="submit">{t['button']}</button>
</div>
<div class="checks">
<label class="check"><input type="checkbox" name="consent" value="on" required>
<span><span class="req">{t['consent']}</span> {t['required']}</span></label>
</div>
<div class="hp" aria-hidden="true"><label for="website">{t['hp']}</label>
<input id="website" name="website" type="text" tabindex="-1" autocomplete="off"></div>
<p id="form-msg" class="form-msg" role="status" aria-live="polite"></p>
<p class="small">{t['small']}</p>
</form>
</div>
</section>
<div class="join-next">
<h3>{h['join_title']}</h3>
<ol>
{steps}
</ol>
</div>
</div>
</main>
{footer(lang, h['shots_note'].format(date=date))}
</body>
</html>
"""


def privacy(lang):
    return legal(lang, "privacy")


LEGAL_DESCRIPTION = {
    "privacy": {"en": "How Rift OS and rift.example handle your personal information: "
                      "what is kept, why, for how long, and your rights.",
                "fr": "Comment Rift OS et rift.example traitent vos renseignements "
                      "personnels : ce qui est gardé, pourquoi, combien de temps, et vos droits."},
    "terms": {"en": "The terms of use of Rift OS and of the rift.example website, "
                    "including the public beta.",
              "fr": "Les conditions d'utilisation de Rift OS et du site rift.example, "
                    "y compris la bêta publique."},
    "notice": {"en": "Legal notice of rift.example: who publishes the Rift OS website "
                     "and how to reach us.",
               "fr": "Mentions légales de rift.example : qui publie le site de Rift OS "
                     "et comment nous joindre."},
    "licenses": {"en": "The free licenses of Rift OS and of the software it includes, "
                       "and the trademarks it names.",
                 "fr": "Les licences libres de Rift OS et des logiciels qu'il contient, "
                       "et les marques qu'il cite."},
}


def legal(lang, page):
    t = T[lang]
    title = legal_text.TITLES[page][lang]
    return f"""{head(lang, page, title + ' · Rift OS', LEGAL_DESCRIPTION[page][lang])}
<body>
<a class="skip-link" href="#main">{'Aller au contenu' if lang == 'fr' else 'Skip to content'}</a>
{topbar(lang, page)}
<main id="main">
<article class="prose card">
<h1>{title}</h1>
{legal_text.body(page, lang, PATHS[lang]).strip()}
</article>
</main>
{footer(lang)}
</body>
</html>
"""


# The source code page. Every repository is on GitHub and copied, commit for
# commit, to Codeberg, GitLab, a copy on Cloudflare (dl.rift.example/git) and our
# own Forgejo server (git.rift.example).
# GitLab reserves the names "files" and "update", so those two carry a prefix there.
REPOS = [
    ("iso", "The build of the installation image and the base packages.",
     "La fabrication de l'image d'installation et les paquets de base."),
    ("installer", "Everything from the USB stick to the first desktop.",
     "Tout ce qui se passe entre la clé USB et le premier bureau."),
    ("theme", "How Rift looks: colours, icons, taskbar, Start menu.",
     "L'apparence de Rift : couleurs, icônes, barre des tâches, menu Démarrer."),
    ("desktop", "Rift's builds of the desktop, with its patches.",
     "Les paquets du bureau, avec les correctifs de Rift."),
    ("files", "Rift Explorer, the file manager.", "L'Explorateur Rift, le gestionnaire de fichiers."),
    ("settings", "The Settings app.", "L'application Paramètres."),
    ("store", "Rift Store, for apps and games.", "Le Rift Store, pour les applis et les jeux."),
    ("update", "Rift Update, the system updates.", "Rift Update, les mises à jour du système."),
    ("apps", "Terminal, Notepad, Task Manager, Calculator and the other small apps.",
     "Terminal, Bloc-notes, Gestionnaire des tâches, Calculatrice et les autres petites applis."),
    ("archive", "Opening and extracting ZIP, 7z, RAR and other archives.",
     "L'ouverture et l'extraction des ZIP, 7z, RAR et autres archives."),
    # the Windows layer repo is left off this page until it is renamed (its
    # current name must not appear in what users read); it is public all the same
    ("account", "Rift accounts: the server and the client.", "Les comptes Rift : le serveur et le client."),
    ("kernel", "The Rift kernel: CachyOS x XanMod patches plus Rift's own patches and tuning, signed for Secure Boot.",
     "Le noyau Rift : les correctifs CachyOS x XanMod plus ceux et les réglages de Rift, signé pour le Secure Boot."),
    ("community", "Rift Community, Rift's own chat: the server and the app.",
     "Rift Community, le chat de Rift : le serveur et l'appli."),
    ("handbook", "The user guide.", "Le guide d'utilisation."),
    ("website", "This website.", "Ce site."),
    ("bot", "The Discord bot, and the tools that publish Rift's code and updates.",
     "Le bot Discord, et les outils qui publient le code et les mises à jour de Rift."),
]
GITLAB_NAME = {"files": "rift-files", "update": "rift-update"}
SOURCE = {
    "en": {"title": "Source code",
           "description": "All the source code of Rift OS, free software: every repository, "
                          "on GitHub, Codeberg, GitLab, Cloudflare and our own server.",
           "lead": "Rift OS is free software. All of its code is public, mostly under the GPL; "
                   "each repository says which licence applies. It lives on GitHub and is copied to "
                   "four other places, so it stays available if one of them goes down.",
           "clone": "To get a copy, clone from any of the five, for example from our own server:",
           "where": "Where to find it", "repo": "Repository", "ours": "Rift server",
           "help": "Found a bug or want to suggest something? Tell us on "
                   "<a href=\"{discord}\" rel=\"noopener\">Discord</a> or at "
                   "<a href=\"mailto:bonjour@rift.example\">bonjour@rift.example</a>. Want to contribute? Read the "
                   "<a href=\"https://github.com/RiftOs-linux/.github/blob/main/CONTRIBUTING.md\" rel=\"noopener\">contributor guide</a>."},
    "fr": {"title": "Code source",
           "description": "Tout le code source de Rift OS, un logiciel libre : chaque dépôt, "
                          "sur GitHub, Codeberg, GitLab, Cloudflare et notre propre serveur.",
           "lead": "Rift OS est un logiciel libre. Tout son code est public, surtout sous licence GPL ; "
                   "chaque dépôt indique la sienne. Il est sur GitHub et copié à quatre autres endroits, "
                   "pour rester disponible si l'un d'eux tombe.",
           "clone": "Pour en avoir une copie, clonez depuis n'importe lequel des cinq, par exemple depuis notre serveur :",
           "where": "Où le trouver", "repo": "Dépôt", "ours": "Serveur Rift",
           "help": "Un bogue, une idée ? Dites-le-nous sur "
                   "<a href=\"{discord}\" rel=\"noopener\">Discord</a> ou à "
                   "<a href=\"mailto:bonjour@rift.example\">bonjour@rift.example</a>. Envie de contribuer ? Lisez le "
                   "<a href=\"https://github.com/RiftOs-linux/.github/blob/main/CONTRIBUTING.md\" rel=\"noopener\">guide des contributeurs</a> (en anglais)."},
}


def source(lang):
    t, s = T[lang], SOURCE[lang]
    rows = []
    for name, en, fr in REPOS:
        links = [("GitHub", f"https://github.com/RiftOs-linux/rift-os/tree/main/{name}"),
                 ("Codeberg", f"https://codeberg.org/Rift-OS/{name}"),
                 ("GitLab", f"https://gitlab.com/rift-linux/{GITLAB_NAME.get(name, name)}"),
                 ("Cloudflare", f"https://dl.rift.example/git/{name}.git"),
                 (s["ours"], f"https://git.rift.example/Rift-OS/{name}")]
        buttons = " · ".join(f'<a href="{url}" rel="noopener">{label}</a>' for label, url in links)
        rows.append(f'<tr><th scope="row">{name}</th><td>{fr if lang == "fr" else en}</td>'
                    f'<td class="source-links">{buttons}</td></tr>')
    return f"""{head(lang, 'source', s['title'] + ' · Rift OS', s['description'])}
<body>
<a class="skip-link" href="#main">{'Aller au contenu' if lang == 'fr' else 'Skip to content'}</a>
{topbar(lang, 'source')}
<main id="main">
<article class="prose card">
<h1>{s['title']}</h1>
<p>{s['lead']}</p>
<p>{s['clone']}</p>
{pre("git clone https://git.rift.example/Rift-OS/iso.git")}
<h2>{s['where']}</h2>
<div class="table-wrap"><table class="source-table">
<thead><tr><th scope="col">{s['repo']}</th><th scope="col"></th><th scope="col"></th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table></div>
<p>{s['help'].format(discord=DISCORD)}</p>
</article>
</main>
{footer(lang)}
</body>
</html>
"""


# The roadmap page. Its list is tools/roadmap.json, the one #roadmap shows
# on the Discord; the French comes from tools/roadmap_text.py.
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")
ROADMAP_STATES = ("done", "doing", "planned")
# the Discord colour of a section, as one of the page's tones
ROADMAP_TONES = {"3ddc97": "done", "9b6bff": "doing", "f5b942": "next", "8a8f98": "later"}
def roadmap_clean(text):
    """The Discord text without its emoji: the key of the French table."""
    return re.sub(r"\s+", " ", EMOJI.sub("", text)).strip()


def roadmap_load():
    with open(ROADMAP, encoding="utf-8") as f:
        return json.load(f)


def roadmap_word(text, lang):
    if text in roadmap_text.RENAMED:
        return roadmap_text.RENAMED[text][0 if lang == "en" else 1]
    return text if lang == "en" else roadmap_text.FR[text]


def roadmap_sections(data, lang):
    """[(title, tone, state, [(state, text)])] in the order of the JSON.

    Stops the build, naming every line, if one has no French or an unknown
    state: the French page must never fall back to English."""
    missing, bad = [], []
    for section in data["sections"]:
        lines = [roadmap_clean(section["title"])] + [roadmap_clean(t) for _, t in section["items"]]
        missing += [t for t in lines if t not in roadmap_text.FR and t not in roadmap_text.RENAMED]
        bad += [k for k, _ in section["items"] if k not in ROADMAP_STATES]
    if missing:
        sys.exit("tools/roadmap_text.py has no French for:\n  " + "\n  ".join(missing))
    if bad:
        sys.exit("tools/roadmap.json: unknown state %s (want done, doing or planned)"
                 % ", ".join(sorted(set(bad))))
    out = []
    for section in data["sections"]:
        items = [(k, roadmap_word(roadmap_clean(t), lang)) for k, t in section["items"]]
        states = {k for k, _ in items}
        state = ("done" if states == {"done"} else "doing" if "doing" in states
                 else "planned")
        tone = ROADMAP_TONES.get(section.get("color", "").lower(), state)
        out.append((roadmap_word(roadmap_clean(section["title"]), lang), tone, state, items))
    return out


def roadmap_heading(title):
    """("V1 Beta 1", "out November 19") from "V1 Beta 1 · out November 19";
    the same for a note in brackets. The heading stays short, the note goes
    on the status line under it."""
    if " · " in title:
        name, note = title.split(" · ", 1)
        return name.strip(), note.strip()
    m = re.fullmatch(r"(.+?)\s*\((.+)\)", title)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return title.strip(), ""


def roadmap_status(title, state, labels):
    """The line under a version heading: its state, then its note. A heading
    that already says its state ("Recently done") gets only its note."""
    name, note = roadmap_heading(title)
    parts = [] if labels[state].casefold() in name.casefold() else [labels[state]]
    return name, " · ".join(parts + ([note] if note else []))


# small flat status icons, in the place of the Discord emoji (the site
# shows no emoji); the words are read out instead of the icon
ROADMAP_ICONS = {
    "done": '<path d="M7.6 12.4l3 3 5.8-6.2" fill="none" stroke-width="2.2" '
            'stroke-linecap="round" stroke-linejoin="round"/>',
    "doing": '<path d="M12 4a8 8 0 0 1 0 16z" stroke="none"/>',
    "planned": '<path d="M12 7.6V12l2.9 1.9" fill="none" stroke-width="2" '
               'stroke-linecap="round" stroke-linejoin="round"/>',
}


def roadmap_icon(state):
    ring = ('<circle cx="12" cy="12" r="9.2" fill="none" stroke-width="1.9"/>'
            if state != "done" else '<circle cx="12" cy="12" r="10" stroke="none"/>')
    return (f'<svg class="rm-icon rm-icon-{state}" viewBox="0 0 24 24" fill="currentColor" '
            f'stroke="currentColor" aria-hidden="true" focusable="false">{ring}'
            f'{ROADMAP_ICONS[state]}</svg>')


def roadmap(lang):
    import html as _html
    r, labels = roadmap_text.PAGE[lang], roadmap_text.STATES[lang]
    esc = lambda x: _html.escape(x, quote=False)
    colon = " :" if lang == "fr" else ":"
    legend = "\n".join(f'<li>{roadmap_icon(k)}<span>{labels[k]}</span></li>'
                       for k in ROADMAP_STATES)
    blocks = []
    for n, (title, tone, state, items) in enumerate(roadmap_sections(roadmap_load(), lang), 1):
        name, status = roadmap_status(title, state, labels)
        done = sum(1 for k, _ in items if k == "done")
        count = r["count"].format(done=done, total=len(items))
        rows = "\n".join(
            f'<li class="rm-item rm-{k}">{roadmap_icon(k)}'
            f'<span class="visually-hidden">{labels[k]}{colon} </span>'
            f'<span>{esc(text)}</span></li>' for k, text in items)
        status = f'\n<p class="rm-status rm-status-{state}">{esc(status)}</p>' if status else ""
        blocks.append(f"""<section class="rm-section rm-tone-{tone}" aria-labelledby="rm-{n}">
<div class="rm-section-head">
<h2 id="rm-{n}">{esc(name)}</h2>{status}
</div>
<div class="rm-progress-row">
<progress class="rm-progress" value="{done}" max="{len(items)}" aria-labelledby="rm-{n}-count"></progress>
<span class="rm-count" id="rm-{n}-count">{count}</span>
</div>
<ul class="rm-items">
{rows}
</ul>
</section>""")
    blocks = "\n".join(blocks)
    return f"""{head(lang, 'roadmap', r['title'] + ' · Rift OS', r['description'])}
<body>
<a class="skip-link" href="#main">{'Aller au contenu' if lang == 'fr' else 'Skip to content'}</a>
{topbar(lang, 'roadmap')}
<main id="main" class="roadmap wrap">
<header class="rm-head">
<h1>{r['title']}</h1>
<p class="lede">{r['lede'].format(discord=DISCORD)}</p>
<p class="rm-same">{r['same']}</p>
<ul class="rm-legend" aria-label="{r['legend']}">
{legend}
</ul>
</header>
<div class="rm-list">
{blocks}
</div>
</main>
{footer(lang)}
</body>
</html>
"""


def not_found():
    """One page for both languages: nginx cannot know which one was meant."""
    return f"""{head('fr', 'home', 'Page introuvable · Page not found', T['fr']['description'])}
<body class="page-result">
<header class="topbar"><a class="brand" href="/" aria-label="Rift OS">
<img src="/assets/rift-mark.svg" alt="" width="28" height="28"><span>Rift OS</span></a></header>
<main id="main" class="result card">
<section class="result-block" lang="fr"><h1>Page introuvable</h1>
<p>Cette adresse n'existe pas sur le site.</p>
<p class="result-home"><a href="/fr/">Retour à l'accueil</a></p></section>
<section class="result-block" lang="en"><h1>Page not found</h1>
<p>This address does not exist on the site.</p>
<p class="result-home"><a href="/en/">Back to the home page</a></p></section>
</main>
</body>
</html>
""".replace(
        '<meta name="viewport"', '<meta name="robots" content="noindex">\n<meta name="viewport"')


def chooser():
    """The bare rift.example: no language of its own. lang.js sends the
    visitor on to /fr/ or /en/ before the page draws; without scripts, the
    two links are all there is."""
    links = "\n".join(
        f'<li><a href="{PATHS[lang]["home"]}" hreflang="{lang}" lang="{lang}">{label}</a></li>'
        for lang, label in (("fr", "Français"), ("en", "English")))
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rift OS</title>
<meta name="description" content="{T['en']['description']}">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#141318">
<link rel="canonical" href="{URL}/">
<link rel="alternate" hreflang="fr" href="{URL}{PATHS['fr']['home']}">
<link rel="alternate" hreflang="en" href="{URL}{PATHS['en']['home']}">
<link rel="alternate" hreflang="x-default" href="{URL}/">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css">
<script src="/assets/lang.js"></script>
</head>
<body class="page-result">
<header class="topbar"><a class="brand" href="/" aria-label="Rift OS">
<img src="/assets/rift-mark.svg" alt="" width="28" height="28"><span>Rift OS</span></a></header>
<main id="main" class="result card">
<noscript>
<section class="result-block"><h1>Rift OS</h1>
<ul class="lang-choice">
{links}
</ul></section>
</noscript>
</main>
</body>
</html>
"""


def strip_links(text):
    keep = ('rel="canonical"', 'rel="alternate"', 'property="og:')
    return "\n".join(l for l in text.split("\n") if not any(k in l for k in keep))


def versioned(text):
    """Give every /assets/ file a ?v=<content hash> address.

    A changed script then has a new URL, so no browser or Cloudflare cache can
    serve an old script with a new page (that once broke the signup button).
    """
    import hashlib, re as _re
    def tag(m):
        name = m.group(1)
        with open(os.path.join(ROOT, "assets", name), "rb") as f:
            return "/assets/%s?v=%s" % (name, hashlib.sha256(f.read()).hexdigest()[:10])
    return _re.sub(r'/assets/([A-Za-z0-9._/-]+)(?:\?v=[0-9a-f]+)?(?=[" ])', tag, text)


def write(rel, text):
    text = versioned(text)
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def french(text):
    # French typography: no line break before a colon
    return text.replace(" :", "\u00a0:")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--release":
        take_release(sys.argv[2])
    elif len(sys.argv) > 1:
        sys.exit("usage: build_pages.py [--release release.json]")
    if not V1_LIVE:
        # the coming-soon site, which is what site/ holds until the launch
        write("index.html", chooser())
        write("fr/index.html", french(home("fr")))
        write("en/index.html", home("en"))
        write("fr/confidentialite/index.html", french(privacy("fr")))
        write("en/privacy/index.html", privacy("en"))
        for page in ("terms", "notice", "licenses"):
            for lang in ("fr", "en"):
                text = legal(lang, page)
                write(PATHS[lang][page].lstrip("/") + "index.html",
                      french(text) if lang == "fr" else text)
        write("fr/code-source/index.html", french(source("fr")))
        write("en/source/index.html", source("en"))
        write("fr/feuille-de-route/index.html", french(roadmap("fr")))
        write("en/roadmap/index.html", roadmap("en"))
        write("fr/telecharger/index.html", french(download("fr")))
        write("en/download/index.html", download("en"))
        write("404.html", french(strip_links(not_found())))
        write("sitemap.xml", sitemap())
        write("robots.txt", robots())
        write(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY + "\n")
    stats = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats.json")
    if os.path.exists(stats):
        with open(stats) as f:
            write("stats.json", f.read())
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import site_v1
    site_v1.build(sys.modules[__name__])
    if V1_LIVE:
        # The coming-soon French pages lived under /fr/. The V1 site puts
        # French at the root, and nginx sends every old /fr/ address there
        # (deploy/nginx/rift-site.conf). The old files must not stay in
        # site/: deploy copies site/ as it is, and they would be served to
        # anyone who reached them some other way.
        import shutil
        shutil.rmtree(os.path.join(ROOT, "fr"), ignore_errors=True)


if __name__ == "__main__":
    main()
