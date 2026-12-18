"""The legal pages of the V1 site: the privacy policy and the terms of use
of the live site with what the V1 adds (applications to join the team, the
live Community page, the beta program), and a new page, the beta program
terms. Written like tools/legal_text.py, whose helpers it uses, French and
English side by side.

These texts are a DRAFT, marked as such on every page: version 3.0 (live)
applies until the V1 site goes online. They are written by the Rift team in plain
words and not reviewed by a lawyer (the project's choice)."""

from legal_text import (H, L, P, PRIVACY, PRIVACY_SUMMARY, S, T, TERMS, TERMS_SUMMARY)

UPDATED = {"fr": "10 décembre 2026", "en": "December 10, 2026"}
VERSION = "4.1"
DRAFT = {
    "fr": "Version préparée pour la V1 du site. Elle s'appliquera à sa mise en ligne ; "
          "d'ici là, la version 3.0 publiée sur rift.example reste celle qui vaut. Ces pages sont "
          "rédigées par l'équipe Rift en mots simples ; elles n'ont pas été relues par un avocat.",
    "en": "Version prepared for the V1 site. It will apply when that site goes online; until "
          "then, version 3.0 published on rift.example is the one in force. These pages are written "
          "by the Rift team in plain words; they were not reviewed by a lawyer.",
}

# how a V1 page names the new pages inside a sentence ({betaterms}, ...)
WORDS = {
    "fr": {"cookies": "page Témoins", "betaterms": "conditions du programme bêta", "rules": "règles de la communauté",
           "join": "Rejoindre l'équipe", "community": "Communauté"},
    "en": {"cookies": "Cookies page", "betaterms": "beta program terms", "rules": "community rules",
           "join": "Join the team", "community": "Community"},
}

TITLES = {
    "cookies": {"fr": "Témoins (cookies) et stockage local", "en": "Cookies and local storage"},
    "betaterms": {"fr": "Conditions du programme bêta", "en": "Beta program terms"},
}


def _with_rows(section, *rows):
    """A copy of a section whose first table has more rows."""
    blocks, done = [], False
    for kind, data in section["blocks"]:
        if kind == "table" and not done:
            head, old = data
            data, done = (head, tuple(old) + rows), True
        blocks.append((kind, data))
    return dict(section, blocks=tuple(blocks))


def _insert(sections, after, *new):
    out = []
    for s in sections:
        out.append(s)
        if s["id"] == after:
            out.extend(new)
    assert len(out) == len(sections) + len(new), "section %s not found" % after
    return out


# ------------------------------------------------------------- privacy

LINK_CHECK = S(
    "link-check", "La vérification des liens sur Discord", "Link check on Discord",
    P("Sur le serveur Discord de Rift OS, Rift Assistant vérifie chaque lien qu'un membre "
      "publie ou ajoute en modifiant un message, sauf les sites connus et sûrs (rift.example, "
      "GitHub, YouTube, etc.). Le message s'affiche tout de suite ; la vérification se fait "
      "après. Elle se fait en deux temps :",
      "On the Rift OS Discord server, Rift Assistant checks every link a member posts or "
      "adds by editing a message, except well-known safe sites (rift.example, GitHub, "
      "YouTube, etc.). The message shows at once; the check happens afterwards. It has two "
      "steps:"),
    L(("<strong>VirusTotal</strong> (Google) : seule l'<strong>adresse du lien</strong> lui est "
       "envoyée, pour savoir si des antivirus l'ont déjà signalée. Ni votre message, ni votre "
       "nom, ni votre compte ne lui sont envoyés. Un lien que VirusTotal n'a jamais vu ne lui "
       "est pas soumis pour analyse ;",
       "<strong>VirusTotal</strong> (Google): only the <strong>link's address</strong> is sent "
       "to it, to learn whether antivirus engines have already flagged it. Neither your "
       "message, nor your name, nor your account is sent. A link VirusTotal has never seen is "
       "not submitted to it for a scan;"),
      ("une <strong>vérification automatique sur mes propres serveurs</strong> lit ensuite le "
       "lien, la réponse de VirusTotal et votre message ; rien de cette étape ne sort de mes "
       "serveurs.",
       "an <strong>automated check on my own servers</strong> then reads the link, "
       "VirusTotal's answer and your message; nothing of this step leaves my servers.")),
    P("Un lien jugé dangereux est retiré avec son message et les modérateurs sont prévenus "
      "dans un salon privé ; un lien douteux, ou qu'on n'a pas pu vérifier, reste visible et "
      "les modérateurs le regardent. Le résultat de chaque lien (adresse et verdict, sans votre "
      "message ni votre nom) est gardé 24 heures sur mon serveur pour ne pas le vérifier deux "
      "fois. La base : garder le serveur sûr pour tous (intérêt légitime).",
      "A link judged dangerous is removed with its message and the moderators are told in a "
      "private channel; a doubtful link, or one that could not be checked, stays visible and "
      "the moderators look at it. Each link's result (address and verdict, without your "
      "message or your name) is kept 24 hours on my server so it is not checked twice. The "
      "basis: keeping the server safe for everyone (legitimate interest)."),
)


