"""Interface du jeu Loup-Garou.

Tous les écrans sont construits avec les composants de ui.py pour garder un
rendu homogène : accueil, préparation, rôles, nuit, jour, victoire, statistiques,
joueurs, historique et paramètres. Les règles du jeu restent dans game.py.
"""
import os
import time
import unicodedata
from datetime import datetime

from kivy.config import Config
Config.set("graphics", "orientation", "portrait")
# Clavier virtuel du système (et non le clavier interne de Kivy) sur Android.
Config.set("kivy", "keyboard_mode", "system")
Config.set("kivy", "keyboard_layout", "")

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.clock import Clock
from kivy.graphics import (Color, RoundedRectangle, Rectangle, Ellipse, Line,
                           InstructionGroup)
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.image import Image

from game import (Game, GameError, BASE_ROLES, UNIQUE_ROLES, WOLF_ROLES, WOLF_TEAM,
                  SOLO_ROLES, NIGHT_ORDER, GROUP_ROLES, COMEDIEN_POWERS,
                  preset_composition)
import events as event_cards
from storage import (save_group, delete_group, save_current_game,
                     load_current_game, clear_current_game)
from statistics import (ROLE_POINTS, COUPLE_POINTS, TRANSFORMED_WOLF_LABEL,
                        TRANSFORMED_WOLF_POINTS, ANGE_CONVERTED_WIN_POINTS, points_for,
                        camp_won)
from narration import Narrator
from audio import AudioManager
import android_keyboard
import profiles
import platform_tools
import soiree_badges
import points_detail
import tutorial
import ui
from ui import (THEME, make_label, make_paragraph, make_button, soft_button, eyebrow,
                Card, ChoiceButton, MenuItem, RoundedButton, RoundedInput, RoundedSlider,
                Avatar, make_scroll, confirm_elimination, show_confirm)

# ---------------------------------------------------------------------------
# Données des rôles
# ---------------------------------------------------------------------------
ROLE_COLORS = {
    "Voleur": (0.42, 0.34, 0.62, 1),
    "Cupidon": (0.82, 0.38, 0.52, 1),
    "Salvateur": (0.22, 0.52, 0.60, 1),
    "Voyante": (0.30, 0.48, 0.72, 1),
    "Loup-Garou": (0.62, 0.25, 0.25, 1),
    "Sorcière": (0.43, 0.34, 0.62, 1),
    "Villageois": (0.28, 0.55, 0.38, 1),
    "Chasseur": (0.65, 0.40, 0.18, 1),
    "Petite Fille": (0.72, 0.48, 0.68, 1),
    "Joueur de flûte": (0.46, 0.32, 0.68, 1),
    "Ancien": (0.45, 0.40, 0.28, 1),
    "Idiot du Village": (0.50, 0.56, 0.30, 1),
    "Renard": (0.80, 0.42, 0.14, 1),
    "Loup-Garou Blanc": (0.55, 0.65, 0.78, 1),
    "Ange": (0.82, 0.68, 0.25, 1),
    "Grand Méchant Loup": (0.48, 0.15, 0.15, 1),
    "Infect Père des Loups": (0.42, 0.20, 0.34, 1),
    "Chien-Loup": (0.58, 0.45, 0.30, 1),
    "Enfant Sauvage": (0.35, 0.52, 0.30, 1),
    "Bouc Émissaire": (0.55, 0.48, 0.36, 1),
    "Corbeau": (0.25, 0.25, 0.32, 1),
    "Pyromane": (0.80, 0.35, 0.12, 1),
    "Montreur d'Ours": (0.50, 0.38, 0.22, 1),
    "Gitane": (0.66, 0.30, 0.50, 1),
    "Deux Sœurs": (0.74, 0.46, 0.58, 1),
    "Trois Frères": (0.36, 0.50, 0.64, 1),
    "Juge Bègue": (0.42, 0.44, 0.56, 1),
    "Chevalier à l'Épée Rouillée": (0.52, 0.55, 0.62, 1),
    "Comédien": (0.70, 0.44, 0.24, 1),
    "Servante Dévouée": (0.38, 0.56, 0.52, 1),
    "Abominable Sectaire": (0.56, 0.16, 0.42, 1),
    "Garde Champêtre": (0.34, 0.46, 0.28, 1),
    "Villageois-Villageois": (0.28, 0.55, 0.38, 1),
}
ROLE_INFO = {
    "Villageois": {"camp": "Village", "picto": "house",
        "description": "Simple habitant du village, il démasque les Loups-Garous pendant le vote."},
    "Loup-Garou": {"camp": "Loups-Garous", "picto": "wolf",
        "description": "Il dévore un habitant chaque nuit et se cache parmi les villageois."},
    "Voyante": {"camp": "Village", "picto": "eye",
        "description": "Chaque nuit, elle découvre le rôle secret d'un joueur de son choix."},
    "Sorcière": {"camp": "Village", "picto": "flask",
        "description": "Elle possède une potion de vie et une potion de mort, une fois chacune : elle peut les utiliser la même nuit."},
    "Chasseur": {"camp": "Village", "picto": "bow",
        "description": "Quand il meurt, quelle qu'en soit la cause, il tire et élimine immédiatement un autre joueur de son choix."},
    "Cupidon": {"camp": "Village", "picto": "heart",
        "description": "La première nuit, il désigne deux amoureux : si l'un meurt, l'autre meurt de chagrin."},
    "Voleur": {"camp": "Ambigus", "picto": "mask",
        "description": "La première nuit, il regarde les deux cartes centrales et peut échanger sa carte contre l'une d'elles. Si les deux sont des Loups-Garous, il doit en prendre une."},
    "Petite Fille": {"camp": "Village", "picto": "child",
        "description": "Elle peut espionner les Loups-Garous en entrouvrant les yeux pendant leur tour. Si un loup la surprend, les loups peuvent la dévorer à la place de leur victime."},
    "Salvateur": {"camp": "Village", "picto": "shield",
        "description": "Chaque nuit, il protège un joueur de la mort des Loups-Garous, jamais deux nuits de suite. Il peut se protéger lui-même."},
    "Joueur de flûte": {"camp": "Solitaire", "picto": "flute",
        "description": "Chaque nuit, il charme deux nouveaux joueurs. Il gagne seul dès que tous les autres joueurs en jeu sont charmés."},
    "Ancien": {"camp": "Village", "picto": "elder",
        "description": "Il survit à sa première morsure des Loups-Garous. Éliminé par le vote, la potion de la Sorcière ou le tir du Chasseur, il fait perdre au village tous ses pouvoirs."},
    "Idiot du Village": {"camp": "Village", "picto": "jester",
        "description": "S'il est désigné par le vote, il retourne sa carte : il est gracié, perd son droit de vote et il n'y a pas de nouveau vote ce jour-là. Une seconde désignation l'élimine."},
    "Renard": {"camp": "Village", "picto": "fox",
        "description": "Chaque nuit, il peut flairer un groupe de trois joueurs voisins. Si aucun loup n'y est, il perd son pouvoir pour toujours."},
    "Loup-Garou Blanc": {"camp": "Solitaire", "picto": "white_wolf",
        "description": "Il dévore avec les loups. Une nuit sur deux, il élimine un autre loup. Il gagne seul, dernier survivant."},
    "Ange": {"camp": "Solitaire", "picto": "angel",
        "description": "S'il est éliminé au premier tour (nuit 1 ou vote du jour 1), il gagne seul. Sinon, il devient simple Villageois."},
    "Grand Méchant Loup": {"camp": "Loups-Garous", "picto": "big_wolf",
        "description": "Il dévore avec les loups. Tant qu'aucun Loup-Garou, Enfant Sauvage ou Chien-Loup n'est éliminé, il dévore une seconde victime chaque nuit."},
    "Infect Père des Loups": {"camp": "Loups-Garous", "picto": "infect",
        "description": "Une fois par partie, il infecte la victime des loups au lieu de la dévorer : elle devient Loup-Garou et garde son éventuel pouvoir nocturne."},
    "Chien-Loup": {"camp": "Ambigus", "picto": "dog_wolf",
        "description": "La première nuit, il choisit définitivement d'être Villageois ou Loup-Garou."},
    "Enfant Sauvage": {"camp": "Ambigus", "picto": "wild_child",
        "description": "La première nuit, il choisit un modèle. Si ce modèle est éliminé, il devient Loup-Garou et dévore avec les loups dès la nuit suivante."},
    # Nouveaux rôles (Nouvelle Lune, Le Village, Personnages)
    "Bouc Émissaire": {"camp": "Village", "picto": "goat",
        "description": "S'il y a égalité lors du vote, il est éliminé. Avant de perdre sa carte, il désigne les joueurs qui auront le droit de voter le lendemain."},
    "Corbeau": {"camp": "Village", "picto": "crow",
        "description": "Chaque nuit, il désigne un joueur : celui-ci reçoit 2 voix supplémentaires lors du prochain vote du village."},
    "Pyromane": {"camp": "Village", "picto": "flame",
        "description": "Une seule fois dans la partie, il désigne une maison la nuit. Si les Loups-Garous dévorent son habitant, le premier loup à droite de la victime est carbonisé et il n'y a aucune victime."},
    "Montreur d'Ours": {"camp": "Village", "picto": "bear",
        "description": "Chaque matin, son ours grogne si un Loup-Garou est l'un de ses deux voisins vivants. S'il est infecté, l'ours grogne toujours."},
    "Gitane": {"camp": "Village", "picto": "cards",
        "description": "Elle dispose des 5 cartes Spiritisme. Chaque nuit, elle en choisit une, une question et un joueur qui devient Spirite le matin. La question est posée au premier éliminé, puis la carte est défaussée."},
    "Deux Sœurs": {"camp": "Village", "picto": "sisters",
        "description": "Les deux Sœurs se reconnaissent la première nuit. Elles jouent 2 cartes pour 2 joueurs."},
    "Trois Frères": {"camp": "Village", "picto": "brothers",
        "description": "Les trois Frères se reconnaissent la première nuit. Ils jouent 3 cartes pour 3 joueurs."},
    "Juge Bègue": {"camp": "Village", "picto": "judge",
        "description": "Une fois par partie, il peut exiger un second vote immédiat sans débat. Il signe de sa marque la première nuit pour se faire reconnaître."},
    "Chevalier à l'Épée Rouillée": {"camp": "Village", "picto": "sword",
        "description": "S'il est dévoré par les Loups-Garous, le premier loup à sa gauche est contaminé et meurt au début de la nuit suivante. Le village découvre son rôle le matin."},
    "Comédien": {"camp": "Village", "picto": "theater",
        "description": "Il possède 3 cartes-pouvoirs (Voyante, Renard, Salvateur) choisies avant la partie. Chacune s'utilise une seule fois, puis la carte est retirée."},
    "Servante Dévouée": {"camp": "Village", "picto": "broom",
        "description": "Juste avant la révélation du vote, elle peut prendre la carte du joueur éliminé sans la dévoiler. Elle ne peut pas le faire si elle est amoureuse. Le nouveau rôle est réinitialisé et les effets du mort sont annulés."},
    "Abominable Sectaire": {"camp": "Solitaire", "picto": "sect",
        "description": "Le village est divisé en deux groupes. Il gagne seul dès que tous les joueurs de l'autre groupe sont éliminés. Infecté, il devient Loup-Garou."},
    "Garde Champêtre": {"camp": "Village", "picto": "lantern",
        "description": "Il reçoit des cartes Événement hors Spiritisme et en annonce une chaque matin à la place du tirage. Il est nommé par le Capitaine."},
    "Villageois-Villageois": {"camp": "Village", "picto": "house",
        "description": "Simple villageois sans pouvoir : sa carte a deux faces Villageois."},
}
CAMP_COLORS = {
    "Village": (0.13, 0.47, 0.31, 1),
    "Loups-Garous": (0.62, 0.20, 0.20, 1),
    "Solitaire": (0.44, 0.30, 0.66, 1),
    "Couple": (0.88, 0.30, 0.55, 1),
    "Ambigus": (0.72, 0.47, 0.16, 1),
}


def role_slug(role):
    """Nom de fichier simple pour assets/roles/<slug>.png."""
    text = unicodedata.normalize("NFKD", role).encode("ascii", "ignore").decode("ascii")
    parts = "".join(c if c.isalnum() else "_" for c in text.lower()).split("_")
    return "_".join(p for p in parts if p) or "role"


def role_image_path(role):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "roles",
                        role_slug(role) + ".png")


def role_camp(role):
    return ROLE_INFO.get(role, {}).get("camp", "Village")


# Boutons de filtre de l'écran Composition : (camp, libellé).
ROLE_FILTERS = (("Tous", "Tous"), ("Village", "Village"),
                ("Loups-Garous", "Loups-Garous"), ("Solitaire", "Solitaires"),
                ("Ambigus", "Ambigus"))


def role_matches_filter(role, camp):
    """Vrai si le rôle doit être affiché pour ce filtre de camp."""
    if camp in (None, "Tous"):
        return True
    return role_camp(role) == camp


def player_camp(player, lovers=()):
    if player.pseudo in (lovers or ()):
        return "Couple"
    if getattr(player, "bredin", False):
        return "Loups-Garous"
    if player.role in WOLF_ROLES:
        return "Loups-Garous"
    if player.role in SOLO_ROLES:
        return "Solitaire"
    return "Village"


# Symbole de camp : le camp reste lisible sans distinguer les couleurs.
CAMP_SYMBOLS = {"Village": "(V)", "Loups-Garous": "(L)", "Solitaire": "(S)",
                "Couple": "(C)", "Ambigus": "(A)"}


def camp_label(camp):
    return f"{CAMP_SYMBOLS.get(camp, '(?)')} {camp}"


def game_results(game):
    """Calcule camp, victoire et points de chaque joueur d'une partie."""
    lovers = set(game.lovers or ())
    infectes = {e.get("target") for e in (game.action_log or [])
                if isinstance(e, dict)
                and e.get("action") == "Infect Père des Loups"
                and e.get("result") == "infecté, devient Loup-Garou"}
    rows = []
    for p in game.players:
        camp = player_camp(p, lovers)
        won = camp_won(camp, game.winner, p.role)
        points = points_for(p.role, won, p.pseudo in lovers, game.winner,
                            p.initial_role, p.pseudo in infectes)
        rows.append({"player": p, "camp": camp, "won": won, "points": points})
    return rows


def archive_camp(role, is_lover):
    """Camp d'un joueur archivé, comme player_camp pour une partie en cours."""
    if is_lover:
        return "Couple"
    if role in WOLF_ROLES:
        return "Loups-Garous"
    if role in SOLO_ROLES:
        return "Solitaire"
    return "Village"


def _infected_names(actions):
    return {e.get("target") for e in (actions or [])
            if isinstance(e, dict) and e.get("action") == "Infect Père des Loups"
            and e.get("result") == "infecté, devient Loup-Garou"}


def points_rows_from_game(game):
    """Lignes du détail des points pour la partie en cours."""
    lovers = set(game.lovers or ())
    infected = _infected_names(game.action_log)
    rows = []
    for row in game_results(game):
        p = row["player"]
        info = points_detail.explain_player(
            p.role, row["won"], row["points"], is_lover=p.pseudo in lovers,
            winner=game.winner, initial_role=p.initial_role or p.role,
            infected=p.pseudo in infected)
        rows.append({"name": p.pseudo, "role": p.role,
                     "initial_role": p.initial_role or p.role,
                     "camp": row["camp"], "won": row["won"],
                     "points": int(row["points"]), **info})
    return rows


def points_rows_from_archive(item):
    """Lignes du détail des points pour une partie archivée."""
    details = item.get("details") if isinstance(item.get("details"), dict) else {}
    extra = {p.get("id"): p for p in (details.get("players") or [])
             if isinstance(p, dict) and p.get("id")}
    lovers = {str(x) for x in (details.get("lovers") or [])}
    infected = _infected_names(details.get("journal"))
    rows = []
    for mp in item.get("players") or []:
        if not isinstance(mp, dict):
            continue
        pid = mp.get("player_id")
        info = extra.get(pid, {})
        name = mp.get("name") or info.get("pseudo") or "Joueur"
        role = mp.get("role") or info.get("role") or "Inconnu"
        initial = info.get("initial_role") or role
        is_lover = str(pid) in lovers
        won = bool(mp.get("won"))
        points = int(mp.get("points") or 0)
        explain = points_detail.explain_player(
            role, won, points, is_lover=is_lover, winner=item.get("winner"),
            initial_role=initial, infected=name in infected)
        rows.append({"name": name, "role": role, "initial_role": initial,
                     "camp": archive_camp(role, is_lover), "won": won,
                     "points": points, **explain})
    return rows


def points_amount_text(value):
    value = int(value)
    return (f"+{value}" if value > 0 else str(value)) + " pt" + ("s" if abs(value) > 1 else "")


def points_short(value):
    value = int(value)
    return f"{value} pt{'s' if abs(value) > 1 else ''}"


def show_points_dialog(rows, title="Détail des points"):
    """Ouvre une fenêtre qui explique les points de chaque joueur."""
    rows = sorted(list(rows or []), key=lambda r: (-int(r.get("points") or 0),
                                                    str(r.get("name", "")).casefold()))
    dialog = ui.Dialog(title, size_hint=(0.94, None),
                       height=min(dp(650), Window.height - dp(24)))
    scroll, box = ui.make_scroll(spacing=dp(8))
    scroll.size_hint_y = 1
    box.add_widget(make_paragraph(
        "Chaque ligne montre la règle appliquée au joueur. Le barème ne change pas.",
        size=12.5, color=ui.THEME["muted"]))
    if not rows:
        box.add_widget(make_paragraph("Aucun joueur à détailler.", size=14,
                                      color=ui.THEME["muted"]))
    for entry in rows:
        points = int(entry.get("points") or 0)
        card = Card(padding=[dp(12), dp(10)], spacing=dp(2),
                    fill=ui.THEME["surface_alt"], radius=dp(14))
        top = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(8))
        name_label = make_label(entry.get("name", "?"), 14.5, dp(26), bold=True, halign="left")
        name_label.shorten = True
        name_label.max_lines = 1
        top.add_widget(name_label)
        tone = (ui.THEME["green"] if points > 0 else
                (ui.THEME["red"] if points < 0 else ui.THEME["muted"]))
        top.add_widget(make_label(points_amount_text(points), 15, dp(26), bold=True,
                                  color=tone, halign="right", width=dp(76)))
        card.add_widget(top)
        role_text = entry.get("role") or "Inconnu"
        initial = entry.get("initial_role") or role_text
        if initial != role_text:
            role_text = f"{role_text} (départ : {initial})"
        camp = entry.get("camp") or "Village"
        card.add_widget(make_paragraph(
            f"{camp_label(camp)} · {role_text} · {entry.get('outcome', '')}",
            size=12.5, bold=True, color=camp_text_color(camp)))
        card.add_widget(make_paragraph(entry.get("note", ""), size=12.5,
                                       color=ui.THEME["muted"]))
        box.add_widget(card)
    dialog.body.add_widget(scroll)
    dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
    dialog.open()
    return dialog


def camp_text_color(camp):
    """Couleur lisible d'un camp sur les surfaces claires ou sombres."""
    if ui.DARK_MODE:
        colors = {"Village": (0.42, 0.82, 0.60, 1), "Loups-Garous": (0.95, 0.52, 0.52, 1),
                  "Solitaire": (0.74, 0.62, 0.96, 1), "Couple": (0.98, 0.56, 0.76, 1),
                  "Ambigus": (0.96, 0.72, 0.38, 1)}
    else:
        colors = {"Village": (0.09, 0.43, 0.27, 1), "Loups-Garous": (0.68, 0.19, 0.19, 1),
                  "Solitaire": (0.42, 0.27, 0.64, 1), "Couple": (0.78, 0.25, 0.48, 1),
                  "Ambigus": (0.62, 0.38, 0.08, 1)}
    return colors.get(camp, ui.THEME["text"])


def team_color(role, is_couple=False):
    # Les amoureux sont toujours identifiés en rose, indépendamment de leur rôle.
    if is_couple:
        return camp_text_color("Couple")
    if role in WOLF_ROLES:
        return camp_text_color("Loups-Garous")
    if role in SOLO_ROLES:
        return camp_text_color("Solitaire")
    return camp_text_color("Village")


def winner_color(winner):
    return {"Village": camp_text_color("Village"),
            "Loups-Garous": camp_text_color("Loups-Garous"),
            "Amoureux": camp_text_color("Couple"),
            "Joueur de flûte": camp_text_color("Solitaire"),
            "Loup-Garou Blanc": camp_text_color("Solitaire"),
            "Ange": camp_text_color("Solitaire")}.get(winner, ui.THEME["accent"])


def full_card_height():
    """Hauteur de la grande carte, adaptée à l'écran du téléphone."""
    return max(dp(200), min(dp(348), Window.height - dp(256)))


def compact_card_height():
    """Hauteur des cartes de composition, adaptée aux petits écrans."""
    return max(dp(96), min(dp(104), Window.height * 0.15))


class RoleCard(Widget):
    """Carte de rôle dessinée au canvas : dégradé, coins arrondis, pictogramme.

    Une illustration PNG est utilisée si assets/roles/<role>.png existe.
    Sinon le pictogramme vectoriel est dessiné directement sur le canvas.
    """

    def __init__(self, role, compact=False, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.compact = compact
        info = ROLE_INFO.get(role, {"camp": "Village", "picto": "house",
                                    "description": "Rôle mystérieux."})
        self.camp = info.get("camp", "Village")
        self.picto = info.get("picto", "house")
        self.description = info.get("description", "")
        self.camp_color = CAMP_COLORS.get(self.camp, CAMP_COLORS["Village"])
        self._bg = InstructionGroup()
        self._picto_group = InstructionGroup()
        self.canvas.before.add(self._bg)
        self.canvas.after.add(self._picto_group)
        self.badge = Label(text=camp_label(self.camp).upper(), bold=True, color=(1, 1, 1, 1),
                           halign="center", valign="middle", size_hint=(None, None))
        self.name_label = Label(text=role, bold=True, color=(1, 1, 1, 1),
                                halign="left" if compact else "center", valign="middle",
                                size_hint=(None, None))
        self.desc_label = Label(text=self.description, color=(1, 1, 1, 0.92),
                                halign="left" if compact else "center", valign="middle",
                                size_hint=(None, None))
        for widget in (self.badge, self.name_label, self.desc_label):
            self.add_widget(widget)
        self._image_widget = None
        path = role_image_path(role)
        if os.path.isfile(path):
            self._image_widget = Image(source=path, size_hint=(None, None),
                                       allow_stretch=True, keep_ratio=True)
            self.add_widget(self._image_widget)
        self.bind(pos=self._refresh, size=self._refresh)
        self._refresh()

    # ---------- mesure du texte ----------
    @staticmethod
    def _measure(label, width=None):
        label.max_lines = 0
        label.shorten = False
        label.text_size = (max(1.0, width), None) if width else (None, None)
        label.texture_update()
        return label.texture_size

    def _fit_font(self, label, width, max_height, max_font, min_font):
        size = float(max_font)
        while True:
            label.font_size = sp(size)
            text_w, text_h = self._measure(label, width)
            if text_h <= max_height or size <= min_font:
                return text_w, text_h
            size -= 1.0

    def _place_label(self, label, box, needed_height):
        bx, by, bw, bh = box
        inner_w = max(1.0, bw - dp(4))
        inner_h = max(1.0, bh)
        label.pos = (bx + dp(2), by)
        label.size = (inner_w, inner_h)
        label.text_size = (inner_w, inner_h)
        if needed_height > inner_h + 0.5:
            line = max(label.font_size * 1.25, 1.0)
            label.max_lines = max(1, int(inner_h // line))
            label.shorten = True
        else:
            label.max_lines = 0
            label.shorten = False
        label.texture_update()

    def _fit_badge(self, max_width, max_height):
        self.badge.text = camp_label(self.camp).upper()
        max_width = max(dp(34), max_width)
        size = 13.0
        natural = 0.0
        while True:
            self.badge.font_size = sp(size)
            natural = self._measure(self.badge)[0] + dp(10)
            if natural <= max_width or size <= 7.0:
                break
            size -= 0.5
        width = min(max_width, max(dp(34), natural))
        self.badge.text_size = (max(1.0, width - dp(8)), None)
        self.badge.texture_update()
        height = max(dp(16), min(max_height, self.badge.texture_size[1] + dp(4)))
        self.badge.size = (width, height)
        self.badge.shorten = natural > width + 0.5
        self.badge.max_lines = 1 if self.badge.shorten else 0
        self.badge.text_size = (max(1.0, width - dp(8)), max(1.0, height - dp(2)))
        self.badge.texture_update()
        return width, height

    # ---------- dessin ----------
    def _refresh(self, *_):
        x, y = self.pos
        w, h = self.size
        if w < dp(24) or h < dp(28):
            return
        self._bg.clear()
        self._picto_group.clear()
        radius = min(dp(20) if not self.compact else dp(14), w / 2.0, h / 2.0)
        top = self.camp_color[:3]
        bottom = tuple(c * 0.34 + 0.05 for c in top)
        steps = max(32, int(h / max(1.0, dp(1.5))))
        strip = h / float(steps)
        for index in range(steps):
            t = index / float(steps - 1)
            sy = y + strip * index
            color = tuple(top[i] * (1 - t) + bottom[i] * t for i in range(3))
            if sy < y + radius:
                dist = sy - y
            elif sy + strip > y + h - radius:
                dist = (y + h) - (sy + strip)
            else:
                dist = radius
            inset = 0.0
            if dist < radius:
                delta = radius - max(0.0, dist)
                inset = radius - (max(0.0, radius * radius - delta * delta)) ** 0.5
            self._bg.add(Color(color[0], color[1], color[2], 1))
            self._bg.add(Rectangle(pos=(x + inset, sy),
                                   size=(max(0.0, w - 2 * inset), strip + 1)))
        self._bg.add(Color(*self.camp_color))
        border = dp(0.8)
        self._bg.add(Line(rounded_rectangle=(x + border, y + border, w - 2 * border,
                                             h - 2 * border, radius), width=dp(1.6)))

        if self.compact:
            badge_box, name_box, desc_box, picto_box = self._compact_layout(x, y, w, h)
        else:
            badge_box, name_box, desc_box, picto_box = self._full_layout(x, y, w, h)

        bx, by, bw, bh = badge_box
        self.badge.pos = (bx, by)
        self._bg.add(Color(1, 1, 1, 0.24))
        self._bg.add(RoundedRectangle(pos=(bx, by), size=(bw, bh),
                                      radius=[min(bh / 2.0, bw / 2.0)]))
        if picto_box and picto_box[2] >= dp(16):
            px, py, pw, ph = picto_box
            self._place_picto(px + pw / 2.0, py + ph / 2.0, min(pw, ph))
        elif self._image_widget:
            self._image_widget.opacity = 0

    def _compact_layout(self, x, y, w, h):
        # Carte compacte : image à gauche, puis camp, nom et description
        # empilés à droite. Le nom garde toute la largeur, même pour les
        # rôles longs (« Infect Père des Loups », « Grand Méchant Loup »).
        margin = dp(8)
        pic = max(dp(20), min(h - 2 * margin, w * 0.24, dp(64)))
        pic_box = (x + margin, y + (h - pic) / 2.0, pic, pic)
        text_x = x + margin + pic + dp(8)
        text_w = max(dp(1), x + w - margin - text_x)
        row_top = y + h - margin
        badge_w, badge_h = self._fit_badge(text_w * 0.6, min(dp(19), h * 0.22))
        badge_box = (text_x, row_top - badge_h, badge_w, badge_h)
        name_top = row_top - badge_h - dp(2)
        name_max = min(dp(42), h * 0.36)
        self.name_label.halign = "left"
        self.name_label.valign = "middle"
        _, name_needed = self._fit_font(self.name_label, text_w - dp(4), name_max, 17.5, 12.0)
        name_h = min(name_needed, name_max)
        name_box = (text_x, name_top - name_h, text_w, name_h)
        desc_top = name_top - name_h - dp(2)
        desc_max = desc_top - (y + margin)
        desc_box = None
        desc_needed = 0.0
        if desc_max >= dp(14):
            self.desc_label.halign = "left"
            self.desc_label.valign = "middle"
            _, desc_needed = self._fit_font(self.desc_label, text_w - dp(4), desc_max, 11.0, 8.0)
            desc_box = (text_x, y + margin, text_w, min(desc_needed, desc_max))
        self._place_label(self.name_label, name_box, name_needed)
        self._place_desc(desc_box, desc_needed)
        return badge_box, name_box, desc_box, pic_box

    def _full_layout(self, x, y, w, h):
        margin = dp(12)
        gap = dp(6)
        inner_w = max(dp(40), w - 2 * margin)
        badge_w, badge_h = self._fit_badge(inner_w, min(dp(26), h * 0.085))
        name_max = min(dp(74), h * 0.24)
        self.name_label.halign = "center"
        self.name_label.valign = "middle"
        _, name_needed = self._fit_font(self.name_label, inner_w - dp(4), name_max, 28.0, 14.0)
        name_h = min(name_needed, name_max)
        # Le bas de la carte est fixe : description, badge, nom. L'image prend le reste.
        desc_max = h - 2 * margin - gap * 2 - name_h - badge_h - dp(34)
        desc_box = None
        desc_needed = 0.0
        if desc_max >= dp(16):
            self.desc_label.halign = "center"
            self.desc_label.valign = "middle"
            _, desc_needed = self._fit_font(self.desc_label, inner_w - dp(4), desc_max, 15.0, 9.0)
            desc_box = (x + margin, y + margin, inner_w, min(desc_needed, desc_max))
        cursor = y + margin + (desc_box[3] if desc_box else 0.0)
        if desc_box:
            cursor += gap
        badge_box = (x + (w - badge_w) / 2.0, cursor, badge_w, badge_h)
        cursor += badge_h + gap
        name_box = (x + margin, cursor, inner_w, name_h)
        picto_top = cursor + name_h + gap
        picto_h = max(0.0, (y + h - dp(6)) - picto_top)
        picto_box = None
        if picto_h >= dp(24):
            # L'image reste à l'intérieur des coins arrondis de la carte.
            side = max(dp(20), min(inner_w - dp(12), picto_h - dp(10)) * 0.88)
            picto_box = (x + (w - side) / 2.0, picto_top + (picto_h - side) / 2.0, side, side)
        self._place_label(self.name_label, name_box, name_needed)
        self._place_desc(desc_box, desc_needed)
        return badge_box, name_box, desc_box, picto_box

    def _place_desc(self, box, needed_height):
        if box:
            self._place_label(self.desc_label, box, needed_height)
            self.desc_label.opacity = 1
        else:
            self.desc_label.opacity = 0
            self.desc_label.size = (1, 1)
            self.desc_label.text_size = (1, 1)

    def _place_picto(self, cx, cy, size):
        if self._image_widget:
            self._image_widget.opacity = 1
            self._image_widget.pos = (cx - size / 2.0, cy - size / 2.0)
            self._image_widget.size = (size, size)
            return
        s = size / 2.0
        ink = Color(1, 1, 1, 0.95)
        self._picto_group.add(ink)
        if self.picto == "house":
            self._picto_group.add(Rectangle(pos=(cx - s * 0.55, cy - s * 0.75),
                                            size=(s * 1.1, s * 1.05)))
            self._picto_group.add(Line(points=(cx - s * 0.8, cy + s * 0.3, cx, cy + s * 0.95,
                                               cx + s * 0.8, cy + s * 0.3),
                                       width=dp(2.4), close=True))
        elif self.picto == "wolf":
            self._picto_group.add(Ellipse(pos=(cx - s * 0.6, cy - s * 0.45),
                                          size=(s * 1.2, s * 1.05)))
            self._picto_group.add(Line(points=(cx - s * 0.55, cy + s * 0.35,
                                               cx - s * 0.32, cy + s * 0.95,
                                               cx - s * 0.05, cy + s * 0.42),
                                       width=dp(2.2)))
            self._picto_group.add(Line(points=(cx + s * 0.55, cy + s * 0.35,
                                               cx + s * 0.32, cy + s * 0.95,
                                               cx + s * 0.05, cy + s * 0.42),
                                       width=dp(2.2)))
            self._picto_group.add(Line(points=(cx - s * 0.62, cy - s * 0.35,
                                               cx + s * 0.62, cy - s * 0.35), width=dp(1.6)))
        elif self.picto == "eye":
            self._picto_group.add(Ellipse(pos=(cx - s * 0.85, cy - s * 0.45),
                                          size=(s * 1.7, s * 0.9)))
            self._picto_group.add(Color(*self.camp_color[:3], 1))
            self._picto_group.add(Ellipse(pos=(cx - s * 0.28, cy - s * 0.28),
                                          size=(s * 0.56, s * 0.56)))
        elif self.picto == "flask":
            self._picto_group.add(Rectangle(pos=(cx - s * 0.16, cy + s * 0.25),
                                            size=(s * 0.32, s * 0.7)))
            self._picto_group.add(Ellipse(pos=(cx - s * 0.62, cy - s * 0.9),
                                          size=(s * 1.24, s * 1.2)))
        elif self.picto == "bow":
            self._picto_group.add(Line(points=(cx + s * 0.55, cy - s * 0.9,
                                               cx - s * 0.1, cy,
                                               cx + s * 0.55, cy + s * 0.9), width=dp(2.6)))
            self._picto_group.add(Line(points=(cx - s * 0.85, cy, cx + s * 0.75, cy),
                                       width=dp(2.2)))
        elif self.picto == "heart":
            self._picto_group.add(Ellipse(pos=(cx - s * 0.78, cy - s * 0.1),
                                          size=(s * 0.8, s * 0.8)))
            self._picto_group.add(Ellipse(pos=(cx - s * 0.02, cy - s * 0.1),
                                          size=(s * 0.8, s * 0.8)))
            self._picto_group.add(Line(points=(cx - s * 0.8, cy,
                                               cx, cy - s * 0.9,
                                               cx + s * 0.8, cy),
                                       width=dp(2.4), close=True))
        elif self.picto == "mask":
            self._picto_group.add(Ellipse(pos=(cx - s * 0.9, cy - s * 0.5),
                                          size=(s * 1.8, s * 1.0)))
            self._picto_group.add(Color(*self.camp_color[:3], 1))
            self._picto_group.add(Ellipse(pos=(cx - s * 0.55, cy - s * 0.08),
                                          size=(s * 0.32, s * 0.24)))
            self._picto_group.add(Ellipse(pos=(cx + s * 0.23, cy - s * 0.08),
                                          size=(s * 0.32, s * 0.24)))
        elif self.picto == "child":
            self._picto_group.add(Ellipse(pos=(cx - s * 0.42, cy + s * 0.05),
                                          size=(s * 0.84, s * 0.84)))
            self._picto_group.add(Rectangle(pos=(cx - s * 0.5, cy - s * 0.95),
                                            size=(s * 1.0, s * 0.95)))
        elif self.picto == "shield":
            self._picto_group.add(Line(points=(cx - s * 0.7, cy + s * 0.75,
                                               cx + s * 0.7, cy + s * 0.75,
                                               cx + s * 0.55, cy - s * 0.35,
                                               cx, cy - s * 0.95,
                                               cx - s * 0.55, cy - s * 0.35),
                                       width=dp(2.4), close=True))
            self._picto_group.add(Rectangle(pos=(cx - s * 0.1, cy - s * 0.4),
                                            size=(s * 0.2, s * 0.85)))
            self._picto_group.add(Rectangle(pos=(cx - s * 0.42, cy + s * 0.02),
                                            size=(s * 0.84, s * 0.2)))
        elif self.picto == "flute":
            self._picto_group.add(Rectangle(pos=(cx - s * 0.9, cy - s * 0.18),
                                            size=(s * 1.8, s * 0.28)))
            for offset in (-0.45, 0.0, 0.45):
                self._picto_group.add(Ellipse(pos=(cx + s * offset - s * 0.1, cy - s * 0.05),
                                              size=(s * 0.2, s * 0.2)))
            self._picto_group.add(Color(*self.camp_color[:3], 1))
            for offset in (-0.45, 0.0, 0.45):
                self._picto_group.add(Ellipse(pos=(cx + s * offset - s * 0.05, cy - s * 0.02),
                                              size=(s * 0.1, s * 0.1)))
        else:
            self._picto_group.add(Ellipse(pos=(cx - s * 0.7, cy - s * 0.7),
                                          size=(s * 1.4, s * 1.4)))


# ---------------------------------------------------------------------------
# Écran de base et pieds de page communs
# ---------------------------------------------------------------------------
class BaseScreen(Screen):
    title = ""

    def make_root(self, title=None, subtitle=None, back=None, actions=()):
        """Construit le fond d'écran et un en-tête homogène."""
        root = BoxLayout(orientation="vertical", spacing=dp(10),
                         padding=[dp(16), dp(12), dp(16), dp(14)])
        with root.canvas.before:
            Color(*ui.THEME["bg"])
            root._background = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(w._background, "pos", w.pos),
                  size=lambda w, *_: setattr(w._background, "size", w.size))
        header = BoxLayout(orientation="horizontal", size_hint_y=None,
                           height=dp(46), spacing=dp(10))
        if back is not None:
            def go_back(*_):
                ui.play_click()
                if callable(back):
                    back()
                else:
                    self.back(back)
            back_button = ui.BackIconButton(fill_color=ui.THEME["soft"],
                                            icon_color=ui.THEME["text"])
            back_button.bind(on_release=go_back)
            header.add_widget(back_button)
        title_text = self.title if title is None else title
        if subtitle:
            titles = BoxLayout(orientation="vertical", spacing=0, size_hint_y=None,
                               height=dp(46))
            titles.add_widget(make_label(title_text, 21, dp(28), bold=True, halign="left"))
            titles.add_widget(make_label(subtitle, 12, dp(18), color=ui.THEME["muted"],
                                         halign="left"))
            header.add_widget(titles)
        else:
            header.add_widget(make_label(title_text, 22, dp(46), bold=True, halign="left"))
        for action in actions:
            header.add_widget(action)
        root.add_widget(header)
        return root

    def back(self, destination="home"):
        self.manager.current = destination


MENU_COLORS = {
    "groups": (0.42, 0.34, 0.62, 1),
    "players": (0.14, 0.53, 0.56, 1),
    "history": (0.77, 0.565, 0.17, 1),
    "stats": (0.78, 0.32, 0.48, 1),
}


class HomeScreen(BaseScreen):
    title = "LOUP-GAROU"

    def on_pre_enter(self, *_):
        self.clear_widgets()
        self.manager.audio.play_music("lobby")
        root = BoxLayout(orientation="vertical", spacing=dp(8),
                         padding=[dp(16), dp(10), dp(16), dp(10)])
        with root.canvas.before:
            Color(*ui.THEME["bg"])
            root._background = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(w._background, "pos", w.pos),
                  size=lambda w, *_: setattr(w._background, "size", w.size))
        top = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42))
        top.add_widget(Widget())
        top.add_widget(ui.GearIconButton(callback=self.open_settings, fill_color=ui.THEME["soft"],
                                         icon_color=ui.THEME["text"]))
        root.add_widget(top)

        scroll, box = ui.make_scroll(spacing=dp(9))
        box.add_widget(ui.HomeHero(size_hint_y=None, height=dp(168)))
        tutorial_tip(self, box, "home")
        box.add_widget(MenuItem("Nouvelle partie", "Créer une partie de 4 à 30 joueurs",
                                self.new_game, color=ui.THEME["accent"], filled=True))
        active = profiles.get_setting("active_soiree", None)
        if isinstance(active, dict) and active.get("id"):
            box.add_widget(MenuItem("Continuer la soirée",
                                    f"{active.get('name', 'Soirée')} · partie {active.get('round', 1)}",
                                    self.resume_soiree, color=ui.THEME["green"], filled=True))
        else:
            box.add_widget(MenuItem("Mode soirée", "Enchaîner les parties et cumuler les points",
                                    self.new_soiree, color=(0.72, 0.42, 0.12, 1)))
        if load_current_game():
            box.add_widget(MenuItem("Reprendre la partie", "Retrouver la partie sauvegardée",
                                    self.resume, color=ui.THEME["green"], filled=True))
        box.add_widget(MenuItem("Groupes sauvegardés", "Charger un groupe et son classement",
                                lambda: self.go("groups"), color=MENU_COLORS["groups"]))
        box.add_widget(MenuItem("Joueurs", "Fiches et statistiques des joueurs",
                                lambda: self.go("players"), color=MENU_COLORS["players"]))
        box.add_widget(MenuItem("Historique", "Revoir les parties terminées",
                                lambda: self.go("history"), color=MENU_COLORS["history"]))
        box.add_widget(MenuItem("Statistiques & classement", "Classement et barème des points",
                                lambda: self.go("stats"), color=MENU_COLORS["stats"]))
        box.add_widget(MenuItem("Tutoriel du meneur", "Le téléphone mène la partie, étape par étape",
                                lambda: self.go("tutorial"), color=(0.26, 0.36, 0.58, 1)))
        box.add_widget(make_label("Version 1.0.0.8", 11, dp(22), color=ui.THEME["muted"]))
        root.add_widget(scroll)
        self.add_widget(root)

    def open_settings(self):
        self.manager.settings_return = "home"
        self.manager.current = "settings"

    def go(self, name):
        self.manager.current = name

    def new_game(self):
        clear_current_game()
        self.manager.player_names = []
        self.manager.player_ids = []
        self.manager.active_group_id = None
        self.manager.pending_composition = None
        self.manager.pending_cupid_selection = []
        self.manager.pending_flute_selection = []
        self.manager.pending_night_role = None
        self.manager.pending_soiree = False
        self.manager.soiree = None
        self.manager.current = "setup"

    def new_soiree(self):
        self.new_game()
        self.manager.pending_soiree = True
        self.manager.audio.sfx("soiree")

    def resume_soiree(self):
        self.manager.resume_soiree()

    def resume(self):
        try:
            data = load_current_game()
            self.manager.game = Game.from_dict(data)
            self.manager.game.paused = False
            saved_soiree = data.get("_soiree")
            self.manager.soiree = dict(saved_soiree) if isinstance(saved_soiree, dict) and saved_soiree.get("id") else None
            if self.manager.soiree:
                profiles.set_setting("active_soiree", dict(self.manager.soiree))
            self.manager.pending_soiree = False
            stage = data.get("_stage", "night")
            self.manager.reveal_index = int(data.get("_reveal_index", len(self.manager.game.players)))
            self.manager.lover_index = int(data.get("_lover_index", 0))
            night_state = data.get("_night_state") or {}
            self.manager.pending_cupid_selection = list(night_state.get("cupid_selection", []))
            self.manager.pending_flute_selection = list(night_state.get("flute_selection", []))
            self.manager.pending_night_role = night_state.get("role")
            if stage == "reveal":
                self.manager.current = "reveal"
            elif stage == "lovers":
                self.manager.current = "lovers"
            else:
                self.manager.current = "night" if self.manager.game.phase == "night" else "day"
        except Exception as e:
            self.manager.alert("Sauvegarde impossible à charger : " + str(e))


