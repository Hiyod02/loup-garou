import os
import unicodedata
from datetime import datetime
from kivy.config import Config
Config.set("graphics", "orientation", "portrait")
from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle, Rectangle, Ellipse, Line, PushMatrix, PopMatrix, Rotate, InstructionGroup
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.widget import Widget
from kivy.uix.slider import Slider
from kivy.uix.image import Image
from kivy.clock import Clock

from game import Game, GameError, BASE_ROLES, UNIQUE_ROLES
from storage import (load_groups, save_group, delete_group, load_stats, save_stats,
                     export_stats, import_stats, save_current_game, load_current_game,
                     clear_current_game)
from statistics import record_game, leaderboard, ROLE_POINTS, COUPLE_POINTS
from narration import Narrator
from audio import AudioManager
import profiles

DARK_MODE = False
BG = (0, 0, 0, 1) if DARK_MODE else (0.96, 0.97, 0.99, 1)
ACCENT = (0.20, 0.42, 0.72, 1)
GREEN = (0.12, 0.52, 0.34, 1)
RED = (0.72, 0.24, 0.24, 1)
GREY = (0.40, 0.43, 0.48, 1)
TEXT = (1, 1, 1, 1) if DARK_MODE else (0.10, 0.12, 0.16, 1)
SELECTED = (0.68, 0.78, 0.91, 1)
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
}

# Camp et phrase de description affichés sur la carte de rôle.
ROLE_INFO = {
    "Villageois": {"camp": "Village", "picto": "house",
        "description": "Simple habitant du village, il démasque les Loups-Garous pendant le vote."},
    "Loup-Garou": {"camp": "Loups-Garous", "picto": "wolf",
        "description": "Il dévore un habitant chaque nuit et se cache parmi les villageois."},
    "Voyante": {"camp": "Village", "picto": "eye",
        "description": "Chaque nuit, elle découvre le rôle secret d'un joueur de son choix."},
    "Sorcière": {"camp": "Village", "picto": "flask",
        "description": "Elle possède une potion de vie et une potion de mort, une fois chacune."},
    "Chasseur": {"camp": "Village", "picto": "bow",
        "description": "S'il meurt, il emporte un joueur de son choix avec un dernier tir."},
    "Cupidon": {"camp": "Village", "picto": "heart",
        "description": "La première nuit, il désigne deux amoureux liés jusqu'à la mort."},
    "Voleur": {"camp": "Village", "picto": "mask",
        "description": "La première nuit, il échange sa carte avec l'une des deux cartes centrales."},
    "Petite Fille": {"camp": "Village", "picto": "child",
        "description": "Elle espionne les Loups-Garous en entrouvrant les yeux pendant leur tour."},
    "Salvateur": {"camp": "Village", "picto": "shield",
        "description": "Chaque nuit, il protège un joueur de la mort des Loups-Garous, jamais deux nuits de suite."},
    "Joueur de flûte": {"camp": "Solitaire", "picto": "flute",
        "description": "Chaque nuit, il charme deux joueurs. Il gagne seul quand tous les survivants sont charmés."},
}
CAMP_COLORS = {
    "Village": (0.13, 0.47, 0.31, 1),
    "Loups-Garous": (0.62, 0.20, 0.20, 1),
    "Solitaire": (0.44, 0.30, 0.66, 1),
    "Couple": (0.88, 0.30, 0.55, 1),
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

def player_camp(player, lovers=()):
    if player.pseudo in (lovers or ()):
        return "Couple"
    if player.role == "Loup-Garou":
        return "Loups-Garous"
    if player.role == "Joueur de flûte":
        return "Solitaire"
    return "Village"

def team_color(role, is_couple=False):
    # Les amoureux sont toujours identifiés en rose, indépendamment de leur rôle.
    if is_couple: return CAMP_COLORS["Couple"]
    if role == "Loup-Garou": return RED
    if role == "Joueur de flûte": return CAMP_COLORS["Solitaire"]
    return GREEN


def full_card_height():
    """Hauteur de la grande carte : elle suit l'écran du téléphone.

    L'écran de révélation garde environ 280 dp pour le titre, la pause,
    les textes et le bouton. La carte prend le reste, sans déborder.
    """
    return max(dp(200), min(dp(348), Window.height - dp(280)))


def compact_card_height():
    """Hauteur des cartes de composition, adaptée aux petits écrans."""
    return max(dp(88), min(dp(104), Window.height * 0.15))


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
        self.camp_color = CAMP_COLORS.get(self.camp, GREEN)
        self._bg = InstructionGroup()
        self._picto_group = InstructionGroup()
        self.canvas.before.add(self._bg)
        self.canvas.after.add(self._picto_group)
        self.badge = Label(text=self.camp.upper(), bold=True, color=(1, 1, 1, 1),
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
        """Taille réelle du texte, pour la largeur donnée."""
        label.max_lines = 0
        label.shorten = False
        label.text_size = (max(1.0, width), None) if width else (None, None)
        label.texture_update()
        return label.texture_size

    def _fit_font(self, label, width, max_height, max_font, min_font):
        """Prend la plus grande police dont le texte tient dans la hauteur."""
        size = float(max_font)
        while True:
            label.font_size = sp(size)
            text_w, text_h = self._measure(label, width)
            if text_h <= max_height or size <= min_font:
                return text_w, text_h
            size -= 1.0

    def _place_label(self, label, box, needed_height):
        """Borne l'étiquette à sa boîte : le texte ne peut pas en sortir."""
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
        """Badge du camp : sa largeur suit le nom du camp."""
        self.badge.text = self.camp.upper()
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
        steps = 30
        strip = h / float(steps)
        for index in range(steps):
            t = index / float(steps - 1)
            sy = y + strip * index
            color = tuple(top[i] * (1 - t) + bottom[i] * t for i in range(3))
            center = sy + strip / 2.0
            dist = min(center - y, (y + h) - center)
            inset = 0.0
            if dist < radius:
                delta = radius - dist
                inset = radius - (max(0.0, radius * radius - delta * delta)) ** 0.5
            self._bg.add(Color(color[0], color[1], color[2], 1))
            self._bg.add(Rectangle(pos=(x + inset, sy),
                                   size=(max(0.0, w - 2 * inset), strip + 1)))
        self._bg.add(Color(*self.camp_color))
        self._bg.add(Line(rounded_rectangle=(x, y, w, h, radius), width=dp(1.6)))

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
        margin = dp(8)
        pic = max(dp(20), min(h - 2 * margin, w * 0.24, dp(64)))
        pic_box = (x + margin, y + (h - pic) / 2.0, pic, pic)
        text_x = x + margin + pic + dp(8)
        text_w = max(dp(1), x + w - margin - text_x)
        badge_w, badge_h = self._fit_badge(text_w * 0.5, min(dp(20), h * 0.22))
        row_top = y + h - margin
        badge_box = (x + w - margin - badge_w, row_top - badge_h, badge_w, badge_h)
        name_w = max(dp(1), text_w - badge_w - dp(4))
        name_max = min(dp(40), h * 0.36)
        self.name_label.halign = "left"
        self.name_label.valign = "middle"
        _, name_needed = self._fit_font(self.name_label, name_w - dp(4), name_max, 17.0, 12.0)
        name_h = min(name_needed, name_max)
        name_box = (text_x, row_top - name_h, name_w, name_h)
        desc_top = row_top - max(name_h, badge_h) - dp(2)
        desc_max = desc_top - (y + margin)
        desc_box = None
        desc_needed = 0.0
        if desc_max >= dp(14):
            self.desc_label.halign = "left"
            self.desc_label.valign = "middle"
            _, desc_needed = self._fit_font(self.desc_label, text_w - dp(4), desc_max, 10.5, 8.0)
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
            side = min(inner_w, picto_h) * 0.9
            picto_box = (x + (w - side) / 2.0, picto_top + (picto_h - side) / 2.0, side, side)
        self._place_label(self.name_label, name_box, name_needed)
        self._place_desc(desc_box, desc_needed)
        return badge_box, name_box, desc_box, picto_box

    def _place_desc(self, box, needed_height):
        if box:
            self._place_label(self.desc_label, box, needed_height)
            self.desc_label.opacity = 1
        else:
            # Pas de place : on masque la description plutôt que de la faire déborder.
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


class RoundedButton(Button):
    def __init__(self, **kwargs):
        self.fill_color = kwargs.pop("fill_color", ACCENT)
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1) if sum(self.fill_color[:3]) < 1.45 else TEXT
        with self.canvas.before:
            self._bg_color = Color(*self.fill_color)
            self._rounded = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(15)])
        self.bind(pos=self._sync_shape, size=self._sync_shape, state=self._sync_state)
    def _sync_shape(self, *_):
        self._rounded.pos = self.pos
        self._rounded.size = self.size
    def _sync_state(self, *_):
        self._bg_color.rgba = tuple(max(0, c * (0.90 if self.state == "down" else 1)) for c in self.fill_color[:3]) + (self.fill_color[3],)

class GearIconButton(RoundedButton):
    """Petit engrenage vectoriel, centré et proportionné au bouton."""
    def __init__(self, **kwargs):
        kwargs["text"] = ""
        super().__init__(**kwargs)
        dark = bool(profiles.get_setting("dark_mode", False))
        ink = (0, 0, 0, 1) if dark else (1, 1, 1, 1)
        with self.canvas.after:
            self._gear_color = Color(*ink)
            self._body = Ellipse(pos=(0, 0), size=(dp(12), dp(12)))
            self._tooth_groups = []
            for angle in range(0, 360, 45):
                group = InstructionGroup()
                group.add(PushMatrix())
                rot = Rotate(angle=angle, origin=(0, 0))
                group.add(rot)
                tooth = Rectangle(pos=(0, 0), size=(dp(3.5), dp(17)))
                group.add(tooth)
                group.add(PopMatrix())
                self.canvas.after.add(group)
                self._tooth_groups.append((rot, tooth))
            self._hole_color = Color(*self.fill_color)
            self._hole = Ellipse(pos=(0, 0), size=(dp(5), dp(5)))
        self.bind(pos=self._sync_gear, size=self._sync_gear)
        self._sync_gear()
    def _sync_gear(self, *_):
        cx, cy = self.center
        self._body.pos = (cx-dp(6), cy-dp(6))
        for rot, tooth in self._tooth_groups:
            rot.origin = (cx, cy)
            tooth.pos = (cx-dp(1.75), cy-dp(8.5))
        self._hole.pos = (cx-dp(2.5), cy-dp(2.5))
        self._hole_color.rgba = self.fill_color