APPLICATIONS = S(
    "applications", "Les candidatures pour rejoindre l'équipe",
    "Applications to join the team",
    P("Les pages « Rejoindre l'équipe » ont un formulaire. Quand vous l'envoyez, je garde, sur "
      "mon serveur au Québec :",
      "The \"Join the team\" pages have a form. When you send it, I keep, on my server in "
      "Québec:"),
    L(("le rôle demandé et la langue de la page ;", "the role asked for and the page language;"),
      ("votre <strong>adresse courriel</strong>, pour vous répondre ;",
       "your <strong>email address</strong>, to answer you;"),
      ("votre <strong>compte Discord</strong>, que vous connectez par Discord : son identifiant "
       "et votre nom d'utilisateur, pour vous donner le rôle (Discord ne nous donne rien "
       "d'autre) ;",
       "your <strong>Discord account</strong>, which you connect through Discord: its id and "
       "your username, to give you the role (Discord gives us nothing else);"),
      ("ce que vous écrivez : langues, ce que vous savez faire, pourquoi vous voulez aider ;",
       "what you write: languages, what you're good at, why you want to help;"),
      ("la version du texte d'accord que vous avez coché, et les dates : envoi, décision, "
       "rôle donné ;",
       "the version of the consent text you ticked, and the dates: sent, decided, role "
       "given;"),
      ("la décision et qui, dans l'équipe, l'a prise.",
       "the decision and who on the team made it.")),
    P("Je ne garde <strong>pas</strong> votre adresse IP : elle sert seulement, en mémoire et "
      "pendant une heure, à limiter le nombre de candidatures par visiteur.",
      "I do <strong>not</strong> keep your IP address: it is only used, in memory and for one "
      "hour, to limit the number of applications per visitor."),
    H("Vérification automatique", "Automated check"),
    P("Avant que quiconque dans l'équipe la voie, chaque candidature passe par une "
      "<strong>vérification automatique</strong> qui tourne entièrement sur mes propres "
      "serveurs : rien n'est envoyé à un service extérieur. Elle cherche la haine, les insultes, "
      "le harcèlement, les menaces, le contenu sexuel et le pourriel, dans votre texte et dans "
      "vos noms Discord et GitHub. Une candidature qu'elle arrête est refusée : elle n'est pas "
      "montrée aux personnes qui étudient les candidatures et ne part pas dans le salon privé, "
      "et on vous dit seulement qu'elle n'a pas pu être acceptée. L'équipe peut encore la lire "
      "dans son panneau, avec la raison, pour corriger une erreur ; elle est effacée 30 jours "
      "après, comme toute candidature refusée. Cette vérification n'accepte jamais personne : "
      "chaque candidature acceptée l'est par une personne.",
      "Before anyone on the team sees it, every application goes through an <strong>automated "
      "check</strong> that runs entirely on my own servers: nothing is sent to an outside "
      "service. It looks for hate, slurs, harassment, threats, sexual content and spam, in your "
      "text and in your Discord and GitHub names. An application it stops is declined: it is "
      "not shown to the people who review applications and is not posted to the private "
      "channel, and you are only told it could not be accepted. The team can still read it in "
      "its panel, with the reason, to correct a mistake; it is deleted 30 days later, like any "
      "declined application. This check never accepts anyone: every accepted application is "
      "accepted by a person."),
    H("Qui la lit", "Who reads it"),
    P("Une fois la vérification passée, un message part dans un salon Discord privé de la Rift "
      "Team, pour qu'elle sache qu'une candidature attend. Il contient le rôle, votre nom Discord, vos langues, ce que vous "
      "savez faire et votre texte. Il ne contient <strong>pas</strong> votre adresse courriel, "
      "qui reste sur mon serveur. Discord est aux États-Unis : voyez la section sur les "
      "transferts plus bas. Seules les personnes de l'équipe qui étudient les candidatures y "
      "ont accès, et elles s'engagent à ne rien en faire d'autre.",
      "Once the check is passed, a message goes to a private Discord channel of the Rift Team, "
      "so it knows an application is waiting. It holds the role, your Discord name, your languages, what "
      "you're good at and your text. It does <strong>not</strong> hold your email address, "
      "which stays on my server. Discord is in the United States: see the section on "
      "transfers below. Only the people on the team who review applications can see it, and "
      "they commit to doing nothing else with it."),
    H("Le panneau de l'équipe", "The team panel"),
    P("Les personnes de la Rift Team qui étudient les candidatures les lisent dans un panneau "
      "réservé, protégé par un jeton ou par un compte Rift ayant le rôle équipe ; il n'a "
      "aucune adresse publique dans le site et n'est pas indexé. Elles y voient votre texte et "
      "votre courriel, y marquent la candidature (nouvelle, en revue, acceptée, refusée) et "
      "peuvent y écrire des <strong>notes internes</strong>, que vous ne voyez pas. Chaque "
      "ouverture d'une candidature et chaque action y est inscrite dans un journal : qui, quoi, "
      "quelle référence, quand. Ce journal ne contient ni courriel ni texte, et il est effacé "
      "au bout d'un an. Les notes sont effacées avec la candidature.",
      "The people of the Rift Team who review applications read them in a restricted panel, "
      "protected by a token or by a Rift account with the team role; it has no public address "
      "on the site and is not indexed. There they see your text and your email, mark the "
      "application (new, in review, accepted, declined) and can write <strong>internal "
      "notes</strong>, which you do not see. Every time an application is opened and every "
      "action is written to a log: who, what, which reference, when. The log holds no email "
      "and no text, and is deleted after one year. Notes are deleted with the application."),
    H("Une fois dans l'équipe : le Trust Score", "Once on the team: the Trust Score"),
    P("Si vous êtes accepté, votre fiche d'équipe garde votre nom et votre identifiant Discord, "
      "votre nom GitHub si vous le donnez, vos rôles et un <strong>Trust Score</strong> avec son "
      "historique (points, raison, date). Le score monte avec vos contributions : pull requests "
      "fusionnées et revues sur GitHub, tâches terminées, et votre activité sur notre serveur "
      "Discord, dont mon serveur compte chaque jour le <strong>nombre de messages</strong> de la "
      "veille, jamais leur contenu. Les sanctions données par un modérateur le font baisser.",
      "If you are accepted, your team record keeps your Discord name and ID, your GitHub name "
      "if you give it, your roles and a <strong>Trust Score</strong> with its history (points, "
      "reason, date). The score grows with your contributions: merged pull requests and reviews "
      "on GitHub, tasks done, and your activity on our Discord server, where my server counts "
      "each day the <strong>number of messages</strong> of the day before, never their content. "
      "Sanctions given by a moderator lower it."),
    P("Sans aucune activité pendant plus de 7 jours, le score baisse doucement ; un message "
      "Discord vous prévient avant, et encore avant qu'un rôle soit retiré parce que le score est "
      "passé sous le minimum de ce rôle. Une absence posée par l'équipe arrête tout. Après un "
      "retrait, la fiche garde le nombre de retraits et le score au moment du retrait, pour qu'un "
      "retour reparte plus bas et monte plus lentement, sauf si le retrait venait d'une erreur de "
      "notre part. Les noms Discord, scores et niveaux sont affichés aux membres de l'équipe dans "
      "un salon Discord réservé.",
      "With no activity for more than 7 days, the score goes down slowly; a Discord message "
      "warns you first, and again before a role is removed because the score fell under that "
      "role's minimum. An absence set by the team stops all of it. After a removal, the record "
      "keeps the number of removals and the score at the time, so a return starts lower and "
      "grows slower, unless the removal came from a mistake on our side. Discord names, scores "
      "and levels are shown to team members in a restricted Discord channel."),
    H("Combien de temps", "How long"),
    T([("Situation", "Situation"), ("Durée", "How long")],
      [("En attente de réponse", "Waiting for an answer"),
       ("180 jours au plus, puis effacée", "180 days at most, then deleted")],
      [("Refusée ou retirée", "Declined or withdrawn"),
       ("effacée 30 jours après la décision", "deleted 30 days after the decision")],
      [("Arrêtée par la vérification automatique", "Stopped by the automated check"),
       ("effacée 30 jours après", "deleted 30 days after")],
      [("Acceptée", "Accepted"),
       ("tant que vous avez le rôle ; effacée sous 30 jours quand vous le quittez",
        "as long as you hold the role; deleted within 30 days when you leave it")],
      [("Fiche d'équipe et historique du Trust Score", "Team record and Trust Score history"),
       ("tant que vous êtes dans l'équipe, puis gardée après un départ pour un retour ; effacée "
        "si vous le demandez",
        "while you are on the team, then kept after you leave for a possible return; deleted "
        "if you ask")],
      [("Notes internes de l'équipe", "Team's internal notes"),
       ("effacées avec la candidature", "deleted with the application")],
      [("Journal des actions de l'équipe", "Team action log"),
       ("un an, sans courriel ni texte", "one year, no email and no text")],
      [("Message du salon privé", "Private channel message"),
       ("supprimé en même temps que la candidature", "deleted with the application")]),
    H("Vos choix", "Your choices"),
    P("Envoyer une candidature est un choix : rien n'en dépend sur le site ni dans Rift. Vous "
      "pouvez retirer votre accord à tout moment en écrivant à {contact} ; votre candidature "
      "est alors effacée et, si vous aviez reçu un rôle, il est retiré. Vous pouvez aussi en "
      "demander une copie ou la faire corriger, comme le dit la section sur vos droits.",
      "Sending an application is a choice: nothing on the site or in Rift depends on it. You "
      "can withdraw your consent at any time by writing to {contact}; your application is "
      "then deleted and, if you had been given a role, it is removed. You can also ask for a "
      "copy or have it corrected, as the section on your rights says."),
)

