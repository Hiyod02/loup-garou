"""Tutoriel du meneur automatique.

Le téléphone est le meneur de la partie : il appelle les rôles, lance les
minuteurs, annonce les éliminations et calcule les points. Ce module fournit
les textes courts affichés au premier passage sur chaque écran, ainsi que le
contenu de l'écran « Tutoriel du meneur ».
"""
import profiles

STEPS = [
    {"key": "home", "title": "Le téléphone est le meneur",
     "text": "Le téléphone appelle les rôles, lance les minuteurs, annonce les morts "
             "et calcule les points. Tu n'as qu'à suivre les écrans."},
    {"key": "setup", "title": "Préparer la table",
     "text": "Choisis le nombre de joueurs ou un groupe enregistré. "
             "Le téléphone garde les rôles secrets et suit l'ordre officiel de la nuit."},
    {"key": "names", "title": "Les joueurs",
     "text": "Entre les pseudos des joueurs. Chaque joueur recevra son rôle en secret, "
             "un par un, sur le téléphone."},
    {"key": "roles", "title": "La composition",
     "text": "Choisis les rôles à la main ou prends un modèle automatique. "
             "Le téléphone vérifie le nombre de cartes et équilibre la partie."},
    {"key": "reveal", "title": "Distribution secrète",
     "text": "Passe le téléphone à chaque joueur. Lui seul regarde sa carte, "
             "puis appuie sur « Masquer » pour passer au joueur suivant."},
    {"key": "night", "title": "La nuit automatique",
     "text": "Le téléphone appelle chaque rôle, affiche le minuteur et choisit au hasard "
             "si le temps est écoulé. Les joueurs font leur choix directement sur l'écran."},
    {"key": "day", "title": "Le jour et le vote",
     "text": "Le téléphone annonce les éliminations de la nuit, lance le vote du village "
             "et prévient le Chasseur quand il doit tirer."},
    {"key": "victory", "title": "Fin de partie",
     "text": "Le téléphone affiche les gagnants, enregistre les points et propose "
             "la partie suivante, avec un classement cumulé en mode soirée."},
]

_BY_KEY = {step["key"]: index for index, step in enumerate(STEPS)}


def enabled():
    try:
        return bool(profiles.get_setting("tutorial_enabled", True))
    except Exception:
        return False


def set_enabled(value):
    try:
        profiles.set_setting("tutorial_enabled", bool(value))
    except Exception:
        pass


def seen():
    try:
        value = profiles.get_setting("tutorial_seen", {})
    except Exception:
        return {}
    return value if isinstance(value, dict) else {}


def should_show(key):
    return enabled() and key in _BY_KEY and not seen().get(key, False)


def mark_seen(key):
    if key not in _BY_KEY:
        return
    data = seen()
    data[key] = True
    try:
        profiles.set_setting("tutorial_seen", data)
    except Exception:
        pass


def reset():
    try:
        profiles.set_setting("tutorial_seen", {})
    except Exception:
        pass


def step_for(key):
    if key not in _BY_KEY:
        return None
    step = STEPS[_BY_KEY[key]]
    return {"key": key, "title": step["title"], "text": step["text"],
            "number": _BY_KEY[key] + 1, "total": len(STEPS)}


def count():
    return len(STEPS)