class SetupScreen(BaseScreen):
    title = "Nouvelle partie"

    def on_pre_enter(self, *args):
        profiles.configure()
        self.clear_widgets()
        soiree_mode = bool(getattr(self.manager, "pending_soiree", False))
        self.title = "Nouvelle soirée" if soiree_mode else "Nouvelle partie"
        root = self.make_root(subtitle=("Mode soirée · enchaîne les parties" if soiree_mode else None), back="home")
        tutorial_tip(self, root, "setup")
        self.count = 8
        card = Card(padding=dp(18), spacing=dp(12))
        card.add_widget(make_label("Nombre de joueurs", 15, dp(28),
                                   color=ui.THEME["muted"], bold=True))
        row = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(14))
        minus = make_button("−", lambda: self.change(-1), ui.THEME["soft"], dp(56), 24,
                            text_color=ui.THEME["text"])
        minus.size_hint_x = None
        minus.width = dp(62)
        self.value_label = make_label(str(self.count), 34, dp(64), bold=True)
        plus = make_button("+", lambda: self.change(1), ui.THEME["accent"], dp(56), 24)
        plus.size_hint_x = None
        plus.width = dp(62)
        row.add_widget(minus)
        row.add_widget(self.value_label)
        row.add_widget(plus)
        card.add_widget(row)
        card.add_widget(make_label("De 4 à 30 joueurs", 13, dp(22), color=ui.THEME["muted"]))
        root.add_widget(card)
        info = Card(padding=[dp(14), dp(12)], spacing=dp(6), fill=ui.THEME["accent_soft"],
                    radius=dp(16))
        info.add_widget(eyebrow("LE TÉLÉPHONE MÈNE LA PARTIE", ui.THEME["accent"]))
        for line in ("Il appelle les rôles, lance les minuteurs et annonce les morts.",
                     "Chaque joueur découvre son rôle en secret sur le téléphone.",
                     "En mode soirée, les points se cumulent et le bilan final décerne des titres."):
            info.add_widget(make_paragraph("· " + line, size=12.5))
        root.add_widget(info)
        if profiles.groups():
            root.add_widget(soft_button("Partir d'un groupe enregistré", self.choose_group,
                                        "accent", dp(48), 14.5))
        root.add_widget(Widget())
        root.add_widget(make_button("Continuer", self.next, ui.THEME["accent"], dp(54)))
        self.add_widget(root)

    def change(self, delta):
        self.count = max(4, min(30, self.count + delta))
        self.value_label.text = str(self.count)

    def next(self):
        n = self.count
        self.manager.player_names = [""] * n
        self.manager.player_ids = []
        self.manager.active_group_id = None
        self.manager.pending_composition = None
        self.manager.current = "names"

    def choose_group(self):
        groups = profiles.groups()
        if not groups:
            return self.manager.alert("Aucun groupe enregistré.")
        dialog = ui.Dialog("Partir d'un groupe", size_hint=(0.92, None),
                           height=min(dp(520), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1

        def pick(group):
            dialog.dismiss()
            self.manager.load_group(group, destination="names")

        for group in groups:
            count = group.get("count", len(group.get("players", [])))
            button = ChoiceButton(f"{group['name']} — {count} joueur{'s' if count != 1 else ''}",
                                  accent=ui.THEME["accent"], height=dp(46))
            button.bind(on_release=lambda *_, g=group: pick(g))
            box.add_widget(button)
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.open()


class NamesScreen(BaseScreen):
    title = "Noms des joueurs"

    def on_pre_enter(self, *args):
        self.clear_widgets()
        root = self.make_root(back="setup")
        tutorial_tip(self, root, "names")
        names = self.manager.player_names or []
        root.add_widget(make_label("Entre le prénom ou le pseudo de chaque joueur.", 14, dp(32),
                                   color=ui.THEME["muted"], halign="left"))
        scroll, box = ui.make_scroll(spacing=dp(8))
        self.inputs = []
        for index, name in enumerate(names):
            row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
            row.add_widget(make_label(str(index + 1), 13, dp(52), color=ui.THEME["muted"],
                                      bold=True, width=dp(24)))
            field = ui.RoundedInput(text=name, hint_text=f"Joueur {index + 1}", height=dp(52))
            self.inputs.append(field)
            row.add_widget(field)
            box.add_widget(row)
        root.add_widget(scroll)
        root.add_widget(make_button("Valider les joueurs", self.validate, ui.THEME["green"], dp(54)))
        self.add_widget(root)

    def validate(self):
        names = [field.text.strip() for field in self.inputs]
        if any(not name for name in names):
            return self.manager.alert("Tous les pseudos doivent être renseignés.")
        if len({name.casefold() for name in names}) != len(names):
            return self.manager.alert("Les pseudos doivent être différents.")
        self.manager.player_names = names
        self.manager.player_ids = []
        known = {p["name"].casefold(): p["id"] for p in profiles.players()}
        for name in names:
            self.manager.player_ids.append(known.get(name.casefold()) or profiles.add_player(name))
        if getattr(self.manager, "pending_soiree", False):
            self.manager.begin_soiree_from_players()
        self.manager.current = "roles"


class GroupsScreen(BaseScreen):
    title = "Groupes"

    def on_pre_enter(self, *_):
        profiles.configure()
        self.clear_widgets()
        root = self.make_root(subtitle="Tes groupes de joueurs enregistrés", back="home")
        scroll, box = ui.make_scroll(spacing=dp(10))
        groups = profiles.groups()
        if not groups:
            empty = Card(padding=dp(18), spacing=dp(6))
            empty.add_widget(make_label("Aucun groupe enregistré", 16, dp(28), bold=True, halign="left"))
            empty.add_widget(make_paragraph("Crée un groupe pour retrouver tes joueurs en un geste.",
                                            size=13.5, color=ui.THEME["muted"]))
            box.add_widget(empty)
        for group in groups:
            box.add_widget(self._group_card(group))
        root.add_widget(scroll)
        root.add_widget(make_button("+ Créer un groupe", self.create_group, ui.THEME["green"], dp(52)))
        self.add_widget(root)

    def _group_card(self, group):
        card = Card(padding=dp(14), spacing=dp(10))
        count = group.get("count", len(group.get("players", [])))
        head = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(8))
        head.add_widget(make_label(group.get("name", ""), 17, dp(28), bold=True, halign="left"))
        head.add_widget(make_label(f"{count} joueur{'s' if count != 1 else ''}", 13, dp(28),
                                   color=ui.THEME["muted"], halign="right", width=dp(86)))
        card.add_widget(head)
        card.add_widget(self._records_block(group))
        row1 = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        row1.add_widget(make_button("Charger", lambda: self.load(group), ui.THEME["accent"], dp(42), 14))
        row1.add_widget(soft_button("Classement", lambda: self.show_leaderboard(group),
                                    "accent", dp(42), 14))
        card.add_widget(row1)
        row2 = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        row2.add_widget(soft_button("Réinitialiser", lambda: self.reset_group(group),
                                    "neutral", dp(42), 14))
        row2.add_widget(soft_button("Supprimer", lambda: self.remove(group), "red", dp(42), 14))
        card.add_widget(row2)
        return card

    def _records_block(self, group):
        """Records du groupe : score, série, rôle gagnant et parties."""
        try:
            records = profiles.group_records(group.get("id"))
        except Exception:
            records = {"games": 0}
        block = Card(padding=[dp(12), dp(10)], spacing=dp(4), fill=ui.THEME["surface_alt"],
                     radius=dp(14))
        block.add_widget(eyebrow("RECORDS DU GROUPE", ui.THEME["accent"]))
        games = int(records.get("games") or 0)
        if games <= 0:
            block.add_widget(make_paragraph("Aucune partie jouée pour le moment.",
                                            size=12.5, color=ui.THEME["muted"]))
            return block

        def add_row(title, value):
            line = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(8))
            line.add_widget(make_label(title, 12, dp(22), color=ui.THEME["muted"],
                                       halign="left", width=dp(142)))
            value_label = make_label(value, 12.5, dp(22), bold=True, halign="right")
            value_label.shorten = True
            value_label.max_lines = 1
            line.add_widget(value_label)
            block.add_widget(line)

        best = records.get("best_score")
        if best:
            points = int(best.get("points") or 0)
            add_row("Meilleur score",
                    f"{best.get('player', '?')} — {points} pt{'s' if abs(points) > 1 else ''}")
        streak = records.get("longest_streak")
        if streak:
            count = int(streak.get("streak") or 0)
            add_row("Plus longue série",
                    f"{streak.get('player', '?')} — {count} victoire{'s' if count > 1 else ''}")
        role = records.get("best_role")
        if role:
            add_row("Rôle le plus gagnant",
                    f"{role.get('role', '?')} — {int(role.get('wins') or 0)}/{int(role.get('games') or 0)}")
        add_row("Parties jouées", str(games))
        return block

    def create_group(self):
        people = profiles.players()
        dialog = ui.Dialog("Créer un groupe", size_hint=(0.94, None),
                           height=min(dp(600), Window.height - dp(20)))
        name_input = ui.RoundedInput(hint_text="Nom du groupe", height=dp(48))
        dialog.body.add_widget(name_input)
        dialog.body.add_widget(make_label("Appuie sur les joueurs à ajouter au groupe.", 12.5, dp(22),
                                          color=ui.THEME["muted"], halign="left"))
        scroll, box = ui.make_scroll(spacing=dp(6))
        scroll.size_hint_y = 1
        buttons = {}
        if not people:
            box.add_widget(make_label("Aucun joueur enregistré pour le moment.", 14, dp(50),
                                      color=ui.THEME["muted"]))
        for person in people:
            button = ChoiceButton(person["name"], accent=ui.THEME["accent"], height=dp(44))
            button.bind(on_release=lambda *_, b=button: b.set_selected(not b.selected))
            buttons[person["id"]] = button
            box.add_widget(button)
        dialog.body.add_widget(scroll)

        def save(*_):
            chosen = [pid for pid, button in buttons.items() if button.selected]
            if not name_input.text.strip() or not chosen:
                return self.manager.alert("Donne un nom et sélectionne au moins un joueur.")
            try:
                profiles.create_group(name_input.text, chosen)
                dialog.dismiss()
                self.on_pre_enter()
            except Exception as e:
                self.manager.alert(str(e))

        dialog.body.add_widget(make_button("Créer le groupe", save, ui.THEME["green"], dp(48), 16))
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def reset_group(self, group):
        def confirm():
            profiles.reset_group_stats(group["id"])
            self.on_pre_enter()
            self.manager.alert("Statistiques du groupe réinitialisées.")
        ui.show_confirm("Réinitialiser le groupe",
                        "Remettre à zéro les points et l'historique de ce groupe ? Les joueurs et le groupe sont conservés.",
                        confirm, confirm_text="Réinitialiser", danger=True)

    def show_leaderboard(self, group):
        rows = profiles.group_leaderboard(group["id"])
        dialog = ui.Dialog("Classement", size_hint=(0.92, None),
                           height=min(dp(520), Window.height - dp(30)))
        dialog.body.add_widget(make_label(group["name"], 14, dp(22),
                                          color=ui.THEME["muted"], halign="left"))
        scroll, box = ui.make_scroll(spacing=dp(4))
        scroll.size_hint_y = 1
        if not rows:
            box.add_widget(make_label("Aucune partie enregistrée pour ce groupe.", 14, dp(50),
                                      color=ui.THEME["muted"]))
        else:
            head = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(4))
            head.add_widget(make_label("#", 11, dp(24), color=ui.THEME["muted"], bold=True,
                                       halign="center", width=dp(24)))
            head.add_widget(make_label("Joueur", 11, dp(24), color=ui.THEME["muted"], bold=True,
                                       halign="left"))
            head.add_widget(make_label("Points", 11, dp(24), color=ui.THEME["muted"], bold=True,
                                       halign="right", width=dp(50)))
            head.add_widget(make_label("V / D", 11, dp(24), color=ui.THEME["muted"], bold=True,
                                       halign="center", width=dp(58)))
            box.add_widget(head)
            box.add_widget(ui.Divider())
            for index, row in enumerate(rows, 1):
                games = int(row.get("games") or 0)
                wins = int(row.get("wins") or 0)
                points = int(row.get("points") or 0)
                line = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
                line.add_widget(make_label(str(index), 13, dp(34), bold=index <= 3, width=dp(24),
                                           halign="center",
                                           color=ui.THEME["accent"] if index <= 3 else ui.THEME["muted"]))
                name_label = make_label(row["name"], 14, dp(34), bold=index <= 3, halign="left")
                name_label.shorten = True
                name_label.max_lines = 1
                line.add_widget(name_label)
                line.add_widget(make_label(f"{points}", 14, dp(34), bold=True, halign="right", width=dp(50)))
                line.add_widget(make_label(f"{wins} / {games - wins}", 13, dp(34), width=dp(58),
                                           halign="center", color=ui.THEME["muted"]))
                box.add_widget(line)
                if index < len(rows):
                    box.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def load(self, group):
        self.manager.load_group(group, destination="roles")

    def remove(self, group):
        def confirm():
            profiles.delete_group(group.get("id"))
            delete_group(group.get("name", ""))
            self.on_pre_enter()
        ui.show_confirm("Supprimer le groupe",
                        "Supprimer ce groupe et son historique ? Les fiches joueurs seront conservées.",
                        confirm, confirm_text="Supprimer définitivement", danger=True)


