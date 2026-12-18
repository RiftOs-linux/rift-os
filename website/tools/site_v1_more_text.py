"""The V1 pages added for the launch: what is in V1, what comes next, games,
the two desktops and older PCs. Same block format as site_v1_text.py, which
imports this module at its end (so everything it needs is already defined).

What is said here comes from the V1 section of the roadmap
(/root/rift-final/roadmap/roadmap.json) and from the lots' reports; a thing
that was not seen working is said to be so in a "what is still missing" box."""

import site_v1_text as V
from site_v1_text import H, L, P, limits

# the screenshots these pages show (placeholders until taken on the 1.0 image)
V.SHOTS.update({
    "try-rift": L("La session d'essai de Rift, lancée depuis la clé USB : le bureau avec l'icône "
                  "Installer Rift OS posée dessus.",
                  "Rift's trial session, started from the USB stick: the desktop with the Install "
                  "Rift OS icon on it."),
    "enroll-key": L("L'écran bleu du démarrage où l'on inscrit la clé de Rift : la liste « Enroll "
                    "MOK » et le champ du code à six chiffres.",
                    "The blue startup screen where Rift's key is enrolled: the “Enroll MOK” list "
                    "and the six-digit code field."),
    "desktop-choice": L("Paramètres, page Environnement de bureau : les deux cartes, le bureau de "
                        "Rift et Hyprland, avec celle qui est utilisée.",
                        "Settings, Desktop environment page: the two cards, Rift's desktop and "
                        "Hyprland, with the one in use marked."),
    "hypr-session": L("La session Hyprland de Rift : des fenêtres rangées côte à côte, et la barre "
                      "de Rift en haut avec l'horloge.",
                      "Rift's Hyprland session: windows tiled side by side, and Rift's bar at the "
                      "top with the clock."),
    "steam-store": L("La page de Steam dans le Rift Store, avec la rangée du format du paquet "
                     "et le bouton Installer.",
                     "Steam's page in the Rift Store, with the package format row and the "
                     "Install button."),
})

# ---------------------------------------------------------------- what is in V1