class ModeIconButton(RoundedButton):
    """Bouton lune/soleil dessiné en vectoriel, réactif au changement de thème."""
    def __init__(self, icon="moon", **kwargs):
        kwargs["text"] = ""
        self.icon = icon
        super().__init__(**kwargs)
        with self.canvas.after:
            self._icon_color = Color(1, 1, 1, 1)
            self._disc = Ellipse(pos=(0, 0), size=(dp(19), dp(19)))
            self._cut_color = Color(*self.fill_color)
            self._cut = Ellipse(pos=(0, 0), size=(dp(17), dp(17)))
            self._rays = [Line(points=(0, 0, 0, 0), width=dp(1.6), cap="round") for _ in range(8)]
        self.set_icon(icon)
        self.bind(pos=self._sync_icon, size=self._sync_icon)

    def set_icon(self, icon):
        self.icon = icon
        dark = bool(profiles.get_setting("dark_mode", False))
        ink = (1, 1, 1, 1) if dark else (0.10, 0.12, 0.16, 1)
        self._icon_color.rgba = ink
        self._cut_color.rgba = self.fill_color
        self._sync_icon()

    def _sync_icon(self, *_):
        cx, cy = self.center_x, self.center_y
        if self.icon == "moon":
            self._disc.pos = (cx - dp(9), cy - dp(9))
            self._disc.size = (dp(18), dp(18))
            self._cut.pos = (cx - dp(2), cy - dp(6))
            self._cut.size = (dp(16), dp(16))
            for ray in self._rays:
                ray.points = (0, 0, 0, 0)
        else:
            self._disc.pos = (cx - dp(6), cy - dp(6))
            self._disc.size = (dp(12), dp(12))
            self._cut.pos = (0, 0)
            self._cut.size = (0, 0)
            import math
            for i, ray in enumerate(self._rays):
                a = i * math.pi / 4
                inner = dp(9)
                outer = dp(14)
                ray.points = (cx + math.cos(a) * inner, cy + math.sin(a) * inner,
                              cx + math.cos(a) * outer, cy + math.sin(a) * outer)

class PauseIconButton(RoundedButton):
    """Pause control drawn with two bars, avoiding missing-font glyphs."""
    def __init__(self, **kwargs):
        kwargs["text"] = ""
        super().__init__(**kwargs)
        dark = bool(profiles.get_setting("dark_mode", False))
        with self.canvas.after:
            self._pause_color = Color(0, 0, 0, 1) if dark else Color(1, 1, 1, 1)
            self._bar_one = Rectangle(pos=(0, 0), size=(dp(4), dp(16)))
            self._bar_two = Rectangle(pos=(0, 0), size=(dp(4), dp(16)))
        self.bind(pos=self._sync_pause, size=self._sync_pause)
        self._sync_pause()
    def _sync_pause(self, *_):
        x=self.center_x-dp(5); y=self.center_y-dp(8)
        self._bar_one.pos=(x,y); self._bar_two.pos=(x+dp(7),y)

ROLE_SECONDS = {"Voleur": 30, "Cupidon": 30, "Salvateur": 25, "Voyante": 25,
                "Loup-Garou": 45, "Sorcière": 30, "Joueur de flûte": 30}

def make_button(text, callback, color=ACCENT, height=dp(56)):
    b = RoundedButton(text=text, size_hint_y=None, height=height, font_size=sp(17), fill_color=color)
    def activate(*_):
        try:
            manager = App.get_running_app().root
            if manager and manager.current not in ("night", "day", "hunter", "reveal", "lovers", "transition", "victory"):
                manager.audio.sfx("click")
        except Exception:
            pass
        callback()
    b.bind(on_release=activate)
    return b

def make_label(text, size=17, height=dp(44), color=None, bold=False):
    # Resolve the theme at creation time, not module-import time.
    if color is None:
        color = TEXT
    # En mode sombre, seuls les textes noirs/neutres foncés du thème clair
    # deviennent blancs. Les couleurs de rôles, équipes et statuts restent intactes.
    if DARK_MODE and tuple(color[:3]) in ((0.10, 0.12, 0.16), (0.0, 0.0, 0.0)):
        color = (1, 1, 1, 1)
    label=Label(text=text, font_size=sp(size), size_hint_y=None, height=height,
                color=color, bold=bold, halign="center", valign="middle")
    label.bind(width=lambda widget,value:setattr(widget,"text_size",(max(1,value-dp(8)),None)))
    return label

def style_confirmation_popup(popup):
    """Applique le thème clair/sombre aux fenêtres de confirmation."""
    dark = bool(profiles.get_setting("dark_mode", False))
    surface = (0, 0, 0, 1) if dark else (1, 1, 1, 1)
    ink = (1, 1, 1, 1) if dark else (0.10, 0.12, 0.16, 1)
    popup.background = ""
    popup.background_color = surface
    popup.title_color = ink
    popup.separator_color = ink
    popup.title_size = sp(19)


def confirm_elimination(name, on_confirm, message=None):
    """Popup « Éliminer <nom> ? » avec Oui / Annuler.

    Annuler ferme la fenêtre et laisse l'écran de sélection tel quel.
    """
    box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(9))
    surface = (0, 0, 0, 1) if profiles.get_setting("dark_mode", False) else (1, 1, 1, 1)
    with box.canvas.before:
        Color(*surface)
        box._panel = RoundedRectangle(pos=box.pos, size=box.size, radius=[dp(12)])
    box.bind(pos=lambda w, *_: setattr(w._panel, "pos", w.pos),
             size=lambda w, *_: setattr(w._panel, "size", w.size))
    text = message or f"Confirmer l'élimination de {name} ?"
    box.add_widget(make_label(text, 17, dp(72)))
    popup = Popup(title=f"Éliminer {name} ?", content=box, size_hint=(.9, .44),
                  background="", background_color=surface, title_color=TEXT,
                  separator_color=TEXT, title_size=sp(20))
    style_confirmation_popup(popup)
    def yes(*_):
        popup.dismiss()
        on_confirm()
    box.add_widget(make_button("Oui", yes, RED, dp(52)))
    box.add_widget(make_button("Annuler", popup.dismiss, GREY, dp(48)))
    popup.open()
    return popup


def add_pause_button(root, callback):
    """Ajoute un petit bouton pause ASCII, aligné en haut à droite."""
    bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(4))
    bar.add_widget(Widget())
    pause = PauseIconButton(size_hint_y=None,height=dp(38),fill_color=((1,1,1,1) if profiles.get_setting("dark_mode",False) else GREY))
    pause.size_hint_x = None
    pause.width = dp(42)
    pause.bind(on_release=lambda *_: callback())
    bar.add_widget(pause)
    root.add_widget(bar, index=0)


def make_scroll():
    scroll = ScrollView()
    grid = GridLayout(cols=1, spacing=dp(7), size_hint_y=None, padding=(0,dp(3)))
    grid.bind(minimum_height=grid.setter("height"))
    scroll.add_widget(grid)
    return scroll, grid

class BaseScreen(Screen):
    title = ""
    def make_root(self):
        root = BoxLayout(orientation="vertical", padding=dp(13), spacing=dp(8))
        with root.canvas.before:
            Color(*BG)
            root._background = RoundedRectangle(pos=root.pos, size=root.size, radius=[0])
        root.bind(pos=lambda w, *_: setattr(w._background, "pos", w.pos),
                  size=lambda w, *_: setattr(w._background, "size", w.size))
        root.add_widget(make_label(self.title, 24, dp(52)))
        return root
    def back(self, destination="home"):
        self.manager.current = destination

class HomeScreen(BaseScreen):
    title = "LOUP-GAROU"
    def on_pre_enter(self, *_):
        self.clear_widgets(); root=self.make_root()
        topbar=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(46))
        gear=GearIconButton(size_hint=(None,None),size=(dp(34),dp(34)),fill_color=((1,1,1,1) if profiles.get_setting("dark_mode",False) else GREY))
        gear.bind(on_release=lambda *_:(setattr(self.manager,"settings_return","home"),setattr(self.manager,"current","settings")))
        topbar.add_widget(gear); topbar.add_widget(Widget())
        root.add_widget(topbar,index=0)
        root.add_widget(make_label("La nuit tombe sur le village...",20,dp(62)))
        root.add_widget(make_label("Une forêt mystérieuse, des secrets et des rôles à découvrir",13,dp(42)))
        root.add_widget(make_button("NOUVELLE PARTIE", self.new_game))
        if load_current_game():
            root.add_widget(make_button("REPRENDRE LA PARTIE SAUVEGARDÉE", self.resume, GREEN))
        root.add_widget(make_button("GROUPES SAUVEGARDÉS", lambda:setattr(self.manager,"current","groups")))
        root.add_widget(make_button("JOUEURS", lambda:setattr(self.manager,"current","players")))
        root.add_widget(make_button("HISTORIQUE DES PARTIES", lambda:setattr(self.manager,"current","history")))
        root.add_widget(make_button("STATISTIQUES & CLASSEMENT", lambda:setattr(self.manager,"current","stats")))
        self.add_widget(root)
    def new_game(self):
        clear_current_game()
        self.manager.player_names=[]
        self.manager.current="setup"
    def resume(self):
        try:
            data=load_current_game()
            self.manager.game=Game.from_dict(data)
            self.manager.game.paused=False
            stage=data.get("_stage","night")
            self.manager.reveal_index=int(data.get("_reveal_index",len(self.manager.game.players)))
            self.manager.lover_index=int(data.get("_lover_index",0))
            night_state=data.get("_night_state") or {}
            self.manager.pending_cupid_selection=list(night_state.get("cupid_selection", []))
            self.manager.pending_flute_selection=list(night_state.get("flute_selection", []))
            self.manager.pending_night_role=night_state.get("role")
            if stage=="reveal": self.manager.current="reveal"
            elif stage=="lovers": self.manager.current="lovers"
            else: self.manager.current="night" if self.manager.game.phase=="night" else "day"
        except Exception as e:
            self.manager.alert("Sauvegarde impossible à charger : "+str(e))

class SetupScreen(BaseScreen):
    title="Nouvelle partie"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        root.add_widget(make_label("Nombre de joueurs (4 à 30)"))
        self.count=TextInput(text="8",multiline=False,input_filter="int",
            size_hint_y=None,height=dp(58),font_size=sp(22))
        root.add_widget(self.count)
        root.add_widget(make_button("Continuer",self.next))
        root.add_widget(make_button("← Retour",lambda:self.back(),GREY,dp(48)))
        self.add_widget(root)
    def next(self):
        try:n=int(self.count.text)
        except ValueError:return self.manager.alert("Saisis un nombre valide.")
        if not 4<=n<=30:return self.manager.alert("Le nombre doit être compris entre 4 et 30.")
        self.manager.player_names=[""]*n; self.manager.current="names"

class NamesScreen(BaseScreen):
    title="Noms des joueurs"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        scroll,grid=make_scroll(); self.inputs=[]
        for i,name in enumerate(self.manager.player_names):
            ti=TextInput(text=name,hint_text=f"Prénom ou pseudo du joueur {i+1}",
                multiline=False,size_hint_y=None,height=dp(54),font_size=sp(17))
            self.inputs.append(ti); grid.add_widget(ti)
        root.add_widget(scroll)
        root.add_widget(make_button("Valider les joueurs",self.validate,GREEN))
        root.add_widget(make_button("← Retour",lambda:self.back("setup"),GREY,dp(48)))
        self.add_widget(root)
    def validate(self):
        names=[x.text.strip() for x in self.inputs]
        if any(not n for n in names):return self.manager.alert("Tous les pseudos doivent être renseignés.")
        if len({n.casefold() for n in names})!=len(names):return self.manager.alert("Les pseudos doivent être différents.")
        self.manager.player_names=names
        self.manager.player_ids=[]
        known={p["name"].casefold():p["id"] for p in profiles.players()}
        for name in names:
            self.manager.player_ids.append(known.get(name.casefold()) or profiles.add_player(name))
        self.manager.current="roles"