COMMUNITY_PAGE = S(
    "community-page", "La page Communauté", "The Community page",
    P("La page d'accueil et la page Communauté affichent le nombre de membres du serveur "
      "Discord et combien sont en ligne. C'est mon serveur qui demande ces deux nombres à "
      "Discord, toutes les dix minutes, par l'adresse publique d'invitation ; votre navigateur "
      "ne contacte pas Discord. Rien sur vous n'est envoyé ni gardé pour cela. Si vous cliquez "
      "sur « Rejoindre le serveur Discord », vous allez sur Discord, et ses propres règles "
      "s'appliquent. Les autres liens vers Discord, en haut et en bas des pages, sont de "
      "simples liens : rien n'est chargé depuis Discord tant que vous ne cliquez pas.",
      "The home page and the Community page show how many members the Discord server has and "
      "how many are online. My server asks Discord for these two numbers, every ten minutes, "
      "through the public invite address; your browser does not contact Discord. Nothing about "
      "you is sent or kept for it. If you click \"Join the Discord server\", you go to Discord, "
      "and its own rules apply. The other Discord links, at the top and bottom of the pages, "
      "are plain links: nothing is loaded from Discord until you click."),
)

BETA_CHANNELS = S(
    "beta-channels", "Le programme bêta et les canaux de mises à jour",
    "The beta program and update channels",
    P("Le programme bêta passe par les candidatures décrites plus haut. Être accepté donne un "
      "rôle et un salon sur Discord, et l'équipe ajoute le badge correspondant (testeur bêta, "
      "développeur) à votre compte Rift. Rift Update a quatre canaux, dans Paramètres › Rift "
      "Update › Rift Insider : Stable, Bêta publique, Bêta et Dev. Bêta publique est ouverte à "
      "tous. Bêta et Dev se débloquent d'après les badges du compte Rift connecté à ce PC, que "
      "Paramètres lit auprès du serveur des comptes ; rien d'autre n'est envoyé pour prouver "
      "l'accès. Les mises à jour de chaque canal sont publiées aux mêmes adresses publiques "
      "que celles de Stable.",
      "The beta program goes through the applications described above. Being accepted gives "
      "a role and a channel on Discord, and the team adds the matching badge (beta tester, "
      "developer) to your Rift account. Rift Update has four channels, in Settings › Rift "
      "Update › Rift Insider: Stable, Public Beta, Beta and Dev. Public Beta is open to "
      "everyone. Beta and Dev unlock from the badges of the Rift account signed in on this PC, "
      "which Settings reads from the account server; nothing else is sent to prove access. "
      "Each channel's updates are published at the same public addresses as Stable's."),
    P("Quel que soit le canal, les vérifications de mises à jour restent celles de la section "
      "« Ce que Rift OS contacte depuis votre PC » : un téléchargement, sans rapport "
      "d'utilisation.",
      "Whatever the channel, update checks stay the ones of the section \"What Rift OS "
      "contacts from your PC\": a download, with no usage report."),
)

