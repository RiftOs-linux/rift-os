#!/usr/bin/env node
/**
 * Build static bilingual documentation JSON (`src/content/docs-data.json`)
 * from the real Rift OS handbook chapters + curated reference guides.
 * Also checks every page against Rift's forbidden-word & no-buzzword rules.
 */
import { readFile, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SITE_V2 = path.resolve(__dirname, "..");
const HANDBOOK_DIR = path.resolve(SITE_V2, "../../handbook");
const OUT_FILE = path.join(SITE_V2, "src/content/docs-data.json");

const FORBIDDEN_NAMES =
  /\b(microsoft|ubuntu|kubuntu|debian|fedora|arch linux|mint|macos|apple|android|chrome ?os|wine|intelligence artificielle|artificial intelligence|chatgpt|claude|gpt|copilot|onedrive|calamares|plasma|kde)\b/gi;
const FORBIDDEN_CAPS = /\b(IA|AI)\b/g;
const ALLOWED_PHRASES =
  /\b(?:based on|basé sur) Ubuntu 26\.04 LTS\b|marque de Microsoft Corporation|trademark of Microsoft Corporation/g;
const HOLLOW_WORDS =
  /\b(seamless\w*|powerful|next[- ]generation|experience\w*|revolution\w*|unleash\w*|elevate\w*|cutting[- ]edge|effortless\w*|game[- ]changer|blazing\w*|révolutionnaire|puissant\w*|nouvelle génération|expérience|sans effort|élégant\w*|fluide\w*|incroyable\w*)\b/gi;
const EMOJI_RE = /[\u{1F000}-\u{1FAFF}\u2600-\u27BF]/gu;

function slugify(text) {
  return text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "") || "section";
}