class GroupsScreen(BaseScreen):
    title="Groupes sauvegardés"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        scroll,grid=make_scroll()
        groups=profiles.groups()
        if not groups:grid.add_widget(make_label("Aucun groupe enregistré."))
        for g in groups:
            row=BoxLayout(size_hint_y=None,height=dp(60),spacing=dp(5))
            row.add_widget(make_label(f"{g.get('name')} • {g.get('count',len(g.get('players',[])))} joueurs",14))
            row.add_widget(make_button("Charger",lambda x=g:self.load(x),height=dp(52)))
            row.add_widget(make_button("Classement",lambda x=g:self.show_leaderboard(x),height=dp(52)))
            row.add_widget(make_button("Reset",lambda x=g:self.reset_group(x),GREY,height=dp(52)))
            row.add_widget(make_button("X",lambda x=g:self.remove(x),RED,height=dp(52)))
            grid.add_widget(row)
            grid.add_widget(make_label("Groupe enregistré",11,dp(25)))
        root.add_widget(scroll)
        root.add_widget(make_button("+ Créer un groupe avec des joueurs enregistrés",self.create_group,GREEN))
        root.add_widget(make_button("← Retour",lambda:self.back(),GREY,dp(48)))
        self.add_widget(root)
    def create_group(self):
        people=profiles.players(); box=BoxLayout(orientation="vertical",padding=dp(8),spacing=dp(6))
        name=TextInput(hint_text="Nom du groupe",multiline=False,size_hint_y=None,height=dp(48)); box.add_widget(name)
        scroll,grid=make_scroll(); checks={}
        for person in people:
            row=BoxLayout(size_hint_y=None,height=dp(42)); row.add_widget(make_label(person["name"],14)); cb=__import__("kivy.uix.checkbox",fromlist=["CheckBox"]).CheckBox(size_hint_x=None,width=dp(50)); checks[person["id"]]=cb; row.add_widget(cb); grid.add_widget(row)
        box.add_widget(scroll)
        pop=Popup(title="Créer un groupe",content=box,size_hint=(.94,.9))
        def save():
            chosen=[pid for pid,cb in checks.items() if cb.active]
            if not name.text.strip() or not chosen:return self.manager.alert("Donne un nom et sélectionne au moins un joueur.")
            try: profiles.create_group(name.text,chosen); pop.dismiss(); self.on_pre_enter()
            except Exception as e:self.manager.alert(str(e))
        box.add_widget(make_button("Créer le groupe",save,GREEN)); box.add_widget(make_button("Annuler",pop.dismiss,GREY,dp(42))); pop.open()
    def reset_group(self,g):
        box=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(8)); box.add_widget(make_label("Remettre à zéro les points et l’historique de ce groupe ? Les joueurs et le groupe seront conservés.",16,dp(85)))
        pop=Popup(title="Confirmer la réinitialisation",content=box,size_hint=(.9,.48))
        style_confirmation_popup(pop)
        def confirm(): profiles.reset_group_stats(g["id"]); pop.dismiss(); self.manager.alert("Statistiques du groupe réinitialisées.")
        box.add_widget(make_button("Oui, réinitialiser",confirm,RED)); box.add_widget(make_button("Annuler",pop.dismiss,GREY)); pop.open()
    def show_leaderboard(self,g):
        rows=profiles.group_leaderboard(g["id"])
        self.manager.alert("Classement de "+g["name"]+"\n"+("\n".join(f"{i+1}. {r['name']} — {r['points']} pts" for i,r in enumerate(rows)) or "Aucune statistique"))
    def load(self,g):
        members=g.get("players",[])
        self.manager.player_names=[p["name"] for p in members]
        self.manager.player_ids=[p["id"] for p in members]
        self.manager.active_group_id=g["id"]
        self.manager.current="roles"
    def remove(self,g):
        box=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(8)); box.add_widget(make_label("Supprimer ce groupe et son historique ? Les fiches joueurs seront conservées.",16,dp(85)))
        pop=Popup(title="Confirmer la suppression",content=box,size_hint=(.9,.45))
        style_confirmation_popup(pop)
        def confirm(): profiles.delete_group(g.get("id")); delete_group(g.get("name","")); pop.dismiss(); self.on_pre_enter()
        box.add_widget(make_button("Supprimer définitivement",confirm,RED)); box.add_widget(make_button("Annuler",pop.dismiss,GREY)); pop.open()

class RolesScreen(BaseScreen):
    title="Composition des rôles"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        self.counts={r:0 for r in BASE_ROLES}; self.rows={}
        self.order_enabled=False
        self.original_order=list(self.manager.player_names)
        self.original_ids=list(getattr(self.manager,"player_ids",[]))
        self.order_button=make_button("Mélanger l'ordre de passage",self.shuffle_order,GREY,dp(44))
        root.add_widget(self.order_button)
        scroll,grid=make_scroll()
        card_h=compact_card_height()
        for role in BASE_ROLES:
            item=BoxLayout(orientation="vertical",size_hint_y=None,height=card_h+dp(56),spacing=dp(3))
            item.add_widget(RoleCard(role=role,compact=True,size_hint_y=None,height=card_h))
            controls=BoxLayout(size_hint_y=None,height=dp(50),spacing=dp(6))
            controls.add_widget(make_button("−",lambda r=role:self.change(r,-1),RED,dp(50)))
            value=make_label("0",18,dp(50))
            controls.add_widget(value)
            controls.add_widget(make_button("+",lambda r=role:self.change(r,1),GREEN,dp(50)))
            item.add_widget(controls)
            grid.add_widget(item); self.rows[role]=value
        root.add_widget(scroll)
        self.total=make_label("",14,dp(48)); root.add_widget(self.total)
        root.add_widget(make_button("SAUVEGARDER CE GROUPE",self.save_group))
        root.add_widget(make_button("LANCER LA PARTIE",self.launch,GREEN))
        root.add_widget(make_button("← Retour",lambda:self.back("names"),GREY,dp(48)))
        self.refresh(); self.add_widget(root)
    def shuffle_order(self):
        import random
        self.order_enabled=not self.order_enabled
        if self.order_enabled:
            pairs=list(zip(self.original_order,self.original_ids))
            random.shuffle(pairs)
            self.manager.player_names=[x[0] for x in pairs]
            self.manager.player_ids=[x[1] for x in pairs]
            self.order_button.fill_color=GREEN
        else:
            self.manager.player_names=list(self.original_order)
            self.manager.player_ids=list(self.original_ids)
            self.order_button.fill_color=GREY
        self.order_button._bg_color.rgba=self.order_button.fill_color
    def change(self,r,d):
        n=len(self.manager.player_names)
        if d<0 and self.counts[r]<=0:return
        proposed=self.counts[r]+d
        if d > 0 and r in UNIQUE_ROLES and proposed > 1:
            return self.manager.alert(f"Un seul rôle {r} maximum par partie.")
        total=sum(self.counts.values())+d
        thief_count=proposed if r=="Voleur" else self.counts["Voleur"]
        maximum=n+(2 if thief_count>0 else 0)
        if d>0 and total>maximum:return
        if d<0 and total<0:return
        if d<0 and total>maximum:return
        self.counts[r]=proposed; self.refresh()
    def refresh(self):
        for r,v in self.counts.items():self.rows[r].text=str(v)
        total=sum(self.counts.values()); n=len(self.manager.player_names)
        extra=2 if self.counts.get("Voleur",0)>0 else 0
        target=n+extra
        self.total.text=f"Cartes sélectionnées : {total}/{target}\n{n} joueurs" + (" + 2 cartes centrales" if extra else "")
    def save_group(self):
        content=BoxLayout(orientation="vertical",padding=dp(10),spacing=dp(8))
        name=TextInput(hint_text="Nom du groupe",multiline=False,size_hint_y=None,height=dp(52))
        content.add_widget(name)
        popup=Popup(title="Enregistrer le groupe",content=content,size_hint=(.88,.4))
        def confirm():
            try:
                save_group(name.text,self.manager.player_names)
                try:
                    self.manager.active_group_id=profiles.save_group_members(name.text,self.manager.player_ids)
                except Exception: pass
                popup.dismiss(); self.manager.alert("Groupe enregistré.")
            except Exception as e:self.manager.alert(str(e))
        content.add_widget(make_button("Enregistrer",confirm,GREEN))
        content.add_widget(make_button("Annuler",popup.dismiss,GREY,dp(45)))
        popup.open()
    def launch(self):
        try:
            self.manager.game=Game(self.manager.player_names.copy(),self.counts.copy())
            for p in self.manager.game.players:
                try: p.id=self.manager.player_ids[self.manager.player_names.index(p.pseudo)]
                except (ValueError,IndexError): pass
            self.manager.game.start()
            self.manager.reveal_index=0
            save_current_game(self.manager.game,0,"reveal")
            self.manager.current="reveal"
        except GameError as e:self.manager.alert(str(e))

class RevealScreen(BaseScreen):
    title="Attribution secrète"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root(); g=self.manager.game
        add_pause_button(root, self.pause_game)
        if self.manager.reveal_index>=len(g.players):
            root.add_widget(make_label("Tous les rôles ont été distribués."))
            root.add_widget(make_button("Commencer la nuit",self.begin,GREEN))
        else:
            p=g.players[self.manager.reveal_index]
            root.add_widget(make_label(f"Rôle de {p.pseudo}",21,dp(50)))
            root.add_widget(make_label("Personne d'autre ne doit regarder l'écran.",13,dp(34)))
            root.add_widget(make_button("Afficher mon rôle",lambda:self.show(p)))
        self.add_widget(root)
    def pause_game(self):
        save_current_game(self.manager.game,self.manager.reveal_index,"reveal")
        self.manager.pause_return="reveal"; self.manager.current="pause"
    def show(self,p):
        self.clear_widgets(); root=self.make_root()
        root.add_widget(make_label(f"{p.pseudo}",20,dp(38)))
        root.add_widget(RoleCard(role=p.role,size_hint_y=None,height=full_card_height()))
        root.add_widget(make_label("Personne d'autre ne doit regarder l'écran.",13,dp(28)))
        root.add_widget(make_button("Masquer et joueur suivant",self.next,GREEN))
        self.add_widget(root)
    def next(self):
        self.manager.reveal_index+=1
        save_current_game(self.manager.game,self.manager.reveal_index,"reveal")
        self.on_pre_enter()
    def begin(self):
        save_current_game(self.manager.game,len(self.manager.game.players),"night")
        self.manager.night_intro_pending=True
        self.manager.narrator.night_start()
        self.manager.audio.play_music("night")
        self.manager.current="night"

class LoversScreen(BaseScreen):
    """Révélation des amoureux : aucun enchaînement automatique.

    L'écran reste affiché jusqu'à ce que le meneur appuie sur
    « Continuer la partie ».
    """
    title="Information privée — Cupidon"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        add_pause_button(root, self.pause_game)
        g=self.manager.game
        if not g.lovers:
            root.add_widget(make_label("Aucun couple formé cette partie.",19,dp(90)))
            root.add_widget(make_button("Continuer la partie",self.finish_lovers,GREEN))
            self.add_widget(root); return
        if self.manager.lover_index>=len(g.players):
            root.add_widget(make_label("Tous les joueurs ont vu leur information privée.",19,dp(90)))
            root.add_widget(make_label("La nuit continue quand le meneur est prêt.",14,dp(40)))
            root.add_widget(make_button("Continuer la partie",self.finish_lovers,GREEN))
            self.add_widget(root); return
        p=g.players[self.manager.lover_index]
        root.add_widget(make_label(f"Information privée : {p.pseudo}",21,dp(60)))
        root.add_widget(make_button("Voir mon information",lambda:self.reveal(p)))
        self.add_widget(root)
    def pause_game(self):
        save_current_game(self.manager.game,len(self.manager.game.players),"lovers",self.manager.lover_index)
        self.manager.pause_return="lovers"
        self.manager.current="pause"
    def reveal(self,p):
        self.clear_widgets(); root=self.make_root()
        if p.pseudo in (self.manager.game.lovers or ()):
            other=p.lover
            message=f"Tu es en couple avec :\n{other}"
        else:
            message="Tu n'es pas amoureux/amoureuse."
        root.add_widget(make_label(message,22,dp(130)))
        final_player = self.manager.lover_index >= len(self.manager.game.players)-1
        root.add_widget(make_button("Continuer la partie" if final_player else "Masquer",self.next,GREEN))
        self.add_widget(root)
    def next(self):
        self.manager.lover_index+=1
        save_current_game(self.manager.game,len(self.manager.game.players),"lovers",self.manager.lover_index)
        self.on_pre_enter()
    def finish_lovers(self):
        # Seul un appui explicite du meneur lance la suite de la nuit.
        save_current_game(self.manager.game,len(self.manager.game.players),"lovers")
        self.manager.pending_cupid_selection=[]
        self.manager.pending_flute_selection=[]
        self.manager.after_lovers()