class RolesScreen(BaseScreen):
    title = "Composition"

    def on_pre_enter(self, *_):
        self.clear_widgets()
        soiree = getattr(self.manager, "soiree", None)
        subtitle = "Répartis les rôles entre les joueurs"
        if soiree:
            subtitle = f"{soiree.get('name', 'Soirée')} · partie {soiree.get('round', 1)}"
        root = self.make_root(subtitle=subtitle, back="names")
        self.counts = {role: 0 for role in BASE_ROLES}
        pending = getattr(self.manager, "pending_composition", None)
        if pending and self.valid_composition(pending):
            for role, value in pending.items():
                self.counts[role] = int(value)
        self.manager.pending_composition = None
        self.rows = {}
        self.order_enabled = False
        self.original_order = list(self.manager.player_names)
        self.original_ids = list(getattr(self.manager, "player_ids", []))
        if not hasattr(self.manager, "roles_filter"):
            self.manager.roles_filter = "Tous"
        preset_row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        preset_row.add_widget(soft_button("Modèle Classique", lambda: self.apply_preset("classique"),
                                          "accent", dp(42), 13.5))
        preset_row.add_widget(soft_button("Modèle Pacte", lambda: self.apply_preset("pacte"),
                                          "accent", dp(42), 13.5))
        root.add_widget(preset_row)
        self.order_button = soft_button("Mélanger l'ordre de passage", self.shuffle_order,
                                        "neutral", dp(42), 14)
        root.add_widget(self.order_button)

        # Filtre par camp : Tous, Village, Loups-Garous, Solitaires, Ambigus.
        self.camp_buttons = {}
        filter_scroll = ScrollView(size_hint_y=None, height=dp(42), do_scroll_y=False,
                                   do_scroll_x=True, bar_width=0)
        filter_row = BoxLayout(size_hint_x=None, height=dp(42), spacing=dp(6))
        filter_row.bind(minimum_width=filter_row.setter("width"))
        for camp, label in ROLE_FILTERS:
            button = soft_button(label, lambda c=camp: self.set_filter(c), "neutral", dp(40), 12.5)
            button.size_hint_x = None
            button.width = dp(98)
            self.camp_buttons[camp] = button
            filter_row.add_widget(button)
        filter_scroll.add_widget(filter_row)
        root.add_widget(filter_scroll)

        summary = Card(padding=[dp(14), dp(12)], spacing=dp(6))
        top = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(8))
        top.add_widget(make_label("Cartes sélectionnées", 13.5, dp(26),
                                  color=ui.THEME["muted"], halign="left"))
        self.total_count = make_label("0 / 0", 17, dp(26), bold=True, halign="right",
                                      width=dp(90), color=ui.THEME["accent"])
        top.add_widget(self.total_count)
        summary.add_widget(top)
        self.progress = ui.MeterBar(height=dp(7))
        summary.add_widget(self.progress)
        self.total = make_label("", 12.5, dp(20), color=ui.THEME["muted"], halign="left")
        summary.add_widget(self.total)
        root.add_widget(summary)

        # Cartes Événement : choix Oui/Non et fréquence de tirage.
        try:
            self.events_enabled = bool(profiles.get_setting("events_enabled", False))
        except Exception:
            self.events_enabled = False
        try:
            self.event_frequency = max(1, min(3, int(profiles.get_setting("event_frequency", 1))))
        except Exception:
            self.event_frequency = 1
        events_card = Card(padding=[dp(12), dp(10)], spacing=dp(6))
        events_card.add_widget(eyebrow("Cartes Événement · Nouvelle Lune", ui.THEME["accent"]))
        events_card.add_widget(make_paragraph(
            "36 cartes : 24 Pleine Lune, 7 Premier Croissant et 5 Nouvelle Lune. "
            "Elles s'ajoutent aux règles normales. À chaque matin tiré, la carte est "
            "appliquée ; les effets sociaux restent à lire par le meneur.",
            size=11.5, color=ui.THEME["muted"]))
        self.events_buttons = {}
        yes_no = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        for label, value in (("Avec cartes", True), ("Sans cartes", False)):
            button = soft_button(label, lambda v=value: self.set_events(enabled=v),
                                 "neutral", dp(38), 12)
            self.events_buttons[("enabled", value)] = button
            yes_no.add_widget(button)
        events_card.add_widget(yes_no)
        freq_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        for label, value in (("Chaque matin", 1), ("1 matin sur 2", 2), ("1 matin sur 3", 3)):
            button = soft_button(label, lambda v=value: self.set_events(frequency=v),
                                 "neutral", dp(38), 12)
            self.events_buttons[("freq", value)] = button
            freq_row.add_widget(button)
        events_card.add_widget(freq_row)
        self.events_summary = make_label("", 12, dp(20), color=ui.THEME["muted"], halign="left")
        events_card.add_widget(self.events_summary)
        root.add_widget(events_card)

        self.list_scroll, self.list_box = ui.make_scroll(spacing=dp(10))
        root.add_widget(self.list_scroll)
        root.add_widget(make_button("LANCER LA PARTIE", self.launch, ui.THEME["green"], dp(52), 16))
        root.add_widget(soft_button("Sauvegarder ce groupe", self.save_group, "accent", dp(42), 14))
        self.refresh()
        self.refresh_filter_buttons()
        self.refresh_events_buttons()
        self.build_role_list()
        self.add_widget(root)

    def set_filter(self, camp):
        self.manager.roles_filter = camp
        self.refresh_filter_buttons()
        self.build_role_list()

    def refresh_filter_buttons(self):
        current = getattr(self.manager, "roles_filter", "Tous")
        for camp, button in getattr(self, "camp_buttons", {}).items():
            try:
                if camp == current:
                    button.set_fill(ui.THEME["accent"], (1, 1, 1, 1))
                else:
                    button.set_fill(ui.THEME["soft"], ui.THEME["text"])
            except Exception:
                pass

    def build_role_list(self):
        if not hasattr(self, "list_box"):
            return
        self.list_box.clear_widgets()
        self.rows = {}
        current = getattr(self.manager, "roles_filter", "Tous")
        if current == "Tous":
            tutorial_tip(self, self.list_box, "roles")
        card_h = compact_card_height()
        for role in BASE_ROLES:
            if not role_matches_filter(role, current):
                continue
            card = Card(padding=dp(6), spacing=dp(6))
            card.add_widget(RoleCard(role=role, compact=True, size_hint_y=None, height=card_h))
            controls = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
            controls.add_widget(Widget())
            controls.add_widget(soft_button("−", lambda r=role: self.change(r, -1), "red", dp(40), 20))
            controls.children[-1].size_hint_x = None
            controls.children[-1].width = dp(54)
            value = make_label("0", 17, dp(40), bold=True, width=dp(46))
            controls.add_widget(value)
            plus = make_button("+", lambda r=role: self.change(r, 1), ui.THEME["accent"], dp(40), 20)
            plus.size_hint_x = None
            plus.width = dp(54)
            controls.add_widget(plus)
            controls.add_widget(Widget())
            card.add_widget(controls)
            if role in GROUP_ROLES:
                card.add_widget(make_label(
                    f"{GROUP_ROLES[role]} cartes pour {GROUP_ROLES[role]} joueurs (0 ou {GROUP_ROLES[role]})",
                    11.5, dp(18), color=ui.THEME["muted"], halign="center"))
            self.list_box.add_widget(card)
            self.rows[role] = value
        self.refresh()

    def set_events(self, enabled=None, frequency=None):
        if enabled is not None:
            self.events_enabled = bool(enabled)
        if frequency is not None:
            self.event_frequency = max(1, min(3, int(frequency)))
        try:
            profiles.set_setting("events_enabled", 1 if self.events_enabled else 0)
            profiles.set_setting("event_frequency", self.event_frequency)
        except Exception:
            pass
        self.refresh_events_buttons()

    def refresh_events_buttons(self):
        for key, button in getattr(self, "events_buttons", {}).items():
            kind, value = key
            if kind == "enabled":
                active = self.events_enabled == value
            else:
                active = self.events_enabled and self.event_frequency == value
            try:
                if active:
                    button.set_fill(ui.THEME["green"], (1, 1, 1, 1))
                else:
                    button.set_fill(ui.THEME["soft"], ui.THEME["text"])
            except Exception:
                pass
        summary = getattr(self, "events_summary", None)
        if summary is not None:
            if self.events_enabled:
                freq = {1: "chaque matin", 2: "1 matin sur 2", 3: "1 matin sur 3"}.get(
                    self.event_frequency, "chaque matin")
                summary.text = f"Cartes Événement activées : {freq}."
            else:
                summary.text = "Cartes Événement désactivées : la partie suit les règles normales."

    def valid_composition(self, composition):
        """Vrai si la composition correspond au nombre de joueurs actuel."""
        if not isinstance(composition, dict):
            return False
        n = len(self.manager.player_names)
        if not 4 <= n <= 30:
            return False
        total = 0
        for role, value in composition.items():
            if role not in BASE_ROLES:
                return False
            try:
                count = int(value)
            except (TypeError, ValueError):
                return False
            if count < 0 or count != value:
                return False
            if role in UNIQUE_ROLES and count > 1:
                return False
            if role in GROUP_ROLES and count not in (0, GROUP_ROLES[role]):
                return False
            total += count
        extra = 2 if composition.get("Voleur", 0) > 0 else 0
        return total == n + extra

    def apply_preset(self, model):
        try:
            counts = preset_composition(len(self.manager.player_names), model)
        except GameError as e:
            return self.manager.alert(str(e))
        self.counts = {role: int(counts.get(role, 0)) for role in BASE_ROLES}
        self.refresh()

    def shuffle_order(self):
        import random
        self.order_enabled = not self.order_enabled
        if self.order_enabled:
            pairs = list(zip(self.original_order, self.original_ids))
            random.shuffle(pairs)
            self.manager.player_names = [x[0] for x in pairs]
            self.manager.player_ids = [x[1] for x in pairs]
            self.order_button.set_fill(ui.THEME["green"], (1, 1, 1, 1))
            self.order_button.text = "Ordre de passage mélangé"
        else:
            self.manager.player_names = list(self.original_order)
            self.manager.player_ids = list(self.original_ids)
            self.order_button.set_fill(ui.THEME["soft"], ui.THEME["text"])
            self.order_button.text = "Mélanger l'ordre de passage"

    def change(self, role, delta):
        n = len(self.manager.player_names)
        if delta < 0 and self.counts[role] <= 0:
            return
        if delta > 0 and role in UNIQUE_ROLES and self.counts[role] >= 1:
            return self.manager.alert(f"Un seul rôle {role} maximum par partie.")
        if role in GROUP_ROLES:
            proposed = GROUP_ROLES[role] if delta > 0 else 0
            if proposed == self.counts[role]:
                return
        elif delta > 0:
            if role in UNIQUE_ROLES or role in GROUP_ROLES:
                proposed = 1 if self.counts[role] == 0 else self.counts[role]
            else:
                proposed = self.counts[role] + 1
        else:
            proposed = self.counts[role] - 1
        if proposed == self.counts[role] and delta != 0 and role not in GROUP_ROLES:
            return
        total = sum(self.counts.values()) - self.counts[role] + proposed
        thief_count = proposed if role == "Voleur" else self.counts["Voleur"]
        maximum = n + (2 if thief_count > 0 else 0)
        if delta > 0 and total > maximum:
            return
        if delta < 0 and total < 0:
            return
        if delta < 0 and total > maximum:
            return
        self.counts[role] = proposed
        self.refresh()

    def refresh(self):
        for role, value in self.rows.items():
            value.text = str(self.counts.get(role, 0))
        total = sum(self.counts.values())
        n = len(self.manager.player_names)
        extra = 2 if self.counts.get("Voleur", 0) > 0 else 0
        target = n + extra
        self.total_count.text = f"{total} / {target}"
        self.total_count.color = ui.THEME["green"] if total == target else ui.THEME["accent"]
        self.progress.set_value(total, target)
        self.total.text = f"{n} joueurs" + (" + 2 cartes centrales" if extra else "")

    def save_group(self):
        dialog = ui.Dialog("Enregistrer le groupe", size_hint=(0.9, None),
                           height=min(dp(300), Window.height - dp(30)))
        dialog.body.add_widget(make_label("Nom du groupe", 12.5, dp(20),
                                          color=ui.THEME["muted"], halign="left"))
        name_input = ui.RoundedInput(hint_text="Nom du groupe", height=dp(50))
        dialog.body.add_widget(name_input)

        def confirm(*_):
            try:
                save_group(name_input.text, self.manager.player_names, self.counts.copy())
                try:
                    gid = profiles.save_group_members(name_input.text, self.manager.player_ids)
                    self.manager.active_group_id = gid
                    profiles.save_group_composition(gid, self.counts.copy())
                except Exception:
                    pass
                dialog.dismiss()
                self.manager.alert("Groupe et composition enregistrés.")
            except Exception as e:
                self.manager.alert(str(e))

        dialog.body.add_widget(make_button("Enregistrer", confirm, ui.THEME["green"], dp(48), 16))
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.body.add_widget(Widget())
        dialog.open()

    def launch(self):
        n = len(self.manager.player_names)
        extra = 2 if self.counts.get("Voleur", 0) > 0 else 0
        if sum(self.counts.values()) != n + extra:
            return self.manager.alert(f"La composition doit contenir {n + extra} cartes.")
        for role, size in GROUP_ROLES.items():
            if self.counts.get(role, 0) not in (0, size):
                return self.manager.alert(f"Il faut 0 ou {size} cartes {role}.")
        if self.counts.get("Abominable Sectaire", 0) > 0:
            return self.ask_sectaire_groups()
        self._start_game()

    def ask_sectaire_groups(self):
        names = list(self.manager.player_names)
        groups = {name: index % 2 for index, name in enumerate(names)}
        dialog = ui.Dialog("Abominable Sectaire", size_hint=(0.92, None),
                           height=min(dp(560), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        box.add_widget(make_paragraph(
            "Le village est divisé en deux groupes secrets (A et B). L'Abominable "
            "Sectaire gagne seul quand tous les joueurs de l'autre groupe sont éliminés. "
            "Touche un joueur pour changer son groupe.", size=12.5))
        buttons = {}

        def refresh_buttons():
            for name, btn in buttons.items():
                btn.text = f"{name} — Groupe {'A' if groups[name] == 0 else 'B'}"
                btn.set_selected(False)

        def toggle(name):
            groups[name] = 1 - groups[name]
            refresh_buttons()

        for name in names:
            btn = ChoiceButton(f"{name} — Groupe {'A' if groups[name] == 0 else 'B'}",
                               lambda n=name: toggle(n), accent=ui.THEME["accent"])
            buttons[name] = btn
            box.add_widget(btn)
        dialog.body.add_widget(scroll)

        def validate(*_):
            if set(groups.values()) != {0, 1}:
                return self.manager.alert("Les deux groupes doivent avoir au moins un joueur.")
            dialog.dismiss()
            self._start_game(groups)

        dialog.body.add_widget(make_button("Valider et lancer la partie", validate,
                                           ui.THEME["green"], dp(48), 16))
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def _start_game(self, sectaire_groups=None):
        try:
            self.manager.game = Game(self.manager.player_names.copy(), self.counts.copy())
            for p in self.manager.game.players:
                try:
                    p.id = self.manager.player_ids[self.manager.player_names.index(p.pseudo)]
                except (ValueError, IndexError):
                    pass
            self.manager.game.events_enabled = bool(getattr(self, "events_enabled", False))
            self.manager.game.event_frequency = int(getattr(self, "event_frequency", 1) or 1)
            if sectaire_groups:
                try:
                    self.manager.game.set_sectaire_groups(sectaire_groups)
                except GameError:
                    self.manager.game.sectaire_groups = dict(sectaire_groups)
            self.manager.game.start()
            if getattr(self.manager, "soiree", None):
                self.manager.soiree.update({
                    "player_names": list(self.manager.player_names),
                    "player_ids": list(self.manager.player_ids),
                    "group_id": getattr(self.manager, "active_group_id", None),
                    "composition": dict(self.counts),
                })
                self.manager.save_soiree_state()
            self.manager.reveal_index = 0
            self.manager.save_game(self.manager.game, 0, "reveal")
            ui.vibrate(45)
            self.manager.current = "reveal"
        except GameError as e:
            self.manager.alert(str(e))


class RevealScreen(BaseScreen):
    title = "Attribution secrète"

    def on_pre_enter(self, *args):
        self.clear_widgets()
        g = self.manager.game
        pause = ui.PauseIconButton(callback=self.pause_game, fill_color=ui.THEME["soft"],
                                   icon_color=ui.THEME["text"])
        root = self.make_root(actions=[pause])
        total = len(g.players)
        index = self.manager.reveal_index
        if index >= total:
            root.add_widget(Widget())
            card = Card(padding=dp(20), spacing=dp(8))
            card.add_widget(make_label("Tous les rôles ont été distribués", 20, dp(34), bold=True))
            card.add_widget(make_paragraph("Le village peut maintenant s'endormir.", size=13.5,
                                            color=ui.THEME["muted"], halign="center"))
            root.add_widget(card)
            root.add_widget(Widget())
            root.add_widget(make_button("Commencer la nuit", self.begin, ui.THEME["green"], dp(54)))
        else:
            p = g.players[index]
            root.add_widget(make_label(f"Joueur {index + 1} sur {total}", 13, dp(26),
                                       color=ui.THEME["muted"], bold=True))
            tutorial_tip(self, root, "reveal")
            root.add_widget(Widget())
            card = Card(padding=dp(20), spacing=dp(8))
            card.add_widget(make_label("Passe le téléphone à", 14, dp(26), color=ui.THEME["muted"]))
            card.add_widget(make_label(p.pseudo, 28, dp(44), bold=True))
            card.add_widget(make_paragraph("Personne d'autre ne doit regarder l'écran.", size=12.5,
                                            color=ui.THEME["muted"], halign="center"))
            root.add_widget(card)
            root.add_widget(Widget())
            root.add_widget(make_button("Afficher mon rôle", lambda: self.show(p), ui.THEME["accent"], dp(54)))
        self.add_widget(root)

    def pause_game(self):
        self.manager.save_game(self.manager.game, self.manager.reveal_index, "reveal")
        self.manager.pause_return = "reveal"
        self.manager.current = "pause"

    def show(self, p):
        ui.vibrate(30)
        tutorial.mark_seen("reveal")
        self.manager.audio.sfx("gift")
        self.clear_widgets()
        root = self.make_root()
        root.add_widget(Widget())
        root.add_widget(make_label(p.pseudo, 19, dp(32), bold=True))
        root.add_widget(RoleCard(role=p.role, size_hint_y=None, height=full_card_height()))
        root.add_widget(make_label("Personne d'autre ne doit regarder l'écran.", 12.5, dp(26),
                                   color=ui.THEME["muted"]))
        root.add_widget(Widget())
        root.add_widget(make_button("Masquer et joueur suivant", self.next, ui.THEME["green"], dp(54)))
        self.add_widget(root)

    def next(self):
        self.manager.reveal_index += 1
        self.manager.save_game(self.manager.game, self.manager.reveal_index, "reveal")
        self.on_pre_enter()

    def begin(self):
        self.manager.save_game(self.manager.game, len(self.manager.game.players), "night")
        self.manager.night_intro_pending = True
        self.manager.narrator.night_start()
        self.manager.audio.play_music("night", fresh=True)
        self.manager.audio.sfx("nightfall")
        self.manager.current = "night"


class LoversScreen(BaseScreen):
    """Révélation des amoureux : aucun enchaînement automatique."""
    title = "Cupidon"

    def on_pre_enter(self, *args):
        self.clear_widgets()
        g = self.manager.game
        pause = ui.PauseIconButton(callback=self.pause_game, fill_color=ui.THEME["soft"],
                                   icon_color=ui.THEME["text"])
        root = self.make_root(title="Cupidon", subtitle="Information privée", actions=[pause])
        if not g.lovers:
            root.add_widget(Widget())
            card = Card(padding=dp(20), spacing=dp(8))
            card.add_widget(make_paragraph("Aucun couple formé cette partie.", size=18, bold=True, halign="center"))
            card.add_widget(make_paragraph("La nuit continue quand le meneur est prêt.", size=13,
                                            color=ui.THEME["muted"], halign="center"))
            root.add_widget(card)
            root.add_widget(Widget())
            root.add_widget(make_button("Continuer la partie", self.finish_lovers, ui.THEME["green"], dp(54)))
            self.add_widget(root)
            return
        if self.manager.lover_index >= len(g.players):
            root.add_widget(Widget())
            card = Card(padding=dp(20), spacing=dp(8))
            card.add_widget(make_paragraph("Tous les joueurs ont vu leur information privée.",
                                            size=17, bold=True, halign="center"))
            card.add_widget(make_paragraph("La nuit continue quand le meneur est prêt.", size=13,
                                            color=ui.THEME["muted"], halign="center"))
            root.add_widget(card)
            root.add_widget(Widget())
            root.add_widget(make_button("Continuer la partie", self.finish_lovers, ui.THEME["green"], dp(54)))
            self.add_widget(root)
            return
        p = g.players[self.manager.lover_index]
        root.add_widget(make_label(f"Joueur {self.manager.lover_index + 1} sur {len(g.players)}", 13,
                                   dp(26), color=ui.THEME["muted"], bold=True))
        root.add_widget(Widget())
        card = Card(padding=dp(20), spacing=dp(8))
        card.add_widget(make_label("Passe le téléphone à", 14, dp(26), color=ui.THEME["muted"]))
        card.add_widget(make_label(p.pseudo, 28, dp(44), bold=True))
        card.add_widget(make_paragraph("Personne d'autre ne doit regarder l'écran.", size=12.5,
                                        color=ui.THEME["muted"], halign="center"))
        root.add_widget(card)
        root.add_widget(Widget())
        root.add_widget(make_button("Voir mon information", lambda: self.reveal(p), ui.THEME["accent"], dp(54)))
        self.add_widget(root)

    def pause_game(self):
        self.manager.save_game(self.manager.game, len(self.manager.game.players), "lovers",
                          self.manager.lover_index)
        self.manager.pause_return = "lovers"
        self.manager.current = "pause"

    def reveal(self, p):
        self.clear_widgets()
        g = self.manager.game
        root = self.make_root(title="Cupidon", subtitle="Information privée")
        root.add_widget(make_label(p.pseudo, 20, dp(34), bold=True))
        root.add_widget(Widget())
        card = Card(padding=dp(20), spacing=dp(8))
        if p.pseudo in (g.lovers or ()):
            card.add_widget(make_label("TU ES EN COUPLE AVEC", 11.5, dp(22),
                                       color=ui.THEME["muted"], bold=True))
            card.add_widget(make_label(p.lover, 28, dp(44), bold=True,
                                       color=camp_text_color("Couple")))
            card.add_widget(make_paragraph("Si l'un de vous meurt, l'autre meurt aussi.", size=13,
                                            color=ui.THEME["muted"], halign="center"))
        else:
            card.add_widget(make_label("Tu n'es pas amoureux/amoureuse.", 19, dp(56), bold=True))
        root.add_widget(card)
        root.add_widget(Widget())
        final_player = self.manager.lover_index >= len(g.players) - 1
        root.add_widget(make_button("Continuer la partie" if final_player else "Masquer",
                                    self.next, ui.THEME["green"], dp(54)))
        self.add_widget(root)

    def next(self):
        self.manager.lover_index += 1
        self.manager.save_game(self.manager.game, len(self.manager.game.players), "lovers",
                          self.manager.lover_index)
        self.on_pre_enter()

    def finish_lovers(self):
        # Seul un appui explicite du meneur lance la suite de la nuit.
        self.manager.save_game(self.manager.game, len(self.manager.game.players), "lovers")
        self.manager.pending_cupid_selection = []
        self.manager.pending_flute_selection = []
        self.manager.after_lovers()


class NightTransitionScreen(BaseScreen):
    title = ""

    def on_pre_enter(self, *_):
        self.clear_widgets()
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))
        with root.canvas.before:
            Color(*ui.THEME["bg"])
            root._background = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(w._background, "pos", w.pos),
                  size=lambda w, *_: setattr(w._background, "size", w.size))
        root.add_widget(Widget())
        holder = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(96))
        holder.add_widget(Widget())
        holder.add_widget(ui.NightEmblem())
        holder.add_widget(Widget())
        root.add_widget(holder)
        root.add_widget(make_label("Phase de nuit", 25, dp(50), bold=True))
        root.add_widget(make_label("Le village s'endort...", 14, dp(28), color=ui.THEME["muted"]))
        root.add_widget(Widget())
        self.add_widget(root)
        Clock.schedule_once(lambda *_: self._continue(), 5)

    def _continue(self):
        callback = getattr(self.manager, "transition_callback", None)
        self.manager.transition_callback = None
        if callback:
            callback()


ROLE_SECONDS = {"Voleur": 30, "Cupidon": 30, "Salvateur": 25, "Voyante": 25,
                "Loup-Garou": 45, "Sorcière": 30, "Joueur de flûte": 30,
                "Chien-Loup": 25, "Enfant Sauvage": 25, "Renard": 25,
                "Infect Père des Loups": 25, "Grand Méchant Loup": 25,
                "Loup-Garou Blanc": 25, "Comédien": 45, "Corbeau": 25,
                "Pyromane": 25, "Gitane": 45}


def role_timer_key(role):
    return "timer_" + role_slug(role)


def role_seconds(role):
    """Durée du minuteur d'un rôle (0 = aucun minuteur)."""
    default = ROLE_SECONDS.get(role, 0)
    try:
        value = int(profiles.get_setting(role_timer_key(role), default))
    except (TypeError, ValueError):
        value = default
    return max(0, min(180, value))


def timers_are_default():
    return all(role_seconds(role) == default for role, default in ROLE_SECONDS.items())


def reset_role_seconds():
    for role, default in ROLE_SECONDS.items():
        profiles.set_setting(role_timer_key(role), default)


def role_heading_color(role):
    """Couleur du rôle lisible sur une carte, en thème clair comme sombre."""
    base = ROLE_COLORS.get(role, ui.THEME["accent"])
    if ui.DARK_MODE:
        return tuple(min(1.0, c * 0.60 + 0.40) for c in base[:3]) + (1,)
    return base


def tutorial_tip(screen, parent, step_key):
    """Ajoute un conseil court du meneur, une seule fois, sans bloquer l'écran."""
    if not tutorial.should_show(step_key):
        return None
    step = tutorial.step_for(step_key)
    if not step:
        return None
    card = Card(padding=[dp(12), dp(8)], spacing=dp(8), orientation="horizontal",
                fill=ui.THEME["accent_soft"], radius=dp(14))
    text_box = BoxLayout(orientation="vertical", spacing=dp(2), size_hint_y=None)
    text_box.bind(minimum_height=text_box.setter("height"))
    text_box.add_widget(make_label(f"CONSEIL DU MENEUR {step['number']}/{step['total']}",
                                   10.5, dp(16), bold=True, color=ui.THEME["accent"],
                                   halign="left"))
    text_box.add_widget(make_paragraph(step["text"], size=12.5))
    card.add_widget(text_box)

    def close(*_):
        tutorial.mark_seen(step_key)
        if card.parent is not None:
            card.parent.remove_widget(card)

    button = soft_button("Compris", close, "accent", dp(36), 11.5)
    button.size_hint_x = None
    button.width = dp(72)
    button.size_hint_y = None
    card.add_widget(button)
    parent.add_widget(card)
    return card


def show_rules_dialog():
    """Aide-mémoire : ordre de nuit et résumé des 33 rôles."""
    dialog = ui.Dialog("Aide-mémoire des règles", size_hint=(0.94, None),
                       height=min(dp(660), Window.height - dp(24)))
    scroll, box = ui.make_scroll(spacing=dp(10))
    scroll.size_hint_y = 1
    order_card = Card(padding=[dp(14), dp(12)], spacing=dp(6))
    order_card.add_widget(eyebrow("Ordre de la nuit", ui.THEME["accent"]))
    order_card.add_widget(make_paragraph(
        "\n".join(f"{index}. {role}" for index, role in enumerate(NIGHT_ORDER, 1)),
        size=13.5))
    order_card.add_widget(make_paragraph(
        "Voleur, Cupidon, Chien-Loup et Enfant Sauvage n'agissent que la première nuit. "
        "Le Chasseur tire quand il meurt. La Petite Fille espionne les Loups-Garous pendant leur tour.",
        size=12, color=ui.THEME["muted"]))
    box.add_widget(order_card)
    # Rôles réellement en jeu, pour un aide-mémoire pendant la partie.
    game = None
    try:
        app = App.get_running_app()
        manager = getattr(app, "root", None) if app else None
        game = getattr(manager, "game", None)
    except Exception:
        game = None
    counts = getattr(game, "role_counts", None) if game else None
    if isinstance(counts, dict) and any(int(v or 0) > 0 for v in counts.values()):
        play_card = Card(padding=[dp(14), dp(12)], spacing=dp(4),
                         fill=ui.THEME["accent_soft"], radius=dp(16))
        play_card.add_widget(eyebrow("Rôles de cette partie", ui.THEME["accent"]))
        for role, count in counts.items():
            count = int(count or 0)
            if count <= 0:
                continue
            play_card.add_widget(make_label(f"{role} ×{count}", 14, dp(24), bold=True,
                                            halign="left"))
        box.add_widget(play_card)
    box.add_widget(make_label("Les 33 rôles", 17, dp(26), bold=True, halign="left"))
    for role in BASE_ROLES:
        info = ROLE_INFO.get(role, {})
        card = Card(padding=[dp(12), dp(10)], spacing=dp(4))
        card.add_widget(make_label(role, 15, dp(24), bold=True, halign="left",
                                   color=role_heading_color(role)))
        card.add_widget(make_label(f"Camp : {info.get('camp', 'Village')}", 11.5, dp(18),
                                   color=ui.THEME["muted"], halign="left"))
        card.add_widget(make_paragraph(info.get("description", ""), size=12.5))
        box.add_widget(card)
    dialog.body.add_widget(scroll)
    dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
    dialog.open()
    return dialog


