import type { Locale, PageKey } from "@/lib/locales";

type LinkItem = { page: PageKey; label: string };
export type Messages = {
  title: string;
  description: string;
  skip: string;
  home: string;
  nav: {
    label: string;
    download: string;
    docs: string;
    whatsNew: string;
    reviews: string;
    signIn: string;
    signUp: string;
    signOut: string;
    team: string;
    community: string;
    search: string;
    searchPlaceholder: string;
    searchEmpty: string;
    searchHint: string;
    close: string;
    lightTheme: string;
    darkTheme: string;
    github: string;
    menu: string;
    language: string;
  };
  download: string;
  hero: {
    title: string;
    body: string;
    docsCta: string;
    whatsNewCta: string;
    note: string;
    shotAlt: string;
    shotCaption: string;
  };
  why: {
    eyebrow: string;
    title: string;
    items: { title: string; body: string; link: string; href: string }[];
  };
  fit: {
    eyebrow: string;
    title: string;
    intro: string;
    goodTitle: string;
    good: string[];
    elsewhereTitle: string;
    elsewhere: string[];
    docsLink: string;
  };
  docsUi: {
    title: string;
    sidebarLabel: string;
    filterPlaceholder: string;
    onThisPage: string;
    previous: string;
    next: string;
    editPage: string;
    menuButton: string;
    closeMenu: string;
    needHelp: string;
    communityLink: string;
  };
  community: {
    eyebrow: string;
    title: string;
    body: string;
    openCommunity: string;
    contribute: string;
    team: string;
    source: string;
  };
  stats: {
    downloads: string;
    pcs: string;
    note: string;
  };
  discord: {
    name: string;
    title: string;
    body: string;
    join: string;
    members: string;
    online: string;
    newTab: string;
    videos: string;
  };
  start: {
    eyebrow: string;
    title: string;
    body: string;
    guide: string;
  };
  footer: {
    tagline: string;
    groups: { title: string; links: LinkItem[] }[];
    legal: LinkItem[];
    note: string;
    contact: string;
  };
};