class NightTransitionScreen(BaseScreen):
    title=""
    def on_pre_enter(self,*_):
        self.clear_widgets()
        root=BoxLayout(orientation="vertical",padding=dp(13),spacing=dp(8))
        with root.canvas.before:
            Color(*BG); root._background=Rectangle(pos=root.pos,size=root.size)
        root.bind(pos=lambda w,*_:setattr(w._background,"pos",w.pos),size=lambda w,*_:setattr(w._background,"size",w.size))
        root.add_widget(Widget())
        root.add_widget(make_label("Phase de nuit",25,dp(70),bold=True))
        root.add_widget(Widget())
        self.add_widget(root)
        Clock.schedule_once(lambda *_:self._continue(),5)
    def _continue(self):
        callback=getattr(self.manager,"transition_callback",None)
        self.manager.transition_callback=None
        if callback: callback()

class NightScreen(BaseScreen):
    title="Phase de nuit"
    MANDATORY = ("Voyante", "Cupidon", "Voleur", "Sorcière", "Salvateur", "Joueur de flûte")
    def on_pre_enter(self,*_):
        self.stop_timer()
        self.clear_widgets()
        self.completed=False
        if self.manager.game.pending_hunters:
            self.manager.hunter_return="night"
            self.manager.current="hunter"; return
        if self.manager.night_intro_pending:
            self.manager.night_intro_pending=False
            root=self.make_root()
            root.add_widget(make_label("Phase de nuit",24,dp(100),bold=True))
            self.add_widget(root)
            Clock.schedule_once(lambda *_: self.on_pre_enter(),5)
            return
        root=self.make_root()
        add_pause_button(root, self.pause_game)
        g=self.manager.game
        self.role=g.next_night_role()
        if not self.role:
            self.morning_event=Clock.schedule_once(lambda *_: self.morning(),5)
        else:
            self.manager.narrator.wake(self.role)
            self.manager.audio.play_music("night")
            root.add_widget(make_label(f"{self.role} se réveille.",24,dp(50)))
            if self.role in ROLE_SECONDS:
                self.timer_label=make_label("",18,dp(38)); root.add_widget(self.timer_label)
            self.build_action(root)
            # Pas de bouton de passage pour les rôles à action obligatoire.
            if self.role not in self.MANDATORY:
                root.add_widget(make_button("Passer",self.skip,GREY))
            if self.role in ROLE_SECONDS:
                self.seconds=(g.timer_remaining if g.timer_remaining is not None else ROLE_SECONDS[self.role])
                g.timer_remaining=None
                self.timer_event=Clock.schedule_interval(self.tick,1)
                self.update_timer()
        self.add_widget(root)
    def pause_game(self):
        self.stop_timer(); self.manager.game.paused=True
        role=getattr(self,"role",None)
        if role in ROLE_SECONDS:
            self.manager.game.timer_remaining=max(1,int(getattr(self,"seconds",ROLE_SECONDS[role])))
        else:
            self.manager.game.timer_remaining=None
        night_state={"role":role,
                     "cupid_selection":list(getattr(self,"selected",[])) if role=="Cupidon" else [],
                     "flute_selection":list(getattr(self,"flute_selected",[])) if role=="Joueur de flûte" else []}
        save_current_game(self.manager.game, self.manager.reveal_index, "night", night_state=night_state)
        self.manager.pending_cupid_selection=night_state["cupid_selection"]
        self.manager.pending_flute_selection=night_state["flute_selection"]
        self.manager.pending_night_role=night_state["role"]
        self.manager.pause_return="night"; self.manager.current="pause"
    def build_action(self,root):
        g=self.manager.game
        color=ROLE_COLORS.get(self.role,ACCENT)
        if self.role=="Voleur":
            p=next((p for p in g.players if p.alive and p.role=="Voleur"),None)
            if p:
                root.add_widget(make_label("Choisis l'un des deux rôles disponibles :",17,dp(54)))
                for i, role_name in enumerate(g.center_cards):
                    root.add_widget(make_button(f"{role_name}",lambda x=i:self.thief_pick(p,x),color))
        elif self.role=="Cupidon":
            root.add_widget(make_label("Sélectionne deux joueurs. Appuie une seconde fois pour désélectionner.",16,dp(58)))
            pending = self.manager.pending_cupid_selection if self.manager.pending_night_role == "Cupidon" else []
            self.selected=[n for n in pending if any(p.pseudo == n and p.alive for p in g.players)][:2]
            self.manager.pending_cupid_selection=list(self.selected)
            self.cupid_buttons={}
            scroll,grid=make_scroll()
            for p in g.players:
                b=make_button(p.pseudo,lambda n=p.pseudo:self.toggle_cupid(n),ACCENT,height=dp(46))
                self.cupid_buttons[p.pseudo]=b
                grid.add_widget(b)
            root.add_widget(scroll)
            self.selection_label=make_label(f"{len(self.selected)}/2 sélectionnés",15,dp(34)); root.add_widget(self.selection_label)
            root.add_widget(make_button("Valider les amoureux",self.cupid_validate,color))
            for name,button in self.cupid_buttons.items():
                if name in self.selected:
                    button.fill_color=SELECTED; button._bg_color.rgba=SELECTED; button.color=TEXT
        elif self.role=="Salvateur":
            root.add_widget(make_label("Choisis un joueur à protéger des Loups-Garous cette nuit.",16,dp(52)))
            if g.last_protected:
                root.add_widget(make_label(f"Protégé la nuit dernière : {g.last_protected} — interdit ce soir.",14,dp(32),color=GREY))
            scroll,grid=make_scroll()
            for p in g.living:
                if g.last_protected and p.pseudo == g.last_protected: continue
                grid.add_widget(make_button(f"Protéger {p.pseudo}",lambda n=p.pseudo:self.salvateur_pick(n),color,height=dp(46)))
            root.add_widget(scroll)
        elif self.role=="Joueur de flûte":
            root.add_widget(make_label("Charme deux joueurs. Appuie une seconde fois pour désélectionner.",16,dp(58)))
            pending = self.manager.pending_flute_selection if self.manager.pending_night_role == "Joueur de flûte" else []
            targets=[p.pseudo for p in g.flute_targets()]
            self.flute_selected=[n for n in pending if n in targets][:2]
            self.manager.pending_flute_selection=list(self.flute_selected)
            self.flute_buttons={}
            scroll,grid=make_scroll()
            for p in g.flute_targets():
                b=make_button(p.pseudo,lambda n=p.pseudo:self.toggle_flute(n),color,height=dp(46))
                self.flute_buttons[p.pseudo]=b
                grid.add_widget(b)
            root.add_widget(scroll)
            self.flute_label=make_label(f"{len(self.flute_selected)}/2 charmés",15,dp(34)); root.add_widget(self.flute_label)
            root.add_widget(make_button("Valider les charmes",self.flute_validate,color))
            for name,button in self.flute_buttons.items():
                if name in self.flute_selected:
                    button.fill_color=SELECTED; button._bg_color.rgba=SELECTED; button.color=TEXT
        elif self.role=="Voyante":
            root.add_widget(make_label("Choisis un joueur pour découvrir son rôle.",17,dp(50)))
            self.target_buttons(root,self.seer_pick)
        elif self.role=="Loup-Garou":
            root.add_widget(make_label("Les Loups choisissent une victime.",17,dp(50)))
            self.target_buttons(root,self.wolf_pick,exclude_wolves=True)
        elif self.role=="Sorcière":
            victim=g.wolf_victim
            self.witch_save=False
            self.witch_poison=None
            root.add_widget(make_label("SORCIÈRE — TES POTIONS",21,dp(48),color=ROLE_COLORS["Sorcière"],bold=True))
            root.add_widget(make_label(f"Victime des Loups : {victim or 'personne'}",18,dp(42)))
            root.add_widget(make_label("POTION DE VIE",17,dp(34),color=GREEN,bold=True))
            if g.witch_life and victim:
                self.witch_save_button=make_button(f"Sauver {victim}",self.toggle_witch_save,GREEN)
                root.add_widget(self.witch_save_button)
            else:
                root.add_widget(make_label("Potion de vie indisponible",14,dp(32),color=GREY))
            root.add_widget(make_label("POTION DE MORT",17,dp(34),color=RED,bold=True))
            self.witch_poison_buttons={}
            if g.witch_death:
                scroll,grid=make_scroll()
                for player in g.living:
                    if self.witch_save and player.pseudo == victim:
                        continue
                    b=make_button(f"Éliminer {player.pseudo}",lambda n=player.pseudo:self.toggle_witch_poison(n),RED,height=dp(43))
                    self.witch_poison_buttons[player.pseudo]=b
                    grid.add_widget(b)
                scroll.height=dp(150); scroll.size_hint_y=None
                root.add_widget(scroll)
            else:
                root.add_widget(make_label("Potion de mort déjà utilisée",14,dp(32),color=GREY))
            self.witch_status=make_label("Aucune potion sélectionnée.",15,dp(42),bold=True); root.add_widget(self.witch_status)
            root.add_widget(make_button("Confirmer mes choix",self.confirm_witch,GREEN))
    def target_buttons(self,root,callback,exclude_wolves=False):
        scroll,grid=make_scroll()
        for p in self.manager.game.living:
            if exclude_wolves and p.role=="Loup-Garou":continue
            grid.add_widget(make_button(p.pseudo,lambda n=p.pseudo:callback(n),ROLE_COLORS.get(self.role,ACCENT),height=dp(46)))
        root.add_widget(scroll)
    def tick(self,dt):
        self.seconds-=1; self.update_timer()
        if self.seconds<=0:
            self.stop_timer()
            self.manager.narrator.say(f"Le temps du rôle {self.role} est écoulé.")
            if self.role == "Voleur":
                p=next((p for p in self.manager.game.players if p.alive and p.role=="Voleur"),None)
                if p and self.manager.game.center_cards:
                    import random
                    self.thief_pick(p, random.randrange(len(self.manager.game.center_cards)), automatic=True)
                    return False
            elif self.role == "Cupidon":
                import random
                living=[p.pseudo for p in self.manager.game.living]
                if len(living)>=2:
                    self.selected=random.sample(living,2)
                    self.cupid_validate(automatic=True)
                    return False
            elif self.role == "Joueur de flûte":
                import random
                targets=[p.pseudo for p in self.manager.game.flute_targets()]
                if targets:
                    self.flute_selected=random.sample(targets,min(2,len(targets)))
                    self.flute_validate(automatic=True)
                    return False
            elif self.role == "Voyante":
                self.timer_label.text="Action obligatoire : sélectionne un joueur pour continuer"
                return False
            self.complete()
            return False
    def update_timer(self):
        if hasattr(self,"timer_label"):self.timer_label.text=f"Temps restant : {max(0,self.seconds)} s"
    def stop_timer(self):
        if hasattr(self,"timer_event") and self.timer_event:
            self.timer_event.cancel(); self.timer_event=None
    def complete(self):
        if getattr(self,"completed",False): return
        self.completed=True
        self.stop_timer()
        g=self.manager.game
        flag={"Voleur":"thief_done","Cupidon":"cupid_done","Voyante":"seer_done",
              "Loup-Garou":"wolf_done","Sorcière":"witch_done",
              "Salvateur":"salvateur_done","Joueur de flûte":"flute_done"}.get(self.role)
        if flag:setattr(g,flag,True)
        self.manager.narrator.sleep(self.role)
        if self.role=="Cupidon" and g.lovers:
            self.manager.lover_index=0
            save_current_game(g,len(g.players),"lovers",0)
            self.manager.transition_callback=lambda:setattr(self.manager,"current","lovers")
        else:
            save_current_game(g,len(g.players),"night")
            self.manager.transition_callback=self.manager.next_night_phase
        self.manager.current="transition"
    def show_action_result(self, message):
        self.stop_timer()
        save_current_game(self.manager.game,len(self.manager.game.players),"night")
        self.clear_widgets(); root=self.make_root()
        root.add_widget(make_label(message,23,dp(130),color=ROLE_COLORS.get(self.role,ACCENT),bold=True))
        root.add_widget(make_button("SUIVANT",self.complete,GREEN))
        self.add_widget(root)
    def thief_pick(self,p,i,automatic=False):
        try:
            new=self.manager.game.thief_choose(p.pseudo,i)
            self.manager.game.action_log[-1]["automatic"]=bool(automatic)
            self.show_action_result(f"Ton nouveau rôle est :\n{new}" + ("\nChoix aléatoire (temps écoulé)." if automatic else ""))
        except GameError as e:self.manager.alert(str(e))
    def toggle_cupid(self,n):
        if n in self.selected:self.selected.remove(n)
        elif len(self.selected)<2:self.selected.append(n)
        for name,button in self.cupid_buttons.items():
            button.fill_color=SELECTED if name in self.selected else ACCENT
            button._bg_color.rgba=button.fill_color
            button.color=TEXT if name in self.selected else (1,1,1,1)
        self.selection_label.text=f"{len(self.selected)}/2 sélectionnés"
        self.manager.pending_cupid_selection=list(self.selected)
        self.manager.pending_night_role="Cupidon"
        save_current_game(self.manager.game, self.manager.reveal_index, "night",
                          night_state={"role":"Cupidon", "cupid_selection":list(self.selected)})
    def cupid_validate(self,automatic=False):
        if len(self.selected)!=2:return self.manager.alert("Sélectionne exactement deux joueurs.")
        try:
            self.manager.game.cupid_choose(*self.selected)
            self.manager.game.action_log[-1]["automatic"]=bool(automatic)
            self.manager.pending_cupid_selection=[]; self.manager.pending_night_role=None
            suffix="\nCouple choisi au hasard (temps écoulé)." if automatic else ""
            self.show_action_result(f"Les amoureux sont :\n{self.selected[0]} et {self.selected[1]}{suffix}")
        except GameError as e:self.manager.alert(str(e))
    def salvateur_pick(self,n):
        try:
            self.manager.game.salvateur_protect(n)
            self.manager.narrator.protect_result(n)
            self.show_action_result(f"{n} est protégé cette nuit.\nLes Loups-Garous ne peuvent pas le tuer.")
        except GameError as e:self.manager.alert(str(e))
    def toggle_flute(self,n):
        if n in self.flute_selected:self.flute_selected.remove(n)
        elif len(self.flute_selected)<2:self.flute_selected.append(n)
        for name,button in self.flute_buttons.items():
            button.fill_color=SELECTED if name in self.flute_selected else ROLE_COLORS.get("Joueur de flûte",ACCENT)
            button._bg_color.rgba=button.fill_color
            button.color=TEXT if name in self.flute_selected else (1,1,1,1)
        self.flute_label.text=f"{len(self.flute_selected)}/2 charmés"
        self.manager.pending_flute_selection=list(self.flute_selected)
        self.manager.pending_night_role="Joueur de flûte"
        save_current_game(self.manager.game, self.manager.reveal_index, "night",
                          night_state={"role":"Joueur de flûte", "flute_selection":list(self.flute_selected)})
    def flute_validate(self,automatic=False):
        available=len(self.manager.game.flute_targets())
        needed=min(2,available)
        if len(self.flute_selected)!=needed:
            return self.manager.alert(f"Sélectionne exactement {needed} joueur(s) à charmer.")
        try:
            picks=list(self.flute_selected)
            charmed=self.manager.game.flute_choose(picks[0], picks[1] if len(picks)>1 else None)
            self.manager.game.action_log[-1]["automatic"]=bool(automatic)
            self.manager.pending_flute_selection=[]; self.manager.pending_night_role=None
            self.manager.narrator.charm_result(charmed)
            suffix="\nChoix aléatoire (temps écoulé)." if automatic else ""
            self.show_action_result("Joueurs charmés :\n" + " et ".join(charmed) + suffix)
        except GameError as e:self.manager.alert(str(e))
    def seer_pick(self,n):
        try:
            role=self.manager.game.seer_reveal(n)
            self.manager.alert(f"Information privée — rôle de {n} : {role}", self.complete)
        except GameError as e:self.manager.alert(str(e))
    def wolf_pick(self,n):
        # Toute élimination passe par une confirmation « Éliminer <nom> ? ».
        confirm_elimination(n, lambda: self.wolf_confirm(n))
    def wolf_confirm(self,n):
        try:self.manager.game.wolves_choose(n);self.complete()
        except GameError as e:self.manager.alert(str(e))
    def toggle_witch_save(self):
        self.witch_save=not self.witch_save
        if self.witch_save and self.witch_poison == self.manager.game.wolf_victim:
            self.witch_poison=None
            for player,button in self.witch_poison_buttons.items():
                button.fill_color=ROLE_COLORS["Sorcière"]
                button._bg_color.rgba=button.fill_color
                button.color=(1,1,1,1)
        self.witch_save_button.fill_color=SELECTED if self.witch_save else ROLE_COLORS["Sorcière"]
        self.witch_save_button._bg_color.rgba=self.witch_save_button.fill_color
        self.witch_save_button.color=TEXT if self.witch_save else (1,1,1,1)
        self.refresh_witch_status()
    def toggle_witch_poison(self,name):
        if self.witch_save and name == self.manager.game.wolf_victim:
            return self.manager.alert("Tu as choisi de sauver cette personne : tu ne peux pas aussi l'empoisonner.")
        self.witch_poison=None if self.witch_poison==name else name
        for player,button in self.witch_poison_buttons.items():
            button.fill_color=SELECTED if player==self.witch_poison else ROLE_COLORS["Sorcière"]
            button._bg_color.rgba=button.fill_color
            button.color=TEXT if player==self.witch_poison else (1,1,1,1)
        self.refresh_witch_status()
    def refresh_witch_status(self):
        parts=[]
        if self.witch_save:parts.append("sauver la victime")
        if self.witch_poison:parts.append("éliminer "+self.witch_poison)
        self.witch_status.text="Actions : "+(" et ".join(parts) if parts else "aucune")
    def confirm_witch(self):
        poison=self.witch_poison
        save=self.witch_save
        if poison:
            confirm_elimination(poison, lambda: self.witch_action(save=save, poison=poison))
        else:
            self.witch_action(save=save, poison=None)
    def witch_action(self,save=False,poison=None):
        try:self.manager.game.witch_act(save,poison);self.complete()
        except GameError as e:self.manager.alert(str(e))
    def skip(self):self.complete()
    def morning(self):
        self.stop_timer()
        deaths=self.manager.game.finish_night()
        self.manager.morning_deaths=deaths
        self.manager.narrator.morning(deaths, self.manager.game)
        save_current_game(self.manager.game)
        if self.manager.game.pending_hunters:
            self.manager.hunter_return="day"; self.manager.current="hunter"
        elif self.manager.game.winner:
            self.manager.audio.stop_music(); self.manager.audio.sfx("victory")
            self.manager.current="victory"
        else:self.manager.current="day"

