"""Small result pages served by the backend (signup without script,
confirmation, unsubscribe). Same look as the static site, no script."""

import html

OTHER = {"fr": "en", "en": "fr"}

MESSAGES = {
    "subscribed": {
        "fr": ("Vérifiez votre boîte de réception",
               "Si l'adresse est valide, un courriel de confirmation est en route. "
               "Cliquez sur le lien qu'il contient pour finaliser l'inscription. "
               "Rien reçu d'ici quelques minutes ? Regardez dans les indésirables."),
        "en": ("Check your inbox",
               "If the address is valid, a confirmation email is on its way. "
               "Click the link inside to finish signing up. Nothing after a few "
               "minutes? Have a look in your spam folder."),
    },
    "bad_email": {
        "fr": ("Cette adresse ne semble pas valide",
               "Vérifiez l'adresse courriel saisie, puis réessayez."),
        "en": ("That address doesn't look right",
               "Check the email address you typed, then try again."),
    },
    "no_consent": {
        "fr": ("Il manque votre accord",
               "Cochez la case pour accepter de recevoir un courriel au lancement, "
               "puis réessayez."),
        "en": ("We need your consent",
               "Tick the box to agree to get an email at launch, then try again."),
    },
    "rate": {
        "fr": ("Un instant",
               "Trop de demandes en peu de temps. Réessayez un peu plus tard."),
        "en": ("Hold on",
               "Too many requests in a short time. Please try again a little later."),
    },
    "confirm_ask": {
        "fr": ("Confirmez votre inscription",
               "En confirmant, vous acceptez de recevoir un seul courriel, au lancement "
               "de Rift OS. Vous pourrez vous désabonner en un clic."),
        "en": ("Confirm your signup",
               "By confirming, you agree to get one email, when Rift OS launches. "
               "You can unsubscribe in one click."),
    },
    "confirmed": {
        "fr": ("C'est confirmé, vous êtes sur la liste",
               "Merci ! Nous vous écrirons quand Rift OS sera prêt. Chaque "
               "courriel contient un lien pour vous désabonner."),
        "en": ("You're on the list",
               "Thank you! We'll write to you when Rift OS is ready. Every "
               "email has a link to unsubscribe."),
    },
    "confirm_already": {
        "fr": ("Adresse déjà confirmée",
               "Votre adresse est déjà sur la liste. Rien d'autre à faire."),
        "en": ("Address already confirmed",
               "Your address is already on the list. Nothing else to do."),
    },
    "confirm_expired": {
        "fr": ("Ce lien a expiré",
               "Les liens de confirmation sont valables 48 heures. Inscrivez-vous "
               "de nouveau pour en recevoir un autre."),
        "en": ("This link has expired",
               "Confirmation links work for 48 hours. Sign up again to get a new one."),
    },
    "invalid": {
        "fr": ("Ce lien ne fonctionne pas",
               "Il est incomplet, expiré ou a déjà été remplacé par un plus récent. "
               "Copiez le lien en entier depuis le courriel, ou inscrivez-vous de nouveau."),
        "en": ("This link doesn't work",
               "It is incomplete, expired or was replaced by a newer one. Copy the "
               "whole link from the email, or sign up again."),
    },
    "unsub_ask": {
        "fr": ("Se désabonner",
               "Vous ne recevrez plus aucun courriel de Rift OS."),
        "en": ("Unsubscribe",
               "You will not get any more emails from Rift OS."),
    },
    "unsub_done": {
        "fr": ("Vous êtes désabonné",
               "C'est fait : vous ne recevrez plus de courriels de Rift OS. "
               "Votre adresse sera effacée sous 30 jours."),
        "en": ("You're unsubscribed",
               "Done: you won't get any more emails from Rift OS. Your address "
               "will be deleted within 30 days."),
    },
    "unsub_already": {
        "fr": ("Vous êtes déjà désabonné",
               "Cette adresse ne reçoit plus de courriels de Rift OS."),
        "en": ("You're already unsubscribed",
               "This address no longer gets emails from Rift OS."),
    },
    "join_ok": {
        "fr": ("Candidature envoyée",
               "Merci ! La Rift Team lit chaque candidature et vous répond sur Discord ou par "
               "courriel. Rien d'autre à faire pour l'instant."),
        "en": ("Application sent",
               "Thank you! The Rift Team reads every application and answers you on Discord "
               "or by email. Nothing else to do for now."),
    },
    "join_error": {
        "fr": ("Il manque quelque chose",
               "Revenez au formulaire et vérifiez l'adresse courriel, le nom Discord, le texte "
               "(30 caractères au moins) et la case d'accord."),
        "en": ("Something is missing",
               "Go back to the form and check the email address, the Discord name, the text "
               "(30 characters at least) and the consent box."),
    },
    "join_rate": {
        "fr": ("Un instant",
               "Trop de candidatures en peu de temps. Réessayez dans une heure."),
        "en": ("Hold on",
               "Too many applications in a short time. Please try again in an hour."),
    },
    "not_found": {
        "fr": ("Page introuvable", "Cette adresse n'existe pas sur le site."),
        "en": ("Page not found", "This address does not exist on the site."),
    },
}

BUTTONS = {
    "confirm_ask": {"fr": "Confirmer mon adresse", "en": "Confirm my address"},
    "unsub_ask": {"fr": "Me désabonner", "en": "Unsubscribe me"},
}

NEWS = {
    "fr": "Envoyez-moi aussi, de temps en temps, quelques nouvelles du projet (facultatif).",
    "en": "Also send me a bit of project news now and then (optional).",
}