class NightScreen(BaseScreen):
    title = "Phase de nuit"
    MANDATORY = ("Voyante", "Cupidon", "Voleur", "Sorcière", "Salvateur",
                 "Joueur de flûte", "Chien-Loup", "Enfant Sauvage",
                 "Infect Père des Loups", "Grand Méchant Loup")

    def on_pre_enter(self, *args):
        self.stop_timer()
        self.clear_widgets()
        self.completed = False
        self.timer_label = None
        g = self.manager.game
        g._action_context = "night"
        self.role_seconds = 0
        if g.pending_hunters:
            self.manager.hunter_return = "night"
            self.manager.current = "hunter"
            return
        if g.winner:
            self.manager.audio.play_victory()
            self.manager.current = "victory"
            return
        if self.manager.night_intro_pending:
            self.manager.night_intro_pending = False
            root = self.make_root(subtitle=f"Nuit {g.night_number}")
            root.add_widget(Widget())
            holder = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(96))
            holder.add_widget(Widget())
            holder.add_widget(ui.NightEmblem())
            holder.add_widget(Widget())
            root.add_widget(holder)
            root.add_widget(make_label("La nuit tombe sur le village...", 20, dp(44), bold=True))
            root.add_widget(Widget())
            self.add_widget(root)
            if getattr(self, "_intro_event", None):
                self._intro_event.cancel()
            self._intro_event = Clock.schedule_once(self._resume_intro, 5)
            return
        self.role = g.next_night_role()
        if not self.role:
            self.morning_event = Clock.schedule_once(self._resume_morning, 5)
            root = self.make_root(subtitle=f"Nuit {g.night_number}")
            root.add_widget(Widget())
            root.add_widget(make_label("Le village se réveille...", 19, dp(44),
                                       color=ui.THEME["muted"], bold=True))
            root.add_widget(Widget())
            self.add_widget(root)
            return
        self.manager.narrator.wake(self.role)
        self.manager.audio.role_sfx(self.role)
        self.manager.audio.play_music("night")
        pause = ui.PauseIconButton(callback=self.pause_game, fill_color=ui.THEME["soft"],
                                   icon_color=ui.THEME["text"])
        root = self.make_root(subtitle=f"Nuit {g.night_number}", actions=[pause])
        tutorial_tip(self, root, "night")
        role_color = role_heading_color(self.role)
        banner = Card(padding=[dp(14), dp(10)], spacing=dp(8), orientation="horizontal",
                      auto_height=False, height=dp(64))
        titles = BoxLayout(orientation="vertical", spacing=0)
        role_size = 19 if len(self.role) <= 13 else (16 if len(self.role) <= 18 else 14.5)
        titles.add_widget(make_label(self.role, role_size, dp(26), bold=True, color=role_color, halign="left"))
        titles.add_widget(make_label("se réveille", 12, dp(18), color=ui.THEME["muted"], halign="left"))
        banner.add_widget(titles)
        self.role_seconds = role_seconds(self.role)
        if self.role_seconds > 0:
            self.timer_label = make_label("", 19, dp(44), bold=True, color=role_color,
                                          halign="right", width=dp(64))
            banner.add_widget(self.timer_label)
        root.add_widget(banner)
        self.build_action(root)
        if self.role not in self.MANDATORY:
            root.add_widget(soft_button("Passer", self.skip, "neutral", dp(42), 14))
        if self.role_seconds > 0:
            self.seconds = (g.timer_remaining if g.timer_remaining is not None
                            else self.role_seconds)
            g.timer_remaining = None
            self.timer_event = Clock.schedule_interval(self.tick, 1)
            self.update_timer()
        self.add_widget(root)

    def _resume_intro(self, *_):
        self._intro_event = None
        if self.manager.current != "night" or self.manager.game is None:
            return
        self.on_pre_enter()

    def _resume_morning(self, *_):
        self.morning_event = None
        if self.manager.current != "night" or self.manager.game is None:
            return
        self.morning()

    def on_leave(self, *_):
        self.stop_timer()
        for attr in ("_intro_event", "morning_event"):
            event = getattr(self, attr, None)
            if event:
                try:
                    event.cancel()
                except Exception:
                    pass
                setattr(self, attr, None)

    def pause_game(self):
        self.stop_timer()
        self.manager.game.paused = True
        role = getattr(self, "role", None)
        limit = int(getattr(self, "role_seconds", 0) or 0)
        if limit > 0:
            self.manager.game.timer_remaining = max(1, int(getattr(self, "seconds", limit)))
        else:
            self.manager.game.timer_remaining = None
        night_state = {"role": role,
                       "cupid_selection": list(getattr(self, "selected", [])) if role == "Cupidon" else [],
                       "flute_selection": list(getattr(self, "flute_selected", [])) if role == "Joueur de flûte" else []}
        self.manager.save_game(self.manager.game, self.manager.reveal_index, "night", night_state=night_state)
        self.manager.pending_cupid_selection = night_state["cupid_selection"]
        self.manager.pending_flute_selection = night_state["flute_selection"]
        self.manager.pending_night_role = night_state["role"]
        self.manager.pause_return = "night"
        self.manager.current = "pause"

    def build_action(self, root):
        g = self.manager.game
        if self.role == "Voleur":
            p = next((p for p in g.players if p.alive and p.role == "Voleur"), None)
            if p:
                root.add_widget(make_label("Choisis l'un des deux rôles disponibles :", 14, dp(30),
                                           color=ui.THEME["muted"], halign="left"))
                for i, role_name in enumerate(g.center_cards):
                    color = CAMP_COLORS.get(role_camp(role_name), ui.THEME["accent"])
                    root.add_widget(make_button(role_name, lambda x=i, pl=p: self.thief_pick(pl, x),
                                                color, dp(56), 17))
                if g.thief_must_swap():
                    root.add_widget(make_paragraph("Les deux cartes centrales sont des Loups-Garous : tu dois en prendre une.",
                                                   size=12.5, color=ui.THEME["muted"]))
                else:
                    root.add_widget(make_paragraph("Tu peux aussi garder ta carte de Voleur : tu n'auras alors plus de pouvoir.",
                                                   size=12.5, color=ui.THEME["muted"]))
                    root.add_widget(soft_button("Garder mon rôle de Voleur",
                                                lambda pl=p: self.thief_pick(pl, None), "neutral", dp(42), 14))
                root.add_widget(Widget())
        elif self.role == "Cupidon":
            root.add_widget(make_label("Sélectionne deux joueurs à unir.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            pending = self.manager.pending_cupid_selection if self.manager.pending_night_role == "Cupidon" else []
            self.selected = [n for n in pending if any(p.pseudo == n and p.alive for p in g.players)][:2]
            self.manager.pending_cupid_selection = list(self.selected)
            self.cupid_buttons = {}
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            for p in g.players:
                button = ChoiceButton(p.pseudo, lambda n=p.pseudo: self.toggle_cupid(n),
                                      accent=CAMP_COLORS["Couple"])
                self.cupid_buttons[p.pseudo] = button
                box.add_widget(button)
            for name, button in self.cupid_buttons.items():
                button.set_selected(name in self.selected)
            root.add_widget(scroll)
            self.selection_label = make_label(f"{len(self.selected)}/2 sélectionnés", 13.5, dp(26),
                                              bold=True,
                                              color=ui.THEME["green"] if len(self.selected) == 2 else ui.THEME["muted"])
            root.add_widget(self.selection_label)
            root.add_widget(make_button("Valider les amoureux", self.cupid_validate,
                                        CAMP_COLORS["Couple"], dp(50), 16))
        elif self.role == "Salvateur":
            root.add_widget(make_label("Choisis un joueur à protéger des Loups-Garous cette nuit.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            if g.last_protected:
                root.add_widget(make_label(f"Protégé la nuit dernière : {g.last_protected} — interdit ce soir.",
                                           12.5, dp(24), color=ui.THEME["muted"], halign="left"))
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            for p in g.living:
                if g.last_protected and p.pseudo == g.last_protected:
                    continue
                box.add_widget(ChoiceButton(f"Protéger {p.pseudo}",
                                            lambda n=p.pseudo: self.salvateur_pick(n),
                                            accent=ui.THEME["accent"]))
            root.add_widget(scroll)
        elif self.role == "Joueur de flûte":
            root.add_widget(make_label("Charme deux joueurs.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            pending = self.manager.pending_flute_selection if self.manager.pending_night_role == "Joueur de flûte" else []
            targets = [p.pseudo for p in g.flute_targets()]
            self.flute_selected = [n for n in pending if n in targets][:2]
            self.manager.pending_flute_selection = list(self.flute_selected)
            self.flute_buttons = {}
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            flute_color = ROLE_COLORS.get("Joueur de flûte", ui.THEME["accent"])
            for p in g.flute_targets():
                button = ChoiceButton(p.pseudo, lambda n=p.pseudo: self.toggle_flute(n), accent=flute_color)
                self.flute_buttons[p.pseudo] = button
                box.add_widget(button)
            for name, button in self.flute_buttons.items():
                button.set_selected(name in self.flute_selected)
            root.add_widget(scroll)
            self.flute_label = make_label(f"{len(self.flute_selected)}/2 charmés", 13.5, dp(26),
                                          bold=True,
                                          color=ui.THEME["green"] if len(self.flute_selected) == 2 else ui.THEME["muted"])
            root.add_widget(self.flute_label)
            root.add_widget(make_button("Valider les charmes", self.flute_validate,
                                        flute_color, dp(50), 16))
        elif self.role == "Chien-Loup":
            root.add_widget(make_label("Choisis ton camp pour toute la partie.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph("Villageois : tu gagnes avec le village et tu ne te réveilles plus la nuit. Loup-Garou : tu dévores avec les loups chaque nuit.",
                                           size=12.5, color=ui.THEME["muted"]))
            root.add_widget(Widget())
            root.add_widget(make_button("Rester Villageois", lambda: self.chien_pick("village"),
                                        CAMP_COLORS["Village"], dp(56), 17))
            root.add_widget(make_button("Rejoindre les Loups-Garous", lambda: self.chien_pick("loup"),
                                        CAMP_COLORS["Loups-Garous"], dp(56), 17))
            root.add_widget(Widget())
        elif self.role == "Enfant Sauvage":
            root.add_widget(make_label("Choisis ton modèle parmi les joueurs.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph("Si ton modèle meurt, tu deviendras Loup-Garou.",
                                           size=12.5, color=ui.THEME["muted"]))
            child = next((p for p in g.players if p.alive and p.role == "Enfant Sauvage"), None)
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            accent = ROLE_COLORS.get("Enfant Sauvage", ui.THEME["accent"])
            for p in g.living:
                if child and p.pseudo == child.pseudo:
                    continue
                box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: self.enfant_pick(n),
                                            accent=accent))
            root.add_widget(scroll)
        elif self.role == "Renard":
            root.add_widget(make_label("Choisis le joueur central du groupe de trois à flairer.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph("Le groupe comprend ce joueur et ses deux voisins vivants. S'il n'y a aucun loup, tu perds ton pouvoir.",
                                           size=12.5, color=ui.THEME["muted"]))
            self.target_buttons(root, self.renard_pick)
        elif self.role == "Infect Père des Loups":
            victim = g.wolf_victim
            root.add_widget(make_label(f"Victime des Loups : {victim or 'personne'}", 15, dp(30),
                                       bold=True, halign="left"))
            root.add_widget(make_paragraph("Une seule fois dans la partie, tu peux infecter la victime au lieu de la dévorer. Elle survit, devient Loup-Garou et garde son éventuel pouvoir nocturne (Voyante, Sorcière, Salvateur, Renard).",
                                           size=12.5, color=ui.THEME["muted"]))
            root.add_widget(Widget())
            if victim:
                root.add_widget(make_button(f"Infecter {victim}", lambda: self.infect_pick(True),
                                            CAMP_COLORS["Loups-Garous"], dp(56), 17))
                root.add_widget(soft_button("Ne pas infecter", lambda: self.infect_pick(False),
                                            "neutral", dp(46), 15))
            root.add_widget(Widget())
        elif self.role == "Grand Méchant Loup":
            root.add_widget(make_label("Dévore une seconde victime cette nuit.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph("Tu ne peux pas dévorer un Loup-Garou ni la victime des loups. Si un Loup-Garou, un Enfant Sauvage ou un Chien-Loup est éliminé, tu perds ce pouvoir.",
                                           size=12.5, color=ui.THEME["muted"]))
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            gm_color = ROLE_COLORS.get("Grand Méchant Loup", ui.THEME["red"])
            for name in g.gm_targets():
                box.add_widget(ChoiceButton(name, lambda n=name: self.gm_pick(n), accent=gm_color))
            root.add_widget(scroll)
        elif self.role == "Loup-Garou Blanc":
            root.add_widget(make_label("Élimine un autre Loup-Garou cette nuit.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph("Une nuit sur deux, tu peux éliminer un autre loup. Tu gagnes seul, en restant le dernier survivant.",
                                           size=12.5, color=ui.THEME["muted"]))
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            lgb_color = ROLE_COLORS.get("Loup-Garou Blanc", ui.THEME["accent"])
            for name in g.white_wolf_targets():
                box.add_widget(ChoiceButton(name, lambda n=name: self.white_wolf_pick(n),
                                            accent=lgb_color))
            root.add_widget(scroll)
        elif self.role == "Comédien":
            left = g.comedien_powers_left()
            if not left:
                root.add_widget(make_label("Plus aucune carte-pouvoir disponible.", 14, dp(30),
                                           color=ui.THEME["muted"]))
                return
            if getattr(self, "comedien_power", None) not in left:
                self.comedien_power = left[0]
            root.add_widget(make_label("Choisis une carte-pouvoir, puis un joueur.", 14, dp(30),
                                       color=ui.THEME["muted"], halign="left"))
            row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
            for power in COMEDIEN_POWERS:
                if power not in left:
                    continue
                row.add_widget(soft_button(power, lambda p=power: self.comedien_set_power(p),
                                           "accent" if power == self.comedien_power else "neutral",
                                           dp(40), 12.5))
            root.add_widget(row)
            hints = {
                "Voyante": "Voyante : découvre le rôle secret d'un joueur.",
                "Renard": "Renard : flaire un groupe de trois joueurs voisins. Si aucun loup n'y est, la carte est perdue comme pour le Renard.",
                "Salvateur": "Salvateur : protège un joueur des Loups-Garous cette nuit (tu peux te protéger).",
            }
            root.add_widget(make_paragraph(hints.get(self.comedien_power, ""), size=12.5,
                                           color=ui.THEME["muted"]))
            root.add_widget(make_label("Cartes déjà utilisées : " + (", ".join(g.comedien_used) or "aucune"),
                                       11.5, dp(20), color=ui.THEME["muted"], halign="left"))
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            accent = ROLE_COLORS.get("Comédien", ui.THEME["accent"])
            for p in g.living:
                box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: self.comedien_pick(n),
                                            accent=accent))
            root.add_widget(scroll)
        elif self.role == "Corbeau":
            root.add_widget(make_label("Désigne le joueur accusé par le Corbeau.", 14, dp(30),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph(
                "Le joueur désigné reçoit 2 voix supplémentaires lors du prochain vote du village.",
                size=12.5, color=ui.THEME["muted"]))
            self.target_buttons(root, self.corbeau_pick)
        elif self.role == "Pyromane":
            root.add_widget(make_label("Désigne une maison (un joueur) à brûler.", 14, dp(30),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(make_paragraph(
                "Une seule fois dans la partie. Si les Loups-Garous dévorent cet habitant cette nuit, "
                "le premier loup à sa droite est carbonisé et il n'y a aucune victime.",
                size=12.5, color=ui.THEME["muted"]))
            self.target_buttons(root, self.pyro_pick)
        elif self.role == "Gitane":
            deck = list(g.gitane_deck)
            if not deck:
                root.add_widget(make_label("Toutes les cartes Spiritisme ont été utilisées.",
                                           13, dp(26), color=ui.THEME["muted"]))
                return
            if getattr(self, "gitane_card", None) not in deck:
                self.gitane_card = deck[0]
            if getattr(self, "gitane_question", None) not in range(4):
                self.gitane_question = 0
            root.add_widget(make_label("Choisis une carte Spiritisme, une question et le Spirite.",
                                       14, dp(28), color=ui.THEME["muted"], halign="left"))
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            for num in deck:
                row.add_widget(soft_button(f"Carte {num}", lambda n=num: self.gitane_set_card(n),
                                           "accent" if num == self.gitane_card else "neutral",
                                           dp(38), 12))
            root.add_widget(row)
            questions = event_cards.SPIRIT_CARDS.get(self.gitane_card, ())
            root.add_widget(make_paragraph(
                "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions)), size=12,
                color=ui.THEME["muted"]))
            qrow = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
            for i in range(len(questions)):
                qrow.add_widget(soft_button(f"Question {i + 1}",
                                            lambda n=i: self.gitane_set_question(n),
                                            "accent" if i == self.gitane_question else "neutral",
                                            dp(36), 11.5))
            root.add_widget(qrow)
            root.add_widget(make_label("Qui devient Spirite ce matin ?", 13.5, dp(24),
                                       bold=True, halign="left"))
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            accent = ROLE_COLORS.get("Gitane", ui.THEME["accent"])
            for p in g.living:
                box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: self.gitane_pick(n),
                                            accent=accent))
            root.add_widget(scroll)
        elif self.role == "Voyante":
            root.add_widget(make_label("Choisis un joueur pour découvrir son rôle.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            self.target_buttons(root, self.seer_pick)
        elif self.role == "Loup-Garou":
            root.add_widget(make_label("Les Loups choisissent une victime.", 14, dp(34),
                                       color=ui.THEME["muted"], halign="left"))
            self.target_buttons(root, self.wolf_pick, exclude_wolves=True)
        elif self.role == "Sorcière":
            self._build_witch(root)

    def _build_witch(self, root):
        g = self.manager.game
        victim = g.wolf_victim
        self.witch_save = False
        self.witch_poison = None
        root.add_widget(make_label(f"Victime des Loups : {victim or 'personne'}", 15, dp(30),
                                   bold=True, halign="left"))
        scroll, box = ui.make_scroll(spacing=dp(10))
        scroll.size_hint_y = 1
        life = Card(padding=[dp(12), dp(10)], spacing=dp(8))
        life.add_widget(eyebrow("Potion de vie", ui.THEME["green"]))
        self.witch_save_button = None
        if g.witch_life and victim:
            self.witch_save_button = ChoiceButton(f"Sauver {victim}", self.toggle_witch_save,
                                                  accent=ui.THEME["green"], height=dp(44))
            life.add_widget(self.witch_save_button)
        else:
            life.add_widget(make_label("Potion de vie indisponible", 13, dp(26),
                                       color=ui.THEME["muted"], halign="left"))
        box.add_widget(life)
        death = Card(padding=[dp(12), dp(10)], spacing=dp(8))
        death.add_widget(eyebrow("Potion de mort", ui.THEME["red"]))
        self.witch_poison_buttons = {}
        if g.witch_death:
            for player in g.living:
                if self.witch_save and player.pseudo == victim:
                    continue
                button = ChoiceButton(f"Éliminer {player.pseudo}",
                                      lambda n=player.pseudo: self.toggle_witch_poison(n),
                                      accent=ui.THEME["red"], height=dp(42))
                self.witch_poison_buttons[player.pseudo] = button
                death.add_widget(button)
        else:
            death.add_widget(make_label("Potion de mort déjà utilisée", 13, dp(26),
                                        color=ui.THEME["muted"], halign="left"))
        box.add_widget(death)
        root.add_widget(scroll)
        self.witch_status = make_label("Aucune potion sélectionnée.", 13, dp(24), bold=True,
                                       color=ui.THEME["muted"])
        root.add_widget(self.witch_status)
        root.add_widget(make_button("Confirmer mes choix", self.confirm_witch,
                                    ui.THEME["green"], dp(48), 16))

    def target_buttons(self, root, callback, exclude_wolves=False):
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        accent = ROLE_COLORS.get(self.role, ui.THEME["accent"])
        for p in self.manager.game.living:
            if exclude_wolves and p.role in WOLF_TEAM:
                continue
            box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: callback(n), accent=accent))
        root.add_widget(scroll)

    def tick(self, dt):
        self.seconds -= 1
        self.update_timer()
        if self.seconds > 0 and self.seconds <= 5:
            self.manager.audio.sfx("tick")
        if self.seconds <= 0:
            self.stop_timer()
            self.manager.audio.sfx("timeout")
            self.manager.narrator.say(f"Le temps du rôle {self.role} est écoulé.")
            if self.role == "Voleur":
                import random
                p = next((p for p in self.manager.game.players if p.alive and p.role == "Voleur"), None)
                if p and self.manager.game.center_cards:
                    self.thief_pick(p, random.randrange(len(self.manager.game.center_cards)), automatic=True)
                    return False
            elif self.role == "Cupidon":
                import random
                living = [p.pseudo for p in self.manager.game.living]
                if len(living) >= 2:
                    self.selected = random.sample(living, 2)
                    self.cupid_validate(automatic=True)
                    return False
            elif self.role == "Joueur de flûte":
                import random
                targets = [p.pseudo for p in self.manager.game.flute_targets()]
                if targets:
                    self.flute_selected = random.sample(targets, min(2, len(targets)))
                    self.flute_validate(automatic=True)
                    return False
            elif self.role == "Voyante":
                if self.timer_label:
                    self.timer_label.text = "0 s"
                self.manager.alert("Temps écoulé. Choisis un joueur pour découvrir son rôle.")
                return False
            elif self.role == "Chien-Loup":
                try:
                    self.manager.game.chien_choose("village")
                    self.show_action_result("Temps écoulé : tu restes Villageois.\nChoix automatique.")
                    return False
                except GameError:
                    pass
            elif self.role == "Enfant Sauvage":
                import random
                child = next((p for p in self.manager.game.players
                              if p.alive and p.role == "Enfant Sauvage"), None)
                choices = [p.pseudo for p in self.manager.game.living
                           if child is None or p.pseudo != child.pseudo]
                if child and choices:
                    model = random.choice(choices)
                    try:
                        self.manager.game.enfant_choose(model)
                        self.show_action_result(f"Ton modèle est {model}.\nChoix aléatoire (temps écoulé).")
                        return False
                    except GameError:
                        pass
            self.complete()
            return False

    def update_timer(self):
        if getattr(self, "timer_label", None):
            remaining = max(0, int(self.seconds))
            self.timer_label.text = f"{remaining} s"
            self.timer_label.color = (ui.THEME["red"] if remaining <= 10
                                      else role_heading_color(self.role))

    def stop_timer(self):
        if getattr(self, "timer_event", None):
            self.timer_event.cancel()
            self.timer_event = None

    def complete(self):
        if getattr(self, "completed", False):
            return
        self.completed = True
        self.stop_timer()
        g = self.manager.game
        flag = {"Voleur": "thief_done", "Cupidon": "cupid_done", "Voyante": "seer_done",
                "Loup-Garou": "wolf_done", "Sorcière": "witch_done",
                "Salvateur": "salvateur_done", "Joueur de flûte": "flute_done",
                "Chien-Loup": "chien_done", "Enfant Sauvage": "enfant_done",
                "Renard": "renard_done", "Infect Père des Loups": "infect_done",
                "Grand Méchant Loup": "gm_done", "Loup-Garou Blanc": "white_done",
                "Comédien": "comedien_done", "Corbeau": "corbeau_done",
                "Pyromane": "pyro_done", "Gitane": "gitane_done"}.get(self.role)
        if flag:
            setattr(g, flag, True)
        self.manager.narrator.sleep(self.role)
        self.manager.audio.sfx("sleep")
        if self.role == "Cupidon" and g.lovers:
            self.manager.lover_index = 0
            self.manager.save_game(g, len(g.players), "lovers", 0)
            self.manager.transition_callback = lambda: setattr(self.manager, "current", "lovers")
        else:
            self.manager.save_game(g, len(g.players), "night")
            self.manager.transition_callback = self.manager.next_night_phase
        self.manager.current = "transition"

    def show_action_result(self, message):
        self.stop_timer()
        self.manager.save_game(self.manager.game, len(self.manager.game.players), "night")
        self.clear_widgets()
        root = self.make_root(subtitle=f"Nuit {self.manager.game.night_number}")
        root.add_widget(Widget())
        card = Card(padding=dp(20), spacing=dp(8))
        card.add_widget(make_label((self.role or "").upper(), 11.5, dp(22), bold=True,
                                   color=role_heading_color(self.role)))
        card.add_widget(make_paragraph(message, size=19, color=ui.THEME["text"],
                                        bold=True, halign="center"))
        root.add_widget(card)
        root.add_widget(Widget())
        root.add_widget(soft_button("Annuler cette action", self.undo_action,
                                    "neutral", dp(42), 13.5))
        root.add_widget(make_button("SUIVANT", self.complete, ui.THEME["green"], dp(54)))
        self.add_widget(root)

    def undo_action(self):
        self.manager.request_undo()

    def thief_pick(self, p, i, automatic=False):
        try:
            new = self.manager.game.thief_choose(p.pseudo, i)
            self.manager.game.action_log[-1]["automatic"] = bool(automatic)
            self.manager.audio.sfx("gift")
            if new == "Voleur":
                message = ("Tu gardes ta carte de Voleur.\nTu n'as plus de pouvoir pour le reste de la partie."
                           + ("\nChoix aléatoire (temps écoulé)." if automatic else ""))
            else:
                message = (f"Ton nouveau rôle est :\n{new}" +
                           ("\nChoix aléatoire (temps écoulé)." if automatic else ""))
            self.show_action_result(message)
        except GameError as e:
            self.manager.alert(str(e))

    def toggle_cupid(self, n):
        if n in self.selected:
            self.selected.remove(n)
        elif len(self.selected) < 2:
            self.selected.append(n)
        for name, button in self.cupid_buttons.items():
            button.set_selected(name in self.selected)
        self.selection_label.text = f"{len(self.selected)}/2 sélectionnés"
        self.selection_label.color = (ui.THEME["green"] if len(self.selected) == 2
                                      else ui.THEME["muted"])
        self.manager.pending_cupid_selection = list(self.selected)
        self.manager.pending_night_role = "Cupidon"
        self.manager.save_game(self.manager.game, self.manager.reveal_index, "night",
                          night_state={"role": "Cupidon", "cupid_selection": list(self.selected)})

    def cupid_validate(self, automatic=False):
        if len(self.selected) != 2:
            return self.manager.alert("Sélectionne exactement deux joueurs.")
        try:
            self.manager.game.cupid_choose(*self.selected)
            self.manager.game.action_log[-1]["automatic"] = bool(automatic)
            self.manager.audio.sfx("love")
            self.manager.pending_cupid_selection = []
            self.manager.pending_night_role = None
            suffix = "\nCouple choisi au hasard (temps écoulé)." if automatic else ""
            self.show_action_result(f"Les amoureux sont :\n{self.selected[0]} et {self.selected[1]}{suffix}")
        except GameError as e:
            self.manager.alert(str(e))

    def salvateur_pick(self, n):
        try:
            self.manager.game.salvateur_protect(n)
            self.manager.audio.sfx("wake")
            self.show_action_result(f"{n} est protégé cette nuit.\nLes Loups-Garous ne peuvent pas le tuer.")
        except GameError as e:
            self.manager.alert(str(e))

    def chien_pick(self, choice):
        try:
            new_role = self.manager.game.chien_choose(choice)
            self.manager.audio.sfx("wolf" if new_role != "Villageois" else "wake")
            text = ("Tu restes Villageois pour toute la partie." if new_role == "Villageois"
                    else "Tu rejoins les Loups-Garous : tu dévoreras avec eux chaque nuit.")
            self.show_action_result(text)
        except GameError as e:
            self.manager.alert(str(e))

    def enfant_pick(self, name):
        try:
            model = self.manager.game.enfant_choose(name)
            self.manager.audio.sfx("wake")
            self.show_action_result(f"Ton modèle est {model}.\nS'il meurt, tu deviendras Loup-Garou.")
        except GameError as e:
            self.manager.alert(str(e))

    def renard_pick(self, name):
        try:
            group, found = self.manager.game.renard_choose(name)
            self.manager.audio.sfx("seer")
            names = ", ".join(group)
            if found:
                message = f"Groupe flairé : {names}.\nOUI, au moins un loup s'y cache."
            else:
                message = (f"Groupe flairé : {names}.\nNON, aucun loup dans ce groupe.\n"
                           "Tu perds ton pouvoir pour le reste de la partie.")
            self.show_action_result(message)
        except GameError as e:
            self.manager.alert(str(e))

    def infect_pick(self, infect):
        try:
            message = self.manager.game.infect_act(infect)
            self.manager.audio.sfx("wolf")
            if message:
                self.show_action_result(message)
            else:
                self.complete()
        except GameError as e:
            self.manager.alert(str(e))

    def gm_pick(self, name):
        confirm_elimination(name, lambda: self.gm_confirm(name))

    def gm_confirm(self, name):
        try:
            self.manager.game.gm_choose(name)
            self.manager.audio.sfx("wolf")
            self.complete()
        except GameError as e:
            self.manager.alert(str(e))

    def white_wolf_pick(self, name):
        confirm_elimination(name, lambda: self.white_wolf_confirm(name),
                            f"Le Loup-Garou Blanc élimine {name}. Confirmer ?")

    def white_wolf_confirm(self, name):
        try:
            self.manager.game.white_wolf_choose(name)
            self.manager.audio.sfx("wolf")
            self.manager.audio.sfx("death")
            self.show_action_result(f"{name} est éliminé par le Loup-Garou Blanc.")
        except GameError as e:
            self.manager.alert(str(e))

    def toggle_flute(self, n):
        if n in self.flute_selected:
            self.flute_selected.remove(n)
        elif len(self.flute_selected) < 2:
            self.flute_selected.append(n)
        for name, button in self.flute_buttons.items():
            button.set_selected(name in self.flute_selected)
        self.flute_label.text = f"{len(self.flute_selected)}/2 charmés"
        self.flute_label.color = (ui.THEME["green"] if len(self.flute_selected) == 2
                                  else ui.THEME["muted"])
        self.manager.pending_flute_selection = list(self.flute_selected)
        self.manager.pending_night_role = "Joueur de flûte"
        self.manager.save_game(self.manager.game, self.manager.reveal_index, "night",
                          night_state={"role": "Joueur de flûte", "flute_selection": list(self.flute_selected)})

    def flute_validate(self, automatic=False):
        available = len(self.manager.game.flute_targets())
        needed = min(2, available)
        if len(self.flute_selected) != needed:
            return self.manager.alert(f"Sélectionne exactement {needed} joueur(s) à charmer.")
        try:
            picks = list(self.flute_selected)
            charmed = self.manager.game.flute_choose(picks[0], picks[1] if len(picks) > 1 else None)
            self.manager.game.action_log[-1]["automatic"] = bool(automatic)
            self.manager.audio.sfx("flute")
            self.manager.pending_flute_selection = []
            self.manager.pending_night_role = None
            suffix = "\nChoix aléatoire (temps écoulé)." if automatic else ""
            self.show_action_result("Joueurs charmés :\n" + " et ".join(charmed) + suffix)
        except GameError as e:
            self.manager.alert(str(e))

    def seer_pick(self, n):
        try:
            role = self.manager.game.seer_reveal(n)
            self.manager.audio.sfx("seer")
            self.manager.alert(f"Rôle de {n} :\n{role}", self.complete)
        except GameError as e:
            self.manager.alert(str(e))

    def comedien_set_power(self, power):
        self.comedien_power = power
        self.on_pre_enter()

    def comedien_pick(self, name):
        power = getattr(self, "comedien_power", None)
        try:
            result = self.manager.game.comedien_act(power, name)
            self.manager.audio.sfx("seer" if power in ("Voyante", "Renard") else "wake")
            if power == "Voyante":
                message = f"Carte Voyante utilisée.\nRôle de {name} : {result['role']}"
            elif power == "Renard":
                names = ", ".join(result["group"])
                if result["found"]:
                    message = (f"Carte Renard utilisée.\nGroupe flairé : {names}.\n"
                               "OUI, au moins un loup s'y cache.")
                else:
                    message = (f"Carte Renard utilisée.\nGroupe flairé : {names}.\n"
                               "NON, aucun loup dans ce groupe.")
            else:
                message = f"Carte Salvateur utilisée.\n{name} est protégé cette nuit."
            self.comedien_power = None
            self.show_action_result(message)
        except GameError as e:
            self.manager.alert(str(e))

    def corbeau_pick(self, name):
        try:
            self.manager.game.corbeau_choose(name)
            self.manager.audio.sfx("wake")
            self.show_action_result(
                f"{name} est accusé par le Corbeau.\n"
                "Il recevra 2 voix supplémentaires au prochain vote du village.")
        except GameError as e:
            self.manager.alert(str(e))

    def pyro_pick(self, name):
        try:
            self.manager.game.pyro_choose(name)
            self.manager.audio.sfx("wake")
            self.show_action_result(
                f"La maison de {name} est désignée.\nSi les Loups-Garous dévorent {name} "
                "cette nuit, le premier loup à sa droite est carbonisé et il n'y a aucune victime.")
        except GameError as e:
            self.manager.alert(str(e))

    def gitane_set_card(self, card):
        self.gitane_card = card
        self.gitane_question = 0
        self.on_pre_enter()

    def gitane_set_question(self, question):
        self.gitane_question = question
        self.on_pre_enter()

    def gitane_pick(self, name):
        try:
            card = getattr(self, "gitane_card", None)
            question = getattr(self, "gitane_question", 0) or 0
            self.manager.game.gitane_act(card, question, name)
            self.manager.audio.sfx("seer")
            text = event_cards.SPIRIT_CARDS[card][question]
            self.show_action_result(
                f"Carte Spiritisme ({card}), question {question + 1}.\n« {text} »\n"
                f"Spirite : {name}.\nLe matin, {name} posera cette question au premier éliminé.")
        except GameError as e:
            self.manager.alert(str(e))

    def wolf_pick(self, n):
        confirm_elimination(n, lambda: self.wolf_confirm(n))

    def wolf_confirm(self, n):
        try:
            self.manager.game.wolves_choose(n)
            self.manager.audio.sfx("wolf")
            self.complete()
        except GameError as e:
            self.manager.alert(str(e))

    def toggle_witch_save(self):
        self.witch_save = not self.witch_save
        if self.witch_save and self.witch_poison == self.manager.game.wolf_victim:
            self.witch_poison = None
            for button in self.witch_poison_buttons.values():
                button.set_selected(False)
        if self.witch_save_button:
            self.witch_save_button.set_selected(self.witch_save)
        victim_button = self.witch_poison_buttons.get(self.manager.game.wolf_victim)
        if victim_button:
            victim_button.disabled = self.witch_save
            victim_button.opacity = 0.45 if self.witch_save else 1.0
        self.refresh_witch_status()

    def toggle_witch_poison(self, name):
        if self.witch_save and name == self.manager.game.wolf_victim:
            return self.manager.alert("Tu as choisi de sauver cette personne : tu ne peux pas aussi l'empoisonner.")
        self.witch_poison = None if self.witch_poison == name else name
        for player, button in self.witch_poison_buttons.items():
            button.set_selected(player == self.witch_poison)
        self.refresh_witch_status()

    def refresh_witch_status(self):
        parts = []
        if self.witch_save:
            parts.append("sauver la victime")
        if self.witch_poison:
            parts.append("éliminer " + self.witch_poison)
        self.witch_status.text = "Actions : " + (" et ".join(parts) if parts else "aucune")
        self.witch_status.color = ui.THEME["text"] if parts else ui.THEME["muted"]

    def confirm_witch(self):
        poison = self.witch_poison
        save = self.witch_save
        if poison:
            confirm_elimination(poison, lambda: self.witch_action(save=save, poison=poison))
        else:
            self.witch_action(save=save, poison=None)

    def witch_action(self, save=False, poison=None):
        try:
            self.manager.game.witch_act(save, poison)
            self.manager.audio.sfx("potion")
            self.complete()
        except GameError as e:
            self.manager.alert(str(e))

    def skip(self):
        self.complete()

    def morning(self):
        self.stop_timer()
        g = self.manager.game
        deaths = g.finish_night()
        event = g.draw_morning_event()
        if event and event.get("id") == "miraculée":
            deaths = [n for n in deaths if g.player(n).alive]
        if deaths:
            self.manager.audio.sfx("death")
        self.manager.morning_deaths = deaths
        self.manager.narrator.morning(deaths, g)
        self.manager.save_game(self.manager.game)
        if self.manager.game.pending_hunters:
            self.manager.hunter_return = "day"
            self.manager.current = "hunter"
        elif self.manager.game.winner:
            self.manager.audio.play_victory()
            self.manager.current = "victory"
        else:
            self.manager.current = "day"


class HunterScreen(BaseScreen):
    title = "Le Chasseur"

    def on_pre_enter(self, *args):
        self.clear_widgets()
        g = self.manager.game
        g._action_context = "hunter:" + str(getattr(self.manager, "hunter_return", "day"))
        pause = ui.PauseIconButton(callback=self.pause_game, fill_color=ui.THEME["soft"],
                                   icon_color=ui.THEME["text"])
        if not g.pending_hunters:
            destination = getattr(self.manager, "hunter_return", "day")
            if destination == "after_vote":
                if g.winner:
                    self.manager.current = "victory"
                else:
                    self.manager.get_screen("day").start_next_night()
            elif g.winner:
                self.manager.current = "victory"
            else:
                self.manager.current = destination
            return
        self.hunter = g.pending_hunters[0]
        if getattr(self.manager, "hunter_return", "day") == "night":
            self.manager.narrator.say("Le village se réveille.")
        root = self.make_root(subtitle=f"{self.hunter} était Chasseur", actions=[pause])
        tutorial_tip(self, root, "night")
        self.manager.narrator.hunter_prompt()
        root.add_widget(make_label("Choisis un joueur vivant à éliminer.", 14, dp(34),
                                   color=ui.THEME["muted"], halign="left"))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        for p in g.living:
            if p.pseudo != self.hunter:
                box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: self.shoot(n),
                                            accent=ui.THEME["red"]))
        root.add_widget(scroll)
        root.add_widget(soft_button("Ne pas tirer", self.no_shot, "neutral", dp(44)))
        self.add_widget(root)

    def pause_game(self):
        self.manager.save_game(self.manager.game, stage="hunter")
        self.manager.pause_return = "hunter"
        self.manager.current = "pause"

    def shoot(self, n):
        confirm_elimination(n, lambda: self.shoot_confirm(n))

    def shoot_confirm(self, n):
        try:
            g = self.manager.game
            g._action_context = "hunter:" + str(getattr(self.manager, "hunter_return", "day"))
            before = set(g.deaths)
            g.resolve_hunter(self.hunter, n)
            self.manager.audio.sfx("shot")
            self.manager.audio.sfx("death")
            self.manager.narrator.hunter_done()
            self.manager.save_game(g)
            newly_dead = [p.pseudo for p in g.players if p.pseudo in g.deaths and p.pseudo not in before]
            if self.manager.hunter_return == "day":
                self.manager.morning_deaths = list(dict.fromkeys(g.deaths))
            details = [f"{name} — {g.player(name).role}" for name in newly_dead]
            self.manager.alert("Élimination du Chasseur :\n" + "\n".join(details),
                               lambda: self.on_pre_enter())
        except GameError as e:
            self.manager.alert(str(e))

    def no_shot(self):
        g = self.manager.game
        g._action_context = "hunter:" + str(getattr(self.manager, "hunter_return", "day"))
        try:
            g.hunter_decline(self.hunter)
        except GameError as e:
            return self.manager.alert(str(e))
        self.manager.save_game(g)
        self.on_pre_enter()


DISCUSSION_CHOICES = (0, 60, 120, 180, 300)


def discussion_seconds_setting():
    """Durée du minuteur de débat (0 = désactivé)."""
    try:
        value = int(profiles.get_setting("discussion_seconds", 120))
    except (TypeError, ValueError):
        value = 120
    return value if value in DISCUSSION_CHOICES else 120


def discussion_timer_label(seconds):
    seconds = int(seconds or 0)
    if seconds <= 0:
        return "Désactivé"
    minutes, rest = divmod(seconds, 60)
    if rest:
        return f"{minutes} min {rest:02d} s"
    return f"{minutes} min"


def clock_text(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def choose_discussion_dialog(on_done=None):
    """Fenêtre de réglage du minuteur de débat (0 = désactivé)."""
    current = discussion_seconds_setting()
    dialog = ui.Dialog("Minuteur de débat", size_hint=(0.92, None),
                       height=min(dp(430), Window.height - dp(30)))
    dialog.body.add_widget(make_paragraph(
        "Temps de discussion avant le vote du village. Le téléphone prévient quand le temps est écoulé.",
        size=12.5, color=ui.THEME["muted"]))
    scroll, box = ui.make_scroll(spacing=dp(8))
    scroll.size_hint_y = 1

    def pick(value):
        profiles.set_setting("discussion_seconds", int(value))
        dialog.dismiss()
        if on_done is not None:
            on_done()

    for value in DISCUSSION_CHOICES:
        label = "Désactivé" if value <= 0 else discussion_timer_label(value)
        button = ChoiceButton(label, accent=ui.THEME["accent"], height=dp(46))
        button.set_selected(value == current)
        button.bind(on_release=lambda *_, v=value: pick(v))
        box.add_widget(button)
    dialog.body.add_widget(scroll)
    dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
    dialog.open()
    return dialog


class DayScreen(BaseScreen):
    title = "Le village se réveille"

    def on_pre_enter(self, *args):
        self.manager.audio.sfx("bell")
        self.manager.audio.sfx("dawn")
        self.build_day()

    def build_day(self):
        self._stop_discussion()
        self.discussion_button = None
        self.clear_widgets()
        g = self.manager.game
        g._action_context = "day"
        self.manager.audio.play_music("day", fresh=True)
        self.manager.narrator.village_wakes()
        deaths = list(self.manager.morning_deaths)
        # Carte Événement du matin (déjà tirée par finish_night, ou plus tard
        # par le Garde Champêtre).
        event = None
        if g.current_event and g.current_event.get("night") == g.night_number:
            event = g.current_event
        elif not g.winner:
            event = g.draw_morning_event()
        if event and event.get("id") == "miraculée":
            deaths = [n for n in deaths if g.player(n).alive]
            self.manager.morning_deaths = deaths
        pause = ui.PauseIconButton(callback=self.pause_game, fill_color=ui.THEME["soft"],
                                   icon_color=ui.THEME["text"])
        root = self.make_root(subtitle=f"Jour {g.night_number}", actions=[pause])
        tutorial_tip(self, root, "day")
        card = Card(padding=[dp(14), dp(12)], spacing=dp(4))
        card.add_widget(eyebrow("Éliminations de la nuit", ui.THEME["red"]))
        if deaths:
            for name in deaths:
                dead_player = g.player(name)
                if g.death_role_visible(name):
                    camp = player_camp(dead_player, g.lovers)
                    color = team_color(dead_player.role, dead_player.pseudo in (g.lovers or ()))
                    card.add_widget(make_paragraph(f"{name} — {dead_player.role} ({camp_label(camp)})",
                                                   size=15, bold=True, color=color))
                else:
                    card.add_widget(make_paragraph(f"{name} — rôle caché", size=15, bold=True,
                                                   color=ui.THEME["muted"]))
        else:
            card.add_widget(make_label("Aucun mort cette nuit", 16, dp(28), bold=True, halign="left"))
            card.add_widget(make_paragraph("Le village se réveille au complet.", size=13,
                                            color=ui.THEME["muted"]))
        if g.village_powers_lost:
            card.add_widget(make_paragraph("L'Ancien a été éliminé : les pouvoirs du village sont perdus jusqu'à la fin de la partie.",
                                           size=12, bold=True, color=ui.THEME["red"]))
        if g.seer_public_result and g.seer_public_night == g.night_number:
            card.add_widget(make_paragraph(
                f"Somnambulisme : la Voyante a découvert un {g.seer_public_result}.",
                size=12, bold=True, color=ui.THEME["accent"]))
        root.add_widget(card)
        if g.winner:
            self.manager.narrator.announce_winner(g.winner)
            self.manager.audio.play_victory()
            self.manager.current = "victory"
            return
        if event:
            root.add_widget(self._event_card(event))
        bear_card = self._bear_card()
        if bear_card is not None:
            root.add_widget(bear_card)
        spirit = self._spirit_card()
        if spirit is not None:
            root.add_widget(spirit)
        notes = self._day_notes()
        if notes is not None:
            root.add_widget(notes)
        actions = self._day_actions()
        if actions is not None:
            root.add_widget(actions)
        self.manager.narrator.vote_start()
        if g.vote_cancelled_today:
            root.add_widget(make_label("Vote supprimé", 17, dp(26), bold=True, halign="left"))
            root.add_widget(make_paragraph(
                "Déluge : le vote du village est supprimé aujourd'hui. Passe à la nuit suivante.",
                size=13.5, color=ui.THEME["muted"]))
            root.add_widget(Widget())
            root.add_widget(make_button("PASSER À LA NUIT SUIVANTE", self.start_next_night,
                                        ui.THEME["green"], dp(52), 16))
        else:
            title = "Second vote du village" if g.second_vote_pending else "Vote du village"
            subtitle = ("Un seul joueur peut être éliminé." if not g.second_vote_pending
                        else f"Second vote immédiat : {g.second_vote_reason or 'événement'}.")
            root.add_widget(make_label(title, 17, dp(26), bold=True, halign="left"))
            root.add_widget(make_label(subtitle, 13.5, dp(22),
                                       color=ui.THEME["muted"], halign="left"))
            root.add_widget(self._discussion_row())
            scroll, box = ui.make_scroll(spacing=dp(8))
            scroll.size_hint_y = 1
            for p in g.living:
                box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: self.vote(n),
                                            accent=ui.THEME["accent"]))
            root.add_widget(scroll)
        root.add_widget(soft_button("Voir tous les joueurs éliminés", self.show_dead,
                                    "neutral", dp(42), 14))
        self.add_widget(root)

    def _event_card(self, event):
        card = Card(padding=[dp(14), dp(12)], spacing=dp(4),
                    fill=ui.THEME["accent_soft"], radius=dp(16))
        moon = event_cards.moon_label(event)
        timing = event_cards.timing_label(event)
        card.add_widget(eyebrow(f"Carte Événement · {moon} · {timing}", ui.THEME["accent"]))
        card.add_widget(make_label(event.get("name", ""), 17, dp(28), bold=True, halign="left"))
        card.add_widget(make_paragraph(event.get("text", ""), size=12.5))
        if event.get("result"):
            card.add_widget(make_paragraph(f"Application : {event['result']}", size=12,
                                           bold=True, color=ui.THEME["accent"]))
        if event.get("manual"):
            card.add_widget(make_paragraph("Effet social : à lire et à appliquer par le meneur.",
                                           size=11.5, color=ui.THEME["muted"]))
        return card

    def _bear_card(self):
        g = self.manager.game
        holder = g.montreur_holder()
        if not holder:
            return None
        card = Card(padding=[dp(12), dp(10)], spacing=dp(4))
        card.add_widget(eyebrow("Montreur d'Ours",
                                 ROLE_COLORS.get("Montreur d'Ours", ui.THEME["accent"])))
        if g.bear_growl():
            card.add_widget(make_paragraph(
                "L'ours grogne ! Un Loup-Garou est l'un des deux voisins vivants du "
                "Montreur d'Ours (ou il a été infecté).", size=12.5, bold=True))
        else:
            card.add_widget(make_paragraph(
                "L'ours ne grogne pas : aucun Loup-Garou n'est son voisin vivant.",
                size=12.5, color=ui.THEME["muted"]))
        return card

    def _spirit_card(self):
        g = self.manager.game
        if not (g.spirite_today and g.spirit_card_today):
            return None
        card = Card(padding=[dp(12), dp(10)], spacing=dp(5))
        card.add_widget(eyebrow("Spiritisme", ROLE_COLORS.get("Gitane", ui.THEME["accent"])))
        questions = event_cards.SPIRIT_CARDS.get(g.spirit_card_today, ())
        card.add_widget(make_label(f"Spirite : {g.spirite_today}", 15, dp(26), bold=True, halign="left"))
        card.add_widget(make_paragraph(
            "Le Spirite lit les questions à voix haute, puis en pose une seule au premier "
            "joueur éliminé (réponse oui ou non).", size=11.5, color=ui.THEME["muted"]))
        chosen = g.spirit_question_today
        if chosen is None:
            card.add_widget(make_paragraph(
                "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions)), size=12.5))
        elif 0 <= chosen < len(questions):
            card.add_widget(make_paragraph(f"Question {chosen + 1} : {questions[chosen]}",
                                           size=13, bold=True))
        if g.spirit_answer_today:
            card.add_widget(make_label(f"Réponse du défunt : {g.spirit_answer_today.upper()}",
                                       14, dp(24), bold=True, halign="left"))
        else:
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
            row.add_widget(soft_button("Réponse OUI", lambda: self.spirit_answer(True),
                                       "accent", dp(40), 13))
            row.add_widget(soft_button("Réponse NON", lambda: self.spirit_answer(False),
                                       "neutral", dp(40), 13))
            card.add_widget(row)
        return card

    def spirit_answer(self, answer):
        try:
            self.manager.game.gitane_answer(answer)
            self.build_day()
        except GameError as e:
            self.manager.alert(str(e))

    def _day_notes(self):
        g = self.manager.game
        lines = []
        if g.corbeau_target:
            lines.append(f"Corbeau : {g.corbeau_target} recevra 2 voix supplémentaires.")
        if g.allowed_voters and g.allowed_voters_day == g.night_number:
            lines.append("Bouc Émissaire : seuls " + ", ".join(g.allowed_voters)
                         + " peuvent voter aujourd'hui.")
        if g.pile_ou_face_active:
            lines.append("Pile ou Face : le prochain vote est soumis à un tirage à pile ou face.")
        if g.pacte_du_diable_active:
            lines.append("Pacte avec le Diable : le condamné peut choisir de survivre.")
        if g.juge_second_vote_requested:
            lines.append("Juge Bègue : un second vote suivra le premier vote du jour.")
        if not lines:
            return None
        card = Card(padding=[dp(12), dp(10)], spacing=dp(4))
        card.add_widget(eyebrow("Effets du jour", ui.THEME["accent"]))
        for line in lines:
            card.add_widget(make_paragraph(line, size=12.5))
        return card

    def _day_actions(self):
        g = self.manager.game
        bouc = g.bouc_voters_pending and any(p.alive and p.role == "Bouc Émissaire" for p in g.players)
        juge = next((p for p in g.players if p.alive and p.role == "Juge Bègue"), None)
        garde = next((p for p in g.players if p.alive and p.role == "Garde Champêtre"), None)
        can_juge = (juge is not None and not g.juge_used
                    and not g.juge_second_vote_requested and not g.second_vote_pending)
        can_garde = garde is not None and not g.garde_used_today and bool(g.garde_hand)
        if not (bouc or can_juge or g.bourreau_required or g.bredin_pending or can_garde):
            return None
        card = Card(padding=[dp(12), dp(10)], spacing=dp(6))
        card.add_widget(eyebrow("Actions du jour", ui.THEME["accent"]))
        if bouc:
            card.add_widget(soft_button("Bouc Émissaire : désigner les votants du lendemain",
                                        self.bouc_dialog, "accent", dp(40), 12.5))
        if can_juge:
            card.add_widget(soft_button("Juge Bègue : exiger un second vote", self.juge_action,
                                        "accent", dp(40), 12.5))
        if g.bourreau_required:
            card.add_widget(soft_button("Élire le Bourreau", self.bourreau_dialog,
                                        "accent", dp(40), 12.5))
        if g.bredin_pending:
            card.add_widget(soft_button("Méchant Bredin : désigner l'allié secret",
                                        self.bredin_dialog, "accent", dp(40), 12.5))
        if can_garde:
            card.add_widget(soft_button("Garde Champêtre : annoncer une carte",
                                        self.garde_dialog, "accent", dp(40), 12.5))
        return card

    def juge_action(self):
        try:
            self.manager.game.juge_trigger()
            self.manager.alert("Le Juge Bègue exige un second vote immédiat sans débat.",
                               self.build_day)
        except GameError as e:
            self.manager.alert(str(e))

    def bouc_dialog(self):
        g = self.manager.game
        chosen = []
        dialog = ui.Dialog("Bouc Émissaire", size_hint=(0.92, None),
                           height=min(dp(520), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        box.add_widget(make_paragraph(
            "Le Bouc Émissaire désigne les joueurs qui auront le droit de voter au prochain jour.",
            size=12.5))
        buttons = {}

        def toggle(name):
            if name in chosen:
                chosen.remove(name)
            else:
                chosen.append(name)
            buttons[name].set_selected(name in chosen)

        for p in g.living:
            btn = ChoiceButton(p.pseudo, lambda n=p.pseudo: toggle(n), accent=ui.THEME["accent"])
            buttons[p.pseudo] = btn
            box.add_widget(btn)
        dialog.body.add_widget(scroll)

        def validate(*_):
            try:
                voters = g.bouc_set_voters(chosen)
                dialog.dismiss()
                self.manager.alert("Votants du lendemain :\n" + ", ".join(voters), self.build_day)
            except GameError as e:
                self.manager.alert(str(e))

        dialog.body.add_widget(make_button("Valider", validate, ui.THEME["green"], dp(46), 15))
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(40)))
        dialog.open()

    def bourreau_dialog(self):
        g = self.manager.game
        dialog = ui.Dialog("Élire le Bourreau", size_hint=(0.92, None),
                           height=min(dp(500), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        box.add_widget(make_paragraph(
            "Les villageois élisent un Bourreau. Lui seul connaîtra l'identité des victimes du vote.",
            size=12.5))

        def pick(name):
            try:
                g.set_bourreau(name)
                dialog.dismiss()
                self.manager.alert(f"{name} est élu Bourreau.", self.build_day)
            except GameError as e:
                self.manager.alert(str(e))

        for p in g.living:
            box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: pick(n), accent=ui.THEME["accent"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(40)))
        dialog.open()

    def bredin_dialog(self):
        g = self.manager.game
        dialog = ui.Dialog("Méchant Bredin", size_hint=(0.92, None),
                           height=min(dp(500), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        box.add_widget(make_paragraph(
            "Désigne l'allié secret des Loups-Garous : un joueur non Loup-Garou en vie. "
            "Il reste villageois mais partage la victoire des loups.", size=12.5))

        def pick(name):
            try:
                g.set_bredin_ally(name)
                dialog.dismiss()
                self.manager.alert(f"{name} devient l'allié secret des Loups-Garous.", self.build_day)
            except GameError as e:
                self.manager.alert(str(e))

        targets = [p for p in g.living if p.role not in WOLF_TEAM and not getattr(p, "bredin", False)]
        for p in targets:
            box.add_widget(ChoiceButton(p.pseudo, lambda n=p.pseudo: pick(n), accent=ui.THEME["accent"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(40)))
        dialog.open()

    def garde_dialog(self):
        g = self.manager.game
        dialog = ui.Dialog("Garde Champêtre", size_hint=(0.92, None),
                           height=min(dp(560), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        box.add_widget(make_paragraph(
            "Le Garde Champêtre annonce une carte de sa main. La carte s'applique "
            "immédiatement à la place du tirage du matin.", size=12.5))

        def announce(card_id):
            try:
                record = g.garde_announce(card_id)
                dialog.dismiss()
                self.manager.alert(f"Carte annoncée : {record['name']}.\n{record['result']}",
                                   self.build_day)
            except GameError as e:
                self.manager.alert(str(e))

        for card_id in list(g.garde_hand):
            card = event_cards.get_event(card_id)
            if not card:
                continue
            btn = soft_button(f"{card['name']} · {event_cards.moon_label(card)}",
                              lambda cid=card_id: announce(cid), "accent", dp(42), 12.5)
            box.add_widget(btn)
            box.add_widget(make_paragraph(card["text"], size=11.5, color=ui.THEME["muted"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(40)))
        dialog.open()

    def pause_game(self):
        self._stop_discussion()
        self.manager.game.paused = True
        self.manager.save_game(self.manager.game, stage="day")
        self.manager.pause_return = "day"
        self.manager.current = "pause"

    def on_leave(self, *_):
        self._stop_discussion()

    def _discussion_row(self):
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        self.discussion_button = soft_button(self._discussion_text(), self.toggle_discussion,
                                             "accent", dp(42), 13.5)
        row.add_widget(self.discussion_button)
        configure = soft_button("Régler", self.choose_discussion, "neutral", dp(42), 12.5)
        configure.size_hint_x = None
        configure.width = dp(76)
        row.add_widget(configure)
        return row

    def _discussion_text(self):
        seconds = discussion_seconds_setting()
        if getattr(self, "discussion_event", None):
            left = max(0, int(getattr(self, "discussion_left", 0)))
            return f"Débat · {clock_text(left)} — Arrêter"
        if seconds <= 0:
            return "Minuteur de débat · désactivé"
        return f"Minuteur de débat · {discussion_timer_label(seconds)}"

    def _refresh_discussion_button(self):
        button = getattr(self, "discussion_button", None)
        if button is not None:
            try:
                button.text = self._discussion_text()
            except Exception:
                pass

    def choose_discussion(self):
        choose_discussion_dialog(self._refresh_discussion_button)

    def toggle_discussion(self):
        if getattr(self, "discussion_event", None):
            self._stop_discussion()
            self._refresh_discussion_button()
            return
        seconds = discussion_seconds_setting()
        if seconds <= 0:
            return self.choose_discussion()
        self._start_discussion(seconds)

    def _start_discussion(self, seconds):
        self._stop_discussion()
        self.discussion_deadline = time.monotonic() + float(seconds)
        self.discussion_left = int(seconds)
        self.discussion_event = Clock.schedule_interval(self._tick_discussion, 0.25)
        ui.vibrate(30)
        self._refresh_discussion_button()

    def _tick_discussion(self, *_):
        if self.manager.current != "day" or self.manager.game is None:
            self._stop_discussion()
            return False
        left = float(getattr(self, "discussion_deadline", 0)) - time.monotonic()
        self.discussion_left = max(0, int(left + 0.999))
        if left <= 0:
            self._stop_discussion()
            self._refresh_discussion_button()
            self._discussion_finished()
            return False
        self._refresh_discussion_button()
        return True

    def _stop_discussion(self):
        event = getattr(self, "discussion_event", None)
        if event:
            try:
                event.cancel()
            except Exception:
                pass
        self.discussion_event = None
        self.discussion_left = 0

    def _discussion_finished(self):
        try:
            self.manager.audio.sfx("timeout")
        except Exception:
            pass
        ui.vibrate(90)
        self.manager.alert("Temps de débat terminé.\nPassez au vote du village.")

    def show_dead(self):
        dead = [p for p in self.manager.game.players if not p.alive]
        dialog = ui.Dialog("Joueurs éliminés", size_hint=(0.9, None),
                           height=min(dp(480), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        if not dead:
            box.add_widget(make_label("Aucun joueur éliminé.", 15, dp(50), color=ui.THEME["muted"]))
        g = self.manager.game
        for player in dead:
            if g.death_role_visible(player.pseudo):
                camp = player_camp(player, g.lovers)
                color = team_color(player.role, player.pseudo in (g.lovers or ()))
                text = f"{player.pseudo} — {player.role} ({camp_label(camp)})"
            else:
                color = ui.THEME["muted"]
                text = f"{player.pseudo} — rôle caché"
            box.add_widget(make_paragraph(text, size=15, bold=True, color=color))
            box.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def vote(self, n):
        self._stop_discussion()
        self._refresh_discussion_button()
        g = self.manager.game
        if not g.second_vote_pending and g.pacte_du_diable_active:
            dialog = ui.Dialog("Pacte avec le Diable", size_hint=(0.92, None),
                               height=min(dp(360), Window.height - dp(30)))
            dialog.body.add_widget(make_paragraph(
                f"Le village condamne {n}. Le condamné peut faire un pacte avec le diable : "
                "il survit à ce vote, mais s'il appartient au camp des vaincus à la fin de la "
                "partie, il sera exclu de la partie suivante.", size=13))

            def pacte():
                dialog.dismiss()
                self.vote_pacte_confirm(n)

            def normal():
                dialog.dismiss()
                confirm_elimination(n, lambda: self.vote_confirm(n),
                                    f"Le village élimine {n}. Confirmer le vote ?")

            dialog.body.add_widget(make_button("Pacte : le condamné survit", pacte,
                                               ui.THEME["accent"], dp(46), 15))
            dialog.body.add_widget(soft_button("Éliminer normalement", normal, "neutral", dp(42), 13.5))
            dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(40), 13))
            dialog.open()
            return
        confirm_elimination(n, lambda: self.vote_confirm(n),
                            f"Le village élimine {n}. Confirmer le vote ?")

    def vote_pacte_confirm(self, n):
        try:
            g = self.manager.game
            g._action_context = "day"
            g.vote_pacte(n)
            self.manager.audio.sfx("gift")
            message = (f"Vote terminé.\n{n} fait un pacte avec le Diable : il survit.\n"
                       f"{n} est inscrit sur la liste des débiteurs du diable.")
            self.manager.save_game(g)
            self.manager.alert(message, self._continue_after_vote)
        except GameError as e:
            self.manager.alert(str(e))

    def vote_confirm(self, n):
        try:
            g = self.manager.game
            g._action_context = "day"
            coin = g.flip_pile_ou_face() if g.pile_ou_face_active else None
            if coin == "pile":
                self.manager.audio.sfx("vote")
                message = f"Vote terminé.\nPile ou Face : PILE.\n{n} est gracié par le village."
                self.manager.save_game(g)
                self.manager.alert(message, self._continue_after_vote)
                return
            spared = g.vote(n) is False
            self.manager.audio.sfx("vote")
            if spared:
                self.manager.audio.sfx("gift")
            else:
                self.manager.audio.sfx("death")
            prefix = "Pile ou Face : FACE.\n" if coin == "face" else ""
            if spared:
                # Règle officielle du Pacte : l'Idiot gracié perd son droit de
                # vote et il n'y a pas de nouveau vote ce jour-là.
                message = (prefix + f"Vote terminé.\n{n} — Idiot du Village\n"
                           "Le village le gracie : il survit, perd son droit de vote "
                           "et il n'y a pas de nouveau vote aujourd'hui.")
                self.manager.narrator.vote_end()
                self.manager.save_game(g)
                self.manager.alert(message, self._continue_after_vote)
                return
            if g.winner is None and g.servante_can_take(n):
                self._ask_servante(n, prefix)
                return
            self._finish_vote_alert(n, prefix)
        except GameError as e:
            self.manager.alert(str(e))

    def _ask_servante(self, n, prefix=""):
        g = self.manager.game
        dialog = ui.Dialog("Servante Dévouée", size_hint=(0.92, None),
                           height=min(dp(380), Window.height - dp(30)))
        dialog.body.add_widget(make_paragraph(
            f"{n} vient d'être éliminé par le vote. La Servante Dévouée peut prendre sa carte "
            "sans la dévoiler. Son nouveau rôle est réinitialisé et les effets du mort sont annulés. "
            "Que fait la Servante Dévouée ?", size=12.5))

        def take():
            dialog.dismiss()
            try:
                g.servante_take(n)
            except GameError as e:
                return self.manager.alert(str(e))
            self._finish_vote_alert(n, prefix, extra=(
                f"La Servante Dévouée prend la carte de {n} sans la révéler.\n"
                "Le rôle du mort reste caché ; les effets de sa mort sont annulés."))

        def refuse():
            dialog.dismiss()
            self._finish_vote_alert(n, prefix)

        dialog.body.add_widget(make_button("Prendre la carte", take, ui.THEME["accent"], dp(46), 15))
        dialog.body.add_widget(soft_button("Ne pas prendre", refuse, "neutral", dp(42), 13.5))
        dialog.open()

    def _finish_vote_alert(self, n, prefix="", extra=None):
        g = self.manager.game
        eliminated = [n]
        if g.lovers and n in g.lovers:
            other = next(x for x in g.lovers if x != n)
            if not g.player(other).alive:
                eliminated.append(other)
        eliminated = list(dict.fromkeys(eliminated))
        details = []
        for name in eliminated:
            if g.death_role_visible(name):
                details.append(f"{name} — {g.player(name).role}")
            else:
                details.append(f"{name} — rôle caché")
        message = prefix + "Vote terminé.\n" + "\n".join(details)
        if extra:
            message += "\n" + extra
        if g.village_powers_lost and g.death_causes.get(n) == "vote":
            message += "\nLes pouvoirs du village sont perdus."
        if g.second_vote_pending:
            message += f"\nSecond vote immédiat : {g.second_vote_reason or 'événement'}."
        self.manager.narrator.vote_end()
        for name in eliminated:
            if g.death_role_visible(name):
                self.manager.narrator.announce_role(name, g.player(name).role)
        self.manager.save_game(g)
        if g.winner:
            self.manager.morning_deaths = eliminated
        self.manager.alert(message, self._continue_after_vote)

    def _continue_after_vote(self):
        g = self.manager.game
        if g.pending_hunters:
            self.manager.hunter_return = "after_vote"
            self.manager.current = "hunter"
        elif g.winner:
            self.manager.audio.play_victory()
            self.manager.current = "victory"
        elif g.second_vote_pending:
            self.build_day()
        else:
            self.start_next_night()

    def start_next_night(self):
        self.manager.game.next_day()
        self.manager.save_game(self.manager.game)
        self.manager.morning_deaths = []
        self.manager.night_intro_pending = True
        self.manager.narrator.night_start()
        self.manager.audio.play_music("night", fresh=True)
        self.manager.current = "night"

    def finish(self, replay=False):
        game = self.manager.game
        soiree = getattr(self.manager, "soiree", None)
        if not getattr(game, "_statistics_recorded", False):
            game._statistics_recorded = True
            try:
                profiles.configure()
                archived = []
                for row in game_results(game):
                    p = row["player"]
                    archived.append({"id": p.id, "role": p.role, "won": row["won"],
                                     "points": row["points"], "journal": game.action_log})
                details = {
                    "players": [p.to_dict() for p in game.players],
                    "lovers": [p.id for p in game.players if p.pseudo in set(game.lovers or ())],
                    "deaths": game.deaths, "journal": game.action_log,
                    "role_counts": dict(game.role_counts),
                    "events": [{"id": e.get("id"), "night": e.get("night"),
                                "source": e.get("source")}
                               for e in (game.event_history or []) if e.get("id")],
                }
                if soiree:
                    details["soiree"] = {"id": soiree.get("id"), "name": soiree.get("name"),
                                         "round": soiree.get("round", 1)}
                match_id = profiles.save_match(getattr(self.manager, "active_group_id", None),
                                               game.winner, archived, details)
                if match_id and soiree:
                    self.manager.record_soiree_match(match_id, game)
            except Exception as e:
                print("Archive joueurs non enregistrée:", e)
        clear_current_game()
        if replay:
            names = [p.pseudo for p in game.players]
            ids = [p.id for p in game.players]
            composition = dict(game.role_counts)
            if soiree:
                extra_names = list(soiree.get("player_names") or [])
                extra_ids = list(soiree.get("player_ids") or [])
                seen = {str(name).casefold() for name in names}
                for name, pid in zip(extra_names, extra_ids):
                    name = str(name or "").strip()
                    if not name or not pid or name.casefold() in seen:
                        continue
                    seen.add(name.casefold())
                    names.append(name)
                    ids.append(pid)
                    composition["Villageois"] = composition.get("Villageois", 0) + 1
                soiree = dict(soiree)
                soiree["player_names"] = names
                soiree["player_ids"] = ids
            self.manager.player_names = names
            self.manager.player_ids = ids
            self.manager.pending_composition = composition
            self.manager.pending_cupid_selection = []
            self.manager.pending_flute_selection = []
            self.manager.pending_night_role = None
            self.manager.morning_deaths = []
            self.manager.night_intro_pending = False
            self.manager.pending_soiree = False
            if soiree:
                self.manager.soiree = dict(soiree)
            self.manager.game = None
            ui.vibrate(35)
            self.manager.current = "roles"
        else:
            self.manager.pending_soiree = False
            self.manager.current = "home"


class VictoryScreen(BaseScreen):
    title = "Fin de partie"

    def on_pre_enter(self, *_):
        self.clear_widgets()
        g = self.manager.game
        ui.vibrate(60)
        winner = g.winner or "Village"
        if winner == "Loups-Garous":
            bg = (0.11, 0.025, 0.035, 1)
            accent = (0.98, 0.52, 0.44, 1)
            image_path = os.path.join(os.path.dirname(__file__), "assets", "victory_wolves.png")
        elif winner == "Amoureux":
            bg = (0.17, 0.05, 0.10, 1)
            accent = (0.98, 0.60, 0.78, 1)
            image_path = os.path.join(os.path.dirname(__file__), "assets", "victory_lovers.png")
        elif winner == "Joueur de flûte":
            bg = (0.09, 0.045, 0.16, 1)
            accent = (0.80, 0.65, 1.0, 1)
            image_path = os.path.join(os.path.dirname(__file__), "assets", "victory_flute.png")
        elif winner == "Loup-Garou Blanc":
            bg = (0.025, 0.07, 0.13, 1)
            accent = (0.72, 0.86, 1.0, 1)
            image_path = os.path.join(os.path.dirname(__file__), "assets", "victory_white_wolf.png")
        elif winner == "Ange":
            bg = (0.16, 0.11, 0.03, 1)
            accent = (1.0, 0.84, 0.48, 1)
            image_path = os.path.join(os.path.dirname(__file__), "assets", "victory_angel.png")
        elif winner == "Abominable Sectaire":
            bg = (0.11, 0.03, 0.09, 1)
            accent = (0.96, 0.55, 0.78, 1)
            image_path = ""
        elif winner == "Aucun":
            bg = (0.10, 0.10, 0.12, 1)
            accent = (0.82, 0.82, 0.86, 1)
            image_path = ""
        else:
            bg = (0.03, 0.14, 0.09, 1)
            accent = (0.64, 0.92, 0.66, 1)
            image_path = os.path.join(os.path.dirname(__file__), "assets", "victory_village.png")
        if profiles.get_setting("dark_mode", False):
            bg = (bg[0] * 0.8, bg[1] * 0.8, bg[2] * 0.8, 1)
        root = BoxLayout(orientation="vertical", spacing=dp(10),
                         padding=[dp(16), dp(12), dp(16), dp(14)])
        with root.canvas.before:
            Color(*bg)
            root._background = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=lambda w, *_: setattr(w._background, "pos", w.pos),
                  size=lambda w, *_: setattr(w._background, "size", w.size))
        scroll = ScrollView(do_scroll_x=False, bar_color=(1, 1, 1, 0.40),
                            bar_inactive_color=(1, 1, 1, 0.15))
        content = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10),
                            padding=[0, 0, dp(2), dp(6)])
        content.bind(minimum_height=content.setter("height"))
        if os.path.isfile(image_path):
            content.add_widget(Image(source=image_path, size_hint_y=None, height=dp(150),
                                     fit_mode="contain"))
        content.add_widget(make_label("VICTOIRE", 12.5, dp(22), color=(1, 0.88, 0.60, 1), bold=True))
        titles = {"Loups-Garous": "LES LOUPS-GAROUS", "Village": "LE VILLAGE",
                  "Amoureux": "LES AMOUREUX", "Joueur de flûte": "LE JOUEUR DE FLÛTE",
                  "Loup-Garou Blanc": "LE LOUP-GAROU BLANC", "Ange": "L'ANGE",
                  "Abominable Sectaire": "L'ABOMINABLE SECTAIRE",
                  "Aucun": "AUCUNE VICTOIRE"}
        title_text = titles.get(winner, winner.upper())
        title_size = 27 if len(title_text) <= 16 else (23 if len(title_text) <= 19 else 20)
        content.add_widget(make_label(title_text, title_size, dp(42),
                                      color=(1, 1, 1, 1), bold=True))
        tutorial_tip(self, content, "victory")
        lovers = set(g.lovers or ())
        winners, losers = [], []
        for player in g.players:
            camp = player_camp(player, lovers)
            won = camp_won(camp, winner, player.role)
            (winners if won else losers).append(player)
        bright = {"Village": (0.72, 0.92, 0.74, 1), "Loups-Garous": (1.0, 0.62, 0.56, 1),
                  "Solitaire": (0.83, 0.72, 1.0, 1), "Couple": (1.0, 0.64, 0.82, 1)}

        def role_text(player):
            if player.initial_role and player.initial_role != player.role:
                return f"{player.role} ({player.initial_role})"
            return player.role

        win_card = Card(padding=[dp(14), dp(12)], spacing=dp(6), fill=(1, 1, 1, 0.08), radius=dp(18))
        win_card.add_widget(eyebrow("Gagnants", accent))
        if winners:
            for player in winners:
                camp = player_camp(player, lovers)
                win_card.add_widget(make_paragraph(
                    f"{CAMP_SYMBOLS.get(camp, '(?)')} {player.pseudo} — {role_text(player)}",
                    size=15.5, bold=True, color=bright.get(camp, accent)))
        else:
            win_card.add_widget(make_paragraph("Aucun gagnant.", size=14, color=(1, 1, 1, 0.75)))
        content.add_widget(win_card)

        lose_card = Card(padding=[dp(14), dp(12)], spacing=dp(6), fill=(1, 1, 1, 0.06), radius=dp(18))
        lose_card.add_widget(eyebrow("Perdants", (1, 0.74, 0.74, 1)))
        if not losers:
            lose_card.add_widget(make_paragraph("Aucun perdant.", size=14, color=(1, 1, 1, 0.75)))
        for camp_name in ("Loups-Garous", "Solitaire", "Couple", "Village"):
            camp_players = [p for p in losers if player_camp(p, lovers) == camp_name]
            if not camp_players:
                continue
            lose_card.add_widget(make_label(camp_label(camp_name).upper(), 10.5, dp(20), bold=True,
                                            halign="left", color=bright.get(camp_name, accent)))
            for player in camp_players:
                lose_card.add_widget(make_paragraph(
                    f"{CAMP_SYMBOLS.get(camp_name, '(?)')} {player.pseudo} — {role_text(player)}",
                    size=14.5, color=(1, 1, 1, 0.92)))
        content.add_widget(lose_card)
        content.add_widget(make_button("Voir le détail des points", self.show_points,
                                       (1, 1, 1, 0.14), dp(42), 13.5,
                                       text_color=(1, 1, 1, 1)))
        soiree = getattr(self.manager, "soiree", None)
        if soiree:
            content.add_widget(self._soiree_card(g, soiree))
        scroll.add_widget(content)
        root.add_widget(scroll)
        root.add_widget(make_button("Partager le récapitulatif", self.share,
                                    (1, 1, 1, 0.16), dp(46), 14.5,
                                    text_color=(1, 1, 1, 1)))
        if soiree:
            root.add_widget(make_button("Partie suivante (soirée)", self.replay,
                                        (1, 1, 1, 0.22), dp(48), 15,
                                        text_color=(1, 1, 1, 1)))
            root.add_widget(soft_button("Terminer la soirée", self.finish_soiree,
                                        "neutral", dp(40), 13.5))
        else:
            root.add_widget(make_button("Rejouer avec les mêmes joueurs", self.replay,
                                        (1, 1, 1, 0.22), dp(48), 15,
                                        text_color=(1, 1, 1, 1)))
        if getattr(g, "undo_stack", None):
            root.add_widget(soft_button("Annuler la dernière action", self.undo,
                                        "neutral", dp(40), 13.5))
        root.add_widget(make_button("Terminer et enregistrer la partie", self.finish, accent, dp(48), 15))
        self.add_widget(root)

    def soiree_standings(self, soiree):
        """Classement cumulé de la soirée, partie en cours incluse."""
        profiles.configure()
        rows = {row["id"]: dict(row) for row in profiles.soiree_leaderboard(soiree["id"])}
        g = self.manager.game
        if g is not None and not getattr(g, "_statistics_recorded", False):
            for row in game_results(g):
                p = row["player"]
                entry = rows.setdefault(p.id, {"id": p.id, "name": p.pseudo,
                                               "points": 0, "games": 0, "wins": 0})
                entry["name"] = p.pseudo
                entry["points"] = int(entry["points"]) + int(row["points"])
                entry["games"] = int(entry["games"]) + 1
                entry["wins"] = int(entry["wins"]) + int(bool(row["won"]))
        # Les invités ajoutés entre deux parties apparaissent avec 0 partie jouée.
        for player_name, pid in zip(soiree.get("player_names") or [],
                                    soiree.get("player_ids") or []):
            player_name = str(player_name or "").strip()
            if player_name and pid and pid not in rows:
                rows[pid] = {"id": pid, "name": player_name, "points": 0,
                             "games": 0, "wins": 0}
        return sorted(rows.values(), key=lambda r: (-int(r["points"]), -int(r["wins"]),
                                                     str(r["name"]).casefold()))

    def _soiree_card(self, g, soiree):
        recorded = getattr(g, "_statistics_recorded", False)
        round_no = max(1, int(soiree.get("round", 1)) - (1 if recorded else 0))
        card = Card(padding=[dp(14), dp(12)], spacing=dp(6), fill=(1, 1, 1, 0.10), radius=dp(18))
        card.add_widget(eyebrow(f"MODE SOIRÉE · {soiree.get('name', 'Soirée')}",
                                (1, 0.88, 0.60, 1)))
        card.add_widget(make_label(f"Classement après la partie {round_no}", 15, dp(26),
                                   bold=True, color=(1, 1, 1, 1), halign="left"))
        for index, row in enumerate(self.soiree_standings(soiree), 1):
            line = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(6))
            line.add_widget(make_label(f"{index}.", 13.5, dp(26), bold=index <= 3,
                                       color=((1, 0.88, 0.60, 1) if index <= 3 else (1, 1, 1, 0.92)),
                                       width=dp(26), halign="left"))
            line.add_widget(make_label(row["name"], 14, dp(26), bold=index <= 3,
                                       color=(1, 1, 1, 1), halign="left"))
            line.add_widget(make_label(f"{points_short(row['points'])} · {int(row['games'])} part.",
                                       12.5, dp(26), color=(1, 1, 1, 0.88),
                                       halign="right", width=dp(108)))
            card.add_widget(line)
        card.add_widget(ui.Divider(color=(1, 1, 1, 0.16)))
        card.add_widget(make_paragraph(
            "Un invité peut rejoindre la soirée entre deux parties : il commence avec 0 point. "
            "Le classement indique le nombre de parties de chacun.",
            size=11.5, color=(1, 1, 1, 0.82)))
        card.add_widget(make_button("Ajouter un joueur (soirée)", self.add_late_player,
                                    (1, 1, 1, 0.20), dp(40), 13.5,
                                    text_color=(1, 1, 1, 1)))
        return card

    def recap_text(self):
        g = self.manager.game
        winner = g.winner or "Village"
        lovers = set(g.lovers or ())
        lines = [f"Loup-Garou — Victoire : {winner}",
                 datetime.now().strftime("%d/%m/%Y")]
        try:
            gid = getattr(self.manager, "active_group_id", None)
            group_name = next((group["name"] for group in profiles.groups()
                               if group.get("id") == gid), "")
        except Exception:
            group_name = ""
        if group_name:
            lines.append("Groupe : " + group_name)
        soiree = getattr(self.manager, "soiree", None)
        if soiree:
            lines.append(f"Soirée : {soiree.get('name', 'Soirée')} — partie {soiree.get('round', 1)}")
        winners, losers = [], []
        for player in g.players:
            camp = player_camp(player, lovers)
            role = player.role
            if player.initial_role and player.initial_role != player.role:
                role = f"{player.role} ({player.initial_role})"
            target = winners if camp_won(camp, winner, player.role) else losers
            target.append(f"{player.pseudo} — {role}")
        lines.append("")
        lines.append("Gagnants : " + (", ".join(winners) if winners else "aucun"))
        lines.append("Perdants : " + (", ".join(losers) if losers else "aucun"))
        return "\n".join(lines)

    def share(self):
        result = platform_tools.share_text("Récapitulatif Loup-Garou", self.recap_text())
        if result == "clipboard":
            self.manager.alert("Récapitulatif copié dans le presse-papiers.")
        elif result == "none":
            self.manager.alert("Partage indisponible sur cet appareil.")

    def show_points(self):
        g = self.manager.game
        if g is None:
            return
        show_points_dialog(points_rows_from_game(g), "Détail des points")

    def add_late_player(self):
        """Ouvre la fenêtre pour ajouter un joueur entre deux parties."""
        soiree = getattr(self.manager, "soiree", None)
        if not soiree:
            return
        dialog = ui.Dialog("Ajouter un joueur", size_hint=(0.92, None),
                           height=min(dp(346), Window.height - dp(30)))
        dialog.body.add_widget(make_paragraph(
            "Il rejoint la soirée à la prochaine partie et commence avec 0 point. "
            "Le classement indique le nombre de parties jouées par chacun.",
            size=13, color=ui.THEME["muted"]))
        name_input = ui.RoundedInput(hint_text="Prénom ou pseudo", height=dp(50))
        dialog.body.add_widget(name_input)
        error_label = make_label("", 12, dp(20), color=ui.THEME["red"], halign="left")
        dialog.body.add_widget(error_label)

        def submit(*_):
            added = name_input.text.strip()
            problem = self._add_player_to_soiree(added)
            if problem:
                error_label.text = problem
                return
            dialog.dismiss()
            self.on_pre_enter()
            self.manager.alert(f"{added} rejoint la soirée. Il commence avec 0 point.")

        dialog.body.add_widget(make_button("Ajouter à la soirée", submit,
                                           ui.THEME["green"], dp(48), 15.5))
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def _add_player_to_soiree(self, raw_name):
        """Ajoute un joueur à la soirée ; renvoie un message d'erreur ou une chaîne vide."""
        soiree = getattr(self.manager, "soiree", None)
        if not soiree:
            return "Aucune soirée en cours."
        name = str(raw_name or "").strip()
        if not name:
            return "Renseigne le prénom ou le pseudo."
        names = list(soiree.get("player_names") or [])
        ids = list(soiree.get("player_ids") or [])
        game = getattr(self.manager, "game", None)
        if not names and game is not None:
            names = [p.pseudo for p in game.players]
            ids = [p.id for p in game.players]
        if len(names) >= 30:
            return "Le jeu est limité à 30 joueurs."
        if name.casefold() in {str(n).casefold() for n in names}:
            return "Ce joueur est déjà dans la soirée."
        try:
            profiles.configure()
            existing = next((p for p in profiles.players()
                             if p["name"].casefold() == name.casefold()), None)
            pid = existing["id"] if existing else profiles.add_player(name)
        except Exception as exc:
            return "Ajout impossible : " + str(exc)
        while len(ids) < len(names):
            ids.append("")
        names.append(name)
        ids.append(pid)
        soiree["player_names"] = names
        soiree["player_ids"] = ids
        self.manager.player_names = list(names)
        self.manager.player_ids = list(ids)
        self.manager.save_soiree_state()
        return ""

    def replay(self):
        self.manager.get_screen("day").finish(replay=True)

    def finish_soiree(self):
        soiree = getattr(self.manager, "soiree", None)
        if not soiree:
            return self.finish()

        def confirm():
            sid = soiree.get("id")
            name = soiree.get("name", "Soirée")
            self.manager.get_screen("day").finish()
            profiles.set_setting("active_soiree", None)
            self.manager.soiree = None
            try:
                rows = profiles.soiree_leaderboard(sid)
                known = {r["id"] for r in rows}
                for player_name, pid in zip(soiree.get("player_names") or [],
                                            soiree.get("player_ids") or []):
                    if name and pid and pid not in known:
                        rows.append({"id": pid, "name": player_name, "points": 0,
                                     "games": 0, "wins": 0})
                rows.sort(key=lambda r: (-int(r["points"]), -int(r["wins"]),
                                         str(r["name"]).casefold()))
                badges = soiree_badges.compute_badges(profiles.soiree_match_details(sid))
            except Exception:
                rows, badges = [], []
            self.manager.show_soiree_summary(name, rows, badges)

        ui.show_confirm("Terminer la soirée",
                        "Afficher le classement final et les titres de la soirée ?",
                        confirm, confirm_text="Terminer la soirée", danger=False)

    def undo(self):
        self.manager.request_undo()

    def finish(self):
        self.manager.get_screen("day").finish()


class SoireeSummaryScreen(BaseScreen):
    title = "Bilan de la soirée"

    def on_pre_enter(self, *_):
        self.clear_widgets()
        data = getattr(self.manager, "soiree_summary", None) or {}
        name = data.get("name") or "Soirée"
        rows = list(data.get("rows") or [])
        badges = list(data.get("badges") or [])
        back = data.get("back") or "home"
        announce = bool(data.get("announce", True))
        if announce:
            self.manager.audio.play_music("lobby")
            ui.vibrate(60)
        root = self.make_root(subtitle=name, back=back if back in ("home", "history") else "home")
        scroll, box = ui.make_scroll(spacing=dp(12))

        hero = Card(padding=[dp(16), dp(14)], spacing=dp(4), fill=ui.THEME["surface_alt"],
                    radius=dp(18))
        hero.add_widget(eyebrow("SOIRÉE TERMINÉE", ui.THEME["accent"]))
        if rows:
            leader = rows[0]
            hero.add_widget(make_label(leader.get("name", "?"), 24, dp(34), bold=True,
                                       halign="left"))
            points = int(leader.get("points") or 0)
            hero.add_widget(make_paragraph(
                f"Vainqueur de la soirée avec {points_short(points)}.",
                size=14, color=ui.THEME["muted"]))
        else:
            hero.add_widget(make_label("Aucune partie enregistrée", 18, dp(30), bold=True,
                                       halign="left"))
        box.add_widget(hero)

        box.add_widget(make_label("Classement final", 17, dp(26), bold=True, halign="left"))
        table = Card(padding=[dp(14), dp(12)], spacing=dp(6))
        if not rows:
            table.add_widget(make_paragraph("Aucune partie enregistrée pour cette soirée.",
                                            size=13.5, color=ui.THEME["muted"]))
        for index, row in enumerate(rows, 1):
            line = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
            line.add_widget(make_label(f"{index}.", 14.5, dp(44), bold=index <= 3,
                                       color=(ui.THEME["accent"] if index <= 3
                                              else ui.THEME["muted"]),
                                       width=dp(28), halign="left"))
            who = BoxLayout(orientation="vertical", spacing=0)
            name_label = make_label(row.get("name", "?"), 15, dp(24), bold=index <= 3,
                                    halign="left")
            name_label.shorten = True
            name_label.max_lines = 1
            who.add_widget(name_label)
            points = int(row.get("points") or 0)
            wins = int(row.get("wins") or 0)
            games = int(row.get("games") or 0)
            who.add_widget(make_label(
                f"{games} partie{'s' if games > 1 else ''} · {wins} victoire{'s' if wins > 1 else ''}",
                11.5, dp(18), color=ui.THEME["muted"], halign="left"))
            line.add_widget(who)
            line.add_widget(make_label(points_short(points), 15, dp(44),
                                       bold=True, color=ui.THEME["accent"],
                                       halign="right", width=dp(78)))
            table.add_widget(line)
            if index < len(rows):
                table.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
        box.add_widget(table)
        box.add_widget(make_paragraph(
            "Le total additionne les points de chaque partie. Le nombre de parties est propre à chaque joueur.",
            size=12, color=ui.THEME["muted"]))

        box.add_widget(make_label("Titres de la soirée", 17, dp(26), bold=True, halign="left"))
        if not badges:
            empty = Card(padding=[dp(14), dp(12)], spacing=dp(4))
            empty.add_widget(make_paragraph("Aucun titre décerné pour cette soirée.",
                                            size=13.5, color=ui.THEME["muted"]))
            box.add_widget(empty)
        for badge in badges:
            card = Card(padding=[dp(14), dp(12)], spacing=dp(4))
            card.add_widget(eyebrow(str(badge.get("title", "Titre")).upper(),
                                    ui.THEME["accent"]))
            card.add_widget(make_label(badge.get("player_name", ""), 18, dp(28), bold=True,
                                       halign="left"))
            card.add_widget(make_paragraph(badge.get("detail", ""), size=14))
            description = badge.get("description", "")
            if description:
                card.add_widget(make_paragraph(description, size=12,
                                               color=ui.THEME["muted"]))
            box.add_widget(card)

        root.add_widget(scroll)
        root.add_widget(make_button("Partager le bilan", self.share, ui.THEME["accent"],
                                    dp(48), 15))
        root.add_widget(soft_button("Retour à l'historique" if back == "history"
                                    else "Retour à l'accueil",
                                    self.go_back, "neutral", dp(44), 14))
        self.add_widget(root)
        if announce:
            try:
                self.manager.narrator.soiree_summary(name, rows, badges)
            except Exception as exc:
                print("Annonce du bilan impossible:", exc)

    def share(self):
        data = getattr(self.manager, "soiree_summary", None) or {}
        text = soiree_badges.share_text(data.get("name") or "Soirée",
                                        data.get("rows") or [], data.get("badges") or [])
        result = platform_tools.share_text("Bilan de la soirée", text)
        if result == "clipboard":
            self.manager.alert("Bilan copié dans le presse-papiers.")
        elif result == "none":
            self.manager.alert("Partage indisponible sur cet appareil.")

    def go_back(self):
        data = getattr(self.manager, "soiree_summary", None) or {}
        dest = data.get("back") or "home"
        self.manager.current = dest if dest in ("home", "history") else "home"

    def go_home(self):
        self.go_back()


PROGRESS_MODES = [("points", "Points cumulés"), ("rate", "Taux de victoire")]


def progression_bounds(values, fixed_max=None):
    """Bornes de l'axe vertical d'une courbe de progression."""
    if fixed_max is not None:
        return 0.0, float(fixed_max)
    values = [float(value) for value in (values or [])]
    if not values:
        return 0.0, 1.0
    low = min(0.0, min(values))
    high = max(0.0, max(values))
    if high - low < 1e-9:
        high = low + 1.0
    return low, high


def short_chart_date(value):
    """Date courte jj/mm pour l'axe des parties."""
    try:
        return datetime.fromisoformat(str(value)).strftime("%d/%m")
    except Exception:
        return str(value or "")[:5]


def short_history_date(value):
    """Date courte jj/mm/aa pour l'historique d'un joueur."""
    try:
        return datetime.fromisoformat(str(value)).strftime("%d/%m/%y")
    except Exception:
        return str(value or "")[:8]


class ProgressChart(Widget):
    """Courbe simple dessinée sur un canvas Kivy : points reliés par une ligne."""

    def __init__(self, values=None, fixed_max=None, color=None, **kwargs):
        super().__init__(**kwargs)
        self.values = [float(value) for value in (values or [])]
        self.fixed_max = fixed_max
        self.color = tuple(color) if color is not None else ui.THEME["accent"]
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *_):
        self.canvas.clear()
        width, height = self.size
        if width <= 0 or height <= 0:
            return
        low, high = progression_bounds(self.values, self.fixed_max)
        pad = dp(6)
        span = max(dp(1), width - 2 * pad)
        grid_color = ui.THEME["border"]

        def y_of(value):
            ratio = (value - low) / (high - low) if high > low else 0.5
            return max(0.0, min(1.0, ratio)) * height

        def x_of(index, count):
            if count <= 1:
                return pad + span / 2.0
            return pad + span * index / float(count - 1)

        with self.canvas:
            Color(*grid_color)
            for fraction in (0.0, 0.5, 1.0):
                y = 0.0 if fraction == 0.0 else (height if fraction == 1.0 else height * 0.5)
                Line(points=[pad, y, width - pad, y], width=dp(0.8))
            if low < 0.0 < high:
                Color(*ui.THEME["muted"])
                Line(points=[pad, y_of(0.0), width - pad, y_of(0.0)], width=dp(0.8))
            if not self.values:
                return
            count = len(self.values)
            points = []
            for index, value in enumerate(self.values):
                points.extend([x_of(index, count), y_of(value)])
            Color(*self.color)
            if count > 1:
                Line(points=points, width=dp(2.2), joint="round")
            radius = dp(3.0) if count <= 30 else dp(1.8)
            if count <= 60:
                for index, value in enumerate(self.values):
                    x = x_of(index, count)
                    y = y_of(value)
                    Ellipse(pos=(x - radius, y - radius), size=(2 * radius, 2 * radius))


class ProgressionCard(Card):
    """Carte « Progression » : points cumulés ou taux de victoire dans le temps."""

    def __init__(self, series, mode="points", on_mode=None, note="", rate_note="", **kwargs):
        kwargs.setdefault("padding", [dp(12), dp(10)])
        kwargs.setdefault("spacing", dp(6))
        super().__init__(**kwargs)
        self.series = list(series or [])
        self.mode = mode if mode in ("points", "rate") else "points"
        self.on_mode = on_mode
        self.note = note
        self.rate_note = rate_note or note
        self.add_widget(eyebrow("Progression"))
        toggles = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
        self.buttons = {}
        for key, label in PROGRESS_MODES:
            button = soft_button(label, lambda k=key: self.set_mode(k), "neutral", dp(34), 12.5)
            toggles.add_widget(button)
            self.buttons[key] = button
        self.add_widget(toggles)
        self.body = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.body.bind(minimum_height=self.body.setter("height"))
        self.add_widget(self.body)
        self._sync_buttons()
        self._render()

    def set_mode(self, mode):
        if mode not in self.buttons or mode == self.mode:
            return
        self.mode = mode
        self._sync_buttons()
        self._render()
        if self.on_mode:
            self.on_mode(mode)

    def _sync_buttons(self):
        active = (ui.THEME["accent_soft"], ui.THEME["accent"])
        idle = (ui.THEME["soft"], ui.THEME["text"])
        for key, button in self.buttons.items():
            fill, ink = active if key == self.mode else idle
            button.set_fill(fill, ink)

    def _render(self):
        self.body.clear_widgets()
        muted = ui.THEME["muted"]
        series = self.series
        if not series:
            self.body.add_widget(make_paragraph("Aucune partie enregistrée pour le moment.",
                                                size=13, color=muted))
            return
        if self.mode == "rate" and len(series) < profiles.MIN_RELIABLE_GAMES:
            self.body.add_widget(make_paragraph(
                "Le taux de victoire s'affiche à partir de 3 parties.", size=13, color=muted))
            return
        if self.mode == "points":
            values = [float(row.get("total") or 0) for row in series]
            fixed_max = None
        else:
            values = [float(row.get("win_rate") or 0) for row in series]
            fixed_max = 100.0
        low, high = progression_bounds(values, fixed_max)

        def axis_text(value):
            if self.mode == "rate":
                return f"{round(value)} %"
            return str(int(round(value)))

        grid = BoxLayout(size_hint_y=None, height=dp(132), spacing=dp(4))
        scale = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(38))
        scale.add_widget(make_label(axis_text(high), 9.5, dp(14), color=muted, halign="right"))
        scale.add_widget(Widget())
        scale.add_widget(make_label(axis_text((low + high) / 2.0), 9.5, dp(14),
                                    color=muted, halign="right"))
        scale.add_widget(Widget())
        scale.add_widget(make_label(axis_text(low), 9.5, dp(14), color=muted, halign="right"))
        grid.add_widget(scale)
        grid.add_widget(ProgressChart(values, fixed_max=fixed_max, size_hint_x=1, size_hint_y=1))
        self.body.add_widget(grid)

        dates = BoxLayout(size_hint_y=None, height=dp(14), spacing=dp(4))
        dates.add_widget(Widget(size_hint_x=None, width=dp(38)))
        date_row = BoxLayout(spacing=dp(4))
        date_row.add_widget(make_label(short_chart_date(series[0].get("date")), 9.5, dp(14),
                                       color=muted, halign="left"))
        date_row.add_widget(make_label(short_chart_date(series[-1].get("date")), 9.5, dp(14),
                                       color=muted, halign="right"))
        dates.add_widget(date_row)
        self.body.add_widget(dates)

        last = series[-1]
        games = len(series)
        count_text = f"{games} partie{'s' if games > 1 else ''}"
        if self.mode == "points":
            summary = f"Total : {points_amount_text(last.get('total') or 0)} sur {count_text}."
        else:
            rate = profiles.rate_label(last.get("rate_wins"), last.get("rate_games"))
            summary = f"Taux de victoire : {rate} sur {count_text}."
        self.body.add_widget(make_paragraph(summary, size=12.5, bold=True))
        active_note = self.note if self.mode == "points" else self.rate_note
        if active_note:
            self.body.add_widget(make_paragraph(active_note, size=11.5, color=muted))


STATS_PERIODS = [(None, "Tout l'historique"), (7, "7 derniers jours"),
                 (30, "30 derniers jours")]


class StatsScreen(BaseScreen):
    title = "Statistiques"

    def choose_group(self):
        profiles.configure()
        groups = profiles.groups()
        dialog = ui.Dialog("Filtrer par groupe", size_hint=(0.92, None),
                           height=min(dp(480), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        current = getattr(self, "group_filter", None)

        def pick(gid):
            self.group_filter = gid
            dialog.dismiss()
            self.on_pre_enter()

        choices = [(None, "Tous les joueurs")] + [(group["id"], group["name"])
                                                    for group in groups]
        for gid, label in choices:
            button = ChoiceButton(label, accent=ui.THEME["accent"], height=dp(46))
            button.set_selected((gid or None) == (current or None))
            button.bind(on_release=lambda *_, value=gid: pick(value))
            box.add_widget(button)
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def choose_period(self):
        dialog = ui.Dialog("Filtrer par période", size_hint=(0.92, None),
                           height=min(dp(340), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1
        current = getattr(self, "period_filter", None)

        def pick(days):
            self.period_filter = days
            dialog.dismiss()
            self.on_pre_enter()

        for days, label in STATS_PERIODS:
            button = ChoiceButton(label, accent=ui.THEME["accent"], height=dp(46))
            button.set_selected((days or None) == (current or None))
            button.bind(on_release=lambda *_, value=days: pick(value))
            box.add_widget(button)
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    @staticmethod
    def _cell(text, width=None, halign="left", size=13.5, bold=False, color=None, shorten=False):
        label = Label(text=str(text), bold=bold, halign=halign, valign="middle",
                      font_size=sp(size), color=color if color is not None else ui.THEME["text"],
                      shorten=shorten, max_lines=1 if shorten else 0)
        if width is not None:
            label.size_hint_x = None
            label.width = width

        def sync(widget, *_):
            widget.text_size = (max(dp(1), widget.width - dp(4)), widget.height)

        label.bind(width=sync, height=sync)
        return label

    @staticmethod
    def _row(cells, height=dp(34)):
        row = BoxLayout(size_hint_y=None, height=height, spacing=dp(4))
        for cell in cells:
            row.add_widget(cell)
        return row

    def on_pre_enter(self, *_):
        profiles.configure()
        self.clear_widgets()
        root = self.make_root(subtitle="Classement, camps et rôles", back="home")
        scroll, box = ui.make_scroll(spacing=dp(12))
        groups = profiles.groups()
        group_id = getattr(self, "group_filter", None)
        if group_id and not any(group["id"] == group_id for group in groups):
            group_id = None
            self.group_filter = None
        group_label = next((group["name"] for group in groups if group["id"] == group_id),
                           "Tous les joueurs")
        period_days = getattr(self, "period_filter", None)
        if period_days not in (7, 30):
            period_days = None
            self.period_filter = None
        since = profiles.period_since(period_days)
        period_label = next((label for days, label in STATS_PERIODS if days == period_days),
                            "Tout l'historique")
        box.add_widget(soft_button(f"Groupe : {group_label}", self.choose_group,
                                   "accent", dp(42), 14))
        box.add_widget(soft_button(f"Période : {period_label}", self.choose_period,
                                   "accent", dp(42), 14))
        breakdown = profiles.statistics_by_camp_and_role(group_id, since)

        box.add_widget(make_label("Classement des joueurs", 17, dp(26), bold=True, halign="left"))
        rows = profiles.group_leaderboard(group_id, since) if group_id else profiles.global_leaderboard(since)
        table = Card(padding=[dp(12), dp(10)], spacing=dp(2))
        if not rows:
            table.add_widget(make_label("Aucune partie enregistrée pour le moment.", 14, dp(44),
                                        color=ui.THEME["muted"]))
        else:
            muted = ui.THEME["muted"]
            table.add_widget(self._row([
                self._cell("#", dp(20), "center", 10, True, muted),
                self._cell("Joueur / rôle préféré", None, "left", 10, True, muted),
                self._cell("Parties", dp(38), "right", 10, True, muted),
                self._cell("Points", dp(36), "right", 10, True, muted),
                self._cell("V/D", dp(40), "center", 10, True, muted),
                self._cell("Réussite", dp(46), "right", 10, True, muted),
            ], height=dp(24)))
            table.add_widget(ui.Divider())

            def player_cell(row, accent, bold):
                cell = BoxLayout(orientation="vertical", spacing=0)
                try:
                    fav = profiles.favorite_role(row.get("id"), group_id, since)
                except Exception:
                    fav = ""
                name_label = Label(text=row["name"], bold=bold, halign="left", valign="middle",
                                   font_size=sp(13), color=accent, shorten=True, max_lines=1,
                                   size_hint_y=None, height=dp(21))
                role_label = Label(text=("Rôle préféré : " + fav) if fav else "Rôle préféré : —",
                                   halign="left", valign="middle", font_size=sp(10.5),
                                   color=muted, shorten=True, max_lines=1,
                                   size_hint_y=None, height=dp(16))
                for label in (name_label, role_label):
                    label.bind(width=lambda w, v: setattr(
                        w, "text_size", (max(dp(1), v - dp(4)), w.height)))
                cell.add_widget(name_label)
                cell.add_widget(role_label)
                return cell

            for index, row in enumerate(rows, 1):
                games = int(row.get("games") or 0)
                wins = int(row.get("wins") or 0)
                points = int(row.get("points") or 0)
                rate = profiles.rate_label(wins, games)
                accent = ui.THEME["accent"] if index <= 3 else ui.THEME["text"]
                table.add_widget(self._row([
                    self._cell(str(index), dp(20), "center", 13, index <= 3, accent),
                    player_cell(row, accent, index <= 3),
                    self._cell(str(games), dp(38), "right", 13, False, muted),
                    self._cell(str(points), dp(36), "right", 13.5, True),
                    self._cell(f"{wins}/{games - wins}", dp(40), "center", 12, False, muted),
                    self._cell(rate, dp(46), "right", 12.5, False, muted),
                ], height=dp(42)))
                if index < len(rows):
                    table.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
        box.add_widget(table)
        box.add_widget(make_paragraph(
            "Réussite : victoires divisées par les parties jouées. « — » : moins de 3 parties ; "
            "le pourcentage est trop incertain.", size=12, color=ui.THEME["muted"]))

        records = profiles.stats_records(group_id, since)
        box.add_widget(make_label("Records", 17, dp(26), bold=True, halign="left"))
        record_muted = ui.THEME["muted"]
        if records.get("games", 0) <= 0:
            records_card = Card(padding=[dp(12), dp(10)])
            records_card.add_widget(make_paragraph(
                "Aucune partie enregistrée pour ce filtre.", size=13.5,
                color=record_muted))
            box.add_widget(records_card)
        else:
            records_grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
            records_grid.bind(minimum_height=records_grid.setter("height"))

            def record_tile(title, value, detail):
                card = Card(padding=[dp(10), dp(8)], spacing=dp(0),
                            fill=ui.THEME["surface_alt"], radius=dp(14))
                for text, size, height, bold, color in (
                        (title, 11, dp(16), False, record_muted),
                        (value, 15, dp(24), True, ui.THEME["text"]),
                        (detail, 11, dp(18), False, record_muted)):
                    label = Label(text=str(text), bold=bold, halign="left", valign="middle",
                                  font_size=sp(size), color=color, shorten=True, max_lines=1,
                                  size_hint_y=None, height=height)
                    label.bind(width=lambda w, v: setattr(
                        w, "text_size", (max(dp(1), v - dp(4)), w.height)))
                    card.add_widget(label)
                return card

            best_score = records.get("best_score")
            records_grid.add_widget(record_tile(
                "Meilleur score",
                best_score["player"] if best_score else "—",
                f"{points_amount_text(best_score['points'])} · "
                f"{best_score.get('role') or 'Inconnu'}" if best_score else "Aucune partie."))
            streak = records.get("longest_streak")
            records_grid.add_widget(record_tile(
                "Plus longue série",
                streak["player"] if streak else "—",
                f"{streak['streak']} victoire{'s' if streak['streak'] > 1 else ''} de suite"
                if streak else "Aucune victoire."))
            total = records.get("best_total")
            records_grid.add_widget(record_tile(
                "Meilleur total", total["player"] if total else "—",
                f"{points_amount_text(total['points'])} au total"
                if total else "Aucune partie."))
            most_wins = records.get("most_wins")
            records_grid.add_widget(record_tile(
                "Plus de victoires", most_wins["player"] if most_wins else "—",
                f"{most_wins['wins']} V en {most_wins['games']} parties"
                if most_wins else "Aucune partie."))
            most_games = records.get("most_games")
            records_grid.add_widget(record_tile(
                "Plus de parties", most_games["player"] if most_games else "—",
                f"{most_games['games']} parties" if most_games else "Aucune partie."))
            best_rate = records.get("best_rate")
            records_grid.add_widget(record_tile(
                "Meilleur taux", best_rate["player"] if best_rate else "—",
                f"{profiles.rate_label(best_rate['wins'], best_rate['games'])} en "
                f"{best_rate['games']} parties" if best_rate
                else "Aucun joueur n'a 3 parties."))
            best_role = records.get("best_role")
            records_grid.add_widget(record_tile(
                "Rôle le plus gagnant", best_role["role"] if best_role else "—",
                f"{best_role['wins']} V en {best_role['games']} parties"
                if best_role else "Aucune victoire."))
            best_camp = records.get("best_camp")
            records_grid.add_widget(record_tile(
                "Camp le plus gagnant",
                camp_label(best_camp["label"]) if best_camp else "—",
                f"{profiles.rate_label(best_camp['wins'], best_camp['games'])} en "
                f"{best_camp['games']} parties" if best_camp
                else "Moins de 3 parties par camp."))
            box.add_widget(records_grid)
            box.add_widget(make_paragraph(
                "Meilleur score : meilleure partie d'un joueur. Série : victoires consécutives "
                "d'un joueur. Taux et camp : au moins 3 parties. Le total et les victoires "
                "additionnent les parties du filtre. « — » : aucune partie pour ce record.",
                size=12, color=record_muted))

        muted = ui.THEME["muted"]
        group_mode = getattr(self, "group_progress_mode", "points")
        if group_mode not in ("points", "rate"):
            group_mode = "points"
            self.group_progress_mode = "points"
        progress_series = profiles.group_progress(group_id, since)
        if group_id:
            points_note = ("Chaque point est une partie, dans l'ordre des dates. Le total "
                           "additionne les points des joueurs du groupe.")
            rate_note = ("Chaque point est une partie, dans l'ordre des dates. Le taux est la "
                         "part des joueurs du groupe qui gagnent.")
        else:
            points_note = ("Chaque point est une partie, dans l'ordre des dates. Le total "
                           "additionne les points de tous les joueurs.")
            rate_note = ("Chaque point est une partie, dans l'ordre des dates. Le taux est la "
                         "part des joueurs qui gagnent.")
        box.add_widget(ProgressionCard(
            progress_series, mode=group_mode,
            on_mode=lambda mode: setattr(self, "group_progress_mode", mode),
            note=points_note, rate_note=rate_note))

        def breakdown_table(title, entries, width_games, width_wins, width_rate, note):
            box.add_widget(make_label(title, 17, dp(26), bold=True, halign="left"))
            card = Card(padding=[dp(12), dp(10)], spacing=dp(2))
            if not entries:
                card.add_widget(make_label("Aucune partie enregistrée pour ce filtre.", 13.5,
                                           dp(40), color=muted))
            else:
                card.add_widget(self._row([
                    self._cell("Nom", None, "left", 10.5, True, muted),
                    self._cell("Parties", width_games, "right", 10.5, True, muted),
                    self._cell("Victoires", width_wins, "right", 10.5, True, muted),
                    self._cell("Réussite", width_rate, "right", 10.5, True, muted),
                ], height=dp(24)))
                card.add_widget(ui.Divider())
                for index, entry in enumerate(entries):
                    games = int(entry.get("games") or 0)
                    wins = int(entry.get("wins") or 0)
                    rate = profiles.rate_label(wins, games)
                    display_label = (camp_label(entry["label"])
                                     if entry["label"] in CAMP_SYMBOLS else entry["label"])
                    card.add_widget(self._row([
                        self._cell(display_label, None, "left", 13, True, shorten=True),
                        self._cell(str(games), width_games, "right", 13, False, muted),
                        self._cell(str(wins), width_wins, "right", 13, False, muted),
                        self._cell(rate, width_rate, "right", 13, True),
                    ]))
                    if index < len(entries) - 1:
                        card.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
            box.add_widget(card)
            box.add_widget(make_paragraph(note, size=12, color=muted))

        breakdown_table("Victoires par camp", breakdown["camps"], dp(42), dp(46), dp(50),
                        "Parties : parties où le camp était présent. Victoires : parties gagnées "
                        "par ce camp. « — » : moins de 3 parties ; le pourcentage est trop incertain.")
        breakdown_table("Victoires par rôle", breakdown["roles"], dp(42), dp(46), dp(50),
                        "Parties : parties où le rôle était présent. Victoires : parties gagnées "
                        "par un joueur de ce rôle. « — » : moins de 3 parties ; le pourcentage est "
                        "trop incertain.")

        box.add_widget(make_label("Cartes Événement", 17, dp(26), bold=True, halign="left"))
        event_stats = profiles.statistics_by_events(group_id, since)
        events_card = Card(padding=[dp(12), dp(10)], spacing=dp(4))
        if not event_stats:
            events_card.add_widget(make_label(
                "Aucune carte Événement enregistrée pour ce filtre.", 13.5, dp(40), color=muted))
        else:
            for index, entry in enumerate(event_stats):
                draws = int(entry.get("draws") or 0)
                row = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(0))
                row.bind(minimum_height=row.setter("height"))
                head = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
                head.add_widget(self._cell(entry.get("name") or entry.get("id") or "Carte inconnue",
                                           None, "left", 13, True, shorten=True))
                head.add_widget(self._cell(f"{draws} tirage{'s' if draws > 1 else ''}",
                                           dp(64), "right", 11.5, False, muted))
                row.add_widget(head)
                camp_text = " · ".join(
                    f"{camp['label']} {profiles.rate_label(camp.get('wins'), camp.get('games'))}"
                    for camp in (entry.get("camps") or []))
                row.add_widget(make_paragraph(camp_text or "Aucun camp enregistré",
                                              size=10.5, color=muted))
                events_card.add_widget(row)
                if index < len(event_stats) - 1:
                    events_card.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
        box.add_widget(events_card)
        box.add_widget(make_paragraph(
            "Tirages : nombre de fois où la carte est sortie. Le taux donne la victoire de chaque "
            "camp dans les parties où la carte est sortie. « — » : moins de 3 parties ; le "
            "pourcentage est trop incertain. Les parties anciennes sans carte enregistrée ne "
            "comptent pas.", size=12, color=muted))

        box.add_widget(make_label("Barème des points", 17, dp(26), bold=True, halign="left"))
        box.add_widget(make_paragraph("Points gagnés en cas de victoire, perdus en cas de défaite.",
                                       size=12.5, color=ui.THEME["muted"]))
        scale = Card(padding=[dp(12), dp(10)], spacing=dp(2))
        scale.add_widget(self._row([
            self._cell("Rôle", None, "left", 10.5, True, ui.THEME["muted"]),
            self._cell("Victoire", dp(64), "right", 10.5, True, ui.THEME["muted"]),
            self._cell("Défaite", dp(64), "right", 10.5, True, ui.THEME["muted"]),
        ], height=dp(24)))
        scale.add_widget(ui.Divider())
        lines = list(ROLE_POINTS.items()) + [(TRANSFORMED_WOLF_LABEL, TRANSFORMED_WOLF_POINTS),
                                             (None, COUPLE_POINTS)]
        for index, (role, values) in enumerate(lines):
            win, loss = values
            name = role if role is not None else "Amoureux (couple)"
            scale.add_widget(self._row([
                self._cell(name, None, "left", 13.5),
                self._cell(f"+{win}", dp(64), "right", 13.5, True, ui.THEME["green"]),
                self._cell(str(loss), dp(64), "right", 13.5, True, ui.THEME["red"]),
            ]))
            if index < len(lines) - 1:
                scale.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
        box.add_widget(scale)
        box.add_widget(make_paragraph(
            "Un joueur amoureux suit le barème du couple. Un joueur devenu Loup-Garou en cours de "
            "partie (Chien-Loup, Enfant Sauvage, Voleur, infecté) suit le barème Loup-Garou "
            "(transformé). Le Chien-Loup resté villageois suit sa ligne. L'Ange gagne "
            f"+{ROLE_POINTS['Ange'][0]} s'il réussit son objectif ; s'il devient Villageois : "
            f"+{ANGE_CONVERTED_WIN_POINTS} en cas de victoire, {ROLE_POINTS['Ange'][1]} en cas "
            "de défaite. Tous les points archivés sont recalculés avec ce barème. Un rôle final "
            "inconnu utilise +5 / -3.",
            size=12.5, color=ui.THEME["muted"]))
        root.add_widget(scroll)
        self.add_widget(root)


PLAYER_COLORS = [("#355D82", "Bleu"), ("#A34343", "Rouge"), ("#39734D", "Vert"),
                 ("#875A9C", "Violet"), ("#C18B35", "Ocre"), ("#398D91", "Sarcelle")]


class PlayersScreen(BaseScreen):
    title = "Joueurs"

    def on_pre_enter(self, *_):
        profiles.configure()
        self.clear_widgets()
        root = self.make_root(subtitle="Fiches et statistiques individuelles", back="home")
        scroll, box = ui.make_scroll(spacing=dp(10))
        people = profiles.players()
        if not people:
            empty = Card(padding=dp(18), spacing=dp(6))
            empty.add_widget(make_label("Aucun joueur enregistré", 16, dp(28), bold=True, halign="left"))
            empty.add_widget(make_paragraph("Crée un joueur ou lance une partie : les joueurs sont ajoutés automatiquement.",
                                            size=13.5, color=ui.THEME["muted"]))
            box.add_widget(empty)
        for person in people:
            card = Card(padding=dp(12), spacing=dp(10))
            head = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
            head.add_widget(Avatar(person["name"], person["color"], size_dp=42))
            head.add_widget(make_label(person["name"], 16.5, dp(44), bold=True, halign="left"))
            ident = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(66), spacing=dp(2))
            ident.add_widget(head)
            ident.add_widget(make_label(self._summary_text(person), 12.5, dp(20),
                                        color=ui.THEME["muted"], halign="left"))
            card.add_widget(ident)
            actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            actions.add_widget(soft_button("Stats", lambda x=person: self.details(x), "accent", dp(40), 13.5))
            actions.add_widget(soft_button("Modifier", lambda x=person: self.edit(x), "neutral", dp(40), 13.5))
            actions.add_widget(soft_button("Supprimer", lambda x=person: self.delete_player(x), "red", dp(40), 13.5))
            card.add_widget(actions)
            box.add_widget(card)
        root.add_widget(scroll)
        root.add_widget(make_button("+ Créer un joueur", self.create, ui.THEME["green"], dp(52)))
        self.add_widget(root)

    @staticmethod
    def _info_row(title, value):
        row = BoxLayout(size_hint_y=None, spacing=dp(8))
        row.bind(minimum_height=row.setter("height"))
        row.add_widget(make_label(title, 13.5, dp(26), color=ui.THEME["muted"],
                                  halign="left", width=dp(124)))
        row.add_widget(make_paragraph(value, size=13.5, bold=True, halign="right"))
        return row

    def delete_player(self, person):
        def confirm():
            try:
                profiles.delete_player(person["id"])
                self.on_pre_enter()
            except Exception as e:
                self.manager.alert("Suppression impossible : " + str(e))

        ui.show_confirm("Supprimer ce joueur ?",
                        f"Supprimer définitivement {person['name']} ? Sa fiche, ses statistiques personnelles et son association aux groupes seront supprimées. Les parties archivées restent dans l'historique, sans ses lignes de statistiques.",
                        confirm, confirm_text="Supprimer définitivement", danger=True)

    @staticmethod
    def _short_number(value):
        value = float(value)
        return str(int(value)) if value.is_integer() else f"{value:.1f}"

    @classmethod
    def _summary_text(cls, person):
        try:
            st = profiles.player_stats(person["id"])
        except Exception:
            return "Statistiques indisponibles"
        games = int(st.get("games") or 0)
        if games <= 0:
            return "Aucune partie jouée"
        points = points_amount_text(st.get("points") or 0)
        if games < profiles.MIN_RELIABLE_GAMES:
            return f"{games} partie{'s' if games > 1 else ''} · moins de 3 parties · {points}"
        rate = cls._short_number(st.get("win_rate") or 0)
        return (f"{games} partie{'s' if games > 1 else ''} · {rate} % de victoires · "
                f"{points}")

    def details(self, person):
        st = profiles.player_stats(person["id"])
        couple = profiles.couple_stats(person["id"])
        dialog = ui.Dialog(person["name"], size_hint=(0.92, None),
                           height=min(dp(600), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(10))
        scroll.size_hint_y = 1
        grid = GridLayout(cols=2, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))

        def tile(title, value, color=None):
            card = Card(padding=[dp(12), dp(10)], spacing=dp(0),
                        fill=ui.THEME["surface_alt"], radius=dp(14))
            card.add_widget(make_label(str(value), 22, dp(30), bold=True, halign="left",
                                       color=color or ui.THEME["text"]))
            card.add_widget(make_label(title, 11.5, dp(18), color=ui.THEME["muted"], halign="left"))
            return card

        has_games = int(st.get("games") or 0) > 0
        try:
            role_averages = profiles.role_averages()
        except Exception:
            role_averages = {}
        grid.add_widget(tile("Parties jouées", st["games"]))
        grid.add_widget(tile("Victoires", st["wins"], ui.THEME["green"]))
        grid.add_widget(tile("Taux de victoire",
                             profiles.rate_label(st["wins"], st["games"]),
                             ui.THEME["accent"]))
        grid.add_widget(tile("Points", st["points"], ui.THEME["accent"]))
        grid.add_widget(tile("Points moyens",
                             self._short_number(st.get("points_avg") or 0) if has_games else "—"))
        grid.add_widget(tile("Meilleure série", st["best_streak"]))
        box.add_widget(grid)

        info = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        current = int(st.get("current_streak") or 0)
        if current > 0:
            streak_text = f"{current} victoire{'s' if current > 1 else ''} de suite"
        elif current < 0:
            count = -current
            streak_text = f"{count} défaite{'s' if count > 1 else ''} de suite"
        else:
            streak_text = "—"
        best_score = st.get("best_score")
        best_loss = int(st.get("best_loss_streak") or 0)
        couple_games = int(couple.get("games") or 0)
        couple_wins = int(couple.get("wins") or 0)

        def add_info(title, value):
            info.add_widget(self._info_row(title, value))
            info.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))

        add_info("Série en cours", streak_text)
        add_info("Série de défaites", f"max {best_loss}" if best_loss > 0 else "—")
        add_info("Meilleur score", points_amount_text(best_score) if best_score is not None else "—")
        add_info("Défaites", str(st["losses"]))
        add_info("Rôle préféré", st.get("favorite_role") or "—")
        info.add_widget(self._info_row(
            "Couple", f"{couple_games} partie{'s' if couple_games > 1 else ''}, "
                      f"{couple_wins} victoire{'s' if couple_wins > 1 else ''}"))
        box.add_widget(info)

        role_card = Card(padding=[dp(14), dp(12)], spacing=dp(2))
        role_card.add_widget(eyebrow("Victoires par rôle"))
        role_rows = st.get("role_stats") or []
        muted = ui.THEME["muted"]
        if not role_rows:
            role_card.add_widget(make_paragraph("Aucune partie jouée pour le moment.",
                                                size=13.5, color=muted))
        else:
            role_card.add_widget(StatsScreen._row([
                StatsScreen._cell("Rôle", None, "left", 10.5, True, muted),
                StatsScreen._cell("Parties", dp(38), "right", 10.5, True, muted),
                StatsScreen._cell("Victoires", dp(42), "right", 10.5, True, muted),
                StatsScreen._cell("Taux", dp(42), "right", 10.5, True, muted),
                StatsScreen._cell("Moyenne", dp(50), "right", 10.5, True, muted),
            ], height=dp(24)))
            role_card.add_widget(ui.Divider())
            for index, entry in enumerate(role_rows):
                role_name = entry.get("role") or "Inconnu"
                average = role_averages.get(role_name) or {}
                role_card.add_widget(StatsScreen._row([
                    StatsScreen._cell(role_name, None, "left", 12.5,
                                      True, shorten=True),
                    StatsScreen._cell(str(int(entry.get("games") or 0)), dp(38), "right",
                                      12.5, False, muted),
                    StatsScreen._cell(str(int(entry.get("wins") or 0)), dp(42), "right",
                                      12.5, False, muted),
                    StatsScreen._cell(profiles.rate_label(entry.get("wins"), entry.get("games")),
                                      dp(42), "right", 12.5, True),
                    StatsScreen._cell(profiles.rate_label(average.get("wins"), average.get("games")),
                                      dp(50), "right", 12.5, False, muted),
                ], height=dp(32)))
                if index < len(role_rows) - 1:
                    role_card.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
            role_card.add_widget(make_paragraph(
                "Taux : victoires du joueur avec ce rôle. Moyenne : taux de victoire de ce rôle "
                "sur toutes les parties. « — » : moins de 3 parties ; le pourcentage est trop "
                "incertain.", size=12, color=muted))
        box.add_widget(role_card)

        player_mode = getattr(self, "player_progress_mode", "points")
        if player_mode not in ("points", "rate"):
            player_mode = "points"
            self.player_progress_mode = "points"
        box.add_widget(ProgressionCard(
            profiles.player_progress(person["id"]), mode=player_mode,
            on_mode=lambda mode: setattr(self, "player_progress_mode", mode),
            note="Chaque point est une partie, dans l'ordre des dates. Le total additionne "
                 "les points du joueur.",
            rate_note="Chaque point est une partie, dans l'ordre des dates. Le taux est la "
                      "part des parties gagnées par le joueur."))

        partners = profiles.player_partners(person["id"])
        partners_card = Card(padding=[dp(12), dp(10)], spacing=dp(2))
        partners_card.add_widget(eyebrow("Avec les autres joueurs"))
        if not partners:
            partners_card.add_widget(make_paragraph("Aucune partie jouée avec un autre joueur.",
                                                    size=13.5, color=muted))
        else:
            for index, entry in enumerate(partners):
                games = int(entry.get("games") or 0)
                name = entry.get("partner_name") or "Joueur"
                me_wins = int(entry.get("wins_me") or 0)
                partner_wins = int(entry.get("wins_partner") or 0)
                points = int(entry.get("points_total") or 0)
                block = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(0))
                block.bind(minimum_height=block.setter("height"))
                top = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
                top.add_widget(StatsScreen._cell(name, None, "left", 12.5, True, shorten=True))
                top.add_widget(StatsScreen._cell(
                    f"{games} partie{'s' if games > 1 else ''}", dp(84), "right", 11, False,
                    muted))
                block.add_widget(top)
                block.add_widget(StatsScreen._row([StatsScreen._cell(
                    f"Toi : {me_wins} V ({profiles.rate_label(me_wins, games)}) · "
                    f"{name} : {partner_wins} V ({profiles.rate_label(partner_wins, games)})",
                    None, "left", 11, False, muted, shorten=True)], height=dp(18)))
                block.add_widget(StatsScreen._row([StatsScreen._cell(
                    f"Ensemble : {points_amount_text(points)}", None, "left", 11.5, True,
                    ui.THEME["green"] if points >= 0 else ui.THEME["red"])], height=dp(18)))
                partners_card.add_widget(block)
                if index < len(partners) - 1:
                    partners_card.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
            partners_card.add_widget(make_paragraph(
                "V : victoires dans les parties jouées avec ce joueur. Ensemble : points "
                "des deux joueurs dans ces parties. « — » : moins de 3 parties.",
                size=11.5, color=muted))
        box.add_widget(partners_card)

        history = profiles.player_history(person["id"], limit=30)
        total_games = int(st.get("games") or 0)
        hist_card = Card(padding=[dp(12), dp(10)], spacing=dp(2))
        hist_card.add_widget(eyebrow("Historique des parties"))
        if not history:
            hist_card.add_widget(make_paragraph("Aucune partie jouée pour le moment.",
                                                size=13.5, color=muted))
        else:
            for index, entry in enumerate(history):
                won = bool(entry.get("won"))
                points = int(entry.get("points") or 0)
                row = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(0))
                row.bind(minimum_height=row.setter("height"))
                top = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
                top.add_widget(StatsScreen._cell(short_history_date(entry.get("date")), dp(52),
                                                 "left", 11, False, muted))
                top.add_widget(StatsScreen._cell(entry.get("role") or "Inconnu", None, "left",
                                                 12.5, True, shorten=True))
                top.add_widget(StatsScreen._cell(points_detail.signed(points), dp(36), "right",
                                                 12.5, True, ui.THEME["green"] if points >= 0
                                                 else ui.THEME["red"]))
                row.add_widget(top)
                bottom = BoxLayout(size_hint_y=None, height=dp(18), spacing=dp(6))
                bottom.add_widget(Widget(size_hint_x=None, width=dp(52)))
                bottom.add_widget(StatsScreen._cell(
                    f"{entry.get('camp') or '—'} · {'Victoire' if won else 'Défaite'}",
                    None, "left", 10.5, False,
                    ui.THEME["green"] if won else ui.THEME["red"], shorten=True))
                row.add_widget(bottom)
                hist_card.add_widget(row)
                if index < len(history) - 1:
                    hist_card.add_widget(ui.Divider(color=ui.THEME["surface_alt"]))
            if total_games > len(history):
                hist_card.add_widget(make_paragraph(
                    f"Les {len(history)} dernières parties sur {total_games}.", size=11.5,
                    color=muted))
        box.add_widget(hist_card)
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def create(self):
        self.edit(None)

    def edit(self, person):
        palette = list(PLAYER_COLORS)
        if person and person["color"] not in [value for value, _ in palette]:
            palette.append((person["color"], "Actuelle"))
        dialog = ui.Dialog("Modifier le joueur" if person else "Nouveau joueur",
                           size_hint=(0.92, None),
                           height=min(dp(470), Window.height - dp(30)))
        dialog.body.add_widget(make_label("Pseudo", 12.5, dp(20), color=ui.THEME["muted"], halign="left"))
        name_input = RoundedInput(text=person["name"] if person else "",
                                  hint_text="Prénom ou pseudo", height=dp(50))
        dialog.body.add_widget(name_input)
        selected = [person["color"] if person else palette[0][0]]

        preview_row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(12))
        preview = Avatar(person["name"] if person else "", selected[0], size_dp=52)
        preview_row.add_widget(preview)
        caption = make_label("", 14, dp(56), bold=True, halign="left")
        preview_row.add_widget(caption)
        dialog.body.add_widget(preview_row)

        swatch_grid = GridLayout(cols=6, spacing=dp(8), size_hint_y=None)
        swatch_grid.bind(minimum_height=swatch_grid.setter("height"))
        swatches = {}

        def update_caption():
            name = next((label for value, label in palette if value == selected[0]), "Personnalisée")
            caption.text = f"Couleur : {name}"

        def choose(value):
            selected[0] = value
            for swatch in swatches.values():
                swatch.set_selected(swatch.hex_color == value)
            preview.set(name_input.text, value)
            update_caption()

        for hex_value, _label in palette:
            swatch = ui.ColorSwatch(hex_value, callback=choose, size_dp=34)
            swatches[hex_value] = swatch
            swatch_grid.add_widget(swatch)
        dialog.body.add_widget(swatch_grid)
        for swatch in swatches.values():
            swatch.set_selected(swatch.hex_color == selected[0])
        name_input.bind(text=lambda _w, value: preview.set(value, selected[0]))
        preview.set(name_input.text, selected[0])
        update_caption()
        dialog.body.add_widget(Widget())

        def save(*_):
            try:
                if person:
                    profiles.update_player(person["id"], name_input.text, color=selected[0])
                else:
                    profiles.add_player(name_input.text, color=selected[0])
                dialog.dismiss()
                self.on_pre_enter()
            except Exception as e:
                self.manager.alert(str(e))

        dialog.body.add_widget(make_button("Enregistrer", save, ui.THEME["green"], dp(48), 16))
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.open()