class HunterScreen(BaseScreen):
    title="Dernier tir du Chasseur"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root(); g=self.manager.game
        add_pause_button(root, self.pause_game)
        if not g.pending_hunters:
            destination=getattr(self.manager,"hunter_return","day")
            if destination=="after_vote":
                if g.winner:self.manager.current="victory"
                else:self.manager.get_screen("day").start_next_night()
            elif g.winner:
                self.manager.current="victory"
            else:self.manager.current=destination
            return
        self.hunter=g.pending_hunters[0]
        if getattr(self.manager,"hunter_return","day") == "night":
            self.manager.narrator.say("Le village se réveille.")
        root.add_widget(make_label(f"{self.hunter} était Chasseur.",22,dp(58)))
        self.manager.narrator.hunter_prompt()
        root.add_widget(make_label("Choisis un joueur vivant à éliminer.",17,dp(48)))
        scroll,grid=make_scroll()
        for p in g.living:
            if p.pseudo!=self.hunter:grid.add_widget(make_button(p.pseudo,lambda n=p.pseudo:self.shoot(n),RED,height=dp(48)))
        root.add_widget(scroll)
        root.add_widget(make_button("Ne pas tirer",self.no_shot,GREY))
        self.add_widget(root)
    def pause_game(self):
        save_current_game(self.manager.game,stage="hunter")
        self.manager.pause_return="hunter"
        self.manager.current="pause"
    def shoot(self,n):
        confirm_elimination(n, lambda: self.shoot_confirm(n))
    def shoot_confirm(self,n):
        try:
            g=self.manager.game
            before=set(g.deaths)
            g.resolve_hunter(self.hunter,n)
            self.manager.narrator.hunter_done()
            save_current_game(g)
            newly_dead=[p.pseudo for p in g.players if p.pseudo in g.deaths and p.pseudo not in before]
            if self.manager.hunter_return=="day":
                self.manager.morning_deaths=list(dict.fromkeys(g.deaths))
            details=[f"{name} — {g.player(name).role}" for name in newly_dead]
            self.manager.alert("Élimination du Chasseur :\n"+"\n".join(details),lambda:self.on_pre_enter())
        except GameError as e:self.manager.alert(str(e))
    def no_shot(self):
        self.manager.game.pending_hunters.remove(self.hunter)
        save_current_game(self.manager.game)
        self.on_pre_enter()