# the V1 site has its French home at the root
HOME = {"fr": ("/", "Retour à l'accueil"), "en": ("/en/", "Back to the home page")}
BRAND_ALT = {"fr": "Rift OS, accueil", "en": "Rift OS, home"}


def _t(text: str) -> str:
    """Escape for a text node; apostrophes stay readable."""
    return html.escape(text, quote=False)


def _block(kind: str, lang: str, form_action: str | None, token: str | None) -> str:
    title, text = MESSAGES[kind][lang]
    parts = [f'<section class="result-block" lang="{lang}">',
             f"<h1>{_t(title)}</h1>", f"<p>{_t(text)}</p>"]
    if form_action and token:
        parts.append(f'<form method="post" action="{html.escape(form_action)}">'
                     f'<input type="hidden" name="t" value="{html.escape(token)}">')
        if kind == "confirm_ask":
            # the only place the news choice is made, unticked to start with
            parts.append('<label class="check"><input type="checkbox" name="news" value="on">'
                         f"<span>{_t(NEWS[lang])}</span></label>")
        parts.append(f'<button class="btn btn-accent" type="submit">'
                     f"{_t(BUTTONS[kind][lang])}</button></form>")
    href, label = HOME[lang]
    parts.append(f'<p class="result-home"><a href="{href}">{_t(label)}</a></p>')
    parts.append("</section>")
    return "".join(parts)


def render(kind: str, lang: str | None, form_action: str | None = None,
           token: str | None = None) -> str:
    """A page in the visitor's language. Without a known language (a link we
    could not match) both languages are shown, French first."""
    langs = [lang] if lang in OTHER else ["fr", "en"]
    title = MESSAGES[kind][langs[0]][0]
    blocks = "\n".join(_block(kind, l, form_action, token) for l in langs)
    return _shell(langs[0], title, blocks)


TASK = {
    "offered": {"fr": "Une tâche pour vous", "en": "A task for you"},
    "accepted": {"fr": "La tâche est à vous", "en": "The task is yours"},
    "declined": {"fr": "C'est noté, vous avez refusé", "en": "Noted, you declined"},
    "taken": {"fr": "Quelqu'un l'a déjà prise", "en": "Someone already took it"},
    "closed": {"fr": "Cette tâche est fermée", "en": "This task is closed"},
    "invalid": {"fr": "Lien inconnu", "en": "Unknown link"},
}
TASK_TEXT = {
    "offered": {"fr": "La première personne qui accepte prend la tâche.",
                "en": "The first person who accepts takes the task."},
    "accepted": {"fr": "Merci ! Quand elle sera finie, dites-le dans les salons de l'équipe : "
                       "ses points s'ajouteront à votre Trust Score.",
                 "en": "Thank you! When it is done, say so in the team channels: its points "
                       "will be added to your Trust Score."},
    "declined": {"fr": "Pas de souci. D'autres tâches viendront.",
                 "en": "No problem. Other tasks will come."},
    "taken": {"fr": "Merci quand même ! D'autres tâches viendront.",
              "en": "Thanks anyway! Other tasks will come."},
    "closed": {"fr": "L'équipe l'a retirée. Rien d'autre à faire.",
               "en": "The team withdrew it. Nothing else to do."},
    "invalid": {"fr": "Ce lien ne correspond à aucune tâche.",
                "en": "This link does not match any task."},
}
TASK_BUTTONS = {"accept": {"fr": "Accepter", "en": "Accept"},
                "decline": {"fr": "Refuser", "en": "Decline"}}
TASK_POINTS = {"fr": "%d points", "en": "%d points"}


def render_task(state: str, task: dict | None, lang: str | None, token: str | None) -> str:
    """The page behind a task link. The buttons only show while the offer is open."""
    langs = [lang] if lang in OTHER else ["fr", "en"]
    blocks = []
    for l in langs:
        parts = [f'<section class="result-block" lang="{l}">', f"<h1>{_t(TASK[state][l])}</h1>"]
        if task and state != "invalid":
            parts.append(f"<h2>{_t(task['title'])}</h2>")
            parts.append(f"<p>{_t(TASK_POINTS[l] % task['points'])}</p>")
            if task.get("details"):
                parts.append(f"<p>{_t(task['details'])}</p>")
        parts.append(f"<p>{_t(TASK_TEXT[state][l])}</p>")
        if token:
            for answer, cls in (("accept", "btn btn-accent"), ("decline", "btn")):
                parts.append('<form method="post" action="/api/team/task">'
                             f'<input type="hidden" name="t" value="{html.escape(token)}">'
                             f'<input type="hidden" name="answer" value="{answer}">'
                             f'<button class="{cls}" type="submit">'
                             f"{_t(TASK_BUTTONS[answer][l])}</button></form>")
        parts.append("</section>")
        blocks.append("".join(parts))
    return _shell(langs[0], TASK[state][langs[0]], "\n".join(blocks))


def _shell(main_lang: str, title: str, blocks: str) -> str:
    home, _ = HOME[main_lang]
    return f"""<!DOCTYPE html>
<html lang="{main_lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#141318">
<title>{_t(title)} · Rift OS</title>
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body class="page-result">
<header class="topbar"><a class="brand" href="{home}" aria-label="{BRAND_ALT[main_lang]}">
<img src="/assets/rift-mark.svg" alt="" width="28" height="28"><span>Rift OS</span></a></header>
<main id="main" class="result card">
{blocks}
</main>
</body>
</html>
"""