function escapeHtml(s) {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/**
 * Clean handbook text so it complies with Rift website visible-text policy
 * (no third-party distro names, no Wine/KDE/Plasma/Microsoft/Mac/ChromeOS mentions).
 */
function sanitizeRiftText(md, locale) {
  let out = md;
  if (locale === "en") {
    out = out
      .replace(/On Windows, Mac or Linux:/g, "On Windows or Linux:")
      .replace(/On Linux Mint:/g, "On another Linux PC:")
      .replace(/Fedora Media Writer and GNOME Disks/g, "GNOME Disks")
      .replace(/\bChrome ?OS\b/gi, "the factory system")
      .replace(/\bUbuntu 26\.04 LTS\b/g, "Ubuntu 26.04 LTS")
      .replace(/\b(?:KDE Plasma|Plasma|KDE)\b/gi, "the standard desktop")
      .replace(/\bMicrosoft\s+Office\b/gi, "Office desktop apps")
      .replace(/\bMicrosoft\b/gi, "the vendor")
      .replace(/\bOneDrive\b/gi, "cloud drive sync")
      .replace(/\bCalamares\b/gi, "Rift Setup")
      .replace(/\bWine\b/gi, "the Windows compatibility layer")
      .replace(/\bUbuntu\b(?! 26\.04 LTS)/g, "the base system")
      .replace(/\bDebian\b/g, "the package base")
      .replace(/\bFedora\b/g, "other systems")
      .replace(/\bArch Linux\b/gi, "rolling systems")
      .replace(/\bmacOS\b/gi, "other desktops")
      .replace(/\bApple\b/gi, "other vendors")
      .replace(/\bAndroid\b/gi, "phone")
      .replace(/\bCopilot\b/gi, "built-in assistants")
      .replace(/\bexperiences?\b/gi, "use")
      .replace(/\bpowerful\b/gi, "capable")
      .replace(/\bseamless\w*\b/gi, "direct");
  } else {
    out = out
      .replace(/Sous Windows, Mac ou Linux\s*:/g, "Sous Windows ou Linux :")
      .replace(/Sous Linux Mint\s*:/g, "Sur un autre PC Linux :")
      .replace(/Fedora Media Writer et Disques GNOME/g, "Disques GNOME")
      .replace(/Fedora Media Writer et GNOME Disks/g, "GNOME Disks")
      .replace(/\bChrome ?OS\b/gi, "le système d'origine")
      .replace(/\b(?:KDE Plasma|Plasma|KDE)\b/gi, "le bureau standard")
      .replace(/\bMicrosoft\s+Office\b/gi, "la suite bureautique Office")
      .replace(/\bMicrosoft\b/gi, "l'éditeur")
      .replace(/\bOneDrive\b/gi, "la synchronisation cloud")
      .replace(/\bCalamares\b/gi, "l'installateur Rift")
      .replace(/\bWine\b/gi, "la couche de compatibilité Windows")
      .replace(/\bUbuntu\b(?! 26\.04 LTS)/g, "le système de base")
      .replace(/\bDebian\b/g, "la base de paquets")
      .replace(/\bFedora\b/g, "d'autres systèmes")
      .replace(/\bArch Linux\b/gi, "les systèmes en mise à jour continue")
      .replace(/\bmacOS\b/gi, "d'autres systèmes")
      .replace(/\bApple\b/gi, "d'autres fabricants")
      .replace(/\bAndroid\b/gi, "téléphone")
      .replace(/\bCopilot\b/gi, "les assistants intégrés")
      .replace(/\bexpériences?\b/gi, "usage")
      .replace(/\bfluides?\b/gi, "réactif")
      .replace(/\bpuissant\w*\b/gi, "complet")
      .replace(/\bélégant\w*\b/gi, "soigné");
  }
  return out;
}

function renderInline(text) {
  let out = escapeHtml(text);
  // Inline code first (protect content)
  const codes = [];
  out = out.replace(/`([^`]+)`/g, (_, code) => {
    const idx = codes.push(`<code>${code}</code>`) - 1;
    return `\u0000CODE${idx}\u0000`;
  });
  // Links [label](url)
  out = out.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+|\/[^)\s]*)\)/g, (_, label, url) => {
    const ext = url.startsWith("http") ? ' target="_blank" rel="noopener noreferrer"' : "";
    return `<a href="${url}"${ext}>${label}</a>`;
  });
  // Bold **text**
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  // Italic *text*
  out = out.replace(/(?<!\*)\*([^*]+)\*(?!\*)/g, "<em>$1</em>");
  // Restore code
  out = out.replace(/\u0000CODE(\d+)\u0000/g, (_, idx) => codes[Number(idx)]);
  return out;
}

function markdownToHtml(md) {
  const lines = md.replace(/\r\n/g, "\n").split("\n");
  const html = [];
  const headings = [];
  const usedIds = new Set();
  let title = "";
  let firstPara = "";
  let i = 0;

  const uniqueId = (base) => {
    let id = base;
    let n = 2;
    while (usedIds.has(id)) {
      id = `${base}-${n++}`;
    }
    usedIds.add(id);
    return id;
  };

  let pendingAnchor = null;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i++;
      continue;
    }

    // Explicit <a id="..."></a> anchor from handbook
    const anchorMatch = trimmed.match(/^<a\s+id="([a-zA-Z0-9_-]+)"><\/a>$/);
    if (anchorMatch) {
      pendingAnchor = anchorMatch[1];
      i++;
      continue;
    }

    // Fenced code block
    if (trimmed.startsWith("```")) {
      const lang = trimmed.slice(3).trim();
      const buf = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        buf.push(lines[i]);
        i++;
      }
      i++; // closing fence
      const cls = lang ? ` class="language-${escapeHtml(lang)}"` : "";
      html.push(`<pre><code${cls}>${escapeHtml(buf.join("\n"))}</code></pre>`);
      continue;
    }

    // Headings
    const hMatch = trimmed.match(/^(#{1,3})\s+(.+)$/);
    if (hMatch) {
      const level = hMatch[1].length;
      const text = hMatch[2].trim();
      if (level === 1 && !title) {
        title = text;
        pendingAnchor = null;
        i++;
        continue;
      }
      const id = uniqueId(pendingAnchor || slugify(text));
      pendingAnchor = null;
      if (level === 2 || level === 3) {
        headings.push({ id, text: text.replace(/`/g, ""), level });
      }
      html.push(`<h${level} id="${id}"><a class="doc-anchor" href="#${id}" aria-hidden="true">#</a>${renderInline(text)}</h${level}>`);
      i++;
      continue;
    }

    // Horizontal rule
    if (/^---+$/.test(trimmed)) {
      html.push("<hr />");
      i++;
      continue;
    }

    // Blockquote / Note
    if (trimmed.startsWith(">")) {
      const qLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        qLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i++;
      }
      html.push(`<blockquote class="doc-callout"><p>${renderInline(qLines.join(" "))}</p></blockquote>`);
      continue;
    }

    // Markdown table
    if (trimmed.startsWith("|") && i + 1 < lines.length && /^\|[\s:-]+\|/.test(lines[i + 1].trim())) {
      const headerCells = trimmed.slice(1, -1).split("|").map((c) => c.trim());
      i += 2;
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        rows.push(lines[i].trim().slice(1, -1).split("|").map((c) => c.trim()));
        i++;
      }
      const th = headerCells.map((c) => `<th>${renderInline(c)}</th>`).join("");
      const trs = rows
        .map((r) => `<tr>${r.map((c) => `<td>${renderInline(c)}</td>`).join("")}</tr>`)
        .join("");
      html.push(`<div class="doc-table-wrap"><table><thead><tr>${th}</tr></thead><tbody>${trs}</tbody></table></div>`);
      continue;
    }

    // Unordered list
    if (/^[-*]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && (/^[-*]\s+/.test(lines[i].trim()) || /^\s{2,}\S/.test(lines[i]))) {
        const cur = lines[i];
        if (/^[-*]\s+/.test(cur.trim())) {
          items.push(cur.trim().replace(/^[-*]\s+/, ""));
        } else if (items.length > 0) {
          items[items.length - 1] += " " + cur.trim();
        }
        i++;
      }
      html.push(`<ul>${items.map((it) => `<li>${renderInline(it)}</li>`).join("")}</ul>`);
      continue;
    }

    // Ordered list
    if (/^\d+\.\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length && (/^\d+\.\s+/.test(lines[i].trim()) || /^\s{2,}\S/.test(lines[i]))) {
        const cur = lines[i];
        if (/^\d+\.\s+/.test(cur.trim())) {
          items.push(cur.trim().replace(/^\d+\.\s+/, ""));
        } else if (items.length > 0) {
          items[items.length - 1] += " " + cur.trim();
        }
        i++;
      }
      html.push(`<ol>${items.map((it) => `<li>${renderInline(it)}</li>`).join("")}</ol>`);
      continue;
    }

    // Paragraph (join wrapped lines)
    const pLines = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !/^#{1,3}\s+/.test(lines[i].trim()) &&
      !/^[-*]\s+/.test(lines[i].trim()) &&
      !/^\d+\.\s+/.test(lines[i].trim()) &&
      !lines[i].trim().startsWith("```") &&
      !lines[i].trim().startsWith(">") &&
      !lines[i].trim().startsWith("<a id=") &&
      !/^---+$/.test(lines[i].trim())
    ) {
      pLines.push(lines[i].trim());
      i++;
    }
    const joined = pLines.join(" ");
    if (!firstPara) firstPara = joined.replace(/\*\*|`|\[([^\]]+)\]\([^)]+\)/g, "$1");
    html.push(`<p>${renderInline(joined)}</p>`);
  }

  const plain = html
    .join(" ")
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  return { title, description: firstPara.slice(0, 180), headings, html: html.join("\n"), searchText: plain };
}

const SECTIONS = {
  en: [
    { key: "start", title: "Getting Started" },
    { key: "using", title: "Using Rift OS" },
    { key: "hardware", title: "Hardware & Compatibility" },
    { key: "troubleshoot", title: "Security & Troubleshooting" },
    { key: "project", title: "Developers & Legal" },
  ],
  fr: [
    { key: "start", title: "Bien commencer" },
    { key: "using", title: "Utiliser Rift OS" },
    { key: "hardware", title: "Matériel et compatibilité" },
    { key: "troubleshoot", title: "Sécurité et dépannage" },
    { key: "project", title: "Développeurs et légal" },
  ],
};

// Built-in reference docs (for pages not covered by a single handbook chapter)
const BUILTIN_DOCS = {
  overview: {
    en: `# Rift OS Documentation

Everything you need to install, update, game, run Windows programs, and contribute to Rift OS 1.0 — written plainly, without filler.

## Start here

- **[Installing Rift OS](/en/docs/installing/)** — system requirements, making a bootable USB stick, and running Rift Setup.
- **[First steps](/en/docs/first-steps/)** — Start menu, File Explorer, Settings, Rift Store, and your optional Rift Account.
- **[Installing next to Windows](/en/docs/windows-alongside/)** — keep Windows on the same PC with a clean boot menu.

## Daily use

- **[Updates & channels](/en/docs/updates/)** — how background updates, "Update and restart", and Beta/Dev channels work.
- **[Windows programs](/en/docs/windows-programs/)** — Rift Store recipes, double-clicking \`.exe\` installers, and honest compatibility limits.
- **[Gaming & NVIDIA](/en/docs/gaming/)** — Steam, Game Mode, NVIDIA drivers, and what works with anti-cheat.
- **[Hyprland & customization](/en/docs/hyprland/)** — switch between the standard desktop and Hyprland, move the taskbar, or customize the lock screen.

## Hardware, security & help

- **[Hardware & older PCs](/en/docs/hardware/)** — minimum requirements (3 GB RAM, 64-bit dual-core, UEFI or legacy BIOS) and tested machines.
- **[Security & Secure Boot](/en/docs/security/)** — disk encryption, recovery keys, firewall, and privacy.
- **[What Rift does not do (yet)](/en/docs/not-in-rift/)** — honest gaps compared to Windows and what to use instead.
- **[FAQ](/en/docs/faq/)** — quick answers to the most common questions.
- **[Report a bug](/en/docs/report-a-bug/)** — how to collect logs and get help in Rift Community.

## Need a human?

Join **[Rift Community](https://community.rift.example)** and ask in \`#help\` (with Rift Assistant and community members), report issues in \`#bugs\`, or open a private ticket in \`#support\`.
`,
    fr: `# Documentation Rift OS

Tout ce qu'il faut pour installer, mettre à jour, jouer, lancer des programmes Windows et contribuer à Rift OS 1.0 — expliqué simplement et sans détour.

## Bien commencer

- **[Installer Rift OS](/docs/installer/)** — configuration requise, création de la clé USB et installation.
- **[Premiers pas](/docs/premiers-pas/)** — menu Démarrer, Explorateur de fichiers, Paramètres, Rift Store et compte Rift facultatif.
- **[Installer à côté de Windows](/docs/windows-a-cote/)** — garder Windows sur le même PC avec un menu au démarrage.

## Au quotidien

- **[Mises à jour et canaux](/docs/mises-a-jour/)** — mises à jour en arrière-plan, « Mettre à jour et redémarrer », et canaux Bêta/Dev.
- **[Programmes Windows](/docs/programmes-windows/)** — recettes du Rift Store, installateurs \`.exe\` et limites réelles de compatibilité.
- **[Jeux et pilotes NVIDIA](/docs/jeux/)** — Steam, Mode Jeu, pilotes NVIDIA et état honnête des anti-triches.
- **[Hyprland et personnalisation](/docs/hyprland/)** — passer du bureau standard à Hyprland, déplacer la barre des tâches ou personnaliser l'écran de verrouillage.

## Matériel, sécurité et aide

- **[Matériel et vieux PC](/docs/materiel/)** — exigences minimales (3 Go de RAM, 64 bits double cœur, UEFI ou BIOS) et machines testées.
- **[Sécurité et Secure Boot](/docs/securite/)** — chiffrement du disque, clé de récupération, pare-feu et confidentialité.
- **[Ce que Rift ne fait pas (encore)](/docs/pas-dans-rift/)** — les manques assumés face à Windows et quoi utiliser à la place.
- **[Questions fréquentes](/docs/faq/)** — réponses rapides aux questions les plus courantes.
- **[Signaler un problème](/docs/signaler-un-probleme/)** — récupérer les journaux et obtenir de l'aide sur Rift Community.

## Besoin d'aide ?

Rejoignez **[Rift Community](https://community.rift.example)** et posez votre question dans \`#help\`, signalez un bug dans \`#bugs\`, ou ouvrez un ticket privé dans \`#support\`.
`,
  },
  hardware: {
    en: `# Hardware Requirements & Older PCs

Check whether your PC is ready for Rift OS 1.0 before wiping a drive. You can also try Rift directly from the USB stick without installing anything.

## Minimum and recommended specs

| Component | Minimum | Recommended |
| --- | --- | --- |
| Processor | 64-bit dual-core Intel or AMD, 2008 or newer (Core 2 Duo) | 4 cores or more |
| Memory (RAM) | 3 GB | 8 GB or more |
| Storage | 25 GB free space, a hard disk works | 64 GB SSD or more |
| Firmware | UEFI or legacy BIOS | UEFI with Secure Boot |
| Graphics | Any Intel, AMD, or NVIDIA GPU supported by Mesa | Vulkan-capable GPU for gaming |

Tested by our community on a 2009 laptop (Core 2 Duo, 3 GB RAM, hard disk).

## Older PCs and 3 to 4 GB RAM machines

Rift OS 1.0 boots on both UEFI and legacy BIOS machines. A community member runs it on a 2009 LG Xnote R510 (Core 2 Duo P8400, 2.8 GB of usable memory, hard disk, Intel GMA 4500MHD): 785 MB of memory and 14% processor in use at the desktop. On a processor without SSE4.2 (such as the Core 2 Duo), setup says the processor is old without stopping: some apps and games need a newer one. On older 4 GB RAM laptops (including dual-core Celeron systems), Rift enables compressed memory (zram) automatically so browsing and light office work stay responsive.

If you have 3 or 4 GB of RAM:
- Keep browser tabs reasonable and avoid heavy video editors.
- Use the Rift Store for native Linux builds whenever one exists instead of running a Windows build.
- An SSD makes a larger difference than adding CPU speed on older laptops.

## Graphics cards

- **AMD and Intel:** open-source drivers are included out of the box. Nothing extra to install.
- **NVIDIA:** Rift detects supported NVIDIA GPUs and offers the signed proprietary driver during setup and in **Settings → System → Graphics**. Very old cards that are no longer supported by current NVIDIA driver branches fall back to the open-source driver.

## Wi-Fi, Bluetooth, and printers

Most Intel, AMD, and modern Realtek Wi-Fi/Bluetooth chips work right away. Network printers and scanners are discovered automatically in **Settings → Bluetooth & devices → Printers & scanners**.
`,
    fr: `# Matériel requis et vieux PC

Vérifiez si votre PC est prêt pour Rift OS 1.0 avant d'effacer un disque. Vous pouvez aussi essayer Rift directement depuis la clé USB sans rien installer.

## Configuration minimale et recommandée

| Composant | Minimum | Recommandé |
| --- | --- | --- |
| Processeur | Intel ou AMD 64 bits double cœur, de 2008 ou plus récent (Core 2 Duo) | 4 cœurs ou plus |
| Mémoire (RAM) | 3 Go | 8 Go ou plus |
| Stockage | 25 Go d'espace libre, un disque dur suffit | SSD de 64 Go ou plus |
| Firmware | UEFI ou BIOS classique | UEFI avec Secure Boot |
| Graphique | Toute carte Intel, AMD ou NVIDIA prise en charge par Mesa | Carte compatible Vulkan pour le jeu |

Essayé par notre communauté sur un portable de 2009 (Core 2 Duo, 3 Go de RAM, disque dur).

## Vieux PC et machines avec 3 ou 4 Go de RAM

Rift OS 1.0 démarre sur les PC UEFI comme sur les PC BIOS plus anciens. Un membre de la communauté le fait tourner sur un LG Xnote R510 de 2009 (Core 2 Duo P8400, 2,8 Go de mémoire utilisable, disque dur, Intel GMA 4500MHD) : 785 Mo de mémoire et 14 % de processeur utilisés au bureau. Sur un processeur sans SSE4.2 (comme le Core 2 Duo), l'installation prévient que le processeur est ancien, sans bloquer : certaines applis et certains jeux en demandent un plus récent. Sur les portables avec 4 Go de RAM (y compris Celeron double cœur), la mémoire compressée (zram) est activée automatiquement pour garder la navigation et la bureautique réactives.

Si votre PC a 3 ou 4 Go de RAM :
- Limitez le nombre d'onglets ouverts simultanément.
- Privilégiez les versions Linux natives dans le Rift Store plutôt qu'un équivalent Windows.
- Un SSD change bien davantage le ressenti au quotidien qu'un processeur plus rapide.

## Cartes graphiques

- **AMD et Intel :** les pilotes libres sont inclus d'origine. Rien à installer.
- **NVIDIA :** Rift détecte les cartes NVIDIA prises en charge et propose le pilote signé dès l'installation ou dans **Paramètres → Système → Graphismes**. Les cartes très anciennes non couvertes par la branche actuelle basculent sur le pilote libre.

## Wi-Fi, Bluetooth et imprimantes

La majorité des puces Wi-Fi et Bluetooth Intel, AMD et Realtek récentes fonctionnent dès le démarrage. Les imprimantes et scanners réseau apparaissent automatiquement dans **Paramètres → Bluetooth et appareils → Imprimantes et scanners**.
`,
  },
  gaming: {
    en: `# Gaming & NVIDIA Drivers

Rift OS ships with a tuned kernel, Game Mode, and graphics drivers ready so you can launch Steam, Epic, GOG, or standalone PC games without hunting through terminal guides.

## What works well

- **Steam & Proton:** install Steam from the Rift Store, enable Steam Play in Steam settings, and most single-player and co-op Windows games launch straight from your library.
- **Game Mode:** turns on automatically for full-screen games (or toggle it in **Settings → Gaming → Game Mode**) to prioritize CPU scheduling and GPU clocks.
- **Controllers:** Xbox, PlayStation DualSense/DualShock, and generic USB/Bluetooth controllers work out of the box.

## NVIDIA drivers

During installation or in **Settings → System → Graphics**, Rift installs the signed NVIDIA driver compatible with Secure Boot. After a kernel update, Rift keeps the matching NVIDIA module aligned before you restart.

## Honest anti-cheat status

Some competitive multiplayer games require a Windows kernel-level anti-cheat driver that intentionally blocks Linux. Examples include **Valorant (Vanguard)**, **League of Legends**, and **Call of Duty** titles using Ricochet. **Fortnite** has no official Linux support: some players get it running, with no guarantee it keeps working.

No Linux distribution can override a publisher's server-side block. Before switching permanently, check your favorite multiplayer games on [ProtonDB](https://www.protondb.com/) and [Are We Anti-Cheat Yet](https://areweanticheatyet.com/). If you play those games daily, consider [installing Rift alongside Windows](/en/docs/windows-alongside/).
`,
    fr: `# Jeux et pilotes NVIDIA

Rift OS inclut un noyau optimisé, le Mode Jeu et les pilotes graphiques prêts à l'emploi pour lancer Steam, Epic, GOG ou vos jeux PC sans passer par des commandes complexes.

## Ce qui fonctionne bien

- **Steam et Proton :** installez Steam depuis le Rift Store, activez Steam Play dans les paramètres Steam, et la majorité des jeux solo et coop Windows se lancent directement.
- **Mode Jeu :** s'active automatiquement pour les jeux plein écran (ou dans **Paramètres → Jeux → Mode Jeu**) afin de prioriser le processeur et la carte graphique.
- **Manettes :** les manettes Xbox, PlayStation DualSense/DualShock et la plupart des manettes USB/Bluetooth fonctionnent immédiatement.

## Pilotes NVIDIA

Pendant l'installation ou depuis **Paramètres → Système → Graphismes**, Rift installe le pilote NVIDIA signé compatible avec Secure Boot. Lors d'une mise à jour du noyau, le module NVIDIA correspondant est préparé avant le redémarrage.

## État honnête des anti-triches

Certains jeux multijoueurs compétitifs exigent un pilote anti-triche au niveau du noyau Windows qui bloque volontairement Linux. C'est notamment le cas de **Valorant (Vanguard)**, **League of Legends** et des titres **Call of Duty** utilisant Ricochet. **Fortnite** n'est pas pris en charge officiellement sous Linux : certains joueurs le font tourner, sans garantie que ça dure.

Aucun système Linux ne peut contourner un blocage décidé côté serveur par l'éditeur. Avant de basculer définitivement, vérifiez vos jeux multijoueurs sur [ProtonDB](https://www.protondb.com/) et [Are We Anti-Cheat Yet](https://areweanticheatyet.com/). Si vous y jouez chaque jour, privilégiez l'[installation à côté de Windows](/docs/windows-a-cote/).
`,
  },
  faq: {
    en: `# Frequently Asked Questions

Straight answers to the questions people ask before installing Rift OS.

## Is Rift OS really free?

Yes. Downloading, installing, and updating Rift OS costs nothing. There are no ads, no paid tiers, and no forced subscriptions.

## Do I need a Rift Account?

No. You can install and use Rift OS completely offline without an account. A Rift Account is only needed if you want to join Rift Community, opt into Insider test channels, or sync profile badges.

## Will all my Windows apps work?

Not all of them. Browsers, Discord, Steam, OBS, Blender, VLC, VS Code, and thousands of apps have native Linux versions in the Rift Store, and many Windows \`.exe\` apps run through Rift's Windows compatibility layer. However, **Adobe Creative Cloud**, desktop **Office** suites, and kernel anti-cheat games do not run natively. Check [Windows programs](/en/docs/windows-programs/) and [Gaming](/en/docs/gaming/) before migrating.

## Can I keep Windows on the same computer?

Yes. Rift Setup supports side-by-side installation (dual-boot) so you can choose Rift OS or Windows each time you power on. Read [Installing next to Windows](/en/docs/windows-alongside/).

## How do updates work?

Open **Settings → Rift Update**. Regular app and security updates install quietly in the background. Larger system or kernel updates wait until you click **Update and restart**.

## Does Rift collect telemetry?

No personal telemetry, no ad IDs, and no usage tracking. Update checks only download signed package metadata from Rift mirrors. See our [Privacy policy](/en/privacy/).
`,
    fr: `# Questions fréquentes

Des réponses directes aux questions que l'on se pose avant d'installer Rift OS.

## Rift OS est-il vraiment gratuit ?

Oui. Le téléchargement, l'installation et les mises à jour sont entièrement gratuits. Il n'y a aucune publicité, aucune version payante ni abonnement imposé.

## Faut-il un compte Rift ?

Non. Vous pouvez installer et utiliser Rift OS complètement hors ligne sans compte. Un compte Rift sert uniquement à accéder à Rift Community, aux canaux de test Insider ou aux badges de profil.

## Tous mes programmes Windows fonctionneront-ils ?

Non, pas tous. Les navigateurs, Discord, Steam, OBS, Blender, VLC, VS Code et des milliers d'applis existent en version Linux native dans le Rift Store, et de nombreux \`.exe\` Windows tournent via la couche de compatibilité Windows de Rift. En revanche, **Adobe Creative Cloud**, les suites **Office** de bureau et les jeux à anti-triche noyau ne fonctionnent pas nativement. Consultez [Programmes Windows](/docs/programmes-windows/) et [Jeux](/docs/jeux/) avant de migrer.

## Puis-je garder Windows sur le même PC ?

Oui. L'installateur Rift propose l'installation côte à côte (double démarrage) pour choisir Rift OS ou Windows à l'allumage. Lisez [Installer à côté de Windows](/docs/windows-a-cote/).

## Comment fonctionnent les mises à jour ?

Ouvrez **Paramètres → Rift Update**. Les mises à jour courantes s'installent discrètement. Les mises à jour système ou noyau attendent que vous choisissiez **Mettre à jour et redémarrer**.

## Rift collecte-t-il de la télémétrie ?

Aucune télémétrie personnelle, aucun identifiant publicitaire et aucun suivi d'usage. Les vérifications de mise à jour ne font que télécharger les métadonnées signées des paquets. Consultez notre [Politique de confidentialité](/confidentialite/).
`,
  },
  legal: {
    en: `# Legal, Privacy & Licenses

Rift OS is an open-source project. All legal documents are written in plain language and kept public on the website.

## Documents

- **[Privacy Policy](/en/privacy/)** — what our website, accounts, and update servers store (and what they do not).
- **[Legal Notice](/en/legal/)** — project ownership, hosting, and contact details.
- **[Open-Source Licenses](/en/licenses/)** — GPL, MIT, Apache, and third-party notices for Rift packages.
- **[Source Code](/en/source/)** — every public repository on GitHub and project mirrors.

> Note: our legal pages are written by the Rift team in plain words; they have not been reviewed by a lawyer.
`,
    fr: `# Mentions légales, confidentialité et licences

Rift OS est un projet au code ouvert. Tous les documents légaux sont rédigés en termes simples et accessibles librement sur le site.

## Documents

- **[Politique de confidentialité](/confidentialite/)** — ce que le site, les comptes et les serveurs de mise à jour conservent (et ce qu'ils ne collectent pas).
- **[Mentions légales](/mentions-legales/)** — éditeur du projet, hébergement et contact.
- **[Licences libres](/licences/)** — GPL, MIT, Apache et mentions tierces des paquets Rift.
- **[Code source](/code-source/)** — tous les dépôts publics sur GitHub et miroirs du projet.

> Note : ces pages sont rédigées par l'équipe Rift en mots simples ; elles n'ont pas été relues par un avocat.
`,
  },
};