class DayScreen(BaseScreen):
    title="Le village se réveille"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root(); g=self.manager.game
        self.manager.audio.play_music("day")
        self.manager.narrator.village_wakes()
        deaths=self.manager.morning_deaths
        add_pause_button(root, self.pause_game)
        if deaths:
            root.add_widget(make_label("ÉLIMINATIONS DE LA NUIT",19,dp(42),bold=True))
            for name in deaths:
                dead_player=g.player(name)
                camp = player_camp(dead_player, g.lovers)
                root.add_widget(make_label(f"{name} — {dead_player.role} ({camp})",18,dp(32),
                                           color=team_color(dead_player.role, dead_player.pseudo in (g.lovers or ())),bold=True))
        else:root.add_widget(make_label("Aucun mort cette nuit.",18,dp(55)))
        if g.winner:
            self.manager.narrator.announce_winner(g.winner)
            self.manager.audio.stop_music(); self.manager.audio.sfx("victory")
            self.manager.current="victory"
            return
        else:
            self.manager.narrator.vote_start()
            root.add_widget(make_label("Vote du village : un seul joueur peut être éliminé.",17,dp(55)))
            scroll,grid=make_scroll()
            for p in g.living:grid.add_widget(make_button(p.pseudo,lambda n=p.pseudo:self.vote(n),ACCENT,height=dp(46)))
            root.add_widget(scroll)
        root.add_widget(make_button("Voir tous les joueurs éliminés",self.show_dead,GREY,dp(48)))
        self.add_widget(root)
    def pause_game(self):
        self.manager.game.paused=True; save_current_game(self.manager.game,stage="day"); self.manager.pause_return="day"; self.manager.current="pause"
    def show_dead(self):
        dead=[p for p in self.manager.game.players if not p.alive]
        content=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(8))
        scroll,grid=make_scroll()
        if not dead:
            grid.add_widget(make_label("Aucun joueur éliminé.",17,dp(42)))
        for player in dead:
            camp = player_camp(player, self.manager.game.lovers)
            grid.add_widget(make_label(f"{player.pseudo} — {player.role} ({camp})",17,dp(36),
                                       color=team_color(player.role, player.pseudo in (self.manager.game.lovers or ())),bold=True))
        content.add_widget(scroll)
        pop=Popup(title="Joueurs éliminés",content=content,size_hint=(.9,.75),
                  background="",background_color=((0,0,0,1) if profiles.get_setting("dark_mode",False) else (1,1,1,1)),title_color=TEXT,
                  separator_color=TEXT,title_size=sp(20))
        content.add_widget(make_button("Fermer",pop.dismiss,GREY,dp(48)))
        pop.open()
    def vote(self,n):
        # Toute élimination passe par une confirmation « Éliminer <nom> ? ».
        confirm_elimination(n, lambda: self.vote_confirm(n),
                            f"Le village élimine {n}. Confirmer le vote ?")
    def vote_confirm(self,n):
        try:
            g=self.manager.game
            g.vote(n)
            eliminated=[n]
            if g.lovers and n in g.lovers:
                other=next(x for x in g.lovers if x!=n)
                if not g.player(other).alive:eliminated.append(other)
            details=[f"{name} — {g.player(name).role}" for name in dict.fromkeys(eliminated)]
            message="Vote terminé.\n"+"\n".join(details)
            self.manager.narrator.vote_end()
            for dead_name in dict.fromkeys(eliminated):
                self.manager.narrator.announce_role(dead_name,g.player(dead_name).role)
            save_current_game(g)
            if g.winner:self.manager.morning_deaths=eliminated
            def continue_after_reveal():
                if g.pending_hunters:
                    self.manager.hunter_return="after_vote"; self.manager.current="hunter"
                elif g.winner:
                    self.manager.audio.stop_music(); self.manager.audio.sfx("victory")
                    self.manager.current="victory"
                else:
                    self.start_next_night()
            self.manager.alert(message, continue_after_reveal)
        except GameError as e:self.manager.alert(str(e))
    def start_next_night(self):
        self.manager.game.next_day(); save_current_game(self.manager.game)
        self.manager.morning_deaths=[]; self.manager.night_intro_pending=True
        self.manager.narrator.night_start()
        self.manager.audio.play_music("night")
        self.manager.current="night"
    def finish(self):
        game=self.manager.game
        if getattr(game,"_statistics_recorded",False):
            clear_current_game(); self.manager.current="home"; return
        record_game(game)
        game._statistics_recorded=True
        try:
            profiles.configure()
            archived=[]
            lovers=set(game.lovers or ())
            for p in game.players:
                camp=player_camp(p, lovers)
                won=(camp==game.winner) or (camp=="Couple" and game.winner=="Amoureux")
                if p.pseudo in lovers:
                    points=COUPLE_POINTS[0] if won else COUPLE_POINTS[1]
                else:
                    points=ROLE_POINTS.get(p.role,ROLE_POINTS["Villageois"])[0 if won else 1]
                archived.append({"id":p.id,"role":p.role,"won":won,"points":points,"journal":game.action_log})
            profiles.save_match(getattr(self.manager,"active_group_id",None),game.winner,archived,
                {"players":[p.to_dict() for p in game.players],
                 "lovers":[p.id for p in game.players if p.pseudo in lovers],
                 "deaths":game.deaths,"journal":game.action_log})
        except Exception as e: print("Archive joueurs non enregistrée:",e)
        clear_current_game(); self.manager.current="home"

class VictoryScreen(BaseScreen):
    title="Fin de partie"
    def on_pre_enter(self,*_):
        self.clear_widgets(); g=self.manager.game; winner=g.winner or "Village"
        if winner=="Loups-Garous": bg=(0.12,0.025,0.035,1); accent=(0.96,0.48,0.40,1); image_path=os.path.join(os.path.dirname(__file__),'assets','victory_wolves.png')
        elif winner=="Amoureux": bg=(0.96,0.72,0.83,1); accent=(0.72,0.18,0.40,1); image_path=os.path.join(os.path.dirname(__file__),'assets','victory_village.png')
        elif winner=="Joueur de flûte": bg=(0.10,0.05,0.16,1); accent=(0.78,0.62,0.98,1); image_path=os.path.join(os.path.dirname(__file__),'assets','victory_village.png')
        else: bg=(0.035,0.16,0.105,1); accent=(0.65,0.91,0.62,1); image_path=os.path.join(os.path.dirname(__file__),'assets','victory_village.png')
        if profiles.get_setting("dark_mode",False): bg=(0,0,0,1)
        root=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(6))
        with root.canvas.before:
            Color(*bg); root._background=Rectangle(pos=root.pos,size=root.size)
        root.bind(pos=lambda w,*_:setattr(w._background,'pos',w.pos),size=lambda w,*_:setattr(w._background,'size',w.size))
        scroll=ScrollView(do_scroll_x=False)
        content=BoxLayout(orientation='vertical',size_hint_y=None,spacing=dp(6),padding=(0,0,0,dp(8)))
        content.bind(minimum_height=content.setter('height'))
        if os.path.isfile(image_path):
            content.add_widget(Image(source=image_path,size_hint_y=None,height=dp(150),fit_mode="contain"))
        content.add_widget(make_label("VICTOIRE",28,dp(48),color=(1,0.90,0.62,1),bold=True))
        content.add_widget(make_label(winner.upper(),23,dp(42),color=(1,1,1,1),bold=True))
        lovers=set(g.lovers or ()); winners=[]; losers=[]
        for player in g.players:
            camp=player_camp(player, lovers)
            won=(camp==winner) or (camp=="Couple" and winner=="Amoureux")
            (winners if won else losers).append(player)
        content.add_widget(make_label("GAGNANTS",18,dp(30),color=accent,bold=True))
        for player in winners:
            is_couple=player.pseudo in lovers; role_text=player.role
            if getattr(player,'initial_role',None)=="Voleur" and player.role!="Voleur": role_text += " (Voleur)"
            camp = player_camp(player, lovers)
            color=(1,0.60,0.82,1) if is_couple else (GREEN if camp=="Village" else (RED if camp=="Loups-Garous" else CAMP_COLORS["Solitaire"]))
            content.add_widget(make_label(f"{player.pseudo} — {role_text} ({camp})",16,dp(32),color=color,bold=True))
        content.add_widget(make_label("PERDANTS",18,dp(30),color=(1,0.67,0.67,1),bold=True))
        for camp_name in ("Loups-Garous", "Solitaire", "Couple", "Village"):
            camp_players=[p for p in losers if player_camp(p, lovers)==camp_name]
            if camp_players:
                content.add_widget(make_label(camp_name.upper(),16,dp(28),color=(1,0.60,0.82,1) if camp_name=="Couple" else (RED if camp_name=="Loups-Garous" else (CAMP_COLORS["Solitaire"] if camp_name=="Solitaire" else accent)),bold=True))
            for player in camp_players:
                role_text=player.role
                if getattr(player,'initial_role',None)=="Voleur" and player.role!="Voleur": role_text += " (Voleur)"
                color=(1,0.60,0.82,1) if camp_name=="Couple" else (RED if camp_name=="Loups-Garous" else (CAMP_COLORS["Solitaire"] if camp_name=="Solitaire" else GREEN))
                content.add_widget(make_label(f"{player.pseudo} — {role_text} ({camp_name})",15,dp(30),color=color,bold=True))
        scroll.add_widget(content); root.add_widget(scroll)
        root.add_widget(make_button("Terminer et enregistrer la partie",self.finish,accent,dp(50)))
        self.add_widget(root)
    def finish(self): self.manager.get_screen("day").finish()

class StatsScreen(BaseScreen):
    title="Statistiques & classement"
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        root.add_widget(make_label("Barème fixe selon la difficulté de chaque rôle",15,dp(42)))
        score_lines=[f"{role} : victoire +{win} / défaite {loss}" for role,(win,loss) in ROLE_POINTS.items()]
        root.add_widget(make_label("\n".join(score_lines),12,dp(24*len(score_lines))))
        scroll,grid=make_scroll()
        for rank,(name,stats) in enumerate(leaderboard(),1):
            grid.add_widget(make_label(
                f"{rank}. {name} — {stats.get('points',0)} pts | {stats.get('wins',0)} V | "
                f"{stats.get('losses',0)} D | {stats.get('deaths',0)} morts | "
                f"{stats.get('games',0)} parties",13,dp(40)))
        root.add_widget(make_label("Classement historique (pseudo)",17,dp(32))); root.add_widget(scroll)
        root.add_widget(make_label("Classement global des joueurs enregistrés",17,dp(40)))
        global_rows=profiles.global_leaderboard()
        for i,row in enumerate(global_rows[:10],1):
            root.add_widget(make_label(f"{i}. {row['name']} — {row['points']} pts | {row['wins']}/{row['games']} victoires",13,dp(34)))
        root.add_widget(make_button("← Retour",lambda:self.back(),GREY,dp(48)))
        self.add_widget(root)
    def file_popup(self,mode):
        content=BoxLayout(orientation="vertical",padding=dp(8),spacing=dp(7))
        chooser=FileChooserListView(path=App.get_running_app().user_data_dir,
                                    filters=["*.json"],size_hint_y=.85)
        content.add_widget(chooser)
        popup=Popup(title="Choisir un fichier JSON",content=content,size_hint=(.95,.85))
        def execute():
            if not chooser.selection:return self.manager.alert("Sélectionne un fichier.")
            path=chooser.selection[0]
            try:
                if mode=="import":
                    import_stats(path); self.manager.alert("Statistiques importées.")
                    popup.dismiss(); self.on_pre_enter()
                else:
                    export_stats(path); self.manager.alert("Export terminé : "+path); popup.dismiss()
            except Exception as e:self.manager.alert("Opération impossible : "+str(e))
        content.add_widget(make_button("Valider",execute,GREEN,dp(48)))
        content.add_widget(make_button("Annuler",popup.dismiss,GREY,dp(42)))
        popup.open()
    def export_popup(self):
        content=BoxLayout(orientation="vertical",padding=dp(8),spacing=dp(7))
        chooser=FileChooserListView(path=App.get_running_app().user_data_dir,
                                    dirselect=True,size_hint_y=.85)
        content.add_widget(chooser)
        popup=Popup(title="Choisir le dossier d'export",content=content,size_hint=(.95,.85))
        def execute():
            folder=chooser.selection[0] if chooser.selection else chooser.path
            if not os.path.isdir(folder):
                return self.manager.alert("Sélectionne un dossier.")
            destination=os.path.join(folder,"loup_garou_stats_export.json")
            try:
                export_stats(destination)
                popup.dismiss()
                self.manager.alert("Export créé :\\n"+destination)
            except Exception as e:
                self.manager.alert("Export impossible : "+str(e))
        content.add_widget(make_button("Exporter ici",execute,GREEN,dp(48)))
        content.add_widget(make_button("Annuler",popup.dismiss,GREY,dp(42)))
        popup.open()
    def import_popup(self):self.file_popup("import")