const fr: Messages = {
  title: "Rift OS : un bureau Linux avec vos habitudes Windows",
  description:
    "Un système Linux gratuit pour votre PC, avec un bureau familier, des mises à jour maîtrisées et une documentation complète.",
  skip: "Aller au contenu",
  home: "Rift OS, accueil",
  nav: {
    label: "Navigation principale",
    download: "Télécharger",
    docs: "Documentation",
    whatsNew: "Nouveautés",
    reviews: "Avis",
    signIn: "Se connecter",
    signUp: "Créer un compte",
    signOut: "Se déconnecter",
    team: "Équipe",
    community: "Communauté",
    search: "Rechercher",
    searchPlaceholder: "Rechercher dans la documentation…",
    searchEmpty: "Aucun résultat pour cette recherche.",
    searchHint: "Tapez un mot-clé : installer, NVIDIA, Secure Boot, mises à jour, Windows…",
    close: "Fermer",
    lightTheme: "Passer au thème clair",
    darkTheme: "Passer au thème sombre",
    github: "Code source sur GitHub",
    menu: "Menu",
    language: "Choisir la langue",
  },
  download: "Télécharger Rift",
  hero: {
    title: "Rift OS, pour retrouver vos habitudes sur Linux.",
    body: "Un système Linux gratuit avec un menu Démarrer, une barre des tâches et un Explorateur que vous connaissez déjà, sans publicité, sans suivi et sans repartir de zéro.",
    docsCta: "Documentation",
    whatsNewCta: "Nouveautés",
    note: "Rift OS 2.0, gratuit. Essayable depuis une clé USB sans toucher à Windows.",
    shotAlt: "Capture réelle du bureau Rift OS 1.0 avec le menu Démarrer ouvert et la barre des tâches centrée.",
    shotCaption: "Capture réelle du bureau Rift OS 1.0 : menu Démarrer, barre des tâches centrée et applications Rift.",
  },
  why: {
    eyebrow: "Pourquoi Rift OS",
    title: "Fait pour un usage quotidien, sans détour.",
    items: [
      {
        title: "Un bureau familier",
        body: "Menu Démarrer, barre des tâches, Explorateur de fichiers (Win + E) et Paramètres regroupés au même endroit, conçus comme des applications natives de Rift.",
        link: "Premiers pas",
        href: "/docs/premiers-pas/",
      },
      {
        title: "Applis Windows et jeux",
        body: "Installez vos applications depuis le Rift Store, lancez les programmes Windows compatibles et jouez sur Steam avec le Mode Jeu et les pilotes graphiques prêts.",
        link: "Programmes Windows et jeux",
        href: "/docs/programmes-windows/",
      },
      {
        title: "Mises à jour maîtrisées",
        body: "Les mises à jour courantes s'installent discrètement pendant que vous travaillez. Les redémarrages système n'ont lieu que lorsque vous le décidez.",
        link: "Comment fonctionnent les mises à jour",
        href: "/docs/mises-a-jour/",
      },
      {
        title: "Code ouvert, sans pistage",
        body: "Tous les paquets Rift sont publiés en source ouverte. Aucun compte imposé à l'installation, aucune publicité dans le bureau et aucune télémétrie personnelle.",
        link: "Sécurité et confidentialité",
        href: "/docs/securite/",
      },
    ],
  },
  fit: {
    eyebrow: "En toute honnêteté",
    title: "Rift OS est-il fait pour vous ?",
    intro: "Avant d'effacer un disque, vérifiez si Rift correspond vraiment à vos programmes et à vos jeux.",
    goodTitle: "Un bon choix si…",
    good: [
      "Vous quittez Windows et voulez garder vos réflexes (menu Démarrer, barre des tâches, raccourcis) sans tout réapprendre.",
      "Vous jouez surtout à des jeux solo, coop ou compatibles Steam et voulez des pilotes prêts dès l'installation.",
      "Vous avez un PC 64 bits, même un portable de 2009 avec un Core 2 Duo et 3 Go de RAM, et cherchez un système plus léger, sans publicité.",
      "Vous appréciez une documentation claire et une vraie communauté francophone et anglophone en cas de souci.",
    ],
    elsewhereTitle: "Regardez ailleurs si…",
    elsewhere: [
      "Vous jouez chaque jour à des jeux multijoueurs dont l'anti-triche noyau bloque Linux (Valorant, League of Legends). Fortnite n'est pas pris en charge officiellement sous Linux : certains joueurs le font tourner, sans garantie.",
      "Votre travail exige Adobe Creative Cloud ou une suite bureautique Windows native sans alternative acceptable.",
      "Vous gérez un parc d'entreprise qui dépend d'Active Directory ou d'un contrat de support commercial.",
      "Vous préférez assembler vous-même un système minimal ligne par ligne depuis un terminal.",
    ],
    docsLink: "Voir tout ce que Rift ne fait pas (encore)",
  },
  docsUi: {
    title: "Documentation",
    sidebarLabel: "Sections de la documentation",
    filterPlaceholder: "Filtrer les pages…",
    onThisPage: "Sur cette page",
    previous: "Précédent",
    next: "Suivant",
    editPage: "Modifier cette page sur GitHub",
    menuButton: "Sommaire",
    closeMenu: "Fermer le sommaire",
    needHelp: "Une question qui n'est pas ici ?",
    communityLink: "Demander sur Rift Community",
  },
  community: {
    eyebrow: "Participer",
    title: "Rejoignez le projet Rift OS.",
    body: "Posez vos questions sur Rift Community, signalez un problème, parcourez le code source ou aidez à traduire, tester et développer Rift.",
    openCommunity: "Ouvrir Rift Community",
    contribute: "Rejoindre l'équipe",
    team: "Voir l'équipe",
    source: "Code source sur GitHub",
  },
  stats: {
    downloads: "téléchargements",
    pcs: "PC sous Rift",
    note: "Téléchargements : les copies complètes de l'ISO servies par dl.rift.example depuis le 14 novembre 2026. PC : les adresses internet différentes qui ont cherché des mises à jour Rift depuis le 12 novembre 2026. Rien n'est collecté sur votre PC : on compte seulement les demandes que nos serveurs reçoivent déjà.",
  },
  discord: {
    name: "Discord",
    title: "Rejoignez la communauté sur Discord",
    body: "Discutez avec l'équipe et les autres utilisateurs, demandez de l'aide et suivez les nouveautés en direct.",
    join: "Rejoindre le serveur Discord",
    members: "membres",
    online: "en ligne",
    newTab: "(s'ouvre dans un nouvel onglet)",
    videos: "Rift en vidéo :",
  },
  start: {
    eyebrow: "Passer à l'action",
    title: "Essayer ou installer Rift OS",
    body: "Téléchargez l'image 64 bits, vérifiez son empreinte SHA-256 et suivez le guide pas à pas. Vous pouvez aussi installer Rift à côté de Windows.",
    guide: "Lire le guide d'installation",
  },
  footer: {
    tagline: "Un bureau Linux gratuit pour votre PC.",
    groups: [
      {
        title: "Documentation",
        links: [
          { page: "docs", label: "Vue d'ensemble" },
          { page: "install", label: "Installation" },
          { page: "windows", label: "Applications Windows" },
          { page: "games", label: "Jeux" },
          { page: "hardware", label: "Matériel compatible" },
        ],
      },
      {
        title: "Rift OS",
        links: [
          { page: "download", label: "Télécharger" },
          { page: "desktop", label: "Le bureau" },
          { page: "updates", label: "Mises à jour" },
          { page: "security", label: "Sécurité et vie privée" },
          { page: "questions", label: "Questions fréquentes" },
        ],
      },
      {
        title: "Le projet",
        links: [
          { page: "about", label: "À propos" },
          { page: "community", label: "Communauté" },
          { page: "team", label: "Équipe" },
          { page: "reviews", label: "Avis" },
          { page: "join", label: "Contribuer" },
          { page: "whatsNew", label: "Nouveautés" },
          { page: "releases", label: "Historique des versions" },
        ],
      },
    ],
    legal: [
      { page: "privacy", label: "Confidentialité" },
      { page: "legal", label: "Mentions légales" },
      { page: "licenses", label: "Licences" },
    ],
    note: "Sans publicité ni suivi externe.",
    contact: "Nous écrire",
  },
};