RIFT_COMMUNITY = S(
    "rift-community", "Rift Community (bêta)", "Rift Community (beta)",
    P("Rift Community est le clavardage de Rift, sur community.rift.example et dans Rift "
      "Linux. Elle est ouverte en bêta depuis Rift OS 1.0. Vous y entrez avec votre compte "
      "Rift, qui ne lui transmet jamais votre mot de passe. Elle tourne sur mon serveur, au "
      "Québec, et garde :",
      "Rift Community is Rift's own chat, on community.rift.example and in Rift OS. It "
      "has been open as a beta since Rift OS 1.0. You enter it with your Rift account, "
      "which never passes it your password. It runs on my server, in Québec, and keeps:"),
    L(("votre profil : l'identifiant de votre compte, votre nom, votre rôle et vos badges, "
       "repris de votre compte Rift à chaque connexion, et les dates de votre arrivée et de "
       "votre dernière visite ;",
       "your profile: your account id, your name, your role and your badges, taken from your "
       "Rift account at each sign-in, and when you joined and last came by;"),
      ("vos messages, du texte seulement (pas d'images ni de pièces jointes dans cette bêta), "
       "vus par les membres du salon et par la modération. Un message que vous supprimez est "
       "effacé tout de suite ; un message supprimé par la modération garde son texte dans le "
       "journal de modération, pour les contestations et les abus répétés ;",
       "your messages, text only (no images or attachments in this beta), seen by the members "
       "of the channel and by moderation. A message you delete is erased at once; a message "
       "moderation deletes keeps its text in the moderation log, for appeals and repeated "
       "abuse;"),
      ("vos amis et vos demandes d'amis, les signalements que vous faites, et les mesures de "
       "modération qui vous visent (mise en sourdine, bannissement, avec leur raison), "
       "inscrites au journal de modération ;",
       "your friends and friend requests, the reports you make, and the moderation actions "
       "about you (mute, ban, with their reason), written in the moderation log;"),
      ("deux témoins : un témoin de session, 30 jours au plus, et, le temps de vous connecter, "
       "un témoin de vérification de 10 minutes.",
       "two cookies: a session cookie, 30 days at most, and, while you sign in, a check "
       "cookie that lasts 10 minutes.")),
    P("Ce qui est gardé reste jusqu'à sa suppression. Il n'y a pas encore de bouton pour tout "
      "exporter ou tout supprimer dans Rift Community : pour consulter, recevoir ou effacer "
      "ce qu'elle garde sur vous, écrivez à {contact}, comme pour vos autres droits.",
      "What is kept stays until it is deleted. Rift Community has no button yet to export or "
      "delete everything: to see, get or erase what it keeps about you, write to {contact}, "
      "as for your other rights."),
)


def _deep(o, old, new):
    """The same structure with a word replaced in every string."""
    if isinstance(o, str):
        return o.replace(old, new)
    if isinstance(o, tuple):
        return tuple(_deep(x, old, new) for x in o)
    if isinstance(o, list):
        return [_deep(x, old, new) for x in o]
    if isinstance(o, dict):
        return {k: _deep(v, old, new) for k, v in o.items()}
    return o


# Rift accounts, open since 1.0 (account.rift.example); written from the
# account server's code and its docs/privacy.md, like the coming-soon text.
ACCOUNTS = S(
    "accounts", "Les comptes Rift", "Rift accounts",
    P("Les comptes Rift sont ouverts depuis Rift OS 1.0, sur account.rift.example et dans "
      "Paramètres › Comptes. Un compte est facultatif : Rift fonctionne pareil sans, et rien "
      "dans le système n'en exige un. Ce qui suit décrit ce que le compte garde, d'après le "
      "code du serveur des comptes, qui tourne sur mon serveur, au Québec.",
      "Rift accounts have been open since Rift OS 1.0, on account.rift.example and in "
      "Settings › Accounts. An account is optional: Rift works the same without one, and "
      "nothing in the system needs one. What follows describes what an account keeps, from "
      "the code of the account server, which runs on my server, in Québec."),
    L(("Gardé : votre courriel, votre nom, votre photo (refaite en image de 256 pixels, ce "
       "qui retire sa position GPS et ses autres données), une liste fermée de {settings} réglages "
       "de Rift (apparence, barre des tâches, langue et région, accessibilité et quelques "
       "autres), votre bibliothèque d'applications du Store et une ligne par PC.",
       "Kept: your email, your name, your picture (redrawn as a 256-pixel image, which "
       "removes its GPS location and other data), a closed list of {settings} Rift settings "
       "(appearance, taskbar, language and region, accessibility and a few more), your Store "
       "app library and one row per PC."),
      ("Jamais lisibles : votre mot de passe, vos jetons et vos codes de secours ne sont "
       "gardés que sous forme d'empreinte ; votre secret de validation en deux étapes est "
       "scellé par une clé qui n'est pas dans la base.",
       "Never readable: your password, tokens and recovery codes are only kept as hashes; "
       "your two-step secret is sealed with a key that is not in the database."),
      ("Pas gardé : votre adresse IP, ce que vous naviguez, vos fichiers, ce que vous "
       "lancez, quand vous utilisez votre PC. Le serveur ne tient aucun journal des "
       "demandes. Mots de passe Wi-Fi et autres mots de passe : pas synchronisés.",
       "Not kept: your IP address, what you browse, your files, what you run, when you use "
       "your PC. The server keeps no request log. Wi-Fi and other passwords: not synced."),
      ("Le site des comptes pose un témoin de session, 14 jours au plus, et, si vous "
       "choisissez une langue, un témoin qui la retient un an ; aucun autre.",
       "The accounts site sets one session cookie, 14 days at most, and, if you pick a "
       "language, one cookie that remembers it for a year; no other."),
      ("Vous pouvez tout exporter en un fichier et supprimer le compte en une fois, avec votre "
       "mot de passe, sur account.rift.example. La base est l'exécution du service que vous "
       "demandez.",
       "You can export everything as one file and delete the account in one go, with your "
       "password, on account.rift.example. The basis is performing the service you ask "
       "for.")),
    P("Combien de temps les sauvegardes du serveur gardent un compte supprimé sera ajouté à "
      "cette section et daté dans l'historique plus bas.",
      "How long the server's backups keep a deleted account will be added to this section "
      "and dated in the history below."),
)