class PlayersScreen(BaseScreen):
    title="Joueurs enregistrés"
    def on_pre_enter(self,*_):
        profiles.configure(); self.clear_widgets(); root=self.make_root()
        scroll,grid=make_scroll()
        for p in profiles.players():
            row=BoxLayout(size_hint_y=None,height=dp(62),spacing=dp(6))
            row.add_widget(make_label(f"{p['name']}  •  {p['color']}",14))
            row.add_widget(make_button("Stats",lambda x=p:self.details(x),height=dp(48)))
            row.add_widget(make_button("Modifier",lambda x=p:self.edit(x),height=dp(48)))
            row.add_widget(make_button("Supprimer",lambda x=p:self.delete_player(x),RED,dp(48)))
            grid.add_widget(row)
        root.add_widget(scroll)
        root.add_widget(make_button("+ Créer un joueur",self.create,GREEN))
        root.add_widget(make_button("← Retour",lambda:self.back(),GREY,dp(48)))
        self.add_widget(root)
    def delete_player(self,p):
        box=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(8))
        box.add_widget(make_label(
            f"Supprimer définitivement le joueur {p['name']} ?\n"
            "Sa fiche, ses statistiques personnelles et son association aux groupes seront supprimées. "
            "Les parties archivées resteront dans l'historique, mais ses lignes de statistiques seront retirées.",
            15,dp(115)))
        pop=Popup(title="Supprimer ce joueur ?",content=box,size_hint=(.9,.48))
        style_confirmation_popup(pop)
        def confirm():
            try:
                profiles.delete_player(p["id"])
                pop.dismiss()
                self.on_pre_enter()
            except Exception as e:
                self.manager.alert("Suppression impossible : "+str(e))
        box.add_widget(make_button("Supprimer définitivement",confirm,RED,dp(48)))
        box.add_widget(make_button("Annuler",pop.dismiss,GREY,dp(44)))
        pop.open()
    def details(self,p):
        st=profiles.player_stats(p["id"])
        couple=profiles.couple_stats(p["id"])
        history="\n".join(f"{x['date'][:10]} : {x['points']:+d} pts" for x in st["points_history"][-5:]) or "Aucun historique de points"
        self.manager.alert(f"{p['name']}\nParties : {st['games']} | Victoires : {st['wins']} | Défaites : {st['losses']}\nTaux de victoire : {st['win_rate']} %\nPoints : {st['points']}\nMeilleure série : {st['best_streak']}\nRôles : {st['roles']}\nCouple : {couple['games']} parties, {couple['wins']} victoires\nDerniers points :\n{history}")
    def create(self): self.edit(None)
    def edit(self,p):
        outer=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(8))
        name=TextInput(text=p['name'] if p else '',hint_text='Pseudo',multiline=False,size_hint_y=None,height=dp(52)); outer.add_widget(name)
        colors=['#355D82','#A34343','#39734D','#875A9C','#C18B35','#398D91']
        selected=[p['color'] if p else colors[0]]
        def rgb(value): return tuple(int(value[i:i+2],16)/255 for i in (1,3,5))+(1,)
        preview=make_button((name.text[:1].upper() or '?'),lambda:None,rgb(selected[0]),dp(58))
        preview.disabled=True; preview.font_size=sp(25); outer.add_widget(preview)
        name.bind(text=lambda _w,v:setattr(preview,'text',(v[:1].upper() or '?')))
        scroll,grid=make_scroll()
        for color in colors:
            def choose(c=color):
                selected[0]=c; preview.fill_color=rgb(c); preview._bg_color.rgba=rgb(c)
                preview.color=(1,1,1,1)
            grid.add_widget(make_button('Couleur '+color,choose,rgb(color),dp(42)))
        outer.add_widget(scroll)
        popup=Popup(title='Fiche joueur',content=outer,size_hint=(.88,.86))
        actions=BoxLayout(size_hint_y=None,height=dp(48),spacing=dp(8))
        def save():
            try:
                if p: profiles.update_player(p['id'],name.text,color=selected[0])
                else: profiles.add_player(name.text,color=selected[0])
                popup.dismiss(); self.on_pre_enter()
            except Exception as e:self.manager.alert(str(e))
        actions.add_widget(make_button('Enregistrer',save,GREEN,dp(44)))
        actions.add_widget(make_button('Annuler',popup.dismiss,GREY,dp(44)))
        outer.add_widget(actions); popup.open()

class HistoryScreen(BaseScreen):
    title="Historique des parties"
    def on_pre_enter(self,*_):
        profiles.configure(); self.clear_widgets(); root=self.make_root(); scroll,grid=make_scroll()
        items=profiles.history()
        if not items: grid.add_widget(make_label('Aucune partie archivée.'))
        group_names={g['id']:g['name'] for g in profiles.groups()}
        for item in items:
            try:
                date_obj=datetime.fromisoformat(item['date'])
                date_text=date_obj.strftime('%d/%m/%Y')
            except Exception:
                date_text=item.get('date','')[:10]
            group_name=group_names.get(item.get('group_id'),'')
            summary=f"{date_text} — Victoire : {item['winner']}" + (f"\n{group_name}" if group_name else '')
            line=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(72),spacing=dp(6))
            line.add_widget(make_button(summary,lambda x=item:self.show_match(x),ACCENT,dp(72)))
            delete_btn=make_button("×",lambda x=item:self.delete_match(x),RED,dp(72))
            delete_btn.size_hint_x=None; delete_btn.width=dp(136)
            delete_btn.font_size=sp(30)
            line.add_widget(delete_btn)
            grid.add_widget(line)
        root.add_widget(scroll); root.add_widget(make_button('Retour',lambda:self.back(),GREY,dp(48))); self.add_widget(root)
    def delete_match(self,item):
        box=BoxLayout(orientation="vertical",padding=dp(12),spacing=dp(8))
        box.add_widget(make_label("Supprimer cette partie de l'historique et de ses points ?",16,dp(70)))
        pop=Popup(title="Confirmer la suppression",content=box,size_hint=(.9,.42))
        style_confirmation_popup(pop)
        def confirm():
            profiles.delete_match(item["id"])
            pop.dismiss()
            self.on_pre_enter()
        box.add_widget(make_button("Supprimer définitivement",confirm,RED))
        box.add_widget(make_button("Annuler",pop.dismiss,GREY))
        pop.open()
    def show_match(self,item):
        d=item.get('details',{})
        roles='\n'.join(f"{p.get('name','?')} — {p.get('role','?')}" for p in item.get('players',[]))
        lovers=d.get('lovers') or []
        id_to_name={x.get('player_id'):x.get('name','?') for x in item.get('players',[])}
        couple_names=[id_to_name.get(x,x) for x in lovers]
        couple='Couple : '+(' et '.join(couple_names) if couple_names else 'aucun')
        deaths='Éliminations : '+(', '.join(d.get('deaths',[])) or 'aucune')
        def fmt_value(value):
            if isinstance(value,(list,tuple)): return ' et '.join(str(v) for v in value)
            if value is None: return '—'
            return str(value)
        lines=[]
        for a in d.get('journal',[]):
            detail=a.get('player') or a.get('target') or a.get('couple') or a.get('charmed') or a.get('result') or ''
            result=a.get('result')
            suffix=f" → {result}" if result and result != detail else ''
            lines.append(f"Nuit {a.get('night','?')} — {a.get('action','Action')} : {fmt_value(detail)}{suffix}")
        journal='\n'.join(lines) or 'Aucune action enregistrée.'
        # Récapitulatif long : contenu défilant avec un bouton Fermer toujours accessible.
        box=BoxLayout(orientation='vertical',padding=dp(12),spacing=dp(8))
        scroll,grid=make_scroll()
        for heading, body in ((f"Victoire : {item.get('winner')}", ''), ('RÔLES', roles), ('COUPLE', couple), ('ÉLIMINATIONS', deaths), ('JOURNAL', journal)):
            grid.add_widget(make_label(heading,18,dp(34),bold=True))
            if body:
                grid.add_widget(make_label(body,15,dp(max(40, 28*len(body.splitlines())))))
        box.add_widget(scroll)
        surface=(0,0,0,1) if profiles.get_setting("dark_mode",False) else (1,1,1,1)
        pop=Popup(title='Récapitulatif de la partie',content=box,size_hint=(.92,.88),
                  background='',background_color=surface,title_color=TEXT,
                  separator_color=TEXT,title_size=sp(19))
        box.add_widget(make_button('Fermer',pop.dismiss,GREY,dp(48)))
        pop.open()