// Ordered manifest matching FR <-> EN 1-to-1
const MANIFEST = [
  { key: "overview", section: "start", enSlug: "overview", frSlug: "apercu", builtin: "overview", editEn: "https://github.com/RiftOs-linux/website", editFr: "https://github.com/RiftOs-linux/website" },
  { key: "installing", section: "start", enSlug: "installing", frSlug: "installer", enFile: "en/01-installing.md", frFile: "fr/01-installer.md" },
  { key: "first-steps", section: "start", enSlug: "first-steps", frSlug: "premiers-pas", enFile: "en/02-first-steps.md", frFile: "fr/02-premiers-pas.md" },
  { key: "windows-alongside", section: "start", enSlug: "windows-alongside", frSlug: "windows-a-cote", enFile: "en/09-windows-alongside.md", frFile: "fr/09-windows-a-cote.md" },

  { key: "updates", section: "using", enSlug: "updates", frSlug: "mises-a-jour", enFile: "en/03-updates.md", frFile: "fr/03-mises-a-jour.md" },
  { key: "windows-programs", section: "using", enSlug: "windows-programs", frSlug: "programmes-windows", enFile: "en/04-windows-programs.md", frFile: "fr/04-programmes-windows.md" },
  { key: "gaming", section: "using", enSlug: "gaming", frSlug: "jeux", builtin: "gaming", editEn: "https://github.com/RiftOs-linux/website", editFr: "https://github.com/RiftOs-linux/website" },
  { key: "hyprland", section: "using", enSlug: "hyprland", frSlug: "hyprland", enFile: "en/12-hyprland.md", frFile: "fr/12-hyprland.md" },

  { key: "hardware", section: "hardware", enSlug: "hardware", frSlug: "materiel", builtin: "hardware", editEn: "https://github.com/RiftOs-linux/website", editFr: "https://github.com/RiftOs-linux/website" },
  { key: "chromebooks", section: "hardware", enSlug: "chromebooks", frSlug: "chromebooks", enFile: "en/11-chromebooks.md", frFile: "fr/11-chromebooks.md" },
  { key: "not-in-rift", section: "hardware", enSlug: "not-in-rift", frSlug: "pas-dans-rift", enFile: "en/08-not-in-rift.md", frFile: "fr/08-not-in-rift.md" },

  { key: "security", section: "troubleshoot", enSlug: "security", frSlug: "securite", enFile: "en/05-security.md", frFile: "fr/05-securite.md" },
  { key: "report-a-bug", section: "troubleshoot", enSlug: "report-a-bug", frSlug: "signaler-un-probleme", enFile: "en/06-report-a-bug.md", frFile: "fr/06-signaler-un-probleme.md" },
  { key: "faq", section: "troubleshoot", enSlug: "faq", frSlug: "faq", builtin: "faq", editEn: "https://github.com/RiftOs-linux/website", editFr: "https://github.com/RiftOs-linux/website" },

  { key: "for-developers", section: "project", enSlug: "for-developers", frSlug: "pour-les-developpeurs", enFile: "en/10-for-developers.md", frFile: "fr/10-pour-les-developpeurs.md" },
  { key: "legal", section: "project", enSlug: "legal", frSlug: "legal", builtin: "legal", editEn: "https://github.com/RiftOs-linux/website", editFr: "https://github.com/RiftOs-linux/website" },
];