WHATSNEW = {
    "eyebrow": L("Le projet", "The project"),
    "h1": L("Ce que contient la version {v}", "What version {v} contains"),
    "description": L("La liste de ce que la V1 de Rift OS apporte : installation, jeux, "
                     "mémoire, Hyprland, applis, et ce qui reste en cours.",
                     "What V1 of Rift OS brings: install, games, memory, Hyprland, apps, and "
                     "what is still in progress."),
    "lede": L("Cette page suit la feuille de route : chaque ligne vient de sa section V1, que je "
              "tiens à jour. Une ligne est écrite ici quand le changement est fait ; ce que je "
              "n'ai pas pu essayer sur un vrai PC est dit à part, en bas.",
              "This page follows the roadmap: every line comes from its V1 section, which I keep "
              "up to date. A line is written here when the change is made; what I couldn't try "
              "on a real PC is said apart, at the bottom."),
    "next": "releases",
    "blocks": [
        H("install", "Installer et démarrer", "Installing and starting"),
        ("list", [
            L("La clé USB démarre sur l'essai de Rift, avec une icône Installer sur le bureau. "
              "L'installateur s'ouvre en plein écran. Détails sur la page "
              "<a href=\"{p:install}\">Installer</a>.",
              "The USB stick starts on the Rift trial, with an Install icon on the desktop. The "
              "installer opens full screen. Details are on the <a href=\"{p:install}\">Install</a> "
              "page."),
            L("Le menu de démarrage est en anglais seulement, et plusieurs défauts de "
              "l'installateur sont corrigés : le bouton Accessibilité décalé, le champ du "
              "Wi-Fi, la fenêtre de copie qui restait sur « Finishing writing ».",
              "The startup menu is in English only, and several installer flaws are fixed: the "
              "misplaced Accessibility button, the Wi-Fi field, the copy window that stayed on "
              "“Finishing writing”."),
            L("Un noyau Rift, qui remplace celui du système de base : des correctifs de la "
              "communauté pour la réactivité, la mémoire et la veille, plus les réglages de "
              "Rift. Le passage de l'un à l'autre demande "
              "d'inscrire une clé une seule fois, sur un écran bleu au redémarrage (page "
              "<a href=\"{p:install}\">Installer</a>).",
              "A Rift kernel, which replaces the base system's: community patches for "
              "responsiveness, memory and sleep, plus Rift's own tuning. Switching from one to "
              "the other asks you to enroll a key once, "
              "on a blue screen at restart (<a href=\"{p:install}\">Install</a> page)."),
        ]),
        H("games", "Jeux et cartes graphiques", "Games and graphics cards"),
        ("list", [
            L("Steam voit vos autres disques : ce qui est monté sous <code>/media</code>, "
              "<code>/run/media</code> et <code>/mnt</code>. Prouvé dans la machine de test, "
              "pour Steam installé par le Store.",
              "Steam sees your other drives: whatever is mounted under <code>/media</code>, "
              "<code>/run/media</code> and <code>/mnt</code>. Proved in the test machine, for "
              "Steam installed from the Store."),
            L("Un correctif pour les anciennes cartes AMD (RX 400 et 500), qui restaient en basse "
              "résolution ou sur un écran noir, et un pour le clignotement noir des cartes NVIDIA "
              "sur un écran à 144 Hz.",
              "A fix for older AMD cards (RX 400 and 500), which stayed in low resolution or on a "
              "black screen, and one for the black flicker of NVIDIA cards on a 144 Hz screen."),
            L("Rift est prêt pour Easy Anti-Cheat v2 : la clé de son noyau a été demandée à Epic. "
              "Tout est sur la page <a href=\"{p:games}\">Jeux</a>.",
              "Rift is ready for Easy Anti-Cheat v2: its kernel's key was sent to Epic. It's all "
              "on the <a href=\"{p:games}\">Games</a> page."),
        ]),
        H("memory", "Mémoire et stabilité", "Memory and stability"),
        ("list", [
            L("La même mémoire au repos sur tous les PC, environ 850 Mo, même avec beaucoup de "
              "RAM. Avant, le noyau en réservait d'autant plus que la machine en avait.",
              "The same memory at idle on every PC, about 850 MB, even with a lot of RAM. "
              "Before, the kernel reserved more of it the more the machine had."),
            L("Plus de gel quand la mémoire manque : le PC ralentit un peu.",
              "No more freezes when memory runs out: the PC slows down a little instead."),
            L("Des services inutiles retirés et des réglages de fond, pour un Rift plus léger et "
              "plus stable.",
              "Unneeded services removed and background tuning, for a lighter and more stable "
              "Rift."),
            L("Les applis Electron qui plantaient au lancement (Qoder, entre autres) démarrent.",
              "The Electron apps that crashed on start (Qoder, among others) start."),
        ]),
        H("apps", "Fichiers, réseau et applis", "Files, network and apps"),
        ("list", [
            L("L'Explorateur s'ouvre tout de suite, même quand un disque réseau ne répond pas.",
              "File Explorer opens right away, even when a network drive doesn't answer."),
            L("La fenêtre de copie vers une clé USB montre la vraie vitesse, avec ses boutons "
              "Réduire et Fermer.",
              "The copy window to a USB stick shows the real speed, with its Minimize and Close "
              "buttons."),
            L("Le champ du mot de passe Wi-Fi des paramètres rapides garde le curseur pendant que "
              "la liste des réseaux se rafraîchit.",
              "The Wi-Fi password field in quick settings keeps the cursor while the list of "
              "networks refreshes."),
            L("Un VPN WireGuard en un clic : importez un fichier, allumez-le depuis les "
              "paramètres rapides.",
              "A WireGuard VPN in one click: import a file, turn it on from quick settings."),
            L("Le Centre d'information ouvre le Gestionnaire des tâches de Rift et en prend "
              "l'allure.",
              "Info Center opens Rift's Task Manager and takes its look."),
            L("La page Programmes Windows liste aussi ceux installés depuis le Store.",
              "The Windows programs page also lists the ones installed from the Store."),
            L("Le Store prend les paquets APT d'abord, Flatpak seulement quand il n'y a pas "
              "d'APT, et accepte les AppImage. Les applis que vous avez en Flatpak passent en "
              "APT une seule fois, sans rien perdre.",
              "The Store takes APT packages first, Flatpak only when there is no APT one, and "
              "accepts AppImage. The apps you have as Flatpak move to APT once, with nothing "
              "lost."),
        ]),
        H("look", "Le bureau et son allure", "The desktop and its look"),
        ("list", [
            L("Le nouveau logo de Rift, dans le système, l'installateur, le site et Discord, "
              "avec une nouvelle animation de démarrage.",
              "Rift's new logo, in the system, the installer, the website and Discord, with a new "
              "startup animation."),
            L("Paramètres de la barre des tâches : à gauche ou au centre, taille des icônes, "
              "hauteur, masquage automatique.",
              "Taskbar settings: left or center, icon size, height, auto-hide."),
            L("Des fenêtres qui ondulent quand on les déplace, avec un interrupteur dans les "
              "Paramètres.",
              "Windows that wobble when you move them, with a switch in Settings."),
        ]),
        H("hypr", "Hyprland", "Hyprland"),
        ("list", [
            L("Une session Hyprland plus souple, des Paramètres et des applis de Rift qui "
              "marchent dessus, et un guide complet. Tout est sur la page "
              "<a href=\"{p:desktops}\">Deux bureaux</a>.",
              "A smoother Hyprland session, Settings and Rift apps that work on it, and a "
              "complete guide. It's all on the <a href=\"{p:desktops}\">Two desktops</a> page."),
        ]),
        limits(L("Une partie de la V1 est encore en cours et n'est pas listée plus haut : le compte "
                 "Rift et Rift Community en bêta, Rift Proton, plus de matériel qui marche "
                 "d'emblée, la page Imprimantes et scanners, l'écran de déverrouillage du disque "
                 "chiffré, le pont complet avec Windows, la barre des tâches en haut ou sur le "
                 "côté. Chaque ligne passe ici quand elle est faite ; la feuille de route dit "
                 "où elles en sont.",
                 "Part of V1 is still in progress and isn't listed above: the Rift account and "
                 "the Rift Community beta, Rift Proton, more hardware that works out of the box, "
                 "the Printers & scanners page, the encrypted-disk unlock screen, the complete "
                 "Windows bridge, the taskbar on top or on the side. Each line moves here when "
                 "it is done; the roadmap says where they stand."),
               L("Les correctifs pour les anciennes cartes AMD et pour les cartes NVIDIA n'ont "
                 "pas été essayés sur une vraie carte : la machine de test n'a pas de carte "
                 "graphique.",
                 "The fixes for older AMD cards and for NVIDIA cards were not tried on a real "
                 "card: the test machine has no graphics card."),
               L("Les PC anciens (démarrage en mode BIOS, processeurs comme le Core 2 Duo, 2 à "
                 "4 Go de mémoire) sont encore en cours d'essai. Voir la page "
                 "<a href=\"{p:oldpcs}\">Vieux PC</a>.",
                 "Older PCs (BIOS-mode start, processors such as the Core 2 Duo, 2 to 4 GB of "
                 "memory) are still being tried. See the <a href=\"{p:oldpcs}\">Older PCs</a> "
                 "page."),
               L("Le noyau de Rift n'a pas encore été essayé sur un vrai PC avec Secure Boot, ni "
                 "avec une vraie carte NVIDIA, et l'hibernation est bloquée quand Secure Boot "
                 "est actif.",
                 "Rift's kernel hasn't yet been tried on a real PC with Secure Boot, or with a "
                 "real NVIDIA card, and hibernation is blocked while Secure Boot is on."),
               L("Je repasse encore chaque écran en français, installateur compris.",
                 "I'm still going through every screen in French, installer included."),
               L("Le VPN WireGuard et les réglages de la barre ont été vus dans la machine de "
                 "test ; je n'ai pas encore vu l'ondulation des fenêtres, que le rendu de la "
                 "machine de test ne peut pas montrer.",
                 "The WireGuard VPN and the taskbar settings were seen in the test machine; I "
                 "haven't seen the wobbling windows yet, which the test machine's rendering "
                 "can't show.")),
    ],
}