# Rift accounts: what the V1 adds. The number of settings follows the sync
# table of the account server (docs/privacy.md, "The 161 settings that sync").
ACCOUNT_SETTINGS = 161
PROFILES = S(
    "profiles", "Les profils publics et les badges", "Public profiles and badges",
    P("Votre profil est <strong>privé par défaut</strong>. Vous pouvez choisir un nom public "
      "et rendre votre profil public : il montre alors ce nom, votre photo et vos badges, "
      "jamais votre nom ni votre courriel. Un profil privé et un nom que personne n'a "
      "répondent la même chose (« introuvable »), pour qu'on ne puisse pas savoir si un compte "
      "existe. Les badges (testeur de la première heure, testeur bêta, traducteur, "
      "développeur...) sont donnés par l'équipe Rift seulement. Supprimer le compte supprime "
      "le nom public et les badges.",
      "Your profile is <strong>private by default</strong>. You can pick a public name and "
      "make your profile public: it then shows that name, your picture and your badges, never "
      "your name or your email. A private profile and a name nobody has give the same answer "
      "(\"not found\"), so nobody can tell whether an account exists. Badges (OG Tester, Beta "
      "tester, Translator, Developer...) are given by the Rift Team only. Deleting the account "
      "deletes the public name and the badges."),
    P("Dans Paramètres, « Synchroniser mes réglages » arrête ou reprend toute la "
      "synchronisation, et chaque catégorie a son interrupteur. Les mots de passe et les "
      "réseaux Wi-Fi ne quittent jamais votre PC.",
      "In Settings, \"Sync my settings\" stops or resumes all syncing, and each category has "
      "its own switch. Passwords and Wi-Fi networks never leave your PC."),
)


REVIEWS = S(
    "reviews", "Les avis sur Rift OS", "Reviews of Rift OS",
    P("Pour laisser un avis, il faut se connecter avec un compte Rift. Je garde l'identifiant "
      "du compte, son nom, la note, le texte, l'état de l'avis (en attente, publié, refusé), "
      "la raison de la modération et les dates ; jamais votre adresse courriel ni votre "
      "adresse IP. Le nom, la note, le texte et la date d'un avis publié sont visibles par tous.",
      "To leave a review, you sign in with a Rift account. I keep the account's id, its name, "
      "the rating, the text, the review's state (waiting, published, refused), the moderation "
      "reason and the dates; never your address or your IP address. The name, rating, text "
      "and date of a published review are visible to everyone."),
    P("Le texte est d'abord lu par un modèle de langue qui tourne sur mon propre serveur, au "
      "Québec : il n'est envoyé à aucune autre entreprise. Le modèle propose de le publier, de "
      "le refuser ou de le garder pour une personne de l'équipe ; dans le doute, c'est une "
      "personne qui décide. Un avis avec un lien ou des coordonnées attend toujours une "
      "personne.",
      "The text is first read by a language model running on my own server, in Québec: it is "
      "not sent to any other company. The model suggests publishing it, refusing it or keeping it "
      "for a team member; when unsure, a person decides. A review with a link or contact "
      "details always waits for a person."),
    P("Un avis par compte. Vous pouvez le modifier ou le supprimer vous-même dans la section "
      "<a href=\"/#avis\">Avis de la page d'accueil</a> tant que vous êtes connecté ; supprimé, il disparaît tout de suite de mon serveur. Il "
      "est gardé tant que vous ne le supprimez pas, et un avis refusé peut être effacé par "
      "l'équipe à tout moment.",
      "One review per account. You can change it or delete it yourself in the "
      "<a href=\"/en/#reviews\">Reviews section of the home page</a> while signed in; once deleted, it is gone from my server at once. It is kept until "
      "you delete it, and the team can erase a refused review at any time."),
)