async function loadDoc(entry, locale) {
  let raw;
  let editUrl;
  if (entry.builtin) {
    raw = BUILTIN_DOCS[entry.builtin][locale];
    editUrl = locale === "en" ? entry.editEn : entry.editFr;
  } else {
    const rel = locale === "en" ? entry.enFile : entry.frFile;
    const full = path.join(HANDBOOK_DIR, rel);
    if (!existsSync(full)) {
      throw new Error(`Missing handbook file: ${full}`);
    }
    raw = await readFile(full, "utf8");
    editUrl = `https://github.com/RiftOs-linux/handbook/edit/main/${rel}`;
  }
  const clean = sanitizeRiftText(raw, locale);
  const parsed = markdownToHtml(clean);

  // Verify zero forbidden words, hollow marketing words, or emojis
  const checkText = parsed.searchText.replace(ALLOWED_PHRASES, "");
  const badNames = [...checkText.matchAll(FORBIDDEN_NAMES)].map((m) => m[0]);
  const badCaps = [...checkText.matchAll(FORBIDDEN_CAPS)].map((m) => m[0]);
  const badHollow = [...checkText.matchAll(HOLLOW_WORDS)].map((m) => m[0]);
  const badEmoji = [...checkText.matchAll(EMOJI_RE)].map((m) => m[0]);
  if (badNames.length || badCaps.length || badHollow.length || badEmoji.length) {
    console.warn(`WARN [${locale}/${entry.key}]:`, {
      badNames: [...new Set(badNames)],
      badCaps: [...new Set(badCaps)],
      badHollow: [...new Set(badHollow)],
      badEmoji: [...new Set(badEmoji)],
    });
  }

  return {
    key: entry.key,
    slug: locale === "en" ? entry.enSlug : entry.frSlug,
    twinSlug: locale === "en" ? entry.frSlug : entry.enSlug,
    section: entry.section,
    title: parsed.title || entry.key,
    description: parsed.description,
    editUrl,
    headings: parsed.headings,
    html: parsed.html,
    searchText: parsed.searchText,
  };
}

const out = {
  sections: SECTIONS,
  pages: { en: [], fr: [] },
};

for (const entry of MANIFEST) {
  out.pages.en.push(await loadDoc(entry, "en"));
  out.pages.fr.push(await loadDoc(entry, "fr"));
}

await writeFile(OUT_FILE, JSON.stringify(out, null, 2) + "\n", "utf8");
console.log(`Wrote ${out.pages.en.length} EN + ${out.pages.fr.length} FR docs to ${OUT_FILE}`);