class SettingsScreen(BaseScreen):
    title="Paramètres"
    def on_pre_enter(self,*_):
        profiles.configure(); self.clear_widgets(); root=self.make_root()
        topbar=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(42),spacing=dp(6))
        topbar.add_widget(Widget())
        dark=bool(profiles.get_setting("dark_mode",False))
        mode=ModeIconButton(icon=("sun" if dark else "moon"),size_hint=(None,None),size=(dp(44),dp(40)),
                            fill_color=((0.40,0.43,0.48,1) if dark else (1,1,1,1)))
        mode.bind(on_release=lambda *_:self.toggle_theme()); topbar.add_widget(mode)
        root.add_widget(topbar,index=0)
        scroll=ScrollView(do_scroll_x=False)
        content=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(8),padding=(0,dp(4)))
        content.bind(minimum_height=content.setter("height"))
        content.add_widget(make_label("Audio",19,dp(46),bold=True))
        music_on=profiles.get_setting("music_enabled",True)
        sfx_on=profiles.get_setting("sfx_enabled",True)
        voice_on=profiles.get_setting("voice",True)
        content.add_widget(make_button("Musique : "+("activée" if music_on else "désactivée"),lambda:self.toggle_audio("music"),GREEN if music_on else GREY))
        content.add_widget(make_label("Volume musique",15,dp(30)))
        music_slider=Slider(min=0,max=1,value=float(profiles.get_setting("music_volume",0.35)),size_hint_y=None,height=dp(42))
        music_slider.bind(value=lambda _w,v:self.manager.audio.set_music_volume(v)); content.add_widget(music_slider)
        theme=profiles.get_setting("music_theme","") or "automatique"
        content.add_widget(make_button("Thème musical : "+theme,self.choose_theme,ACCENT))
        content.add_widget(make_button("Effets sonores : "+("activés" if sfx_on else "désactivés"),lambda:self.toggle_audio("sfx"),GREEN if sfx_on else GREY))
        content.add_widget(make_label("Volume effets sonores",15,dp(30)))
        sfx_slider=Slider(min=0,max=1,value=float(profiles.get_setting("sfx_volume",0.8)),size_hint_y=None,height=dp(42))
        sfx_slider.bind(value=lambda _w,v:self.manager.audio.set_sfx_volume(v)); content.add_widget(sfx_slider)
        content.add_widget(make_button("Voix de narration : "+("activée" if voice_on else "désactivée"),self.toggle_voice,GREEN if voice_on else GREY))

        # Volume et vitesse de la voix du narrateur (0 à 100 %).
        volume_value=make_label("",14,dp(28))
        volume=int(profiles.get_setting("narrator_volume",100))
        content.add_widget(make_label("Volume narration",15,dp(30)))
        volume_slider=Slider(min=0,max=100,value=volume,size_hint_y=None,height=dp(42))
        volume_value.text=f"{volume} %"
        def change_volume(_w,v):
            value=int(round(v))
            profiles.set_setting("narrator_volume",value)
            volume_value.text=f"{value} %"
            self.manager.narrator.apply_settings()
        volume_slider.bind(value=change_volume)
        content.add_widget(volume_slider); content.add_widget(volume_value)

        speed_value=make_label("",14,dp(28))
        speed=int(profiles.get_setting("narrator_speed",55))
        content.add_widget(make_label("Vitesse de lecture de la voix",15,dp(30)))
        speed_slider=Slider(min=0,max=100,value=speed,size_hint_y=None,height=dp(42))
        speed_value.text=f"{speed} %"
        def change_speed(_w,v):
            value=int(round(v))
            profiles.set_setting("narrator_speed",value)
            speed_value.text=f"{value} %"
            self.manager.narrator.apply_settings()
        speed_slider.bind(value=change_speed)
        content.add_widget(speed_slider); content.add_widget(speed_value)

        content.add_widget(make_label("Statistiques",19,dp(44),bold=True))
        content.add_widget(make_button("Exporter les statistiques",lambda:self.manager.get_screen("stats").export_popup()))
        content.add_widget(make_button("Importer des statistiques",lambda:self.manager.get_screen("stats").import_popup()))
        content.add_widget(make_label("Sauvegarde et données",19,dp(44),bold=True))
        content.add_widget(make_button('Réinitialiser toutes les statistiques',self.confirm_reset,RED))
        content.add_widget(make_button('Sauvegarder la base de données',self.backup,GREEN))
        content.add_widget(make_button('Restaurer une sauvegarde',self.restore,GREY))
        scroll.add_widget(content); root.add_widget(scroll)
        root.add_widget(make_button('Retour',lambda:setattr(self.manager,"current",getattr(self.manager,"settings_return","home")),GREY,dp(48)))
        self.add_widget(root)
    def choose_theme(self):
        themes=self.manager.audio.list_themes()
        content=BoxLayout(orientation="vertical",padding=dp(10),spacing=dp(6))
        scroll,grid=make_scroll()
        current=profiles.get_setting("music_theme","")
        popup=Popup(title="Thème musical",content=content,size_hint=(.92,.8))
        style_confirmation_popup(popup)
        def pick(name):
            self.manager.audio.set_music_theme(name)
            popup.dismiss(); self.on_pre_enter()
        grid.add_widget(make_button("Automatique (premier fichier trouvé)",lambda:pick(""),GREEN if not current else GREY))
        for name in themes:
            grid.add_widget(make_button(name,lambda n=name:pick(n),GREEN if name==current else ACCENT))
        if not themes:
            grid.add_widget(make_label("Aucun fichier .mp3 trouvé dans assets/audio/.",15,dp(70)))
            grid.add_widget(make_label("Ajoute des musiques puis relance l'application.",14,dp(50)))
        content.add_widget(scroll)
        content.add_widget(make_button("Fermer",popup.dismiss,GREY,dp(48)))
        popup.open()
    def toggle_theme(self):
        new_dark = not bool(profiles.get_setting("dark_mode", False))
        profiles.set_setting("dark_mode", new_dark)
        global BG, TEXT, DARK_MODE
        DARK_MODE = new_dark
        if DARK_MODE:
            BG = (0, 0, 0, 1)
            TEXT = (1, 1, 1, 1)
        else:
            BG = (0.96, 0.97, 0.99, 1)
            TEXT = (0.10, 0.12, 0.16, 1)

        from kivy.core.window import Window
        Window.clearcolor = BG
        self.on_pre_enter()

    def toggle_voice(self):
        profiles.set_setting("voice", not profiles.get_setting("voice",True))
        self.on_pre_enter()
    def toggle_audio(self, kind):
        if kind == "music":
            enabled=not profiles.get_setting("music_enabled",True)
            self.manager.audio.set_music_enabled(enabled)
        else:
            enabled=not profiles.get_setting("sfx_enabled",True)
            self.manager.audio.set_sfx_enabled(enabled)
        self.on_pre_enter()
    def confirm_reset(self):
        box=BoxLayout(orientation='vertical',padding=dp(12),spacing=dp(10)); box.add_widget(make_label('Supprimer toutes les statistiques et historiques ? Les joueurs et groupes seront conservés.',16,dp(90)))
        pop=Popup(title='Confirmation obligatoire',content=box,size_hint=(.9,.48))
        style_confirmation_popup(pop)
        box.add_widget(make_button('Oui, supprimer',lambda:(profiles.reset_all_stats(),pop.dismiss(),self.manager.alert('Statistiques réinitialisées.')),RED)); box.add_widget(make_button('Annuler',pop.dismiss,GREY)); pop.open()
    def backup(self):
        path=os.path.join(App.get_running_app().user_data_dir,'loup_garou_backup.sqlite3')
        profiles.backup(path); self.manager.alert('Sauvegarde créée : '+path)
    def restore(self):
        box=BoxLayout(orientation="vertical",padding=dp(8),spacing=dp(8)); chooser=FileChooserListView(path=App.get_running_app().user_data_dir,filters=["*.sqlite3","*.db"]); box.add_widget(chooser)
        pop=Popup(title="Restaurer une sauvegarde",content=box,size_hint=(.95,.85))
        def go():
            if not chooser.selection:return self.manager.alert("Sélectionne un fichier.")
            try: profiles.restore_backup(chooser.selection[0]); pop.dismiss(); self.manager.alert("Sauvegarde restaurée.")
            except Exception as e:self.manager.alert("Restauration impossible : "+str(e))
        box.add_widget(make_button("Restaurer",go,GREEN)); box.add_widget(make_button("Annuler",pop.dismiss,GREY)); pop.open()

class PauseScreen(BaseScreen):
    title='Partie en pause'
    def on_pre_enter(self,*_):
        self.clear_widgets(); root=self.make_root()
        topbar=BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(40), spacing=dp(4))
        gear=GearIconButton(size_hint=(None,None), size=(dp(34),dp(34)),
                            fill_color=((1,1,1,1) if profiles.get_setting("dark_mode",False) else GREY))
        gear.bind(on_release=lambda *_: self.open_settings())
        topbar.add_widget(gear); topbar.add_widget(Widget())
        root.add_widget(topbar, index=0)
        root.add_widget(make_label('La partie est sauvegardée. Tu peux reprendre plus tard.',18,dp(90)))
        root.add_widget(make_button('Reprendre la partie',self.resume,GREEN))
        root.add_widget(make_button('Retour à l’accueil',lambda:setattr(self.manager,'current','home'),GREY))
        self.manager.settings_return = 'pause'
        self.add_widget(root)
    def open_settings(self):
        self.manager.settings_return = 'pause'
        self.manager.current = 'settings'
    def resume(self):
        self.manager.game.paused=False; self.manager.current=getattr(self.manager,'pause_return','night')

class LGManager(ScreenManager):
    def __init__(self,**kwargs):
        super().__init__(**kwargs); self.transition=SlideTransition(duration=.15)
        # Initialize SQLite schema before the first screen can run on_pre_enter.
        profiles.configure()
        self.pending_cupid_selection=[]
        self.pending_flute_selection=[]
        self.pending_night_role=None
        for name,cls in [("home",HomeScreen),("setup",SetupScreen),("names",NamesScreen),
            ("groups",GroupsScreen),("roles",RolesScreen),("reveal",RevealScreen),
            ("lovers",LoversScreen),("night",NightScreen),("transition",NightTransitionScreen),("hunter",HunterScreen),("day",DayScreen),("victory",VictoryScreen),("stats",StatsScreen),("players",PlayersScreen),("history",HistoryScreen),("settings",SettingsScreen),("pause",PauseScreen)]:
            self.add_widget(cls(name=name))
        self.audio=AudioManager()
        self.narrator=Narrator()
        self.player_names=[]; self.game=None; self.reveal_index=0
        self.lover_index=0; self.morning_deaths=[]
        self.night_intro_pending=False; self.hunter_return="day"; self.transition_callback=None
    def next_night_phase(self):
        if self.game.pending_hunters:
            self.hunter_return="night" if self.game.phase=="night" else "day"
            self.current="hunter"
        elif self.current == "night":
            # Setting ScreenManager.current to its existing value does not trigger
            # on_pre_enter; explicitly rebuild the night screen to avoid a deadlock.
            Clock.schedule_once(lambda *_: self.get_screen("night").on_pre_enter(), 0)
        else:
            self.current="night"
    def after_lovers(self):
        # Écran « Phase de nuit » pendant cinq secondes avant le rôle suivant.
        self.transition_callback=lambda:setattr(self,"current","night")
        self.current="transition"
    def alert(self,message,on_dismiss=None):
        box=BoxLayout(orientation="vertical",padding=dp(16),spacing=dp(12))
        surface=(0,0,0,1) if profiles.get_setting("dark_mode",False) else (1,1,1,1)
        with box.canvas.before:
            Color(*surface); box._white_bg=RoundedRectangle(pos=box.pos,size=box.size,radius=[dp(12)])
        box.bind(pos=lambda w,*_:setattr(w._white_bg,"pos",w.pos),size=lambda w,*_:setattr(w._white_bg,"size",w.size))
        popup=Popup(title="Information",content=box,size_hint=(.92,.72),
                    background="",background_color=surface,title_color=TEXT,
                    separator_color=TEXT,title_size=sp(20))
        message_scroll=ScrollView(size_hint=(1,1),do_scroll_x=False)
        message_label=Label(text=message,font_size=sp(21),bold=True,color=TEXT,
                            size_hint_y=None,halign="center",valign="middle")
        message_label.bind(width=lambda w,v:setattr(w,"text_size",(v,None)))
        message_label.bind(texture_size=lambda w,v:setattr(w,"height",max(dp(65),v[1]+dp(18))))
        message_scroll.add_widget(message_label)
        box.add_widget(message_scroll)
        def close(*_):
            popup.dismiss()
            if on_dismiss:on_dismiss()
        box.add_widget(make_button("OK",close,GREEN,dp(54)))
        popup.open()

class LoupGarouApp(App):
    def build(self):
        global DARK_MODE, BG, TEXT

        self.title = "Loup-Garou"

        db_path = os.path.join(
            self.user_data_dir,
            ".loup_garou",
            "profiles.sqlite3"
        )

        profiles.configure(db_path)

        DARK_MODE = bool(profiles.get_setting("dark_mode", False))
        BG = (0, 0, 0, 1) if DARK_MODE else (0.96, 0.97, 0.99, 1)
        TEXT = (1, 1, 1, 1) if DARK_MODE else (0.10, 0.12, 0.16, 1)

        return LGManager()

if __name__=="__main__":LoupGarouApp().run()

