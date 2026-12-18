"""Text of the roadmap page (tools/build_pages.py).

The list itself is tools/roadmap.json, the same file as #roadmap on the
Discord (copied here by roadmap/update.sh). FR holds the French of every
section title and item, keyed by the English without its emoji. An item
missing here stops the build: add its French, then rebuild."""

PAGE = {
    "en": {
        "title": "Roadmap",
        "nav": "Roadmap",
        "description": "What's coming to Rift OS, in order: what's done, what's being "
                       "built and what's planned.",
        "lede": "What's next for Rift OS. Ideas from the community come first: share "
                "yours in #ideas on <a href=\"{discord}\" rel=\"noopener\">our Discord</a>.",
        "same": "The #roadmap channel on the Discord has the same list.",
        "legend": "Legend",
        "count": "{done} of {total} done",
    },
    "fr": {
        "title": "Feuille de route",
        "nav": "Feuille de route",
        "description": "Ce qui s'en vient pour Rift OS, dans l'ordre : ce qui est fait, "
                       "ce qui est en cours et ce qui est prévu.",
        "lede": "La suite pour Rift OS. Les idées de la communauté passent en premier : "
                "proposez les vôtres dans #ideas sur <a href=\"{discord}\" "
                "rel=\"noopener\">notre Discord</a>.",
        "same": "Le salon #roadmap du Discord a la même liste.",
        "legend": "Légende",
        "count": "Fait : {done} sur {total}",
    },
}

STATES = {
    "en": {"done": "Done", "doing": "In progress", "planned": "Planned"},
    "fr": {"done": "Fait", "doing": "En cours", "planned": "Prévu"},
}

# Items the site words its own way: the site names no other system, even
# where the Discord does. English and French.
RENAMED = {
    "Arch edition, kept in sync with the Ubuntu edition":
        ("A second edition with rolling updates, kept in sync with the main one",
         "Une deuxième édition en mise à jour continue, synchronisée avec la principale"),
    "Android apps":
        ("Phone apps on your PC", "Les applis de téléphone sur votre PC"),
    "Faster Ubuntu updates everywhere: your country's server first, others as backup":
        ("Faster system updates everywhere: your country's server first, others as backup",
         "Des mises à jour du système plus rapides partout : le serveur de votre pays "
         "d'abord, les autres en secours"),
    "Rift kernel only (Ubuntu's kernel removed)":
        ("Rift kernel only (the stock kernel is removed)",
         "Seulement le noyau Rift (le noyau d'origine est retiré)"),
}