# ---------------------------------------------------------------- what comes next

SOON = {
    "eyebrow": L("Le projet", "The project"),
    "h1": L("Ce qui vient après la V1", "What comes after V1"),
    "description": L("La version 1.1 de Rift OS et la suite : ce qui est prévu, dans quel ordre, "
                     "et ce que je ne promets pas encore.",
                     "Version 1.1 of Rift OS and what follows: what is planned, in what order, and "
                     "what I'm not promising yet."),
    "lede": L("Une version tous les quinze jours environ. Les dates sont des cibles, pas des "
              "promesses : quand quelque chose prend plus de temps que prévu, ça passe à la "
              "version suivante. La liste complète et à jour est sur la page "
              "<a href=\"{p:roadmap}\">Feuille de route</a>.",
              "About one version every two weeks. The dates are targets, not promises: when "
              "something takes longer than planned, it moves to the next version. The full, "
              "up-to-date list is on the <a href=\"{p:roadmap}\">Roadmap</a> page."),
    "next": "roadmap",
    "blocks": [
        H("v11", "La 1.1, début décembre", "1.1, early December"),
        ("list", [
            L("Rift Community complète : images et vidéos, messages privés, outils pour "
              "l'équipe, puis elle remplace le serveur Discord.",
              "Rift Community complete: images and videos, private messages, tools for the team, "
              "then it replaces the Discord server."),
            L("Rift dans toutes les langues.",
              "Rift in every language."),
            L("Rift Insider, dans les Paramètres : la bêta publique (inscription sur le site) et "
              "les canaux Bêta et Dev, sur candidature, liés à votre compte Rift. Vous pouvez "
              "en sortir à tout moment.",
              "Rift Insider, in Settings: the public beta (sign up on the website) and the Beta "
              "and Dev channels, by application, tied to your Rift account. You can leave "
              "anytime."),
            L("Plus de 40 programmes Windows populaires dans le Store, essayés un par un, avec "
              "un badge « Optimisé pour Rift ».",
              "More than 40 popular Windows programs in the Store, each one tried, with an "
              "“Optimized for Rift” badge."),
            L("Des options pour développeurs et une page web distante.",
              "Developer options and a remote web page."),
            L("Les comptes : badges, communauté et panneau d'administration.",
              "Accounts: badges, community and an admin panel."),
            L("Une seconde édition de Rift, tenue au même niveau que celle-ci.",
              "A second edition of Rift, kept in step with this one."),
        ]),
        H("later", "Plus tard", "Later"),
        ("list", [
            L("Le bureau Budgie comme autre choix.",
              "The Budgie desktop as another choice."),
            L("D'autres bureaux au choix, GNOME et niri, avec l'allure de Windows.",
              "More desktops to choose from, GNOME and niri, with a Windows look."),
        ]),
        limits(L("Rien de cette page n'est fait : tout est prévu, certaines lignes sont "
                 "commencées. Je les retire ou je les déplace plutôt que de les laisser "
                 "traîner sans le dire.",
                 "None of this page is done: all of it is planned, some lines are started. I "
                 "remove or move them rather than leave them sitting without saying so.")),
    ],
}

# ---------------------------------------------------------------- games