MOIS_FR = ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout",
           "septembre", "octobre", "novembre", "decembre")


def normalize_search(text):
    """Texte sans accents ni majuscules, pour comparer une recherche."""
    text = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in text if not unicodedata.combining(ch)).casefold()


def match_search_blob(item, group_names=None):
    """Texte cherchable d'une partie : joueurs, rôles, vainqueur, date, groupe, soirée."""
    details = item.get("details") if isinstance(item.get("details"), dict) else {}
    parts = [str(item.get("winner") or ""), str(item.get("date") or "")]
    try:
        moment = datetime.fromisoformat(item.get("date") or "")
        parts.extend([moment.strftime("%d/%m/%Y"), moment.strftime("%d/%m/%Y %H:%M"),
                      moment.strftime("%H:%M"),
                      f"{moment.day} {MOIS_FR[moment.month - 1]} {moment.year}"])
    except Exception:
        pass
    group_id = item.get("group_id")
    if group_id in (group_names or {}):
        parts.append(str(group_names.get(group_id) or ""))
    soiree_meta = details.get("soiree") if isinstance(details.get("soiree"), dict) else {}
    if soiree_meta.get("name"):
        parts.append(str(soiree_meta["name"]))
    for player in item.get("players") or []:
        if isinstance(player, dict):
            parts.append(str(player.get("name") or ""))
            parts.append(str(player.get("role") or ""))
    return normalize_search(" ".join(parts))