FR = {
    # section titles; \u00a0 keeps « » on the line of their words
    "Recently done": "Fait récemment",
    "V1 Beta 1 · out November 19": "V1 Bêta 1 · sortie le 19 novembre",
    "V1 Beta 2 (next big update)": "V1 Bêta 2 (la prochaine grosse mise à jour)",
    "V1 Beta 2 · out November 21": "V1 Bêta 2 · sortie le 21 novembre",
    "V1 final": "V1 finale",
    "V1 · end of November": "V1 · fin novembre",
    "Rift Team panel: the team adds someone by hand (no application needed), gives or removes roles, including an admin role, and links a member's Rift account later": "Panneau de l'équipe Rift : l'équipe ajoute quelqu'un à la main (sans candidature), donne ou retire des rôles, dont un rôle admin, et relie plus tard le compte Rift d'un membre",
    "Fix: TikTok LIVE Studio (Windows app) shows a black window, and screen capture sees every screen": "Correctif : TikTok LIVE Studio (programme Windows) affiche une fenêtre noire, et la capture d'écran voit tous les écrans",
    "Fix: the built-in microphone array of Intel laptops sounds clean, like on Windows": "Correctif : le réseau de micros intégré des portables Intel a un son propre, comme sous Windows",
    "Rift account: a short wait between two sign-in codes by email, so they never land in spam": "Compte Rift : un court délai entre deux codes de connexion par courriel, pour qu'ils n'arrivent jamais dans les indésirables",
    "Fix: Start comes back on the taskbar after \"Show Alternatives\" and back": "Correctif : Démarrer revient sur la barre des tâches après « Afficher les alternatives » et retour",
    "Fix: the NVIDIA driver is offered and installs from Settings on the Rift kernel": "Correctif : le pilote NVIDIA est proposé et s'installe depuis les Paramètres sur le noyau Rift",
    "Fix: File Explorer shows the PC's internal drives as drives, not as USB keys, and no longer lists a \"root\" entry": "Correctif : l'Explorateur de fichiers affiche les disques internes du PC comme des disques, plus comme des clés USB, et n'affiche plus d'entrée « root »",
    "Fix: the Home folder in File Explorer opens right away, without lag": "Correctif : le dossier Accueil de l'Explorateur de fichiers s'ouvre tout de suite, sans ralentir",
    "Fix: File Explorer keeps showing your network drives (NAS) when they are idle, and never freezes on them": "Correctif : l'Explorateur de fichiers garde vos lecteurs réseau (NAS) affichés quand ils sont au repos, et ne fige plus jamais dessus",
    "Fix: the sign-in screen waits for the graphics driver, so some AMD PCs no longer get a black sign-in screen or desktop": "Correctif : l'écran de connexion attend le pilote graphique, et certains PC AMD n'ont plus d'écran de connexion ou de bureau noir",
    "Fix: your saved passwords keep opening after you change your sign-in password in Settings": "Correctif : vos mots de passe enregistrés s'ouvrent toujours après un changement de mot de passe de connexion dans les Paramètres",
    "Fix: Windows games start on older graphics cards that can't run DirectX on Vulkan, using the OpenGL path instead": "Correctif : les jeux Windows démarrent sur les cartes graphiques plus anciennes qui ne gèrent pas DirectX sur Vulkan, en passant par OpenGL",
    "Fix: the terminal no longer crashes or loses lines when you scroll up": "Correctif : le terminal ne plante plus et ne perd plus de lignes quand on remonte",
    "Temporary files cleaned up on their own and smartly, so the disk never fills up": "Les fichiers temporaires nettoyés tout seuls, intelligemment, pour que le disque ne se remplisse jamais",
    "Fix: App Installer opens downloaded .deb packages (like OpenCode's) instead of saying it can't open the file": "Correctif : l'Installateur d'applications ouvre les paquets .deb téléchargés (comme celui d'OpenCode) au lieu de dire qu'il ne peut pas ouvrir le fichier",
    "Store: apps that also come as a .deb package (like OpenCode) install from it with automatic updates, not only from Flathub": "Store : les applis qui existent aussi en paquet .deb (comme OpenCode) s'installent depuis ce paquet avec les mises à jour automatiques, pas seulement depuis Flathub",
    "Fix: messages in Windows programs' file windows are shown in full, not cut off": "Correctif : les messages des fenêtres de fichiers des programmes Windows s'affichent en entier, sans être coupés",
    "SPICE (to view virtual machines) works out of the box, nothing to set up": "SPICE (pour afficher les machines virtuelles) marche tout de suite, sans rien configurer",
    "Fix: Rift starts with the right display in virtual machines": "Correctif : Rift démarre avec le bon affichage dans les machines virtuelles",
    "A real Rift error screen instead of the text-only blue screen": "Un vrai écran d'erreur Rift au lieu de l'écran bleu en texte seulement",
    "Secure Boot: Rift's key enrolled easily and automatically, no commands to type": "Secure Boot : la clé de Rift enregistrée facilement et automatiquement, sans commande à taper",
    "Fix: the Devices page of the Rift account shows the version of Rift each PC really runs, kept up to date": "Correctif : la page Appareils du compte Rift affiche la version de Rift que chaque PC utilise vraiment, tenue à jour",
    "Rift WinLayer: the first program opens fast after install, and installers no longer show an old-style gray window": "Rift WinLayer : le premier programme s'ouvre vite après l'installation, et les installateurs n'affichent plus de vieille fenêtre grise",
    "Rift WinLayer: programs that need the original .NET Framework or Edge's WebView2 start too": "Rift WinLayer : les programmes qui ont besoin du .NET Framework d'origine ou de WebView2 d'Edge démarrent aussi",
    "An immutable edition: the whole system checked at every start (dm-verity), with updates that switch in one go": "Une édition immuable : tout le système vérifié à chaque démarrage (dm-verity), avec des mises à jour qui basculent d'un coup",
    "Verified boot: the kernel, its startup files and its boot options in one image signed with Rift's key (UKI), so the PC refuses to start anything that was changed": "Démarrage vérifié : le noyau, ses fichiers de démarrage et ses options réunis dans une seule image signée avec la clé de Rift (UKI), pour que le PC refuse de démarrer ce qui a été modifié",
    "A new website: a simpler, hand-made look with one real screenshot on the home page, an honest \"Is Rift for you?\" part, and full documentation with a sidebar and search (install, updates, games, Windows programs, help)": "Un nouveau site : un style plus simple et fait main avec une vraie capture sur l'accueil, une partie honnête « Rift est-il fait pour vous ? », et une documentation complète avec menu latéral et recherche (installation, mises à jour, jeux, programmes Windows, aide)",
    "Rift's own code forge (Forgejo) for all the source code, with issues and pull requests; GitHub, Codeberg and GitLab stay as mirrors": "Une forge de code à Rift (Forgejo) pour tout le code source, avec tickets et pull requests ; GitHub, Codeberg et GitLab restent des miroirs",
    "Rift Setup: the slides shown during the install use the new screenshots of the real system, the same as the website": "Rift Setup : les diapos affichées pendant l'installation utilisent les nouvelles captures du vrai système, les mêmes que sur le site",
    "Fix: choosing a file from a browser or an app (\"Select file\") opens Rift's File Explorer without turning the window behind it grey": "Correctif : choisir un fichier depuis un navigateur ou une appli (« Choisir un fichier ») ouvre l'Explorateur de fichiers de Rift sans rendre grise la fenêtre derrière",
    "Fix: Open and Save windows show your files in Home again instead of \"Loading canceled\"": "Correctif : les fenêtres Ouvrir et Enregistrer affichent de nouveau vos fichiers dans Accueil au lieu de « Loading canceled »",
    "Donations through Open Collective: the money goes to the project (servers, domains, development tools, test hardware), never to one person, with a public ledger": "Dons par Open Collective : l'argent va au projet (serveurs, domaines, outils de développement, matériel de test), jamais à une personne, avec un registre public",
    "Already out on the Dev and Beta channels: 35 fixes and community ideas (File Explorer, sign-in screen, Secure Boot, NVIDIA drivers, Bluetooth, Windows apps, Welcome app...), each one listed in #release-notes": "Déjà sortis sur les canaux Dev et Beta : 35 correctifs et idées de la communauté (Explorateur de fichiers, écran de connexion, Secure Boot, pilotes NVIDIA, Bluetooth, applis Windows, app de bienvenue...), chacun détaillé dans #release-notes",
    "Rift OS 1.0 is out, with the 1.0.1 and 1.0.2 updates: everything it brought is in #release-notes and on rift.example/en/whats-new": "Rift OS 1.0 est sortie, avec les mises à jour 1.0.1 et 1.0.2 : tout ce qu'elle apporte est dans #release-notes et sur rift.example/nouveautes",
    "Fix: choosing Indonesian (or any language Rift does not translate yet) no longer breaks the sign-in screen": "Correctif : choisir l'indonésien (ou toute langue que Rift ne traduit pas encore) ne casse plus l'écran de connexion",
    "Fix: Bluetooth devices with no screen or code (adapters, headphones) pair without asking for a PIN or saying the code does not match": "Correctif : les appareils Bluetooth sans écran ni code (adaptateurs, écouteurs) s'appairent sans demander de code PIN ni dire que le code ne correspond pas",
    "Fix: Windows apps from the Store are checked after install, so a missing file (like FL Studio's \"QuickFontCache DLL not found\") is caught and repaired by itself, for every app": "Correctif : les applis Windows du Store sont vérifiées après l'installation, pour qu'un fichier manquant (comme « QuickFontCache DLL not found » de FL Studio) soit repéré et réparé tout seul, pour chaque appli",
    "FL Studio runs great on Rift: tested in the lab, its own recipe, low latency, and Open in the Store launches FL Studio itself, not one of its plugins": "FL Studio tourne super bien sur Rift : testé au labo, sa propre recette, faible latence, et Ouvrir dans le Store lance FL Studio lui-même, pas un de ses plugins",
    "Rift ASIO: low-latency audio for music apps like FL Studio, through PipeWire": "Rift ASIO : un son à faible latence pour les logiciels de musique comme FL Studio, grâce à PipeWire",
    "Fix: a Windows program installed by double-click always shows up in Start and as installed in the Store, even if the PC went to sleep or was turned off during setup, and its space is never lost": "Correctif : un programme Windows installé par double-clic apparaît toujours dans Démarrer et comme installé dans le Store, même si le PC s'est mis en veille ou a été éteint pendant l'installation, et son espace n'est jamais perdu",
    "V1.3 · December": "V1.3 · décembre",
    "Rift WinLayer: the common Windows parts (COM, controls, Explorer pieces) rewritten by Rift, app by app from the lab's list": "Rift WinLayer : les parties communes de Windows (COM, contrôles, morceaux de l'Explorateur) réécrites par Rift, appli par appli d'après la liste du labo",
    "Rift WinLayer: Direct3D 9, 10 and 11 games on Rift's own engine, and a published list of real apps tested and compared": "Rift WinLayer : des jeux Direct3D 9, 10 et 11 sur le moteur de Rift, et une liste publiée de vraies applis testées et comparées",
    "Rift WinLayer engine: real console tools, the registry and small apps without the heavy Windows parts run on Rift's own engine (experimental)": "Moteur de Rift WinLayer : de vrais outils en console, le registre et de petites applis sans les grosses parties de Windows tournent sur le moteur de Rift (expérimental)",
    "Rift WinLayer tuned for Rift: the Rift kernel's speedups, lab-tested recipes sent to every Rift PC, and graphics drivers already in place": "Rift WinLayer taillé pour Rift : les accélérations du noyau Rift, des recettes testées au labo envoyées à chaque PC Rift, et les pilotes graphiques déjà en place",
    "Rift WinLayer engine: new parts built by Rift on the ReactOS foundation take over step by step, first for console tools and small apps": "Moteur de Rift WinLayer : de nouvelles parties construites par Rift sur la base de ReactOS prennent le relais petit à petit, d'abord pour les outils en console et les petites applis",
    "An automated lab that installs and tests Windows apps on its own, compares them with Windows and fixes what breaks": "Un labo automatique qui installe et teste les applis Windows tout seul, les compare à Windows et corrige ce qui casse",
    "Rift WinLayer: Rift's Windows layer, faster with ntsync, a ready recipe for each tested app (components installed by themselves), and a diagnosis that suggests a fix when an app crashes": "Rift WinLayer : la couche Windows de Rift, plus rapide avec ntsync, une recette prête pour chaque appli testée (composants installés d'eux-mêmes), et un diagnostic qui propose une solution quand une appli plante",
    "Rift Wine: faster with ntsync and the best Proton, GE and Staging patches, a ready recipe for each tested app (components installed by themselves), and a diagnosis that suggests a fix when an app crashes": "Rift Wine : plus rapide avec ntsync et les meilleurs correctifs de Proton, GE et Staging, une recette prête pour chaque appli testée (composants installés d'eux-mêmes), et un diagnostic qui propose une solution quand une appli plante",
    "Windows programs: a Rift window with a progress bar when one gets ready, showing each step live (preparing, installing, setting up) instead of a single notification": "Programmes Windows : une fenêtre Rift avec une barre de progression quand un programme se prépare, qui montre chaque étape en direct (préparation, installation, configuration) au lieu d'une seule notification",
    "Fix for the sign-in screen that shows only its background on some PCs (it still works when you type your password)": "Correctif pour l'écran de connexion qui n'affiche que son fond sur certains PC (il fonctionne quand même quand on tape son mot de passe)",
    "Community idea: DankMaterialShell (DMS) as a one-click setup for Hyprland, and for niri and MangoWC once Rift offers them": "Idée de la communauté : DankMaterialShell (DMS) comme configuration en un clic pour Hyprland, et pour niri et MangoWC quand Rift les proposera",
    "Community idea: Horizon (Minecraft Java rewritten in Rust, faster) in the Store, with Game Mode while you play": "Idée de la communauté : Horizon (Minecraft Java réécrit en Rust, plus rapide) dans le Store, avec le mode Jeu pendant la partie",
    "A Team page on the website: everyone accepted into the Rift team shows up on their own, grouped by role (team, developers, translators, contributors, testers), with their Discord name and picture, or their Rift account's picture": "Une page Équipe sur le site : chaque personne acceptée dans l'équipe Rift y apparaît d'elle-même, par rôle (équipe, développeurs, traducteurs, contributeurs, testeurs), avec son nom et sa photo Discord, ou la photo de son compte Rift",
    "Join the team: links to your past work in the form, a starting trust score that grows with your work, emails at each step, and accepting someone gives their Discord role": "Rejoindre l'équipe : des liens vers vos travaux dans le formulaire, un score de confiance de départ qui monte avec votre travail, un courriel à chaque étape, et accepter quelqu'un lui donne son rôle Discord",
    "Join the team: access step by step as the trust score grows (a safe test mirror, GitHub, the server mirror), and new developers' changes go to the Dev channel for testers": "Rejoindre l'équipe : les accès s'ouvrent petit à petit selon le score de confiance (un miroir de test sans danger, GitHub, le miroir du serveur), et les changements des nouveaux développeurs vont dans le canal Dev pour les testeurs",
    "Rift Team: roadmap tasks offered to each member by skill, with Accept and Decline buttons": "Rift Team : les tâches de la feuille de route proposées à chaque membre selon ses compétences, avec des boutons Accepter et Refuser",
    "Rift Team panel: new moderators and team members start on probation, then get full access and sign in with their Rift account; people already in the team are added and told by private message": "Panneau Rift Team : les nouveaux modérateurs et membres de l'équipe commencent en probation, puis reçoivent l'accès complet et se connectent avec leur compte Rift ; les membres déjà dans l'équipe sont ajoutés et prévenus par message privé",
    "Rift Team panel: new moderators and team members start on probation, then get full access and their own staff key by email (Rift account plus key to sign in); people already in the team are added and told by private message": "Panneau Rift Team : les nouveaux modérateurs et membres commencent en probation, puis reçoivent l'accès complet et leur propre clé staff par courriel (compte Rift plus clé pour se connecter) ; les membres déjà dans l'équipe sont ajoutés et prévenus par message privé",
    "Join the team: links to your past work in the form, a starting trust score that grows with your work, emails at each step; accepting someone gives their Discord role, then access step by step (a safe test mirror, GitHub, the server mirror), and new developers' changes go to the Dev channel for testers": "Rejoindre l'équipe : des liens vers vos travaux dans le formulaire, un score de confiance de départ qui monte avec votre travail, un courriel à chaque étape ; accepter quelqu'un donne son rôle Discord, puis ses accès petit à petit (un miroir de test sans danger, GitHub, le miroir du serveur), et les changements des nouveaux développeurs vont dans le canal Dev pour les testeurs",
    "Rift Community complete, built on Matrix: end-to-end encryption everywhere (your Rift account handles the keys), images and videos, private messages, the same channels as the Discord server and support tickets, a layout like Discord's with older messages as you scroll, who's online and a status (online, idle, do not disturb, invisible), your Rift profile picture, its own right-click menu, bots and commands with Rift Assistant answering, staff tools, then it replaces the Discord server": "Rift Community complet, basé sur Matrix : chiffrement de bout en bout partout (votre compte Rift gère les clés), images et vidéos, messages privés, les mêmes salons que le serveur Discord et des tickets d'aide, une disposition comme Discord avec les anciens messages en remontant, qui est en ligne et un statut (en ligne, inactif, ne pas déranger, invisible), la photo de profil de votre compte Rift, son propre menu du clic droit, des bots et des commandes avec Rift Assistant qui répond, des outils pour le staff, puis il remplace le serveur Discord",
    "Join the team: people already in the team (accepted on the website or on Discord) are added to the new system and told by private message": "Rejoindre l'équipe : les personnes déjà dans l'équipe (acceptées sur le site ou sur Discord) sont ajoutées au nouveau système et prévenues par message privé",
    "Join the team: changes from new developers, once built and tested, go to the Dev channel of Rift Insider so testers can try them": "Rejoindre l'équipe : les changements des nouveaux développeurs, une fois construits et testés, vont dans le canal Dev de Rift Insider pour que les testeurs les essaient",
    "Join the team: a starting trust score from what you write in the form, then it grows with your work": "Rejoindre l'équipe : un score de confiance de départ selon ce que vous écrivez dans le formulaire, qui monte ensuite avec votre travail",
    "Join the team: the form takes links to your past work (GitHub, projects, translations) to show what you've collaborated on": "Rejoindre l'équipe : le formulaire accepte des liens vers vos travaux (GitHub, projets, traductions) pour montrer ce à quoi vous avez collaboré",
    "Rift Team panel: new moderators and team members start on probation with a trust score, then get full access, their Discord role and their own staff key by email (sign in with your Rift account plus your key)": "Panneau Rift Team : les nouveaux modérateurs et membres de l'équipe commencent en probation avec un score de confiance, puis reçoivent l'accès complet, leur rôle Discord et leur propre clé staff par courriel (connexion avec votre compte Rift plus votre clé)",
    "Join the team: accepting someone gives their Discord role, then access step by step (a safe test mirror, GitHub, the server mirror) as their trust score grows, with an email at each step": "Rejoindre l'équipe : accepter quelqu'un lui donne son rôle Discord, puis ses accès petit à petit (un miroir de test sans danger, GitHub, le miroir du serveur) selon son score de confiance, avec un courriel à chaque étape",
    "Community idea: app icons closer to the Windows 11 look, drawn by Rift": "Idée de la communauté : des icônes d'applis plus proches du style de Windows 11, dessinées par Rift",
    "Community idea: a lock screen you can customize (picture, clock, what it shows)": "Idée de la communauté : un écran de verrouillage personnalisable (image, horloge, ce qu'il affiche)",
    "Community idea: more blur, like Windows' acrylic, on the taskbar, Start, menus and panels": "Idée de la communauté : plus de flou, comme l'acrylique de Windows, sur la barre des tâches, Démarrer, les menus et les panneaux",
    "Community idea: bigger icons in Start, with a size setting": "Idée de la communauté : de plus grandes icônes dans Démarrer, avec un réglage de taille",
    "Taskbars on several screens show the same apps in the same order": "Les barres des tâches de plusieurs écrans montrent les mêmes applis dans le même ordre",
    "Rift Community: who's online in the member list, and a status like Discord's: online, idle, do not disturb, invisible": "Rift Community : qui est en ligne dans la liste des membres, et un statut comme Discord : en ligne, inactif, ne pas déranger, invisible",
    "Rift Community built on Matrix: your Rift account handles the encryption keys and their backup, nothing to set up": "Rift Community basé sur Matrix : votre compte Rift s'occupe des clés de chiffrement et de leur sauvegarde, rien à configurer",
    "Rift Community: your Rift account's profile picture in the chat, with settings like Discord's (show it or not)": "Rift Community : la photo de profil de votre compte Rift dans le chat, avec des réglages comme Discord (l'afficher ou non)",
    "Rift Community: its own right-click menu (reply, react, edit, copy text or link, report) instead of the web browser's": "Rift Community : son propre menu du clic droit (répondre, réagir, modifier, copier le texte ou le lien, signaler) au lieu de celui du navigateur web",
    "Join the team: emails from the staff panel (application received, accepted or not, a reply written by staff for each application)": "Rejoindre l'équipe : des courriels depuis le panneau du staff (candidature reçue, acceptée ou non, une réponse écrite par le staff pour chaque candidature)",
    "Rift Community: end-to-end encryption everywhere, private messages and channels (only the people in the conversation can read it, not even Rift's server)": "Rift Community : chiffrement de bout en bout partout, messages privés et salons (seules les personnes de la conversation peuvent lire, pas même le serveur de Rift)",
    "V1.1 · early December": "V1.1 · début décembre",
    "V1.2 · December 11–12": "V1.2 · 11-12 décembre",
    "Later": "Plus tard",
    "V1.2 · December": "V1.2 · décembre",
    "Rift Community: bots and commands like RivenBot (welcome, roles, polls, levels) and Rift Assistant answering in the chat": "Rift Community : des bots et des commandes comme RivenBot (bienvenue, rôles, sondages, niveaux) et Rift Assistant qui répond dans le chat",
    "Fix for apps that crash on start (Qoder and other Electron apps)": "Correctif des applis qui plantent au démarrage (Qoder et autres applis Electron)",
    "Wi-Fi password box keeps the cursor while networks refresh": "La case du mot de passe Wi-Fi garde le curseur pendant le rafraîchissement des réseaux",
    "File Explorer opens right away, even when a network drive is out of reach": "L'Explorateur s'ouvre tout de suite, même si un disque réseau est injoignable",
    "Windows programs page lists the ones installed from the Store": "La page Programmes Windows liste aussi ceux installés depuis le Store",
    "Smoother Hyprland": "Hyprland sans saccades",
    "Unneeded services removed and global optimizations, for a lighter and more stable Rift": "Services inutiles retirés et optimisations globales, pour un Rift plus léger et plus stable",
    "WireGuard VPN in one click: import a file, turn it on from Quick Settings": "VPN WireGuard en un clic : importer un fichier, l'activer depuis les Paramètres rapides",
    "Info Center opens Rift's Task Manager and looks like Rift": "Le Centre d'informations ouvre le Gestionnaire des tâches de Rift et prend le style Rift",
    "Budgie desktop as another choice": "Le bureau Budgie comme autre choix",
    "V1 Beta 4": "V1 Bêta 4",
    "V1 Beta 3": "V1 Bêta 3",
    "Every language: all of Rift translated": "Toutes les langues : tout Rift traduit",
    "Rift Community: older messages load as you scroll up, and a layout like Discord's (channel categories, member list with roles, unread markers)": "Rift Community : les anciens messages se chargent en remontant, et une disposition comme Discord (catégories de salons, liste des membres avec leurs rôles, messages non lus)",
    "Welcome app after install: quick setup (drivers, updates, apps, Rift account, look) and where to get help": "Appli de bienvenue après l'installation : réglages rapides (pilotes, mises à jour, applis, compte Rift, apparence) et où trouver de l'aide",
    "Taskbar: a transparency slider and an apps-only taskbar": "Barre des tâches : un curseur de transparence et une barre avec seulement les applis",
    "Rift Community: the same channels as the Discord server, set up for you, and support tickets": "Rift Community : les mêmes salons que le serveur Discord, déjà en place, et des tickets d'aide",
    "Forgot your password? Reset it from the sign-in screen, with a recovery key made in Setup or with your Rift account": "Mot de passe oublié ? Réinitialisez-le depuis l'écran de connexion, avec une clé de récupération créée dans l'installation ou avec votre compte Rift",
    "Complete Windows bridge: Windows programs see your drives, printers, network and ports": "Pont Windows complet : les programmes Windows voient vos disques, imprimantes, réseau et ports",
    "Rift Proton built on GE-Proton, with per-game fixes from Rift Update": "Rift Proton construit sur GE-Proton, avec des correctifs par jeu livrés par Rift Update",
    "Rift in Spanish, German, Brazilian Portuguese and Italian": "Rift en espagnol, allemand, portugais du Brésil et italien",
    "Rift Community: Rift's own chat on the website and in Rift OS, with your Rift account, friends, roles, moderation, images and videos, private messages and staff tools, then it replaces the Discord server":
        "Rift Community : le chat de Rift, sur le site et dans Rift OS, avec votre compte Rift, les amis, les rôles, la modération, les images et vidéos, les messages privés et les outils du staff, puis il remplace le serveur Discord",
    "The V1 website, with fresh screenshots of the real system":
        "Le site de la V1, avec de nouvelles captures du vrai système",
    "Website refresh: a cleaner, more professional look and more pages":
        "Site refait : un style plus soigné et plus professionnel, et plus de pages",
    "New Rift logo everywhere: system, installer, website, Discord":
        "Nouveau logo de Rift partout : système, installateur, site, Discord",
    "New boot animation with the new logo": "Nouvelle animation de démarrage avec le nouveau logo",
    "V1 Beta 3 · next week": "V1 Bêta 3 · la semaine prochaine",
    "Steam sees your other drives": "Steam voit vos autres disques",
    "Same low RAM use at idle on every PC (about 850 MB), even with lots of RAM":
        "La même faible RAM au repos sur tous les PC (environ 850 Mo), même avec beaucoup de RAM",
    "V1 Beta 1 (Nov 19): faster boot, AMD and NVIDIA panels, Clock app, bigger Store, new installer, Try Rift":
        "V1 Bêta 1 (19 novembre) : démarrage plus rapide, panneaux AMD et NVIDIA, appli Horloge, Store plus grand, nouvel installateur, Essayer Rift",
    "V2": "V2",
    "V3": "V3",
    "V4": "V4",

    # recently done
    "New download (Nov 18) with all the latest fixes built in":
        "Nouveau téléchargement (18 novembre) avec tous les derniers correctifs inclus",
    "New download (Nov 21): 1.0 Beta Sundog, with all the latest fixes built in":
        "Nouveau téléchargement (21 novembre) : 1.0 Bêta Sundog, avec tous les derniers correctifs inclus",
    "Join the team: apply in #join-the-team":
        "Rejoindre l'équipe : postulez dans #join-the-team",
    "Automatic graphics fallback for older cards (more fixes for some AMD cards still coming)":
        "Affichage de secours automatique pour les cartes graphiques plus anciennes "
        "(d'autres correctifs arrivent pour certaines cartes AMD)",
    "Simpler updates: no extra \"Install now\" step, apps reopen by themselves":
        "Mises à jour plus simples : plus d'étape «\u00a0Install now\u00a0», les applis se rouvrent "
        "toutes seules",
    "USB drives in This PC, opened in one click":
        "Les clés USB dans Ce PC, ouvertes en un clic",
    "Apps open at their own size, minimize animation into the taskbar":
        "Les applis s'ouvrent à leur propre taille, et la réduction s'anime vers la barre "
        "des tâches",
    "No more freeze when plugging in a second screen":
        "Plus de gel quand on branche un deuxième écran",

    # V1 Beta 1
    "A much faster boot": "Un démarrage beaucoup plus rapide",
    "NVIDIA and AMD control panels (fans, power, profiles)":
        "Panneaux de contrôle NVIDIA et AMD (ventilateurs, alimentation, profils)",
    "Better File Explorer and smoother mouse scrolling everywhere":
        "Un meilleur Explorateur de fichiers et un défilement à la souris plus doux partout",
    "Many more settings like Windows 11, with a transparency switch":
        "Beaucoup plus de réglages comme dans Windows 11, avec un bouton pour la transparence",
    "New Clock app: alarms, timer, stopwatch, world clocks":
        "Nouvelle appli Horloge : alarmes, minuteur, chronomètre, horloges du monde",
    "Windows apps work out of the box, plus better support for Windows apps and games":
        "Les applis Windows marchent dès l'installation, et les applis et jeux Windows sont "
        "mieux pris en charge",
    "Bigger Store, with Steam and Heroic built in":
        "Un Store plus grand, avec Steam et Heroic inclus",
    "Pinned web apps keep their real icon":
        "Les applis web épinglées gardent leur vraie icône",
    "New installer: dual boot next to Windows or another Linux, resize partitions, "
    "better Wi-Fi page":
        "Nouvel installateur : double démarrage à côté de Windows ou d'un autre Linux, "
        "partitions redimensionnables, meilleure page Wi-Fi",
    "Cleaner, more reliable Rift Update": "Rift Update plus clair et plus fiable",
    "\"Try Rift\" mode: use Rift from the USB stick without installing":
        "Mode «\u00a0Essayer Rift\u00a0» : utilisez Rift depuis la clé USB, sans l'installer",
    "Store reviews and ratings": "Avis et notes dans le Store",
    "Switch to Rift from another system and keep your files":
        "Passez à Rift depuis un autre système en gardant vos fichiers",

    # V1 Beta 2
    "Windows-style window animations, maximize and snap":
        "Des animations de fenêtres comme dans Windows, pour l'agrandissement et l'ancrage aussi",
    "TikTok LIVE Studio and Affinity in the Store, FL Studio settings checked":
        "TikTok LIVE Studio et Affinity dans le Store, réglages de FL Studio vérifiés",
    "Game mode that turns on by itself while you play":
        "Un mode jeu qui s'active tout seul pendant que vous jouez",
    "Community Store requests: rekordbox and Mixxx":
        "Demandes de la communauté pour le Store : rekordbox et Mixxx",
    "14 more Windows apps in the Store, each one tested":
        "14 applis Windows de plus dans le Store, chacune essayée",
    "Windows bridge: copy your files, wallpaper and favorites from Windows":
        "Pont Windows : copiez vos fichiers, votre fond d'écran et vos favoris depuis Windows",
    "Clock: opens from the taskbar clock, and alarms wake the PC from sleep when it can":
        "Horloge : s'ouvre depuis l'horloge de la barre des tâches, et les alarmes sortent le PC de la veille quand il le permet",
    "Your files from Windows offered right after Setup":
        "Vos fichiers de Windows proposés juste après l'installation",
    "40+ popular Windows apps in the Store, each one tested, and \"Optimized for Rift\" badges":
        "Plus de 40 applis Windows populaires dans le Store, chacune essayée, avec le badge « Optimisé pour Rift »",
    "Complete Windows bridge: share drivers and settings with Windows":
        "Pont Windows complet : partager pilotes et réglages avec Windows",
    "Choose KDE or Hyprland during installation":
        "Choisir KDE ou Hyprland pendant l'installation",
    "Windows 10 look option": "Option pour l'apparence de Windows 10",
    "A real Windows 10 Start menu": "Un vrai menu Démarrer de Windows 10",
    "Windows-style window animations and snap previews":
        "Des animations de fenêtres comme dans Windows, et les aperçus d'ancrage",
    "FL Studio, TikTok LIVE Studio and Affinity, \"Optimized for Rift\" once tested":
        "FL Studio, TikTok LIVE Studio et Affinity, «\u00a0Optimisé pour Rift\u00a0» une fois testés",
    "Import your files from Windows": "Importer vos fichiers depuis Windows",
    "Install guide and keyboard support for Intel/AMD Chromebooks":
        "Guide d'installation et prise en charge du clavier pour les Chromebook Intel et AMD",
    "Fix for older AMD cards (RX 400/500) stuck on a black screen or low resolution":
        "Correctif pour les cartes AMD plus anciennes (RX 400/500) bloquées sur un écran noir "
        "ou en basse résolution",
    "Game performance: higher FPS and an advanced game mode":
        "Performances en jeu : plus d'images par seconde et un mode jeu avancé",
    "New Rift kernel: CachyOS and XanMod patches plus Rift's own tuning":
        "Nouveau noyau Rift : les correctifs de CachyOS et XanMod, plus les réglages de Rift",
    "Ready for Easy Anti-Cheat v2 (Fortnite): Rift's kernel key sent to Epic":
        "Prêt pour Easy Anti-Cheat v2 (Fortnite) : la clé du noyau Rift envoyée à Epic",
    "Lower RAM use at idle: 600–700 MB":
        "Moins de mémoire utilisée au repos : 600 à 700 Mo",
    "Ready-made virtual machine images": "Des images de machine virtuelle prêtes à l'emploi",
    "Community Store requests: Quadra, rekordbox and Mixxx":
        "Demandes de la communauté pour le Store : Quadra, rekordbox et Mixxx",
    "40+ popular Windows apps in the Store, each one tested":
        "Plus de 40 applis Windows populaires dans le Store, chacune testée",
    "Windows apps install silently with a real progress bar, start to finish":
        "Les applis Windows s'installent sans fenêtres à cliquer, avec une vraie barre de "
        "progression du début à la fin",
    "Complete Windows bridge: share drivers, files and settings with Windows":
        "Un vrai pont avec Windows : partagez pilotes, fichiers et réglages avec Windows",

    # V1 final
    "Final polish and fixes from both betas":
        "Dernières finitions et correctifs venus des deux bêtas",
    "New website, with fresh screenshots of the real system":
        "Nouveau site, avec de nouvelles captures du vrai système",
    "More languages": "Plus de langues",
    "Rift Assistant updated, on Discord and the website":
        "Assistant Rift mis à jour, sur Discord et sur le site",
    "Works on older PCs too (legacy BIOS, older processors like Core 2 Duo, 2–4 GB RAM)":
        "Marche aussi sur les PC plus anciens (BIOS ancien, processeurs plus vieux comme les Core 2 Duo, 2 à 4 Go de "
        "mémoire)",
    "Legal pages and FAQ": "Pages légales et foire aux questions",
    "New ISO for everyone": "Une nouvelle image ISO pour tout le monde",

    # V2
    "Rift account: your settings follow you to every PC":
        "Compte Rift : vos réglages vous suivent sur tous vos PC",
    "ARM PCs": "Les PC ARM",
    "Spanish, German, Portuguese and Italian": "Espagnol, allemand, portugais et italien",
    "Fingerprint readers": "Les lecteurs d'empreintes digitales",
    'More hardware works out of the box: Realtek and other Wi-Fi, webcam and sound drivers installed on their own when a device needs them':
        'Plus de matériel fonctionne tout de suite : les pilotes Wi-Fi, webcam et son de Realtek et d\'autres s\'installent tout seuls quand un appareil en a besoin',
    'More desktops to choose from: GNOME and niri, with a Windows look':
        'Plus de bureaux au choix : GNOME et niri, avec un look Windows',
    'Quick fixes (Nov 21): Steam and Heroic .deb install again, cleaner Game Mode list, Hyprland fixed (one taskbar on every screen, full screen, no wallet popup)':
        'Correctifs rapides (21 nov.) : les .deb de Steam et Heroic s\'installent de nouveau, liste du mode jeu épurée, Hyprland corrigé (une barre des tâches sur chaque écran, plein écran, plus de fenêtre du portefeuille)',
    'Printers & scanners page and a Scan app, plus longer laptop battery life':
        'Page Imprimantes et scanners et une appli de numérisation, plus d\'autonomie sur les portables',
    'Urgent fixes (Nov 20): full NVIDIA game speed, updates never stop halfway':
        'Correctifs urgents (20 nov.) : pleine vitesse en jeu sur NVIDIA, les mises à jour ne s\'arrêtent plus à moitié',
    'New install: start in Try Rift with an Install icon, full-screen Setup, English boot menu, Setup fixes':
        'Nouvelle installation : on démarre dans Essayer Rift avec une icône Installer, installateur en plein écran, menu de la clé en anglais, correctifs de l\'installateur',
    'Store apps you have move from Flatpak to APT once, nothing lost':
        'Vos applis du Store passent de Flatpak à APT une seule fois, sans rien perdre',
    'USB copies show the real speed, with close and minimize buttons':
        'Les copies vers une clé USB montrent la vraie vitesse, avec boutons fermer et réduire',
    'Customize Hyprland your way: your own settings file, simple instructions, never overwritten':
        'Personnaliser Hyprland à votre façon : votre propre fichier de réglages, des instructions simples, jamais écrasé',
    'Developer options and remote web page':
        'Options pour développeurs et page web à distance',
    'A real Rift screen to unlock an encrypted disk at startup':
        'Un vrai écran Rift pour déverrouiller un disque chiffré au démarrage',
    'Everything checked in French, screen by screen (installer included)':
        'Tout vérifié en français, écran par écran (installateur compris)',
    'Adobe apps: Photoshop first, then the others we can make work':
        "Applis Adobe : Photoshop d'abord, puis celles qu'on arrive à faire fonctionner",
    'Quadra in the Store (AppImage), with game mode on while Roblox runs':
        'Quadra dans le Store (AppImage), avec le mode jeu actif pendant Roblox',
    'No more freezes when RAM runs out: the PC slows down a little instead':
        'Plus de gel quand la mémoire manque : le PC ralentit un peu à la place',
    'Lower RAM use at idle: about 850 MB, down from 1 GB':
        'Moins de mémoire utilisée au repos : environ 850 Mo, contre 1 Go',
    'Switch between KDE and Hyprland from Settings in seconds, your apps reopen':
        'Passer de KDE à Hyprland depuis les Paramètres en quelques secondes, vos applis se rouvrent',
    'Updates always end on the newest version, even mid-download':
        'Les mises à jour finissent toujours sur la version la plus récente, même en plein téléchargement',
    'Store: APT apps first, Flatpak only when not on APT, plus AppImage':
        'Store : les applis APT d\'abord, Flatpak seulement si elles ne sont pas en APT, et AppImage',
    'Taskbar settings: left or center, icon size, taskbar height, auto-hide':
        'Réglages de la barre des tâches : à gauche ou au centre, taille des icônes, hauteur de la barre, masquage automatique',
    'Settings and every Rift app work well on Hyprland': 'Les Paramètres et toutes les applis Rift marchent bien sous Hyprland',
    'Complete Hyprland guide: change everything, Rift apps included, step by step': 'Guide complet de Hyprland : tout modifier, applis Rift comprises, étape par étape',
    'Install other Hyprland setups (dotfiles like Caelestia) in one step, and go back to Rift\'s anytime': 'Installer d’autres configurations Hyprland (dotfiles comme Caelestia) en une étape, et revenir à celle de Rift à tout moment',
    'KDE or Hyprland: choose at install, switch from Settings in seconds': 'KDE ou Hyprland : au choix à l’installation, bascule depuis les Paramètres en quelques secondes',
    'Windows 10 look, real Windows 10 Start menu, Windows-style animations and snap': 'Look Windows 10, vrai menu Démarrer de Windows 10, animations et dispositions à la Windows',
    'Bring your files, wallpaper, Wi-Fi and apps from Windows or your old system': 'Vos fichiers, fond d’écran, Wi-Fi et applis repris de Windows ou de votre ancien système',
    'Bigger Store: TikTok LIVE Studio, Affinity, rekordbox, Mixxx and 14 more tested apps': 'Store plus grand : TikTok LIVE Studio, Affinity, rekordbox, Mixxx et 14 autres applis testées',
    'Game mode on by itself, NVIDIA Control Panel, RAM at idle about 850 MB': 'Mode jeu automatique, Panneau de configuration NVIDIA, RAM au repos d’environ 850 Mo',
    'Many more settings, Clock that wakes the PC, real update percentage at startup': 'Beaucoup plus de réglages, Horloge qui réveille le PC, vrai pourcentage de mise à jour au démarrage',
    'Safe by default: firewall, private Wi-Fi address, automatic kernel security updates': 'Sûr par défaut : pare-feu, adresse Wi-Fi privée, mises à jour de sécurité du noyau automatiques',
    "Many fixes: snap, taskbar edge, sleep on PCs that can't, faster updates from your country's server": 'Beaucoup de correctifs : dispositions, bord de la barre des tâches, veille sur les PC incompatibles, mises à jour plus rapides depuis le serveur de votre pays',
    'Upgraded Windows layer: newest version, faster, more Windows apps tested and working': 'Couche Windows améliorée : dernière version, plus rapide, plus d’applis Windows testées et qui marchent',
    'Wobbly windows: a switch in Settings': 'Fenêtres gélatine : un interrupteur dans les Paramètres',
    'Taskbar on top or on the side of the screen': 'Barre des tâches en haut ou sur le côté de l’écran',
    'Join the team and a staff panel on the website':
        "Rejoindre l'équipe et un panneau du staff sur le site",
    'Public profiles and badges':
        'Profils publics et badges',
    'Rift Insider in Settings: Public Beta (sign up on the website), Beta and Dev update channels (application, access tied to your Rift account), leave anytime':
        'Rift Insider dans les Paramètres : canaux de mises à jour Bêta publique (inscription sur le site), Bêta et Dev (candidature, accès lié à votre compte Rift), quittez quand vous voulez',
    'Rift Assistant knows every version since 0.5':
        'Rift Assistant connaît chaque version depuis la 0.5',
    "Urgent fix (Nov 20): full game speed on NVIDIA again, one recommended driver, Graphics Card app fixed":
        "Correctif urgent (20 nov.) : pleine vitesse des jeux sur NVIDIA, un seul pilote recommandé, appli Carte graphique corrigée",
    "Urgent fix (Nov 20): updates no longer stop halfway, stuck PCs repair themselves, boot screen kept":
        "Correctif urgent (20 nov.) : les mises à jour ne s'arrêtent plus à moitié, les PC bloqués se réparent seuls, l'écran de démarrage reste",
    "Fix: the right NVIDIA driver installs automatically again (full FPS), and the NVIDIA app works":
        "Correctif : le bon pilote NVIDIA s'installe de nouveau tout seul (FPS au complet), et l'appli NVIDIA fonctionne",
    "Fix: an update can never stop halfway again (sign-in screen without mouse or keyboard)":
        "Correctif : une mise à jour ne peut plus s'arrêter à moitié (écran de connexion sans souris ni clavier)",
    "Rift Community beta: Rift's own chat, on the website and in Rift OS, with your Rift account, roles, moderation and friends":
        "Rift Community en bêta : la discussion de Rift, sur le site et dans Rift OS, avec ton compte Rift, des rôles, de la modération et des amis",
    "Rift Community complete: images and videos, private messages, staff tools, then it replaces the Discord server":
        "Rift Community complète : images et vidéos, messages privés, outils du staff, puis elle remplace le serveur Discord",
    "New account website and emails, with two-factor sign-in":
        "Nouveau site et nouveaux courriels du compte, avec la connexion en deux étapes",
    "Chromebooks with ARM chips": "Les Chromebook à puce ARM",
    "Rift Proton: pick Rift's Windows layer for Steam games":
        "Rift Proton : choisir la couche Windows de Rift pour les jeux Steam",

    # V3
    "Accounts: badges, community and admin panel":
        "Comptes : badges, communauté et panneau d'administration",
    "Local assistant, developer options and remote web page":
        "Assistant local, options pour les développeurs et page web à distance",
    "Every other language": "Toutes les autres langues",
    "Performance options in Settings, with a transparency switch":
        "Options de performances dans les Paramètres, avec un interrupteur de transparence",
    "Windows apps get their fonts, 32-bit games can use 4 GB, Store packages open":
        "Les applis Windows ont leurs polices, les jeux 32 bits peuvent utiliser 4 Go, les paquets du Store s'ouvrent",
    "AMD Graphics Card panel (fans, power, profiles) and the NVIDIA Control Panel":
        "Panneau Carte graphique AMD (ventilateurs, puissance, profils) et Panneau de configuration NVIDIA",
    "Fix for the flicker on NVIDIA cards at 144 Hz":
        "Correctif du scintillement des cartes NVIDIA à 144 Hz",
    "NVIDIA Control Panel opened from Settings":
        "Panneau de configuration NVIDIA ouvert depuis les Paramètres",
    "Clock: opens from the taskbar clock, and alarms wake the PC from sleep":
        "Horloge : s'ouvre depuis l'horloge de la barre des tâches, et les alarmes sortent le PC de la veille",
    "Many more settings like Windows 11":
        "Beaucoup plus de réglages comme dans Windows 11",
    "Windows layer fully hidden: Rift file dialogs, no technical names in Task Manager":
        "Couche Windows entièrement cachée : fenêtres de fichiers Rift, aucun nom technique dans le Gestionnaire des tâches",
    "Bring your wallpaper, Wi-Fi networks, apps and browser data from your old system":
        "Ramener ton fond d'écran, tes réseaux Wi-Fi, tes applis et les données de ton navigateur de ton ancien système",
    "Import your files from Windows right in Setup":
        "Importer tes fichiers de Windows directement pendant l'installation",
    "Check for very old processors before installing":
        "Vérification des très vieux processeurs avant l'installation",
    "Update screen at startup shows its real percentage":
        "L'écran de mise à jour au démarrage montre son vrai pourcentage",
    "Try Rift never touches the PC's own swap":
        "Le mode Essayer Rift ne touche jamais à l'espace d'échange du PC",
    "Store settings, and Synaptic removed":
        "Paramètres du Store, et Synaptic retiré",
    "Fix the maximize and snap glitch":
        "Correctif du bug d'agrandissement et d'ancrage des fenêtres",
    "Taskbar buttons clickable up to the screen edge":
        "Boutons de la barre des tâches cliquables jusqu'au bord de l'écran",
    "PCs whose sleep doesn't work get it turned off automatically, with a clear message "
    "(turn it back on in Settings)":
        "Sur les PC où la veille ne marche pas, elle est coupée automatiquement, avec un message "
        "clair (on peut la réactiver dans les Paramètres)",
    "Automatic kernel security updates":
        "Mises à jour de sécurité du noyau automatiques",
    "Fix the Merge folders window in File Explorer":
        "Correctif de la fenêtre « Fusionner les dossiers » de l'Explorateur",
    "The ISO works in virtual machines (VirtualBox, VMware, QEMU guest tools included)":
        "L'ISO fonctionne dans les machines virtuelles (outils invités VirtualBox, VMware et QEMU inclus)",
    "Safe by default: firewall on and a private Wi-Fi address, encrypted DNS one click away "
    "in Settings, nothing slowed down":
        "Sûr par défaut : pare-feu actif et adresse Wi-Fi privée, DNS chiffré à un clic dans "
        "les Paramètres, rien de ralenti",
    "Webcam, a built-in MIDI synth and Print to PDF for Windows programs":
        "Webcam, synthé MIDI intégré et Imprimer en PDF pour les programmes Windows",
    'NVIDIA 620 modules for the Rift kernel, built and published automatically when a new NVIDIA driver comes out':
        'Modules NVIDIA 620 pour le noyau Rift, construits et publiés automatiquement quand un nouveau pilote NVIDIA sort',
    'Fix: an NVIDIA card left on nouveau gets the newest driver Rift has modules for':
        'Correctif : une carte NVIDIA restée sur nouveau reçoit le pilote le plus récent pour lequel Rift a des modules',
    'Fix: desktop zoomed in on some older graphics cards':
        'Correctif : bureau zoomé sur certaines anciennes cartes graphiques',
    'Fix: Device Portal turned on but unreachable (port 50443 never answered); Settings now shows when it is not running':
        'Correctif : Device Portal activé mais injoignable (le port 50443 ne répondait jamais) ; les Paramètres indiquent maintenant quand il ne tourne pas',
    'Fix: Bluetooth headsets and earbuds show a headset icon in the Bluetooth panel, not a blank page':
        'Correctif : les casques et écouteurs Bluetooth affichent une icône de casque dans le panneau Bluetooth, plus une page blanche',
    'Fix: the brightness and volume pop-ups are cut off ("10" instead of "100")':
        'Correctif : les fenêtres de luminosité et de volume sont coupées (« 10 » au lieu de « 100 »)',
    'Stable channel: a full review of everything now on Beta, security first, before it reaches every Rift PC (two problems found so far, fixes on the way)':
        'Canal Stable : vérification complète de tout ce qui est en Beta, la sécurité d’abord, avant que ça arrive sur tous les PC Rift (deux problèmes trouvés pour l’instant, correctifs en cours)',
    "Rift Community complete, built on Matrix: encryption, images, private messages, the Discord server's channels and support tickets, statuses, your Rift profile picture, bots with Rift Assistant and staff tools, then it replaces the Discord server":
        "Rift Community complet, basé sur Matrix : chiffrement, images, messages privés, les salons et les tickets d'aide du serveur Discord, statuts, la photo de votre compte Rift, des bots avec Rift Assistant et des outils pour le staff, puis il remplace le serveur Discord",
}