def _privacy():
    out = []
    for s in PRIVACY:
        if s["id"] == "accounts":
            s = _deep(ACCOUNTS, "{settings}", str(ACCOUNT_SETTINGS))
        if s["id"] == "overview":
            s = _with_rows(
                s,
                [("Candidature pour rejoindre l'équipe (rôle, courriel, compte Discord : "
                  "identifiant et nom, texte, dates, décision, résultat de la vérification "
                  "automatique)",
                  "Application to join the team (role, email, Discord account: id and name, "
                  "text, dates, decision, result of the automated check)"),
                 ("mon serveur, au Québec ; sans le courriel : salon Discord privé",
                  "my server, in Québec; without the email: private Discord channel"),
                 ("en attente : 180 jours ; refusée : 30 jours ; acceptée : tant que vous avez "
                  "le rôle",
                  "waiting: 180 days; declined: 30 days; accepted: while you hold the role")],
                [("Nombres du serveur Discord (accueil et page Communauté)",
                  "Discord server numbers (home and Community pages)"),
                 ("mémoire de mon serveur", "my server's memory"),
                 ("10 minutes ; rien sur vous", "10 minutes; nothing about you")],
                [("Compte Rift (courriel, nom, photo, réglages, bibliothèque, PC)",
                  "Rift account (email, name, picture, settings, library, PCs)"),
                 ("mon serveur, au Québec", "my server, in Québec"),
                 ("jusqu'à la suppression du compte", "until you delete the account")],
                [("Avis sur le site (compte, nom, note, texte, état, raison, dates)",
                  "Website reviews (account, name, rating, text, state, reason, dates)"),
                 ("mon serveur, au Québec", "my server, in Québec"),
                 ("jusqu'à ce que vous le supprimiez", "until you delete it")],
                [("Liens publiés sur le serveur Discord (adresse du lien, verdict)",
                  "Links posted on the Discord server (link address, verdict)"),
                 ("mon serveur, au Québec ; l'adresse seule : VirusTotal (Google)",
                  "my server, in Québec; the address alone: VirusTotal (Google)"),
                 ("24 heures", "24 hours")],
                [("Rift Community (profil, messages, amis, signalements, modération)",
                  "Rift Community (profile, messages, friends, reports, moderation)"),
                 ("mon serveur, au Québec", "my server, in Québec"),
                 ("jusqu'à leur suppression", "until they are deleted")])
        elif s["id"] == "bases":
            s = _with_rows(
                s,
                [("Candidatures", "Applications"),
                 ("étudier votre candidature, vous donner le rôle",
                  "review your application, give you the role"),
                 ("consentement exprès", "express consent")],
                [("Avis", "Reviews"),
                 ("publier votre avis, le modérer", "publish your review, moderate it"),
                 ("consentement exprès", "express consent")],
                [("Décision gardée pendant le rôle", "Decision kept while you hold the role"),
                 ("savoir qui a quel accès", "know who has which access"),
                 ("intérêt légitime", "legitimate interest")],
                [("Vérification des liens sur Discord", "Link check on Discord"),
                 ("retirer les liens dangereux", "remove dangerous links"),
                 ("intérêt légitime", "legitimate interest")])
        elif s["id"] == "recipients":
            s = _with_rows(
                s,
                [("VirusTotal (Google LLC)", "VirusTotal (Google LLC)"),
                 ("vérifier l'adresse des liens publiés sur le serveur Discord, rien d'autre",
                  "check the address of links posted on the Discord server, nothing else"),
                 ("États-Unis", "United States")])
        out.append(s)
    out = _insert(out, "discord", LINK_CHECK, APPLICATIONS, COMMUNITY_PAGE, BETA_CHANNELS)
    out = _insert(out, "accounts", PROFILES)
    out = _insert(out, "profiles", RIFT_COMMUNITY)
    return _insert(out, "rift-community", REVIEWS)


PRIVACY_V1 = _privacy()
PRIVACY_V1_SUMMARY = PRIVACY_SUMMARY[:4] + [
    ("Une candidature pour rejoindre l'équipe garde votre courriel, votre compte Discord "
     "(identifiant et nom) et votre texte, le temps de l'étudier ; elle passe d'abord par une "
     "vérification automatique sur nos serveurs ; votre courriel n'est jamais envoyé sur Discord.",
     "An application to join the team keeps your email, your Discord account (id and name) and "
     "your text, while it is reviewed; it first goes through an automated check on our "
     "servers; your email is never sent to Discord."),
    ("Sur le serveur Discord, l'adresse des liens publiés (rien d'autre) est vérifiée auprès "
     "de VirusTotal, puis par une vérification automatique sur nos serveurs ; un lien dangereux "
     "est retiré.",
     "On the Discord server, the address of posted links (nothing else) is checked with "
     "VirusTotal, then by an automated check on our servers; a dangerous link is removed."),
] + PRIVACY_SUMMARY[4:]

# ------------------------------------------------------------- terms

TEAM = S(
    "team", "Rejoindre l'équipe", "Joining the team",
    P("Les rôles de l'équipe (tests, modération, traduction, code, design) sont du bénévolat. "
      "Ils ne créent aucun emploi, aucun contrat de travail ni aucune rémunération.",
      "Team roles (testing, moderation, translation, code, design) are volunteer work. They "
      "create no employment, no work contract and no pay."),
    L(("Chaque candidature est lue par la Rift Team, qui décide seule de l'accepter ou non, "
       "sans avoir à se justifier.",
       "Each application is read by the Rift Team, which alone decides whether to accept it, "
       "without having to give a reason."),
      ("Un rôle peut être retiré si les {rules} ne sont pas suivies, ou après une longue "
       "absence ; nous vous prévenons d'abord quand c'est possible.",
       "A role can be removed if the {rules} are not followed, or after a long absence; we tell "
       "you first whenever we can."),
      ("Ce que vous créez pour Rift (code, traduction, image, son) est publié sous la licence "
       "libre du dépôt où il entre ; vous en restez l'auteur.",
       "What you create for Rift (code, translation, picture, sound) is published under the "
       "free license of the repository it goes into; you remain its author."),
      ("Les tests suivent en plus les {betaterms}.",
       "Testing also follows the {betaterms}.")),
)


CHAT = S(
    "rift-community", "Rift Community (bêta)", "Rift Community (beta)",
    P("Rift Community, le clavardage de Rift, est ouverte en bêta, avec votre compte Rift. "
      "Elle suit les {rules} et ces conditions : vous êtes responsable de ce que vous y "
      "écrivez, la modération peut supprimer un message ou suspendre un accès (mise en "
      "sourdine, bannissement), et vous pouvez partir à tout moment. C'est une bêta : les "
      "salons du serveur Discord, les images, les messages privés et les tickets arrivent "
      "avec la 1.1.",
      "Rift Community, Rift's own chat, is open as a beta, with your Rift account. It "
      "follows the {rules} and these terms: you are responsible for what you write there, "
      "moderation can delete a message or suspend access (mute, ban), and you can leave at "
      "any time. It is a beta: the Discord server's channels, images, private messages and "
      "tickets come with 1.1."),
)


def _terms():
    return _insert(_insert(list(TERMS), "community", TEAM), "community", CHAT)


TERMS_V1 = _terms()
TERMS_V1_SUMMARY = TERMS_SUMMARY + [
    ("Les rôles de l'équipe sont bénévoles et accordés par la Rift Team seule.",
     "Team roles are volunteer work and granted by the Rift Team only."),
]

# ------------------------------------------------------------- beta terms