def match_matches_query(item, group_names, query):
    """Vrai si chaque mot de la recherche se trouve dans la partie."""
    tokens = normalize_search(query).split()
    if not tokens:
        return True
    blob = match_search_blob(item, group_names)
    return all(token in blob for token in tokens)


class HistoryScreen(BaseScreen):
    title = "Historique"

    def on_pre_enter(self, *_):
        profiles.configure()
        self.clear_widgets()
        if getattr(self, "tab", None) not in ("matches", "soirees"):
            self.tab = "matches"
        self.search_text = ""
        root = self.make_root(subtitle="Parties terminées et bilans de soirée", back="home")
        tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        for key, label in (("matches", "Parties"), ("soirees", "Bilans de soirée")):
            button = ChoiceButton(label, accent=ui.THEME["accent"], height=dp(44))
            button.set_selected(self.tab == key)
            button.bind(on_release=lambda *_, k=key: self.switch_tab(k))
            tabs.add_widget(button)
        root.add_widget(tabs)
        scroll, box = ui.make_scroll(spacing=dp(8))
        if self.tab == "soirees":
            self._build_soirees(box)
        else:
            self._build_matches(box)
        root.add_widget(scroll)
        self.add_widget(root)

    def switch_tab(self, key):
        if key == getattr(self, "tab", "matches"):
            return
        self.tab = key
        self.on_pre_enter()

    def _build_matches(self, box):
        self._match_items = profiles.history()
        self._group_names = {g["id"]: g["name"] for g in profiles.groups()}
        self.search_text = ""
        search_row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        self.search_input = ui.RoundedInput(hint_text="Joueur, rôle ou date", height=dp(46))
        self.search_input.bind(text=self._on_search_text)
        search_row.add_widget(self.search_input)
        clear = soft_button("Effacer", self.clear_search, "neutral", dp(46), 12.5)
        clear.size_hint_x = None
        clear.width = dp(78)
        search_row.add_widget(clear)
        box.add_widget(search_row)
        self.matches_info = make_label("", 12, dp(20), color=ui.THEME["muted"], halign="left")
        box.add_widget(self.matches_info)
        self.matches_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
        self.matches_box.bind(minimum_height=self.matches_box.setter("height"))
        box.add_widget(self.matches_box)
        self._fill_matches()

    def _on_search_text(self, _widget, value):
        self.search_text = value or ""
        if hasattr(self, "matches_box"):
            self._fill_matches()

    def clear_search(self):
        input_widget = getattr(self, "search_input", None)
        if input_widget is not None and input_widget.text:
            input_widget.text = ""
        else:
            self.search_text = ""
            if hasattr(self, "matches_box"):
                self._fill_matches()

    def _fill_matches(self):
        self.matches_box.clear_widgets()
        all_items = getattr(self, "_match_items", [])
        group_names = getattr(self, "_group_names", {})
        query = (getattr(self, "search_text", "") or "").strip()
        items = all_items
        if query:
            items = [item for item in all_items if match_matches_query(item, group_names, query)]
        total = len(all_items)
        if query:
            count = len(items)
            text = f"{count} partie{'s' if count > 1 else ''} trouvée{'s' if count > 1 else ''}"
            if count != total:
                text += f" sur {total}"
        else:
            text = f"{total} partie{'s' if total > 1 else ''}" if total else ""
        self.matches_info.text = text
        if not items:
            empty = Card(padding=dp(18), spacing=dp(6))
            if query:
                empty.add_widget(make_label("Aucune partie trouvée", 16, dp(28), bold=True,
                                            halign="left"))
                empty.add_widget(make_paragraph(
                    "Essaie un autre nom de joueur, de rôle ou une autre date.",
                    size=13.5, color=ui.THEME["muted"]))
            else:
                empty.add_widget(make_label("Aucune partie archivée", 16, dp(28), bold=True,
                                            halign="left"))
                empty.add_widget(make_paragraph("Termine une partie pour la retrouver ici.",
                                                size=13.5, color=ui.THEME["muted"]))
            self.matches_box.add_widget(empty)
            return
        for item in items:
            try:
                date_text = datetime.fromisoformat(item["date"]).strftime("%d/%m/%Y")
            except Exception:
                date_text = item.get("date", "")[:10]
            group_id = item.get("group_id")
            subtitle = date_text + (f" · {group_names[group_id]}" if group_id in group_names else "")
            item_details = item.get("details") if isinstance(item.get("details"), dict) else {}
            soiree_meta = item_details.get("soiree") if isinstance(item_details.get("soiree"), dict) else {}
            if soiree_meta.get("name"):
                subtitle += f" · {soiree_meta['name']}"
                if soiree_meta.get("round"):
                    subtitle += f" (partie {soiree_meta['round']})"
            row = BoxLayout(size_hint_y=None, height=dp(66), spacing=dp(8))
            row.add_widget(MenuItem(item["winner"], subtitle,
                                    lambda x=item: self.show_match(x),
                                    color=winner_color(item.get("winner")), height=dp(66)))
            delete = make_button("×", lambda x=item: self.delete_match(x), ui.THEME["red_soft"],
                                 dp(66), 22, text_color=ui.THEME["red"])
            delete.size_hint_x = None
            delete.width = dp(46)
            row.add_widget(delete)
            self.matches_box.add_widget(row)

    def _build_soirees(self, box):
        items = profiles.soirees()
        if not items:
            empty = Card(padding=dp(18), spacing=dp(6))
            empty.add_widget(make_label("Aucun bilan de soirée", 16, dp(28), bold=True, halign="left"))
            empty.add_widget(make_paragraph(
                "Termine une soirée en mode soirée pour retrouver ici son classement et ses titres.",
                size=13.5, color=ui.THEME["muted"]))
            box.add_widget(empty)
            return
        for soiree in items:
            sid = soiree.get("id")
            try:
                rows = profiles.soiree_leaderboard(sid)
            except Exception:
                rows = []
            card = Card(padding=[dp(14), dp(12)], spacing=dp(8))
            count = int(soiree.get("matches") or 0)
            head = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(8))
            name_label = make_label(soiree.get("name") or "Soirée", 17, dp(28), bold=True,
                                    halign="left")
            name_label.shorten = True
            name_label.max_lines = 1
            head.add_widget(name_label)
            head.add_widget(make_label(f"{count} partie{'s' if count > 1 else ''}", 12.5, dp(28),
                                       color=ui.THEME["muted"], halign="right", width=dp(82)))
            card.add_widget(head)
            meta = []
            try:
                last_date = datetime.fromisoformat(soiree.get("last_date") or "").strftime("%d/%m/%Y")
            except Exception:
                last_date = ""
            if last_date:
                meta.append("Dernière partie : " + last_date)
            if rows:
                meta.append(f"Vainqueur : {rows[0].get('name', '?')} — "
                            f"{points_short(rows[0].get('points') or 0)}")
            if meta:
                card.add_widget(make_paragraph(" · ".join(meta), size=12.5,
                                               color=ui.THEME["muted"]))
            card.add_widget(soft_button(
                "Voir le bilan",
                lambda s=soiree: self.show_soiree_bilan(s.get("id"), s.get("name")),
                "accent", dp(42), 14))
            box.add_widget(card)

    def show_soiree_bilan(self, soiree_id, name=None):
        if not soiree_id:
            return
        try:
            info = profiles.soiree_info(soiree_id)
            rows = profiles.soiree_leaderboard(soiree_id)
            badges = soiree_badges.compute_badges(profiles.soiree_match_details(soiree_id))
        except Exception:
            info, rows, badges = None, [], []
        title = name or (info.get("name") if info else "") or "Soirée"
        self.manager.show_soiree_summary(title, rows, badges, back="history", announce=False)

    def delete_match(self, item):
        def confirm():
            profiles.delete_match(item["id"])
            self.on_pre_enter()
        ui.show_confirm("Supprimer la partie",
                        "Supprimer cette partie de l'historique et ses points ?",
                        confirm, confirm_text="Supprimer définitivement", danger=True)

    def show_match(self, item):
        details = item.get("details", {})
        roles = "\n".join(f"{p.get('name', '?')} — {p.get('role', '?')}"
                           for p in item.get("players", []))
        lovers = details.get("lovers") or []
        id_to_name = {x.get("player_id"): x.get("name", "?") for x in item.get("players", [])}
        couple_names = [id_to_name.get(x, x) for x in lovers]
        couple = " et ".join(couple_names) if couple_names else "Aucun"
        deaths = ", ".join(details.get("deaths", [])) or "Aucune"

        def fmt_value(value):
            if isinstance(value, (list, tuple)):
                return " et ".join(str(v) for v in value)
            if value is None:
                return "—"
            return str(value)

        lines = []
        for action in details.get("journal", []):
            detail = (action.get("player") or action.get("target") or action.get("couple")
                      or action.get("charmed") or action.get("result") or "")
            result = action.get("result")
            suffix = f" → {result}" if result and result != detail else ""
            lines.append(f"Nuit {action.get('night', '?')} — {action.get('action', 'Action')} : "
                         f"{fmt_value(detail)}{suffix}")
        journal = "\n".join(lines) or "Aucune action enregistrée."
        dialog = ui.Dialog("Récapitulatif de la partie", size_hint=(0.94, None),
                           height=min(dp(620), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(10))
        scroll.size_hint_y = 1
        header = Card(padding=[dp(14), dp(12)], spacing=dp(2), fill=ui.THEME["surface_alt"],
                      radius=dp(14))
        header.add_widget(make_label(f"Victoire : {item.get('winner')}", 17, dp(28), bold=True,
                                     halign="left"))
        try:
            match_date = datetime.fromisoformat(item.get("date", "")).strftime("%d/%m/%Y à %H:%M")
        except Exception:
            match_date = str(item.get("date", ""))[:10]
        meta_parts = [match_date] if match_date else []
        soiree_meta = details.get("soiree") if isinstance(details.get("soiree"), dict) else {}
        if soiree_meta.get("name"):
            meta_parts.append(f"Soirée : {soiree_meta['name']}"
                              + (f" (partie {soiree_meta['round']})" if soiree_meta.get("round") else ""))
        group_name = next((g["name"] for g in profiles.groups()
                           if g["id"] == item.get("group_id")), "")
        if group_name:
            meta_parts.append(group_name)
        if meta_parts:
            header.add_widget(make_paragraph(" · ".join(meta_parts), size=12.5,
                                             color=ui.THEME["muted"]))
        box.add_widget(header)
        for title, body in (("Rôles", roles), ("Couple", couple),
                            ("Éliminations", deaths), ("Journal", journal)):
            card = Card(padding=[dp(14), dp(12)], spacing=dp(6))
            card.add_widget(eyebrow(title))
            card.add_widget(make_paragraph(body or "—", size=14))
            box.add_widget(card)
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Détail des points",
                                           lambda: show_points_dialog(points_rows_from_archive(item)),
                                           "accent", dp(44), 14))
        soiree_id = soiree_meta.get("id")
        if soiree_id:
            try:
                soiree_record = profiles.soiree_info(soiree_id)
            except Exception:
                soiree_record = None
            if soiree_record and int(soiree_record.get("matches") or 0) > 0:
                def open_bilan():
                    dialog.dismiss()
                    self.show_soiree_bilan(soiree_id,
                                           soiree_meta.get("name") or soiree_record.get("name"))
                dialog.body.add_widget(soft_button("Voir le bilan de la soirée", open_bilan,
                                                   "accent", dp(44), 14))
        dialog.body.add_widget(make_button("Rejouer cette composition",
                                           lambda: self.replay(item, dialog),
                                           ui.THEME["green"], dp(46), 15))
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def replay(self, item, dialog=None):
        try:
            data = profiles.match_replay_data(item)
        except Exception as e:
            if dialog:
                dialog.dismiss()
            return self.manager.alert("Rejeu impossible : " + str(e))
        if len(data["names"]) < 4:
            if dialog:
                dialog.dismiss()
            return self.manager.alert("Cette partie n'a pas assez de joueurs pour être rejouée.")
        if dialog:
            dialog.dismiss()
        self.manager.prepare_replay(data)