const en: Messages = {
  title: "Rift OS: a Linux desktop with familiar Windows controls",
  description:
    "A free Linux operating system for your PC, with a familiar desktop, predictable updates, and complete documentation.",
  skip: "Skip to content",
  home: "Rift OS, home",
  nav: {
    label: "Main navigation",
    download: "Download",
    docs: "Docs",
    whatsNew: "What's new",
    reviews: "Reviews",
    signIn: "Sign in",
    signUp: "Create account",
    signOut: "Sign out",
    team: "Team",
    community: "Community",
    search: "Search",
    searchPlaceholder: "Search documentation…",
    searchEmpty: "No matching documentation pages.",
    searchHint: "Try searching: install, NVIDIA, Secure Boot, updates, Windows…",
    close: "Close",
    lightTheme: "Switch to light theme",
    darkTheme: "Switch to dark theme",
    github: "Source code on GitHub",
    menu: "Menu",
    language: "Choose your language",
  },
  download: "Download Rift",
  hero: {
    title: "Rift OS brings your Windows habits to Linux.",
    body: "A free Linux desktop with a Start menu, taskbar, and File Explorer laid out the way you already know, without ads, forced accounts, or starting from scratch.",
    docsCta: "Documentation",
    whatsNewCta: "What's new",
    note: "Rift OS 2.0, free. Try it from a USB stick first without touching Windows.",
    shotAlt: "Real desktop screenshot of Rift OS 1.0 showing the Start menu and centered taskbar.",
    shotCaption: "Real capture of Rift OS 1.0: Start menu, centered taskbar, and native Rift applications.",
  },
  why: {
    eyebrow: "Why Rift OS",
    title: "Built for daily PC work, without the noise.",
    items: [
      {
        title: "Familiar layout",
        body: "Start menu, centered taskbar, File Explorer (Win + E), and Settings arranged where Windows users already expect them, built as native Rift apps.",
        link: "Read First Steps",
        href: "/en/docs/first-steps/",
      },
      {
        title: "Windows apps & gaming",
        body: "Install apps from Rift Store, launch compatible Windows .exe programs, and play Steam games with Game Mode and graphics drivers ready out of the box.",
        link: "Windows apps & gaming docs",
        href: "/en/docs/windows-programs/",
      },
      {
        title: "Updates you control",
        body: "Routine app and security updates install quietly while you work. System restarts only happen when you pick “Update and restart”.",
        link: "How updates work",
        href: "/en/docs/updates/",
      },
      {
        title: "Open source, no tracking",
        body: "Every Rift package is public on GitHub. No required online account during setup, no ads in the Start menu, and no personal telemetry.",
        link: "Security & privacy",
        href: "/en/docs/security/",
      },
    ],
  },
  fit: {
    eyebrow: "Honest fit check",
    title: "Is Rift OS for you?",
    intro: "Before wiping a drive, check whether Rift actually fits the programs and games you rely on.",
    goodTitle: "A good fit if…",
    good: [
      "You want to leave Windows without relearning where every menu, folder, and keyboard shortcut lives.",
      "You play single-player, co-op, or Steam-compatible games and want drivers and Game Mode ready out of the box.",
      "You have a 64-bit PC, even a 2009 laptop with a Core 2 Duo and 3 GB of RAM, and want a lighter, ad-free desktop.",
      "You value clear written documentation and an active community when you need a hand.",
    ],
    elsewhereTitle: "Look elsewhere if…",
    elsewhere: [
      "You play competitive multiplayer games whose kernel anti-cheat blocks Linux (Valorant, League of Legends). Fortnite has no official Linux support: some players get it running, with no guarantee.",
      "Your daily job depends on Adobe Creative Cloud or native desktop Office apps with no workable alternative.",
      "You manage a corporate fleet that requires Active Directory policies or paid enterprise vendor SLAs.",
      "You prefer assembling a minimal system piece by piece from a bare terminal.",
    ],
    docsLink: "See everything Rift does not do (yet)",
  },
  docsUi: {
    title: "Documentation",
    sidebarLabel: "Documentation sections",
    filterPlaceholder: "Filter pages…",
    onThisPage: "On this page",
    previous: "Previous",
    next: "Next",
    editPage: "Edit this page on GitHub",
    menuButton: "Docs menu",
    closeMenu: "Close docs menu",
    needHelp: "Still stuck on something?",
    communityLink: "Ask in Rift Community",
  },
  community: {
    eyebrow: "Get involved",
    title: "Help build Rift OS.",
    body: "Ask for help in Rift Community, report bugs, inspect the source code, or apply to contribute to development, testing, translations, or design.",
    openCommunity: "Open Rift Community",
    contribute: "Join the team",
    team: "Meet the team",
    source: "Source code on GitHub",
  },
  stats: {
    downloads: "downloads",
    pcs: "PCs running Rift",
    note: "Downloads: full copies of the ISO served by dl.rift.example since November 14, 2026. PCs: different internet addresses that checked for Rift updates since November 12, 2026. Nothing is collected from your PC: we only count the requests our servers already receive.",
  },
  discord: {
    name: "Discord",
    title: "Join the community on Discord",
    body: "Chat with the team and other users, ask for help and follow what's new as it happens.",
    join: "Join the Discord server",
    members: "members",
    online: "online",
    newTab: "(opens in a new tab)",
    videos: "Rift on video:",
  },
  start: {
    eyebrow: "Ready to try it",
    title: "Download Rift OS",
    body: "Grab the 64-bit ISO, verify its SHA-256 checksum, and follow the step-by-step installation guide. Side-by-side dual-boot with Windows is supported.",
    guide: "Read the installation guide",
  },
  footer: {
    tagline: "A free Linux desktop for your PC.",
    groups: [
      {
        title: "Documentation",
        links: [
          { page: "docs", label: "Overview" },
          { page: "install", label: "Installation" },
          { page: "windows", label: "Windows applications" },
          { page: "games", label: "Games" },
          { page: "hardware", label: "Compatible hardware" },
        ],
      },
      {
        title: "Rift OS",
        links: [
          { page: "download", label: "Download" },
          { page: "desktop", label: "The desktop" },
          { page: "updates", label: "Updates" },
          { page: "security", label: "Security and privacy" },
          { page: "questions", label: "Frequently asked questions" },
        ],
      },
      {
        title: "The project",
        links: [
          { page: "about", label: "About Rift" },
          { page: "community", label: "Community" },
          { page: "team", label: "Team" },
          { page: "reviews", label: "Reviews" },
          { page: "join", label: "Contribute" },
          { page: "whatsNew", label: "What's new" },
          { page: "releases", label: "Release history" },
        ],
      },
    ],
    legal: [
      { page: "privacy", label: "Privacy" },
      { page: "legal", label: "Legal notice" },
      { page: "licenses", label: "Licenses" },
    ],
    note: "No ads or external tracking.",
    contact: "Get in touch",
  },
};

export const messages = { fr, en } satisfies Record<Locale, Messages>;