BETA_TERMS = [
    S("program", "Le programme", "The program",
      P("Le programme bêta permet d'essayer Rift avant ses versions finales. Il a trois "
        "niveaux : la bêta publique, ouverte à qui la demande ; la bêta privée, et la bêta "
        "Dev, réservées aux personnes que la Rift Team accepte après une candidature sur "
        "{join}.",
        "The beta program lets you try Rift before its final versions. It has three levels: "
        "the public beta, open to whoever asks; the private beta, and the Dev beta, kept for "
        "people the Rift Team accepts after an application on {join}."),
      P("Être accepté donne un rôle et un salon sur notre serveur Discord, et le badge "
        "correspondant sur votre compte Rift. Ce badge débloque le canal Bêta ou Dev dans "
        "Paramètres › Rift Update › Rift Insider ; Bêta publique y est ouverte à tous.",
        "Being accepted gives a role and a channel on our Discord server, and the matching "
        "badge on your Rift account. That badge unlocks the Beta or Dev channel in Settings › "
        "Rift Update › Rift Insider; Public Beta is open to everyone there.")),
    S("software", "Un logiciel en essai", "Software under test",
      P("Une bêta n'est pas finie. Elle peut planter, mal se comporter avec votre matériel, "
        "ou demander de réinstaller Rift. La bêta Dev casse plus souvent que les autres.",
        "A beta is not finished. It can crash, misbehave with your hardware, or need Rift to "
        "be reinstalled. The Dev beta breaks more often than the others."),
      L(("Gardez une copie de vos fichiers importants ailleurs que sur le PC de test.",
         "Keep a copy of your important files somewhere other than the test PC."),
        ("N'installez pas une bêta privée ou Dev sur le seul PC dont vous avez besoin pour "
         "travailler.",
         "Don't install a private or Dev beta on the only PC you need for work."),
        ("Les points de restauration de Rift aident, mais ne remplacent pas une copie.",
         "Rift's restore points help, but don't replace a copy."))),
    S("warranty", "Aucune garantie", "No warranty",
      P("Les bêtas sont fournies telles quelles, sans garantie qu'elles fonctionnent ou "
        "conviennent à un usage précis, dans la mesure où la loi le permet. Les sections "
        "« Garanties » et « Responsabilité » des {terms} s'appliquent. Rien ici ne retire les "
        "droits que la loi vous donne comme consommateur.",
        "Betas are provided as they are, with no warranty that they work or suit a given use, "
        "as far as the law allows. The \"Warranties\" and \"Liability\" sections of the "
        "{terms} apply. Nothing here removes the rights the law gives you as a consumer.")),
    S("feedback", "Vos rapports et vos idées", "Your reports and ideas",
      P("Les rapports, captures et idées que vous partagez servent à corriger et améliorer "
        "Rift. Vous nous permettez de les utiliser librement, sans paiement. Vous restez "
        "l'auteur de ce que vous écrivez. Ne mettez dans un rapport ni mot de passe, ni clé de "
        "récupération, ni renseignement sur une autre personne.",
        "The reports, screenshots and ideas you share are used to fix and improve Rift. You "
        "let us use them freely, without payment. You remain the author of what you write. "
        "Don't put a password, a recovery key or information about another person in a "
        "report.")),
    S("confidentiality", "Ce qui n'est pas encore sorti", "What hasn't shipped yet",
      P("Rien dans le programme n'est secret par défaut, et il n'y a aucun accord de "
        "confidentialité à signer. Quand l'équipe demande de garder une version ou une "
        "fonction pour vous jusqu'à sa sortie, elle le dit clairement dans le salon concerné, "
        "et nous comptons sur vous pour le respecter. Ne pas le faire peut mener au retrait du "
        "rôle.",
        "Nothing in the program is secret by default, and there is no confidentiality "
        "agreement to sign. When the team asks you to keep a version or a feature to yourself "
        "until it ships, it says so clearly in the channel concerned, and we count on you to "
        "respect it. Not doing so can lead to the role being removed.")),
    S("leaving", "Partir, ou perdre l'accès", "Leaving, or losing access",
      L(("Vous pouvez quitter le programme à tout moment : dites-le sur Discord ou à "
         "{contact}.",
         "You can leave the program at any time: say so on Discord or at {contact}."),
        ("L'équipe peut retirer l'accès si les {rules} ou ces conditions ne sont pas "
         "suivies, ou après une longue absence.",
         "The team can remove access if the {rules} or these terms are not followed, or after "
         "a long absence."),
        ("Le programme peut changer ou s'arrêter ; les changements importants sont annoncés "
         "sur Discord.",
         "The program can change or stop; important changes are announced on Discord."))),
    S("privacy", "Vos renseignements", "Your information",
      P("Ce que la candidature garde, combien de temps et comment le faire effacer est dans la "
        "{privacy}, section « Les candidatures pour rejoindre l'équipe ».",
        "What the application keeps, for how long and how to have it deleted is in the "
        "{privacy}, section \"Applications to join the team\".")),
    S("contact", "Contact", "Contact",
      P("Une question sur ces conditions : {contact}.",
        "A question about these terms: {contact}.")),
]

BETA_TERMS_SUMMARY = [
    ("Trois niveaux : bêta publique pour qui la demande ; bêta privée et Dev après acceptation "
     "par la Rift Team.",
     "Three levels: public beta for whoever asks; private and Dev beta after the Rift Team "
     "accepts you."),
    ("Une bêta peut casser : gardez une copie de vos fichiers, pas de bêta Dev sur votre seul "
     "PC de travail.",
     "A beta can break: keep a copy of your files, no Dev beta on your only work PC."),
    ("Aucune garantie, dans la mesure où la loi le permet ; vos droits de consommateur "
     "restent.",
     "No warranty, as far as the law allows; your consumer rights stay."),
    ("Aucun accord de confidentialité ; si l'équipe demande de garder quelque chose pour vous, "
     "elle le dit.",
     "No confidentiality agreement; if the team asks you to keep something to yourself, it "
     "says so."),
    ("Vous partez quand vous voulez.", "You leave whenever you like."),
]

# ------------------------------------------------------------- cookies