class SettingsScreen(BaseScreen):
    title = "Paramètres"

    def on_pre_enter(self, *_):
        profiles.configure()
        self.clear_widgets()
        dark = bool(profiles.get_setting("dark_mode", False))
        mode = ui.ModeIconButton(icon=("sun" if dark else "moon"), callback=self.toggle_theme,
                                 fill_color=ui.THEME["soft"], icon_color=ui.THEME["text"])
        root = self.make_root(
            subtitle="Audio, narration, confort et données",
            back=lambda: setattr(self.manager, "current",
                                 getattr(self.manager, "settings_return", "home")),
            actions=[mode])
        scroll, box = ui.make_scroll(spacing=dp(12))

        music_on = bool(profiles.get_setting("music_enabled", True))
        sfx_on = bool(profiles.get_setting("sfx_enabled", True))
        voice_on = bool(profiles.get_setting("voice", True))
        audio = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        audio.add_widget(eyebrow("Audio", ui.THEME["accent"]))
        audio.add_widget(self._toggle_row("Musique", music_on, lambda: self.toggle_audio("music")))
        audio.add_widget(self._slider_block("Volume musique",
                                            float(profiles.get_setting("music_volume", 0.35)) * 100,
                                            lambda v: self.manager.audio.set_music_volume(v / 100.0)))
        theme_value = profiles.get_setting("music_theme", "") or "Automatique (mélange)"
        audio.add_widget(soft_button(f"Thème musical : {theme_value}", self.choose_theme,
                                     "neutral", dp(40), 13.5))
        audio.add_widget(ui.Divider())
        audio.add_widget(self._toggle_row("Effets sonores", sfx_on, lambda: self.toggle_audio("sfx")))
        audio.add_widget(self._slider_block("Volume effets sonores",
                                            float(profiles.get_setting("sfx_volume", 0.8)) * 100,
                                            lambda v: self.manager.audio.set_sfx_volume(v / 100.0)))
        box.add_widget(audio)

        narration = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        narration.add_widget(eyebrow("Narration", ui.THEME["accent"]))
        narration.add_widget(self._toggle_row("Voix de narration", voice_on, self.toggle_voice))
        narration.add_widget(self._slider_block("Volume de la voix",
                                                float(profiles.get_setting("narrator_volume", 100)),
                                                lambda v: profiles.set_setting("narrator_volume", int(round(v)))))
        narration.add_widget(self._slider_block("Vitesse de la voix",
                                                float(profiles.get_setting("narrator_speed", 50)),
                                                self.set_voice_speed))
        voice_name = profiles.get_setting("narrator_voice", "") or ""
        voice_label = self.manager.narrator.voice_label(voice_name)
        narration.add_widget(soft_button(f"Voix : {voice_label}", self.choose_voice,
                                         "neutral", dp(40), 13.5))
        box.add_widget(narration)

        part = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        part.add_widget(eyebrow("Partie", ui.THEME["accent"]))
        timer_summary = "Par défaut (25 à 45 s)" if timers_are_default() else "Personnalisé"
        part.add_widget(soft_button(f"Minuteur de nuit : {timer_summary}", self.choose_timers,
                                    "neutral", dp(42), 13.5))
        part.add_widget(soft_button(
            f"Minuteur de débat : {discussion_timer_label(discussion_seconds_setting())}",
            self.choose_discussion, "neutral", dp(42), 13.5))
        keep_on = bool(profiles.get_setting("keep_screen_on", True))
        part.add_widget(self._toggle_row("Garder l'écran allumé", keep_on, self.toggle_keep_screen))
        box.add_widget(part)

        comfort = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        comfort.add_widget(eyebrow("Affichage et confort", ui.THEME["accent"]))
        scale = float(profiles.get_setting("text_scale", 1.0))
        comfort.add_widget(soft_button(f"Taille du texte : {ui.text_scale_label(scale)}",
                                       self.choose_text_size, "neutral", dp(42), 13.5))
        dys_on = bool(profiles.get_setting("dyslexic_font", False))
        comfort.add_widget(self._toggle_row("Police lisible (dyslexie)", dys_on,
                                            self.toggle_dyslexic))
        contrast_on = bool(profiles.get_setting("high_contrast", False))
        comfort.add_widget(self._toggle_row("Contraste renforcé", contrast_on,
                                            self.toggle_contrast))
        vibration_on = bool(profiles.get_setting("vibration", True))
        comfort.add_widget(self._toggle_row("Vibration aux actions importantes", vibration_on,
                                            self.toggle_vibration))
        box.add_widget(comfort)

        help_card = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        help_card.add_widget(eyebrow("Tutoriel du meneur", ui.THEME["accent"]))
        tips_on = tutorial.enabled()
        help_card.add_widget(self._toggle_row("Conseils au premier passage", tips_on,
                                              self.toggle_tutorial))
        help_card.add_widget(soft_button("Ouvrir le tutoriel du meneur", self.open_tutorial,
                                         "accent", dp(42), 14))
        help_card.add_widget(soft_button("Revoir les conseils", self.reset_tutorial,
                                         "neutral", dp(42), 14))
        box.add_widget(help_card)

        data = Card(padding=[dp(14), dp(12)], spacing=dp(8))
        data.add_widget(eyebrow("Sauvegarde et données", ui.THEME["accent"]))
        data.add_widget(soft_button("Sauvegarder la base de données", self.backup, "green", dp(42), 14))
        data.add_widget(soft_button("Partager la sauvegarde", self.share_backup, "accent", dp(42), 14))
        data.add_widget(soft_button("Exporter les parties (CSV)",
                                    lambda *_: self.export_csv("matches"), "neutral", dp(42), 14))
        data.add_widget(soft_button("Exporter les statistiques (CSV)",
                                    lambda *_: self.export_csv("stats"), "neutral", dp(42), 14))
        data.add_widget(soft_button("Restaurer une sauvegarde", self.restore, "neutral", dp(42), 14))
        data.add_widget(ui.Divider())
        data.add_widget(make_button("Réinitialiser toutes les statistiques", self.confirm_reset,
                                    ui.THEME["red"], dp(46), 15))
        box.add_widget(data)
        root.add_widget(scroll)
        self.add_widget(root)

    @staticmethod
    def _toggle_row(title, active, callback):
        row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(10))
        row.add_widget(make_label(title, 15, dp(36), halign="left"))
        pill = make_button("Oui" if active else "Non", callback,
                           ui.THEME["green"] if active else ui.THEME["soft"],
                           height=dp(34), font_size=13,
                           text_color=(1, 1, 1, 1) if active else ui.THEME["muted"])
        pill.size_hint_x = None
        pill.width = dp(72)
        row.add_widget(pill)
        return row

    @staticmethod
    def _slider_block(title, value, on_change, fmt="{:.0f} %"):
        block = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2), height=dp(56))
        top = BoxLayout(size_hint_y=None, height=dp(22))
        top.add_widget(make_label(title, 13.5, dp(22), color=ui.THEME["muted"], halign="left"))
        top.add_widget(make_label(fmt.format(value), 13.5, dp(22), bold=True, halign="right",
                                  width=dp(56)))
        value_label = top.children[0]
        slider = RoundedSlider(min=0, max=100, value=max(0, min(100, value)),
                               size_hint_y=None, height=dp(32))

        def changed(_widget, new_value):
            value_label.text = fmt.format(new_value)
            on_change(new_value)

        slider.bind(value=changed)
        block.add_widget(top)
        block.add_widget(slider)
        return block

    def choose_theme(self):
        themes = self.manager.audio.list_themes()
        current = profiles.get_setting("music_theme", "")
        dialog = ui.Dialog("Thème musical", size_hint=(0.92, None),
                           height=min(dp(520), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1

        def pick(name):
            self.manager.audio.set_music_theme(name)
            dialog.dismiss()
            self.on_pre_enter()

        auto = ChoiceButton("Automatique (mélange)", accent=ui.THEME["accent"])
        auto.set_selected(not current)
        auto.bind(on_release=lambda *_: pick(""))
        box.add_widget(auto)
        for name in themes:
            button = ChoiceButton(name, accent=ui.THEME["accent"])
            button.set_selected(name == current)
            button.bind(on_release=lambda *_, n=name: pick(n))
            box.add_widget(button)
        if not themes:
            box.add_widget(make_label("Aucun fichier audio trouvé dans assets/audio/.", 13.5, dp(46),
                                      color=ui.THEME["muted"]))
            box.add_widget(make_label("Ajoute des musiques (.mp3, .wav ou .ogg) puis relance l'application.",
                                      12.5, dp(44), color=ui.THEME["muted"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def toggle_theme(self):
        new_dark = not bool(profiles.get_setting("dark_mode", False))
        profiles.set_setting("dark_mode", new_dark)
        ui.set_dark_mode(new_dark)
        Window.clearcolor = ui.THEME["bg"]
        self.on_pre_enter()

    def toggle_dyslexic(self):
        enabled = not bool(profiles.get_setting("dyslexic_font", False))
        profiles.set_setting("dyslexic_font", enabled)
        ui.set_dyslexic_font(enabled)
        self.on_pre_enter()

    def toggle_contrast(self):
        enabled = not bool(profiles.get_setting("high_contrast", False))
        profiles.set_setting("high_contrast", enabled)
        ui.set_high_contrast(enabled)
        Window.clearcolor = ui.THEME["bg"]
        self.on_pre_enter()

    def toggle_tutorial(self):
        tutorial.set_enabled(not tutorial.enabled())
        self.on_pre_enter()

    def open_tutorial(self):
        self.manager.tutorial_return = "settings"
        self.manager.current = "tutorial"

    def reset_tutorial(self):
        tutorial.reset()
        tutorial.set_enabled(True)
        self.on_pre_enter()
        self.manager.alert("Les conseils du meneur s'afficheront de nouveau.")

    def toggle_voice(self):
        profiles.set_setting("voice", not profiles.get_setting("voice", True))
        self.on_pre_enter()

    def toggle_audio(self, kind):
        if kind == "music":
            enabled = not profiles.get_setting("music_enabled", True)
            self.manager.audio.set_music_enabled(enabled)
        else:
            enabled = not profiles.get_setting("sfx_enabled", True)
            self.manager.audio.set_sfx_enabled(enabled)
        self.on_pre_enter()

    def toggle_keep_screen(self):
        enabled = not bool(profiles.get_setting("keep_screen_on", True))
        profiles.set_setting("keep_screen_on", enabled)
        platform_tools.set_keep_screen_on(enabled)
        self.on_pre_enter()

    def toggle_vibration(self):
        enabled = not bool(profiles.get_setting("vibration", True))
        profiles.set_setting("vibration", enabled)
        if enabled:
            ui.vibrate(35)
        self.on_pre_enter()

    def set_voice_speed(self, value):
        profiles.set_setting("narrator_speed", int(round(value)))
        self.manager.narrator.set_rate()

    def choose_discussion(self):
        choose_discussion_dialog(self.on_pre_enter)

    def choose_timers(self):
        dialog = ui.Dialog("Minuteur de nuit", size_hint=(0.94, None),
                           height=min(dp(620), Window.height - dp(24)))
        dialog.body.add_widget(make_label("Durée en secondes par rôle. 0 = pas de minuteur.",
                                          12.5, dp(22), color=ui.THEME["muted"], halign="left"))
        scroll, box = ui.make_scroll(spacing=dp(6))
        scroll.size_hint_y = 1
        values = {}
        labels = {}

        def change(role, delta):
            values[role] = max(0, min(180, values[role] + delta))
            labels[role].text = f"{values[role]} s"
            profiles.set_setting(role_timer_key(role), values[role])

        for role in ROLE_SECONDS:
            values[role] = role_seconds(role)
            row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            row.add_widget(make_label(role, 13.5, dp(40), halign="left"))
            minus = soft_button("−", lambda r=role: change(r, -5), "red", dp(38), 18)
            minus.size_hint_x = None
            minus.width = dp(42)
            row.add_widget(minus)
            label = make_label(f"{values[role]} s", 13.5, dp(40), bold=True, width=dp(46))
            labels[role] = label
            row.add_widget(label)
            plus = make_button("+", lambda r=role: change(r, 5), ui.THEME["accent"], dp(38), 18)
            plus.size_hint_x = None
            plus.width = dp(42)
            row.add_widget(plus)
            box.add_widget(row)
        dialog.body.add_widget(scroll)

        def reset(*_):
            reset_role_seconds()
            dialog.dismiss()
            self.on_pre_enter()

        dialog.body.add_widget(make_button("Réinitialiser les durées", reset,
                                           ui.THEME["green"], dp(46), 15))
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def choose_voice(self):
        voices = self.manager.narrator.list_voices()
        current = profiles.get_setting("narrator_voice", "") or ""
        dialog = ui.Dialog("Voix du narrateur", size_hint=(0.94, None),
                           height=min(dp(520), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1

        def pick(name):
            self.manager.narrator.set_voice(name)
            dialog.dismiss()
            self.on_pre_enter()
            if name:
                self.manager.narrator.say("Voix du narrateur sélectionnée.")

        auto = ChoiceButton("Automatique", accent=ui.THEME["accent"], height=dp(46))
        auto.set_selected(not current)
        auto.bind(on_release=lambda *_: pick(""))
        box.add_widget(auto)
        for voice in voices:
            button = ChoiceButton(voice["label"], accent=ui.THEME["accent"],
                                  height=dp(46), font_size=13)
            button.set_selected(voice["name"] == current)
            button.bind(on_release=lambda *_, n=voice["name"]: pick(n))
            box.add_widget(button)
        if not voices:
            box.add_widget(make_label("Aucune autre voix disponible sur cet appareil.\n"
                                      "Le choix de voix fonctionne avec la synthèse vocale Android.",
                                      13, dp(54), color=ui.THEME["muted"]))
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def choose_text_size(self):
        current = float(profiles.get_setting("text_scale", 1.0))
        dialog = ui.Dialog("Taille du texte", size_hint=(0.9, None),
                           height=min(dp(360), Window.height - dp(30)))
        scroll, box = ui.make_scroll(spacing=dp(8))
        scroll.size_hint_y = 1

        def pick(scale):
            profiles.set_setting("text_scale", scale)
            ui.set_text_scale(scale)
            dialog.dismiss()
            self.on_pre_enter()

        for scale, label in ui.TEXT_SIZES:
            button = ChoiceButton(label, accent=ui.THEME["accent"], height=dp(48))
            button.set_selected(abs(scale - current) < 0.02)
            button.bind(on_release=lambda *_, s=scale: pick(s))
            box.add_widget(button)
        dialog.body.add_widget(scroll)
        dialog.body.add_widget(soft_button("Fermer", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def confirm_reset(self):
        def do_reset():
            profiles.reset_all_stats()
            self.manager.alert("Statistiques réinitialisées.")

        ui.show_confirm("Réinitialiser les statistiques",
                        "Supprimer toutes les statistiques et l'historique des parties ? Les joueurs et les groupes sont conservés.",
                        do_reset, confirm_text="Tout supprimer", danger=True)

    def backup(self):
        path = os.path.join(App.get_running_app().user_data_dir, "loup_garou_backup.sqlite3")
        profiles.backup(path)
        self.manager.alert("Sauvegarde créée :\n" + path)

    def share_backup(self):
        filename = "loup_garou_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".sqlite3"
        local = os.path.join(App.get_running_app().user_data_dir, filename)
        try:
            profiles.backup(local)
        except Exception as e:
            return self.manager.alert("Sauvegarde impossible : " + str(e))
        result = platform_tools.export_backup(filename, local)
        if not result.get("ok"):
            return self.manager.alert("Export impossible : " + str(result.get("error", ""))
                                      + "\n\nSauvegarde locale :\n" + local)
        if result.get("where") == "android_downloads":
            message = "Sauvegarde copiée dans :\n" + result.get(
                "display", "Téléchargements/Loup-Garou")
            if not result.get("shared"):
                message += "\n\nPartage indisponible : ouvre le fichier depuis Téléchargements."
            self.manager.alert(message)
        else:
            self.manager.alert("Sauvegarde copiée :\n" + result.get("path", local))

    def export_csv(self, kind):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if kind == "matches":
            if not profiles.stats_records().get("games"):
                return self.manager.alert("Aucune partie enregistrée à exporter.")
            label = "Parties"
            filename = f"loup_garou_parties_{stamp}.csv"
            content = profiles.export_matches_csv()
        else:
            if not profiles.players():
                return self.manager.alert("Aucun joueur à exporter.")
            label = "Statistiques"
            filename = f"loup_garou_statistiques_{stamp}.csv"
            content = profiles.export_stats_csv()
        local = os.path.join(App.get_running_app().user_data_dir, filename)
        try:
            with open(local, "w", encoding="utf-8-sig", newline="") as handle:
                handle.write(content)
        except OSError as e:
            return self.manager.alert("Export impossible : " + str(e))
        result = platform_tools.export_backup(filename, local, mime="text/csv",
                                              title=f"Partager {label} (CSV)")
        if not result.get("ok"):
            return self.manager.alert("Export impossible : " + str(result.get("error", ""))
                                      + "\n\nFichier local :\n" + local)
        if result.get("where") == "android_downloads":
            message = "Export CSV copié dans :\n" + result.get(
                "display", "Téléchargements/Loup-Garou")
            if not result.get("shared"):
                message += "\n\nPartage indisponible : ouvre le fichier depuis Téléchargements."
            self.manager.alert(message)
        else:
            self.manager.alert("Export CSV copié :\n" + result.get("path", local))

    def restore(self):
        if platform_tools.is_android():
            if not platform_tools.pick_backup_file(self.restore_from_bytes):
                self.manager.alert("Sélecteur de fichiers indisponible.")
            return
        dialog = ui.Dialog("Restaurer une sauvegarde", size_hint=(0.95, None),
                           height=min(dp(600), Window.height - dp(30)))
        dialog.body.add_widget(make_label("Choisis un fichier de sauvegarde (.sqlite3 ou .db).",
                                          12.5, dp(22), color=ui.THEME["muted"], halign="left"))
        chooser = FileChooserListView(path=App.get_running_app().user_data_dir,
                                      filters=["*.sqlite3", "*.db"])
        dialog.body.add_widget(chooser)

        def go(*_):
            if not chooser.selection:
                return self.manager.alert("Sélectionne un fichier.")
            try:
                profiles.restore_backup(chooser.selection[0])
                dialog.dismiss()
                self.manager.alert("Sauvegarde restaurée.")
            except Exception as e:
                self.manager.alert("Restauration impossible : " + str(e))

        dialog.body.add_widget(make_button("Restaurer", go, ui.THEME["green"], dp(46), 15.5))
        dialog.body.add_widget(soft_button("Annuler", dialog.dismiss, "neutral", dp(42)))
        dialog.open()

    def restore_from_bytes(self, data, error=None):
        if error:
            return self.manager.alert("Restauration impossible : " + error)
        if data is None:
            return
        try:
            profiles.restore_backup_bytes(data)
        except Exception as e:
            return self.manager.alert("Restauration impossible : " + str(e))
        self.manager.alert("Sauvegarde restaurée.")


class TutorialScreen(BaseScreen):
    title = "Tutoriel du meneur"

    def on_pre_enter(self, *_):
        self.clear_widgets()
        back_dest = getattr(self.manager, "tutorial_return", "home") or "home"
        root = self.make_root(subtitle="Le téléphone mène la partie", back=back_dest)
        scroll, box = ui.make_scroll(spacing=dp(10))
        intro = Card(padding=[dp(14), dp(12)], spacing=dp(6), fill=ui.THEME["accent_soft"],
                     radius=dp(16))
        intro.add_widget(eyebrow("PRINCIPE", ui.THEME["accent"]))
        intro.add_widget(make_paragraph(
            "Le téléphone est le meneur automatique : il appelle les rôles dans l'ordre, "
            "gère les minuteurs, annonce les morts, distribue les rôles en secret et "
            "calcule les points. Les joueurs n'ont qu'à suivre l'écran.",
            size=13.5))
        box.add_widget(intro)
        for index, step in enumerate(tutorial.STEPS, 1):
            card = Card(padding=[dp(14), dp(12)], spacing=dp(4))
            head = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(8))
            head.add_widget(make_label(f"{index}/{tutorial.count()}", 11.5, dp(24), bold=True,
                                       color=ui.THEME["accent"], width=dp(32), halign="left"))
            head.add_widget(make_label(step["title"], 15, dp(24), bold=True, halign="left"))
            card.add_widget(head)
            card.add_widget(make_paragraph(step["text"], size=13.5))
            box.add_widget(card)
        root.add_widget(scroll)
        root.add_widget(soft_button("Fermer le tutoriel", lambda: self.back(back_dest),
                                    "neutral", dp(44), 14.5))
        self.add_widget(root)


class PauseScreen(BaseScreen):
    title = "Partie en pause"

    def on_pre_enter(self, *_):
        self.clear_widgets()
        gear = ui.GearIconButton(callback=self.open_settings, fill_color=ui.THEME["soft"],
                                 icon_color=ui.THEME["text"])
        root = self.make_root(actions=[gear])
        scroll, box = ui.make_scroll(spacing=dp(10))
        card = Card(padding=dp(16), spacing=dp(8))
        card.add_widget(make_label("La partie est sauvegardée", 19, dp(32), bold=True))
        card.add_widget(make_paragraph("Tu peux reprendre la partie maintenant ou plus tard, même après avoir fermé l'application.",
                                        size=14, color=ui.THEME["muted"], halign="center"))
        box.add_widget(card)
        box.add_widget(make_button("Reprendre la partie", self.resume, ui.THEME["green"], dp(54)))
        box.add_widget(soft_button("Aide-mémoire des règles", show_rules_dialog, "accent", dp(46), 14.5))

        def open_tutorial():
            self.manager.tutorial_return = "pause"
            self.manager.current = "tutorial"

        box.add_widget(soft_button("Tutoriel du meneur", open_tutorial, "accent", dp(46), 14.5))
        game = getattr(self.manager, "game", None)
        if game and getattr(game, "undo_stack", None):
            box.add_widget(soft_button("Annuler la dernière action", self.undo, "neutral", dp(46), 14.5))
        box.add_widget(soft_button("Retour à l'accueil", self.go_home, "neutral", dp(44), 14.5))
        root.add_widget(scroll)
        self.manager.settings_return = "pause"
        self.add_widget(root)

    def open_settings(self):
        self.manager.settings_return = "pause"
        self.manager.current = "settings"

    def go_home(self):
        self.manager.current = "home"

    def resume(self):
        self.manager.game.paused = False
        self.manager.current = getattr(self.manager, "pause_return", "night")

    def undo(self):
        self.manager.request_undo()


class LGManager(ScreenManager):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.transition = SlideTransition(duration=0.15)
        # Initialise le schéma SQLite avant le premier écran.
        profiles.configure()
        self.pending_cupid_selection = []
        self.pending_flute_selection = []
        self.pending_night_role = None
        self.pending_composition = None
        self.active_group_id = None
        self.soiree = None
        self.soiree_summary = None
        self.pending_soiree = False
        self.tutorial_return = "home"
        # Audio et narration prêts avant le premier écran (l'accueil lance la musique).
        self.audio = AudioManager()
        self.narrator = Narrator()
        self.player_names = []
        self.game = None
        self.reveal_index = 0
        self.lover_index = 0
        self.morning_deaths = []
        self.night_intro_pending = False
        self.hunter_return = "day"
        self.transition_callback = None
        screens = [("home", HomeScreen), ("setup", SetupScreen), ("names", NamesScreen),
                   ("groups", GroupsScreen), ("roles", RolesScreen), ("reveal", RevealScreen),
                   ("lovers", LoversScreen), ("night", NightScreen),
                   ("transition", NightTransitionScreen), ("hunter", HunterScreen),
                   ("day", DayScreen), ("victory", VictoryScreen),
                   ("soiree_summary", SoireeSummaryScreen), ("stats", StatsScreen),
                   ("players", PlayersScreen), ("history", HistoryScreen),
                   ("settings", SettingsScreen), ("pause", PauseScreen),
                   ("tutorial", TutorialScreen)]
        for name, cls in screens:
            self.add_widget(cls(name=name))

    def show_screen(self, name):
        """Affiche un écran et le reconstruit s'il est déjà affiché."""
        if self.current == name:
            Clock.schedule_once(lambda *_: self.get_screen(name).on_pre_enter(), 0)
        else:
            self.current = name

    def save_game(self, *args, **kwargs):
        """Sauvegarde la partie en cours, avec la soirée éventuelle."""
        kwargs["soiree"] = getattr(self, "soiree", None)
        return save_current_game(*args, **kwargs)

    def save_soiree_state(self):
        if getattr(self, "soiree", None):
            profiles.set_setting("active_soiree", dict(self.soiree))

    def begin_soiree_from_players(self):
        if not getattr(self, "pending_soiree", False):
            return
        self.soiree = profiles.create_soiree()
        self.soiree.update({"player_names": list(self.player_names),
                            "player_ids": list(self.player_ids),
                            "group_id": self.active_group_id, "composition": None})
        self.pending_soiree = False
        self.save_soiree_state()
        self.audio.sfx("soiree")

    def resume_soiree(self):
        active = profiles.get_setting("active_soiree", None)
        if not isinstance(active, dict) or not active.get("id"):
            self.soiree = None
            return self.alert("Aucune soirée en cours.")
        self.soiree = dict(active)
        self.pending_soiree = False
        # Une soirée interrompue retrouve ses joueurs et sa dernière
        # composition : inutile de ressaisir les noms.
        names = [str(name) for name in (active.get("player_names") or [])]
        ids = list(active.get("player_ids") or [])
        if len(names) >= 4:
            self.player_names = names
            self.player_ids = ids
            self.active_group_id = active.get("group_id")
            composition = active.get("composition")
            self.pending_composition = (dict(composition)
                                        if isinstance(composition, dict) and composition else None)
            self.pending_cupid_selection = []
            self.pending_flute_selection = []
            self.pending_night_role = None
            self.morning_deaths = []
            self.night_intro_pending = False
            self.game = None
            self.current = "roles"
        else:
            self.current = "setup"

    def record_soiree_match(self, match_id, game=None):
        if not self.soiree or not match_id:
            return False
        round_no = int(self.soiree.get("round", 1))
        if not profiles.link_soiree_match(self.soiree.get("id"), match_id, round_no):
            return False
        self.soiree["round"] = round_no + 1
        self.save_soiree_state()
        return True

    def show_soiree_summary(self, name, rows, badges=None, back="home", announce=True):
        """Prépare le bilan (classement + titres) et affiche son écran."""
        self.soiree_summary = {"name": name or "Soirée", "rows": list(rows or []),
                               "badges": list(badges or []), "back": back,
                               "announce": bool(announce)}
        self.show_screen("soiree_summary")

    def prepare_replay(self, data):
        """Relance une composition archivée (historique)."""
        self.player_names = list(data.get("names") or [])
        self.player_ids = list(data.get("ids") or [])
        composition = data.get("composition") or {}
        self.pending_composition = dict(composition) if composition else None
        self.active_group_id = data.get("group_id")
        self.pending_cupid_selection = []
        self.pending_flute_selection = []
        self.pending_night_role = None
        self.pending_soiree = False
        self.soiree = None
        self.morning_deaths = []
        self.night_intro_pending = False
        self.game = None
        self.current = "roles"

    def load_group(self, group, destination="roles"):
        """Charge un groupe : joueurs, composition enregistrée et groupe actif."""
        members = group.get("players", [])
        if not 4 <= len(members) <= 30:
            self.alert("Un groupe doit contenir entre 4 et 30 joueurs.")
            return False
        self.player_names = [p["name"] for p in members]
        self.player_ids = [p["id"] for p in members]
        self.active_group_id = group.get("id")
        comp = group.get("composition")
        self.pending_composition = dict(comp) if isinstance(comp, dict) else None
        self.current = destination
        return True

    def request_undo(self):
        game = getattr(self, "game", None)
        if not game or not getattr(game, "undo_stack", None):
            return self.alert("Aucune action à annuler.")
        ui.show_confirm("Annuler la dernière action",
                        "Revenir juste avant la dernière action du meneur ? Les choix suivants devront être refaits.",
                        self.undo_last_action, confirm_text="Annuler l'action", danger=False)

    def undo_last_action(self):
        game = getattr(self, "game", None)
        if not game or not getattr(game, "undo_stack", None):
            return self.alert("Aucune action à annuler.")
        context = game.undo()
        if context is None:
            return self.alert("Aucune action à annuler.")
        self.pending_cupid_selection = []
        self.pending_flute_selection = []
        self.pending_night_role = None
        self.night_intro_pending = False
        game.paused = False
        game.timer_remaining = None
        if context == "day":
            self.morning_deaths = list(dict.fromkeys(game.deaths)) if game.phase == "day" else []
            game._action_context = "day"
            save_current_game(game, stage="day", night_state={})
            self.show_screen("day")
            return
        if context.startswith("hunter:"):
            self.hunter_return = context.split(":", 1)[1] or "day"
            if game.pending_hunters:
                save_current_game(game, stage="hunter", night_state={})
                self.show_screen("hunter")
                return
            if game.winner:
                self.show_screen("victory")
                return
            if self.hunter_return == "after_vote":
                self.morning_deaths = list(dict.fromkeys(game.deaths))
                save_current_game(game, stage="day", night_state={})
                self.show_screen("day")
            else:
                save_current_game(game, stage="night", night_state={})
                self.show_screen("night")
            return
        # Contexte nuit : pouvoir, élimination ou vote du Chasseur.
        if game.pending_hunters:
            self.hunter_return = "night"
            save_current_game(game, stage="hunter", night_state={})
            self.show_screen("hunter")
        elif game.winner:
            self.show_screen("victory")
        elif game.phase == "day":
            self.morning_deaths = list(dict.fromkeys(game.deaths))
            save_current_game(game, stage="day", night_state={})
            self.show_screen("day")
        else:
            game._action_context = "night"
            save_current_game(game, stage="night", night_state={})
            self.show_screen("night")

    def next_night_phase(self):
        if self.game.pending_hunters:
            self.hunter_return = "night" if self.game.phase == "night" else "day"
            self.current = "hunter"
        elif self.game.winner:
            # Un rôle peut faire gagner la partie en pleine nuit
            # (Ange empoisonné, Loup-Garou Blanc dernier survivant).
            self.audio.play_victory()
            self.current = "victory"
        else:
            self.show_screen("night")

    def after_lovers(self):
        self.transition_callback = lambda: setattr(self, "current", "night")
        self.current = "transition"

    def alert(self, message, on_dismiss=None):
        return ui.show_alert(message, on_dismiss)


class LoupGarouApp(App):
    def build(self):
        self.title = "Loup-Garou"
        db_path = os.path.join(self.user_data_dir, ".loup_garou", "profiles.sqlite3")
        profiles.configure(db_path)
        ui.set_dark_mode(bool(profiles.get_setting("dark_mode", False)))
        ui.set_text_scale(profiles.get_setting("text_scale", 1.0))
        ui.set_dyslexic_font(bool(profiles.get_setting("dyslexic_font", False)))
        ui.set_high_contrast(bool(profiles.get_setting("high_contrast", False)))
        Window.clearcolor = ui.THEME["bg"]
        try:
            # 'pan' laisse le système déplacer la fenêtre au-dessus du clavier.
            # 'below_target' provoque des pertes de focus et des sauts d'écran
            # sur Android 15 avec les versions récentes de Kivy.
            Window.softinput_mode = "pan"
        except Exception:
            pass
        android_keyboard.setup()
        manager = LGManager()
        platform_tools.set_keep_screen_on(bool(profiles.get_setting("keep_screen_on", True)))
        return manager


if __name__ == "__main__":
    LoupGarouApp().run()