GAMES = {
    "eyebrow": L("Découvrir", "Look around"),
    "h1": L("Les jeux : Steam, Proton et les anti-triche",
            "Games: Steam, Proton and anti-cheat"),
    "description": L("Jouer sur Rift OS : Steam, la couche Windows pour les jeux, Easy "
                     "Anti-Cheat v2 et les jeux qui ne marchent pas, dits franchement.",
                     "Playing on Rift OS: Steam, the Windows layer for games, Easy Anti-Cheat "
                     "v2 and the games that don't run, said plainly."),
    "lede": L("Beaucoup de jeux Windows marchent sur Rift, certains non, et la raison est "
              "souvent un programme anti-triche. Cette page dit ce que je sais, et ce que je "
              "n'ai pas encore pu essayer : je n'ai mesuré aucun jeu sur un vrai PC.",
              "Many Windows games run on Rift, some don't, and the reason is often an "
              "anti-cheat program. This page says what I know, and what I haven't been able to "
              "try yet: I haven't measured a single game on a real PC."),
    "next": "install",
    "blocks": [
        H("steam", "Steam", "Steam"),
        P("Steam est dans le Rift Store. Rift l'installe comme un paquet de Rift (APT) plutôt "
          "qu'en Flatpak ; si vous l'aviez déjà en Flatpak, Rift le déplace une fois, avec vos "
          "jeux et vos réglages, et vous prévient à la connexion. Steam voit vos autres disques : "
          "ce qui est monté sous <code>/media</code>, <code>/run/media</code> et "
          "<code>/mnt</code> est proposé quand vous ajoutez un dossier de bibliothèque.",
          "Steam is in the Rift Store. Rift installs it as a Rift package (APT) rather than "
          "Flatpak; if you already had it as Flatpak, Rift moves it once, with your games and "
          "settings, and tells you at sign-in. Steam sees your other drives: whatever is "
          "mounted under <code>/media</code>, <code>/run/media</code> and <code>/mnt</code> is "
          "offered when you add a library folder."),
        ("shot", "steam-store"),
        P("Le mode jeu s'allume tout seul pendant une partie. Heroic, pour les boutiques "
          "d'autres éditeurs, est aussi dans le Store.",
          "Game Mode turns on by itself while you play. Heroic, for other publishers' stores, "
          "is also in the Store."),
        limits(L("Sur une carte NVIDIA, Steam qui s'ouvre puis n'affiche rien a été signalé. J'ai "
                 "corrigé ce que j'ai trouvé, sans pouvoir l'essayer sans carte NVIDIA : si ça "
                 "vous arrive, dites-le moi.",
                 "On an NVIDIA card, Steam that opens and then shows nothing was reported. I "
                 "fixed what I found, without being able to try it without an NVIDIA card: if "
                 "it happens to you, tell me.")),
        H("proton", "Proton, la couche Windows des jeux", "Proton, the Windows layer for games"),
        P("Steam lance les jeux Windows avec Proton, sa couche de compatibilité : c'est elle "
          "qui fait tourner la plupart d'entre eux. Rift prévoit sa propre couche, Rift Proton, "
          "que vous choisirez pour un jeu dans Steam. Elle est prévue pour la 1.1, pas pour la "
          "V1.",
          "Steam launches Windows games with Proton, its compatibility layer: that's what runs "
          "most of them. Rift is planning its own layer, Rift Proton, which you'll pick for a "
          "game in Steam. It's planned for 1.1, not for V1."),
        H("anticheat", "Les anti-triche", "Anti-cheat"),
        P("Un anti-triche est un programme qui surveille le jeu et, parfois, le système. Ce qu'il "
          "faut savoir sur Rift tient en trois lignes :",
          "An anti-cheat is a program that watches the game and, sometimes, the system. What "
          "you need to know about Rift fits in three lines:"),
        ("list", [
            L("<strong>Ceux qui vivent dans le noyau de Windows</strong>, comme Vanguard de "
              "Valorant : ils ne marchent pas sur Rift, et je ne vois pas comment cela "
              "changerait.",
              "<strong>The ones that live in the Windows kernel</strong>, such as Valorant's "
              "Vanguard: they don't run on Rift, and I don't see how that would change."),
            L("<strong>Easy Anti-Cheat v2</strong> : il existe pour Linux, mais il vérifie le "
              "noyau et l'état de Secure Boot, et son éditeur, Epic, tient une liste des clés "
              "qu'il accepte. Voir plus bas.",
              "<strong>Easy Anti-Cheat v2</strong>: it exists for Linux, but it checks the "
              "kernel and the state of Secure Boot, and its publisher, Epic, keeps a list of the "
              "keys it accepts. See below."),
            L("<strong>Tous les autres</strong> : cela dépend du jeu et de son studio. "
              "ProtonDB dit, jeu par jeu, ce que les joueurs ont constaté.",
              "<strong>All the others</strong>: it depends on the game and its studio. "
              "ProtonDB says, game by game, what players have found."),
        ]),
        H("eac", "Easy Anti-Cheat v2 et le noyau de Rift", "Easy Anti-Cheat v2 and Rift's kernel"),
        P("Le noyau de Rift est signé avec une clé de Rift, que vous inscrivez une fois dans "
          "votre PC. Avec Secure Boot actif, Rift met en route ce qu'Easy Anti-Cheat v2 "
          "contrôle : le verrouillage du noyau, <code>kexec</code> coupé et l'IOMMU sans "
          "passthrough. Je les ai vérifiés dans la machine de test, avec Secure Boot et une puce "
          "TPM virtuelle, pas encore sur un vrai portable.",
          "Rift's kernel is signed with a Rift key, which you enroll once in your PC. With "
          "Secure Boot on, Rift turns on what Easy Anti-Cheat v2 checks: kernel lockdown, "
          "<code>kexec</code> off and the IOMMU without passthrough. I checked those settings "
          "in the test machine, with Secure Boot and a virtual TPM chip, not yet on a real "
          "laptop."),
        P("Reste la liste d'Epic. J'ai demandé qu'on y ajoute les clés de Rift ; la réponse "
          "n'est pas arrivée. Tant qu'Epic ne les connaît pas, Easy Anti-Cheat v2 refuse le "
          "noyau de Rift. Le jour où elles y sont, ce sera écrit ici, pas avant.",
          "What's left is Epic's list. I asked for Rift's keys to be added; the answer hasn't "
          "come. As long as Epic doesn't know them, Easy Anti-Cheat v2 refuses Rift's kernel. "
          "The day they're on it, it will be written here, not before."),
        limits(L("Même avec la clé acceptée, un jeu n'est jouable que si son studio a activé "
                 "Easy Anti-Cheat pour Linux. Fortnite est le but que je me suis donné ; je ne "
                 "peux pas vous le promettre.",
                 "Even with the key accepted, a game is only playable if its studio turned on "
                 "Easy Anti-Cheat for Linux. Fortnite is the goal I set myself; I can't promise "
                 "it to you."),
               L("Les PC qui ont déjà inscrit l'ancienne clé de Rift doivent la retirer : "
                 "Easy Anti-Cheat veut que toutes les clés inscrites soient connues.",
                 "PCs that already enrolled Rift's old key have to remove it: Easy Anti-Cheat "
                 "wants every enrolled key to be known.")),
        H("graphics", "Les cartes graphiques", "Graphics cards"),
        P("Rift sait revenir à un affichage plus simple quand le bureau ne démarre pas deux fois "
          "de suite, et choisir « Safe graphics » sur la clé aide quand l'écran reste noir. Deux "
          "problèmes signalés par des joueurs sont corrigés dans la V1 : les anciennes cartes "
          "AMD (RX 400 et 500) qui restaient en basse résolution, et le clignotement noir de "
          "cartes NVIDIA sur un écran à 144 Hz. Je n'ai ni l'une ni l'autre de ces cartes : "
          "dites-moi si ça marche chez vous.",
          "Rift can fall back to a simpler display when the desktop doesn't start twice in a row, "
          "and picking “Safe graphics” on the stick helps when the screen stays black. Two "
          "problems reported by players are fixed in V1: older AMD cards (RX 400 and 500) that "
          "stayed in low resolution, and the black flicker of NVIDIA cards on a 144 Hz screen. I "
          "have neither of those cards: tell me if it works for you."),
        limits(L("Des images par seconde faibles dans Counter-Strike 2 ont été signalées sur une "
                 "GTX 1650 ; je ne l'ai pas mesuré.",
                 "Low frames per second in Counter-Strike 2 were reported on a GTX 1650; I "
                 "haven't measured it.")),
    ],
}