COOKIES = [
    S("none", "Ce que le site pose aujourd'hui", "What the site sets today",
      P("rift.example n'utilise <strong>aucun témoin (cookie)</strong>, aucun pixel, aucun "
        "script, aucune police d'un tiers, et ne mesure pas son audience, sauf si vous vous "
        "connectez avec votre compte Rift pour laisser un avis (voir plus bas). Il n'y a donc "
        "rien à accepter ni à refuser : aucune bannière de consentement n'est nécessaire.",
        "rift.example uses <strong>no cookies</strong>, no pixels, and no third-party scripts "
        "or fonts, and does not measure its audience, unless you sign in with your Rift account "
        "to leave a review (see below). There is nothing to accept or refuse: no consent banner "
        "is needed.")),
    S("reviews-cookie", "Si vous vous connectez pour laisser un avis",
      "If you sign in to leave a review",
      P("Se connecter pose un témoin de session, qui vous garde connecté 30 jours au plus "
        "(ou jusqu'à « Se déconnecter »), et, le temps de la connexion, deux témoins de "
        "vérification de 10 minutes. Ils ne servent qu'à savoir quel compte écrit l'avis ; "
        "ils sont strictement nécessaires et ne suivent rien d'autre.",
        "Signing in sets one session cookie, which keeps you signed in for 30 days at most "
        "(or until \"Sign out\"), and, while you sign in, two check cookies that last 10 "
        "minutes. They only tell which account writes the review; they are strictly "
        "necessary and track nothing else.")),
    S("storage", "Ce qui reste dans votre navigateur", "What stays in your browser",
      T([("Quoi", "What"), ("Où", "Where"), ("Pourquoi", "Why"), ("Combien de temps", "How long")],
        [("Votre langue (« rift-lang », « fr » ou « en »)",
          "Your language (\"rift-lang\", \"fr\" or \"en\")"),
         ("stockage local, votre appareil seulement",
          "local storage, your device only"),
         ("ouvrir la bonne langue ; jamais envoyé au serveur",
          "open the right language; never sent to the server"),
         ("jusqu'à ce que vous videz les données du site",
          "until you clear the site's data")],
        [("La bulle d'aide, la case de la page de téléchargement, le formulaire de candidature",
          "The help bubble, the download page's tick box, the application form"),
         ("la page ouverte seulement", "the open page only"),
         ("fonctionner pendant que vous êtes sur la page",
          "work while you are on the page"),
         ("jusqu'à la fermeture de la page", "until you close the page")]),
      P("Pour effacer votre langue, videz les données du site dans votre navigateur.",
        "To clear your language, clear the site's data in your browser.")),
    S("third", "Les autres services", "Other services",
      P("Cloudflare sert les pages et le fichier ISO (voir la {privacy}). Il essaie d'ajouter un "
        "script de mesure d'audience aux pages ; la politique de sécurité du site le bloque, "
        "il ne s'exécute pas. Discord, GitHub, Codeberg et GitLab, où mènent certains liens, "
        "ont leurs propres témoins et règles : ils ne s'appliquent qu'une fois que vous y êtes.",
        "Cloudflare serves the pages and the ISO file (see the {privacy}). It tries to add an "
        "audience measurement script to the pages; the site's security policy blocks it, so it "
        "never runs. Discord, GitHub, Codeberg and GitLab, where some links lead, have their "
        "own cookies and rules: they only apply once you are there.")),
    S("accounts", "Le site des comptes et Rift Community", "The accounts site and Rift Community",
      P("Le site des comptes Rift (account.rift.example) pose un témoin de session, qui vous "
        "garde connecté 14 jours au plus, et, si vous choisissez une langue, un témoin qui la "
        "retient un an ; aucun autre.",
        "The Rift accounts site (account.rift.example) sets one session cookie, which keeps "
        "you signed in for 14 days at most, and, if you pick a language, one cookie that "
        "remembers it for a year; no other."),
      P("Rift Community (community.rift.example) pose un témoin de session, 30 jours au plus, "
        "et, le temps de vous connecter avec votre compte Rift, un témoin de vérification de "
        "10 minutes ; aucun autre.",
        "Rift Community (community.rift.example) sets one session cookie, 30 days at most, "
        "and, while you sign in with your Rift account, one check cookie that lasts 10 "
        "minutes; no other."),
      P("Le panneau de l'équipe garde le jeton de la personne connectée dans le stockage de "
        "l'onglet (sessionStorage), jamais dans un témoin ; il disparaît à la fermeture de "
        "l'onglet.",
        "The team panel keeps the signed-in person's token in the tab's storage "
        "(sessionStorage), never in a cookie; it is gone when the tab closes.")),
    S("software", "Rift OS lui-même", "Rift OS itself",
      P("Le système n'envoie aucun rapport d'utilisation ni de plantage. Le navigateur "
        "(Firefox) que vous y utilisez a ses propres témoins, comme sur n'importe quel système.",
        "The system sends no usage or crash reports. The browser (Firefox) you use in it has "
        "its own cookies, as on any system.")),
]
COOKIES_SUMMARY = [
    ("Le site n'utilise aucun témoin et ne mesure pas l'audience, sauf un témoin de session "
     "si vous vous connectez pour laisser un avis.",
     "The site uses no cookies and does not measure its audience, except a session cookie "
     "if you sign in to leave a review."),
    ("Seule votre langue peut rester sur votre appareil, si vous la choisissez.",
     "Only your language can stay on your device, if you pick one."),
    ("Le site des comptes et Rift Community posent chacun un témoin de session ; le site des "
     "comptes, aussi un témoin de langue si vous en choisissez une.",
     "The accounts site and Rift Community each set a session cookie; the accounts site also "
     "a language cookie if you pick one."),
]

PAGES = {
    "cookies": (COOKIES, COOKIES_SUMMARY),
    "privacy": (PRIVACY_V1, PRIVACY_V1_SUMMARY),
    "terms": (TERMS_V1, TERMS_V1_SUMMARY),
    "betaterms": (BETA_TERMS, BETA_TERMS_SUMMARY),
}