# ---------------------------------------------------------------- the two desktops

DESKTOPS = {
    "eyebrow": L("Découvrir", "Look around"),
    "h1": L("Deux bureaux : celui de Rift et Hyprland",
            "Two desktops: Rift's and Hyprland"),
    "description": L("Rift OS a deux bureaux : le sien, qui ressemble à Windows 11, et "
                     "Hyprland, où les fenêtres se rangent seules. Comment choisir, et le guide.",
                     "Rift OS has two desktops: its own, which looks like Windows 11, and "
                     "Hyprland, where windows tile themselves. How to choose, and the guide."),
    "lede": L("Le bureau dont parle tout ce site est celui de Rift. Hyprland est un second "
              "bureau, pour ceux qui veulent des fenêtres rangées d'office et le clavier "
              "d'abord. Les deux sont dans la même installation, et vous passez de l'un à "
              "l'autre sans réinstaller.",
              "The desktop all of this site talks about is Rift's. Hyprland is a second "
              "desktop, for people who want windows tiled by default and the keyboard first. "
              "Both are in the same install, and you move from one to the other without "
              "reinstalling."),
    "next": "install",
    "blocks": [
        H("choose", "Choisir", "Choosing"),
        P("Le bureau de Rift reprend la disposition de Windows 11 : barre centrée, Démarrer, "
          "fenêtres qu'on glisse et qu'on accroche. C'est celui qu'on a après l'installation.",
          "Rift's desktop keeps the Windows 11 layout: centered taskbar, Start, windows you "
          "drag and snap. It's the one you get after installing."),
        P("Hyprland est un bureau où les fenêtres se rangent côte à côte sans qu'on les "
          "place, et où l'on fait presque tout au clavier. Il est pour qui le connaît déjà, ou "
          "veut l'apprendre. Rift lui met sa barre, son thème et ses applis, et l'installation "
          "propose Hyprland si vous le voulez.",
          "Hyprland is a desktop where windows line up side by side without you placing them, "
          "and where you do almost everything with the keyboard. It's for people who already "
          "know it, or want to learn it. Rift gives it its bar, its theme and its apps, and the "
          "installer offers Hyprland if you want it."),
        ("shot", "desktop-choice"),
        P("Le choix se fait dans Paramètres > Personnalisation > Environnement de bureau, ou "
          "sur l'écran de connexion, avec le bouton Bureau en bas à droite. Passer de l'un à "
          "l'autre rouvre l'Explorateur et les Paramètres sur le nouveau bureau.",
          "You choose in Settings > Personalization > Desktop environment, or on the sign-in "
          "screen, with the Desktop button at the bottom right. Switching reopens File Explorer "
          "and Settings on the new desktop."),
        ("shot", "hypr-session"),
        H("yours", "Le régler à votre façon", "Setting it up your way"),
        P("Rift garde sa configuration d'Hyprland pour elle et vous laisse un fichier à vous : "
          "<code>user.conf</code>. Rift ne l'écrase jamais, même à une mise à jour. Sur la page "
          "Environnement de bureau, « Ouvrir mes réglages Hyprland » l'ouvre dans l'éditeur, et "
          "<code>rift-hyprland-config</code> recharge, ouvre ou revient aux réglages de Rift "
          "depuis le terminal. Pour y revenir d'un coup, il suffit de retirer vos lignes.",
          "Rift keeps its Hyprland configuration for itself and leaves you a file of your own: "
          "<code>user.conf</code>. Rift never overwrites it, even on an update. On the Desktop "
          "environment page, “Open my Hyprland settings” opens it in the editor, and "
          "<code>rift-hyprland-config</code> reloads, opens or goes back to Rift's settings from "
          "the terminal. To go back in one go, just remove your lines."),
        H("guide", "Le guide", "The guide"),
        P("Le manuel de Rift a un chapitre sur Hyprland, « Hyprland sur Rift », ouvert par le "
          "bouton « Guide Hyprland » de la même page. Il dit où sont les fichiers, ce qu'on "
          "peut changer et comment : écarts, bordures, coins, flou, animations, raccourcis, "
          "règles de fenêtres, écrans et échelle, clavier, démarrage, fond d'écran, barre, "
          "verrouillage et veille. Chaque exemple est à copier, et tous passent la vérification "
          "de configuration d'Hyprland. Il dit aussi comment régler les applis de Rift "
          "(thème, icônes, curseur, polices) et que faire quand l'une s'affiche mal.",
          "Rift's handbook has a chapter on Hyprland, “Hyprland on Rift”, opened by the "
          "“Hyprland guide” button on that same page. It says where the files are, what you can "
          "change and how: gaps, borders, corners, blur, animations, shortcuts, window rules, "
          "screens and scale, keyboard, startup, wallpaper, bar, lock and sleep. Every example "
          "is ready to copy, and all of them pass Hyprland's configuration check. It also says "
          "how to set Rift's apps (theme, icons, cursor, fonts) and what to do when one "
          "displays badly."),
        H("others", "Les réglages des autres", "Other people's setups"),
        P("Beaucoup de gens publient leur configuration d'Hyprland. Rift peut en installer une "
          "d'une commande, <code>rift-hyprland-config dots install</code> suivie de l'adresse du "
          "dépôt. Avant de lancer quoi que ce soit, la commande sauvegarde vos réglages, vous "
          "montre le script et ce qu'il touche (<code>sudo</code>, installation de paquets, "
          "suppressions) et vous demande de taper <code>yes</code>. Sans réponse, rien n'est "
          "modifié. <code>dots restore</code> remet l'état d'avant, et le bureau de Rift "
          "revient tout seul à la connexion suivante si la configuration installée plante "
          "au démarrage.",
          "Many people publish their Hyprland setup. Rift can install one with a single "
          "command, <code>rift-hyprland-config dots install</code> followed by the repository "
          "address. Before running anything, the command saves your settings, shows you the "
          "script and what it touches (<code>sudo</code>, package installs, deletions) and "
          "asks you to type <code>yes</code>. With no answer, nothing is changed. "
          "<code>dots restore</code> puts the previous state back, and Rift's desktop comes "
          "back by itself at the next sign-in if the installed setup crashes at start."),
        limits(L("Beaucoup de ces configurations sont écrites pour d'autres systèmes : leur "
                 "script peut ne pas marcher sur Rift. Dans ce cas la sauvegarde vous protège, "
                 "mais l'installation n'aboutit pas. Je n'ai pas encore essayé un dépôt public "
                 "de bout en bout.",
                 "Many of these setups are written for other systems: their script may not run "
                 "on Rift. In that case the backup protects you, but the install doesn't go "
                 "through. I haven't yet tried a public repository from end to end."),
               L("Sous Hyprland, les Paramètres chargent leurs 90 pages sans erreur, mais je ne "
                 "les ai pas toutes regardées à l'écran. Éclairage nocturne et Multitâche sont "
                 "marqués « Disponible sous le bureau de Rift », car ils ne commandent que ce "
                 "bureau. La souris, l'écran de verrouillage et les effets de transparence se "
                 "règlent dans le fichier d'Hyprland plutôt que dans les Paramètres.",
                 "Under Hyprland, Settings loads its 90 pages without error, but I haven't "
                 "looked at all of them on screen. Night light and Multitasking say “Available "
                 "on Rift's desktop”, because they only control that desktop. The mouse, the "
                 "lock screen and the transparency effects are set in Hyprland's file rather "
                 "than in Settings.")),
    ],
}

# ---------------------------------------------------------------- older PCs

OLDPCS = {
    "eyebrow": L("Avant d'installer", "Before you install"),
    "h1": L("Un vieux PC : ce qui a été essayé et ce qui ne l'a pas été",
            "An older PC: what was tried and what wasn't"),
    "description": L("Rift OS sur un PC ancien : démarrage en mode BIOS, vieux processeur, 2 à "
                     "4 Go de mémoire, carte graphique sans 3D. Ce qui est vu, et ce qui ne "
                     "l'est pas.",
                     "Rift OS on an older PC: BIOS-mode start, old processor, 2 to 4 GB of "
                     "memory, graphics card without 3D. What was seen, and what wasn't."),
    "lede": L("Rift OS a été essayé dans une machine virtuelle imitant un PC d'avant 2012 et par "
              "des utilisateurs sur de vrais PC modestes, comme des Intel Celeron avec 4 Go de "
              "mémoire. Voici ce qui a été observé et ce qui manque encore de mesures formelles.",
              "Rift OS has been tried in a virtual machine imitating a pre-2012 PC and by "
              "community users on real low-end hardware such as Intel Celeron PCs with 4 GB of "
              "memory. Here is what has been seen and what still lacks formal measurements."),
    "next": "hardware",
    "blocks": [
        H("seen", "Ce que j'ai vu", "What I saw"),
        ("list", [
            L("Des utilisateurs ont fait tourner Rift OS sur de vrais PC Intel Celeron 64 bits "
              "avec 4 Go de mémoire.",
              "Community users have run Rift OS on real 64-bit Intel Celeron PCs with 4 GB of "
              "memory."),
            L("Dans une machine virtuelle en mode BIOS d'autrefois, avec 2 Go de mémoire, un "
              "processeur générique et une carte graphique simple, la clé démarre, et "
              "l'installateur s'ouvre en une vingtaine de secondes.",
              "In a virtual machine in the old BIOS mode, with 2 GB of memory, a generic "
              "processor and a plain graphics card, the stick starts, and the installer opens "
              "in about twenty seconds."),
            L("L'installateur dit alors, dès sa première page, que le processeur est ancien : "
              "certains programmes et certains jeux en demandent un plus récent. Il ne bloque "
              "pas l'installation.",
              "The installer then says, on its first page, that the processor is on the older "
              "side: some programs and some games need a newer one. It doesn't stop the "
              "install."),
        ]),
        H("tried", "Ce que j'essaie pour la V1", "What I'm trying for V1"),
        ("list", [
            L("Le démarrage en mode BIOS, jusqu'à l'installation complète.",
              "Starting in BIOS mode, all the way through a full install."),
            L("Les processeurs 64 bits anciens, comme le Core 2 Duo.",
              "Older 64-bit processors, such as the Core 2 Duo."),
            L("2 à 4 Go de mémoire.",
              "2 to 4 GB of memory."),
            L("Une carte graphique sans accélération 3D.",
              "A graphics card without 3D acceleration."),
        ]),
        limits(L("L'installation complète en mode BIOS n'a pas été refaite avec la version "
                 "actuelle : seul le démarrage jusqu'à l'installateur a été vu.",
                 "A full install in BIOS mode wasn't redone with the current version: only the "
                 "start up to the installer was seen."),
               L("Si des utilisateurs ont fait tourner Rift sur de vrais PC Intel Celeron de 4 Go, "
                 "il n'y a pas encore de mesure formelle sur un vrai PC de 2 Go. Sous 4 Go, le "
                 "bureau peut être à l'étroit : 8 Go restent conseillés.",
                 "While users have run Rift on real 4 GB Intel Celeron PCs, there are still no "
                 "formal measurements on a real 2 GB PC. Under 4 GB, the desktop may feel tight: "
                 "8 GB is still recommended."),
               L("Rift est 64 bits : un PC 32 bits, ou un processeur de 64 bits trop ancien pour "
                 "le système de base, ne peut pas le démarrer.",
                 "Rift is 64-bit: a 32-bit PC, or a 64-bit processor too old for the base "
                 "system, can't start it.")),
        H("yours", "Si vous essayez", "If you try it"),
        P("Si vous avez un PC ancien, essayez la session d'essai depuis la clé : elle ne touche "
          "pas au disque. Puis dites-moi, sur Discord ou à "
          "<a href=\"mailto:bonjour@rift.example\">bonjour@rift.example</a>, le modèle du PC, "
          "ce qui s'est passé, et le fichier <code>rift-gpu.txt</code> si l'écran est resté "
          "noir ou en basse résolution. C'est comme ça que cette page s'allongera.",
          "If you have an older PC, try the trial session from the stick: it doesn't touch the "
          "disk. Then tell me, on Discord or at "
          "<a href=\"mailto:bonjour@rift.example\">bonjour@rift.example</a>, the PC's model, "
          "what happened, and the <code>rift-gpu.txt</code> file if the screen stayed black or "
          "in low resolution. That's how this page will grow."),
    ],
}


# ---------------------------------------------------------------- Rift Insider

INSIDER = {
    "eyebrow": L("Mises à jour en avance", "Early updates"),
    "h1": L("Rift Insider", "Rift Insider"),
    "description": L("Rift Insider : les nouveautés de Rift en avance. Bêta publique est "
                     "ouverte à tous ; Bêta et Dev se demandent avec votre compte Rift.",
                     "Rift Insider: Rift's new features early. Public Beta is open to everyone; "
                     "Beta and Dev are asked for with your Rift account."),
    "lede": L("Rift Insider vous donne les nouveautés avant tout le monde, en échange de vos "
              "retours. Le choix se fait dans Paramètres, et vous pouvez revenir à Stable quand "
              "vous voulez.",
              "Rift Insider gives you new features before everyone else, in exchange for your "
              "feedback. You pick it in Settings, and you can go back to Stable whenever you "
              "want."),
    "next": "join",
    "blocks": [
        H("channels", "Les quatre canaux", "The four channels"),
        ("keys", [
            (L("Stable", "Stable"),
             L("Le canal de tout le monde, choisi d'office : des mises à jour testées.",
               "Everyone's channel, picked by default: tested updates.")),
            (L("Bêta publique", "Public Beta"),
             L("Les nouveautés quelques semaines en avance, une fois qu'elles marchent bien. "
               "Ouvert à tous, sans compte.",
               "New features a few weeks early, once they work well. Open to everyone, no "
               "account needed.")),
            (L("Bêta", "Beta"),
             L("Les nouveautés pendant qu'on les termine : attendez-vous à de petits problèmes. "
               "Réservé aux comptes Rift acceptés comme testeurs.",
               "Features while we finish them: expect small problems. For Rift accounts "
               "accepted as testers.")),
            (L("Dev", "Dev"),
             L("Chaque changement dès qu'il est fait, pour ceux qui construisent Rift. Des "
               "choses peuvent casser. Réservé aux comptes Rift acceptés pour Dev.",
               "Every change as soon as it's made, for people who build Rift. Things can "
               "break. For Rift accounts accepted for Dev.")),
        ]),
        H("join", "Comment entrer", "How to join"),
        ("steps", [
            (L("Bêta publique", "Public Beta"),
             L("Inscrivez-vous sur la page <a href=\"{p:jpublic}\">Testeur de la bêta "
               "publique</a> si vous voulez le salon Discord, puis ouvrez Paramètres › Rift "
               "Update › Rift Insider et choisissez Bêta publique. Le choix seul suffit pour "
               "recevoir les mises à jour.",
               "Sign up on the <a href=\"{p:jpublic}\">Public beta tester</a> page if you want "
               "the Discord channel, then open Settings › Rift Update › Rift Insider and pick "
               "Public Beta. Picking it is enough to get the updates.")),
            (L("Bêta ou Dev", "Beta or Dev"),
             L("Posez votre candidature sur la page <a "
               "href=\"{p:jbeta}\">Testeur de la bêta privée</a> ou <a href=\"{p:jdev}\">Testeur "
               "Dev</a>. Une personne de l'équipe la lit. Une fois acceptée, connectez ce PC à "
               "votre compte dans Paramètres › Comptes : le canal se débloque dans Rift "
               "Insider.",
               "Apply on the <a href=\"{p:jbeta}\">Beta tester</a> or <a "
               "href=\"{p:jdev}\">Beta tester Dev</a> page. A person of the team reads it. "
               "Once you're accepted, sign this PC in to your account in Settings › Accounts: "
               "the channel unlocks in Rift Insider.")),
        ]),
        H("leave", "Quitter", "Leaving"),
        P("Choisissez Stable dans Rift Insider. Rien n'est retiré de votre PC : les versions "
          "plus récentes que vous avez reçues restent jusqu'à ce que Stable les rattrape, puis "
          "elles se mettent à jour depuis Stable comme d'habitude. Revenir en arrière de force "
          "pourrait casser le système, alors Rift ne le fait pas.",
          "Pick Stable in Rift Insider. Nothing is taken off your PC: the newer versions you "
          "got stay until Stable catches up, then they update from Stable as usual. Going "
          "back by force could break the system, so Rift doesn't do it."),
        limits(L("Les canaux Bêta et Dev se débloquent d'après les badges de votre compte Rift : "
                 "sans compte connecté sur ce PC, ou sans le badge, ils restent fermés dans "
                 "Paramètres.",
                 "The Beta and Dev channels unlock from your Rift account's badges: without an "
                 "account signed in on this PC, or without the badge, they stay closed in "
                 "Settings."),
               L("Les mises à jour des canaux sont publiées au même endroit que celles de "
                 "Stable : le canal est un choix, pas un secret.",
                 "The channels' updates are published in the same place as Stable's: the "
                 "channel is a choice, not a secret.")),
    ],
}

CONTENT = {"v1": WHATSNEW, "games": GAMES, "desktops": DESKTOPS,
           "oldpcs": OLDPCS, "insider": INSIDER}
