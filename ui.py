"""Thème, composants graphiques et dialogues communs de l'interface.

Tous les écrans du jeu utilisent ce fichier pour garder un rendu cohérent :
couleurs, arrondis, espacements, boutons, cartes, champs de saisie et
fenêtres de dialogue. Le thème clair et le thème sombre partagent les mêmes
composants ; seul le jeu de couleurs change.
"""
import math
import os

from kivy.app import App
from kivy.metrics import dp, sp, Metrics
from kivy.graphics import (Color, RoundedRectangle, Rectangle, Ellipse, Line,
                           Triangle, InstructionGroup, PushMatrix, PopMatrix, Rotate,
                           BorderImage)
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.modalview import ModalView
from kivy.uix.slider import Slider

import android_keyboard
import profiles
import platform_tools

# ---------------------------------------------------------------------------
# Thème
# ---------------------------------------------------------------------------
DARK_MODE = False
HIGH_CONTRAST = False
DYSLEXIC_FONT = False
TEXT_SCALE = 1.0
TEXT_SIZES = ((0.9, "Petit"), (1.0, "Normal"), (1.15, "Grand"))
THEME = {}
BG = (0.95, 0.96, 0.98, 1)
TEXT = (0.08, 0.11, 0.16, 1)

_LIGHT_THEME = {
    "bg": (0.949, 0.957, 0.973, 1),          # fond général doux
    "surface": (1.0, 1.0, 1.0, 1),           # cartes et dialogues
    "surface_alt": (0.957, 0.967, 0.984, 1), # tuiles secondaires
    "border": (0.863, 0.886, 0.922, 1),
    "text": (0.078, 0.110, 0.161, 1),
    "muted": (0.369, 0.427, 0.514, 1),
    "accent": (0.153, 0.325, 0.584, 1),      # bleu nuit
    "accent_soft": (0.886, 0.925, 0.976, 1),
    "soft": (0.902, 0.925, 0.953, 1),
    "green": (0.090, 0.451, 0.278, 1),
    "green_soft": (0.878, 0.949, 0.910, 1),
    "red": (0.686, 0.227, 0.227, 1),
    "red_soft": (0.976, 0.902, 0.902, 1),
    "gold": (0.769, 0.565, 0.169, 1),
}

_DARK_THEME = {
    "bg": (0.043, 0.059, 0.086, 1),
    "surface": (0.082, 0.110, 0.153, 1),
    "surface_alt": (0.106, 0.145, 0.200, 1),
    "border": (0.165, 0.212, 0.278, 1),
    "text": (0.945, 0.957, 0.973, 1),
    "muted": (0.608, 0.663, 0.733, 1),
    "accent": (0.388, 0.588, 0.878, 1),
    "accent_soft": (0.110, 0.173, 0.275, 1),
    "soft": (0.118, 0.157, 0.212, 1),
    "green": (0.196, 0.655, 0.416, 1),
    "green_soft": (0.075, 0.192, 0.125, 1),
    "red": (0.890, 0.392, 0.392, 1),
    "red_soft": (0.227, 0.110, 0.110, 1),
    "gold": (0.906, 0.737, 0.400, 1),
}

_HIGH_CONTRAST_LIGHT = {
    "bg": (1.0, 1.0, 1.0, 1),
    "surface": (1.0, 1.0, 1.0, 1),
    "surface_alt": (0.93, 0.93, 0.93, 1),
    "border": (0.10, 0.10, 0.10, 1),
    "text": (0.0, 0.0, 0.0, 1),
    "muted": (0.18, 0.18, 0.18, 1),
    "accent": (0.0, 0.16, 0.55, 1),
    "accent_soft": (0.84, 0.90, 1.0, 1),
    "soft": (0.87, 0.87, 0.87, 1),
    "green": (0.0, 0.34, 0.15, 1),
    "green_soft": (0.83, 1.0, 0.87, 1),
    "red": (0.62, 0.0, 0.0, 1),
    "red_soft": (1.0, 0.85, 0.85, 1),
    "gold": (0.52, 0.32, 0.0, 1),
}

_HIGH_CONTRAST_DARK = {
    "bg": (0.0, 0.0, 0.0, 1),
    "surface": (0.04, 0.04, 0.04, 1),
    "surface_alt": (0.13, 0.13, 0.13, 1),
    "border": (0.85, 0.85, 0.85, 1),
    "text": (1.0, 1.0, 1.0, 1),
    "muted": (0.86, 0.86, 0.86, 1),
    "accent": (1.0, 0.86, 0.12, 1),
    "accent_soft": (0.20, 0.18, 0.05, 1),
    "soft": (0.18, 0.18, 0.18, 1),
    "green": (0.30, 0.95, 0.48, 1),
    "green_soft": (0.05, 0.20, 0.08, 1),
    "red": (1.0, 0.38, 0.38, 1),
    "red_soft": (0.25, 0.05, 0.05, 1),
    "gold": (1.0, 0.86, 0.20, 1),
}

WHITE = (1, 1, 1, 1)
INK = (0.078, 0.110, 0.161, 1)


def apply_theme():
    """Recharge la palette courante sans remplacer l'objet THEME."""
    global BG, TEXT
    THEME.clear()
    THEME.update(_DARK_THEME if DARK_MODE else _LIGHT_THEME)
    if HIGH_CONTRAST:
        THEME.update(_HIGH_CONTRAST_DARK if DARK_MODE else _HIGH_CONTRAST_LIGHT)
    BG = THEME["bg"]
    TEXT = THEME["text"]


def set_dark_mode(value):
    global DARK_MODE
    DARK_MODE = bool(value)
    apply_theme()


def set_high_contrast(value):
    """Active ou coupe le contraste renforcé (texte et bordures plus nets)."""
    global HIGH_CONTRAST
    HIGH_CONTRAST = bool(value)
    apply_theme()


def set_dyslexic_font(value):
    """Remplace la police par OpenDyslexic, ou remet la police Kivy par défaut."""
    global DYSLEXIC_FONT
    DYSLEXIC_FONT = bool(value)
    try:
        from kivy.core.text import LabelBase
        if DYSLEXIC_FONT:
            folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "fonts")
            regular = os.path.join(folder, "OpenDyslexic-Regular.otf")
            bold = os.path.join(folder, "OpenDyslexic-Bold.otf")
            if not (os.path.isfile(regular) and os.path.isfile(bold)):
                DYSLEXIC_FONT = False
                return
            LabelBase.register(name="Roboto", fn_regular=regular, fn_italic=regular,
                               fn_bold=bold, fn_bolditalic=bold)
        else:
            import kivy
            fonts = os.path.join(os.path.dirname(kivy.__file__), "data", "fonts")
            LabelBase.register(
                name="Roboto",
                fn_regular=os.path.join(fonts, "Roboto-Regular.ttf"),
                fn_italic=os.path.join(fonts, "Roboto-Italic.ttf"),
                fn_bold=os.path.join(fonts, "Roboto-Bold.ttf"),
                fn_bolditalic=os.path.join(fonts, "Roboto-BoldItalic.ttf"))
    except Exception:
        pass


def set_text_scale(value):
    """Règle la taille du texte pour les écrans construits ensuite."""
    global TEXT_SCALE
    try:
        TEXT_SCALE = max(0.85, min(1.25, float(value)))
    except (TypeError, ValueError):
        TEXT_SCALE = 1.0
    try:
        Metrics.fontscale = TEXT_SCALE
    except Exception:
        pass


def text_scale_label(value):
    try:
        target = float(value)
    except (TypeError, ValueError):
        target = 1.0
    for scale, label in TEXT_SIZES:
        if abs(scale - target) < 0.02:
            return label
    return "Normal"


def vibrate(duration_ms=35):
    """Vibration courte si l'option est active (Android uniquement)."""
    try:
        if profiles.get_setting("vibration", True):
            platform_tools.vibrate(duration_ms)
    except Exception:
        pass


apply_theme()


def contrast_text(color):
    """Couleur de texte lisible sur un fond donné (blanc ou encre)."""
    lum = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
    return INK if lum > 0.6 else WHITE


def play_click():
    """Joue le petit clic des menus, sauf pendant les phases de jeu."""
    try:
        app = App.get_running_app()
        manager = app.root if app else None
        if manager and manager.current not in ("night", "day", "hunter", "reveal",
                                                "lovers", "transition", "victory"):
            manager.audio.sfx("click")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Boutons
# ---------------------------------------------------------------------------
def strip_button_background(widget):
    """Retire le fond rectangulaire par défaut de Kivy (BorderImage).

    Les boutons arrondis dessinent eux-mêmes leur fond dans canvas.before.
    Sans cette suppression, le fond par défaut de Button peut réapparaître
    (état pressé ou désactivé, selon la version de Kivy) et former un
    rectangle autour des coins arrondis.
    """
    for instruction in list(widget.canvas.children):
        if isinstance(instruction, BorderImage):
            widget.canvas.remove(instruction)


class RoundedButton(Button):
    """Bouton plat aux coins arrondis, avec état pressé et couleur libre."""

    def __init__(self, text="", fill_color=None, text_color=None, radius=dp(14),
                 font_size=16, bold=True, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(52))
        super().__init__(text=text, **kwargs)
        self.fill_color = tuple(fill_color) if fill_color is not None else THEME["accent"]
        self.background_normal = ""
        self.background_down = ""
        self.background_disabled_normal = ""
        self.background_disabled_down = ""
        self.background_color = (0, 0, 0, 0)
        strip_button_background(self)
        self.font_size = sp(font_size)
        self.bold = bold
        self.color = tuple(text_color) if text_color is not None else contrast_text(self.fill_color)
        self._radius = radius
        with self.canvas.before:
            self._bg_color = Color(*self.fill_color)
            self._rounded = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
        self.bind(pos=self._sync_shape, size=self._sync_shape, state=self._sync_state)

    def _sync_shape(self, *_):
        self._rounded.pos = self.pos
        self._rounded.size = self.size

    def _sync_state(self, *_):
        c = self.fill_color
        factor = 0.86 if self.state == "down" else 1.0
        alpha = c[3] if len(c) > 3 else 1.0
        self._bg_color.rgba = (c[0] * factor, c[1] * factor, c[2] * factor, alpha)

    def set_fill(self, fill_color, text_color=None):
        """Change la couleur du bouton (utilisé pour les états sélectionnés)."""
        self.fill_color = tuple(fill_color)
        self.color = tuple(text_color) if text_color is not None else contrast_text(self.fill_color)
        self._sync_state()


def make_button(text, callback, color=None, height=dp(54), font_size=16, text_color=None):
    """Bouton principal : fond coloré, texte contrasté, clic sonore."""
    button = RoundedButton(text=text, fill_color=color or THEME["accent"], text_color=text_color,
                           height=height, font_size=font_size)
    button.bind(on_release=lambda *_: (play_click(), callback()))
    return button


def soft_button(text, callback, tone="neutral", height=dp(46), font_size=14.5):
    """Bouton secondaire discret : fond pastel et texte de la même famille."""
    fills = {
        "neutral": (THEME["soft"], THEME["text"]),
        "accent": (THEME["accent_soft"], THEME["accent"]),
        "green": (THEME["green_soft"], THEME["green"]),
        "red": (THEME["red_soft"], THEME["red"]),
    }
    fill, ink = fills.get(tone, fills["neutral"])
    button = RoundedButton(text=text, fill_color=fill, text_color=ink, height=height,
                           font_size=font_size, radius=dp(13))
    button.bind(on_release=lambda *_: (play_click(), callback()))
    return button


class ChoiceButton(Button):
    """Ligne de choix pour une liste de joueurs ou d'options.

    État normal : carte claire avec bordure fine. État sélectionné : fond
    coloré plein et texte blanc.
    """

    def __init__(self, text, callback=None, accent=None, height=dp(48), font_size=15.5, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        super().__init__(text=text, height=height, **kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_disabled_normal = ""
        self.background_disabled_down = ""
        self.background_color = (0, 0, 0, 0)
        strip_button_background(self)
        self.font_size = sp(font_size)
        self.bold = True
        self._accent = tuple(accent) if accent is not None else THEME["accent"]
        self.selected = False
        self._radius = dp(13)
        self._idle = THEME["surface"]
        self._ink = THEME["text"]
        self._outline = THEME["border"]
        self.color = self._ink
        with self.canvas.before:
            self._bg_color = Color(*self._idle)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            self._border_color = Color(*self._outline)
            self._border_line = Line(rounded_rectangle=(self.pos[0], self.pos[1], self.size[0],
                                                         self.size[1], self._radius), width=dp(1))
        self.bind(pos=self._sync, size=self._sync, state=self._sync)
        if callback is not None:
            self.bind(on_release=lambda *_: callback())

    def set_selected(self, selected):
        self.selected = bool(selected)
        self.color = WHITE if self.selected else self._ink
        self._sync()

    def _sync(self, *_):
        x, y = self.pos
        w, h = self.size
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._border_line.rounded_rectangle = (x + dp(0.5), y + dp(0.5),
                                               max(dp(1), w - dp(1)), max(dp(1), h - dp(1)),
                                               self._radius)
        if self.selected:
            self._bg_color.rgba = self._accent
            self._border_color.rgba = self._accent
        else:
            factor = 0.95 if self.state == "down" else 1.0
            self._bg_color.rgba = (self._idle[0] * factor, self._idle[1] * factor,
                                   self._idle[2] * factor, self._idle[3])
            self._border_color.rgba = self._accent if self.state == "down" else self._outline


class MenuItem(Button):
    """Grande carte cliquable de l'accueil : titre, sous-titre et chevron."""

    def __init__(self, title, subtitle="", callback=None, color=None, filled=False,
                 height=dp(60), **kwargs):
        kwargs.setdefault("size_hint_y", None)
        super().__init__(text="", height=height, **kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_disabled_normal = ""
        self.background_disabled_down = ""
        self.background_color = (0, 0, 0, 0)
        strip_button_background(self)
        self._accent = tuple(color) if color is not None else THEME["accent"]
        self._filled = filled
        self._radius = dp(18)
        self._surface = THEME["surface"]
        self._outline = THEME["border"]
        with self.canvas.before:
            self._bg_color = Color(*(self._accent if filled else self._surface))
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._radius])
            if not filled:
                self._line_color = Color(*self._outline)
                self._line = Line(rounded_rectangle=(self.pos[0], self.pos[1], self.size[0],
                                                      self.size[1], self._radius), width=dp(1))
            else:
                self._line = None
            self._dot_color = Color(0, 0, 0, 0)
            self._dot = Ellipse(pos=(0, 0), size=(0, 0))
        ink = contrast_text(self._accent) if filled else THEME["text"]
        sub_color = (ink[0], ink[1], ink[2], 0.82) if filled else THEME["muted"]
        self._start_x = dp(20) if filled else dp(40)
        self._title = Label(text=title, color=ink, bold=True, font_size=sp(16.5),
                            halign="left", valign="middle", shorten=True, max_lines=1)
        self._sub = Label(text=subtitle, color=sub_color, font_size=sp(12),
                          halign="left", valign="middle", shorten=True, max_lines=1)
        self._chevron = Label(text="›", color=(ink[0], ink[1], ink[2], 0.55),
                              font_size=sp(24), bold=True)
        for widget in (self._title, self._sub, self._chevron):
            widget.size_hint = (None, None)
            self.add_widget(widget)
        if filled:
            self._dot_color.rgba = (ink[0], ink[1], ink[2], 0.35)
        else:
            self._dot_color.rgba = self._accent
        self.bind(pos=self._layout, size=self._layout, state=self._state)
        if callback is not None:
            self.bind(on_release=lambda *_: (play_click(), callback()))
        self._layout()

    def _state(self, *_):
        base = self._accent if self._filled else self._surface
        if self.state == "down":
            factor = 0.86 if self._filled else 0.95
        else:
            factor = 1.0
        self._bg_color.rgba = (base[0] * factor, base[1] * factor, base[2] * factor, 1.0)

    def _layout(self, *_):
        x, y = self.pos
        w, h = self.size
        self._bg.pos = self.pos
        self._bg.size = self.size
        if self._line is not None:
            self._line.rounded_rectangle = (x + dp(0.5), y + dp(0.5), max(dp(1), w - dp(1)),
                                            max(dp(1), h - dp(1)), self._radius)
        if self._filled:
            self._dot.size = (0, 0)
        else:
            d = dp(8)
            self._dot.pos = (x + dp(18) - d / 2.0, y + h / 2.0 - d / 2.0)
            self._dot.size = (d, d)
        left = x + self._start_x
        text_w = max(dp(10), w - self._start_x - dp(36))
        if self._sub.text:
            block_h = dp(24) + dp(17)
            bottom = y + (h - block_h) / 2.0
            self._sub.pos = (left, bottom)
            self._sub.size = (text_w, dp(17))
            self._sub.text_size = (text_w, dp(17))
            self._title.pos = (left, bottom + dp(17))
            self._title.size = (text_w, dp(24))
            self._title.text_size = (text_w, dp(24))
        else:
            self._title.pos = (left, y + (h - dp(30)) / 2.0)
            self._title.size = (text_w, dp(30))
            self._title.text_size = (text_w, dp(30))
            self._sub.pos = (0, 0)
            self._sub.size = (0, 0)
            self._sub.text_size = (1, 1)
        chev_w, chev_h = dp(18), dp(30)
        self._chevron.pos = (x + w - dp(14) - chev_w, y + (h - chev_h) / 2.0)
        self._chevron.size = (chev_w, chev_h)
        self._chevron.text_size = (chev_w, chev_h)


class BackIconButton(RoundedButton):
    """Bouton retour avec un chevron dessiné (aucun caractère spécial)."""

    def __init__(self, callback=None, fill_color=None, icon_color=None, **kwargs):
        super().__init__(text="", fill_color=fill_color or THEME["soft"],
                         text_color=icon_color or THEME["text"], radius=dp(13),
                         size_hint=(None, None), size=(dp(42), dp(42)),
                         height=dp(42), **kwargs)
        ink = tuple(icon_color) if icon_color is not None else THEME["text"]
        with self.canvas.after:
            self._chevron_color = Color(*ink)
            self._chevron = Line(points=(0, 0, 0, 0, 0, 0), width=dp(2.4),
                                 cap="round", joint="round")
        self.bind(pos=self._sync_back, size=self._sync_back)
        if callback is not None:
            self.bind(on_release=lambda *_: (play_click(), callback()))
        self._sync_back()

    def _sync_back(self, *_):
        cx, cy = self.center
        self._chevron.points = [cx + dp(2.5), cy + dp(6.5), cx - dp(3.5), cy,
                                cx + dp(2.5), cy - dp(6.5)]


class PauseIconButton(RoundedButton):
    """Bouton pause dessiné avec deux barres (aucun caractère spécial)."""

    def __init__(self, callback=None, fill_color=None, icon_color=None, **kwargs):
        super().__init__(text="", fill_color=fill_color or THEME["soft"],
                         text_color=icon_color or THEME["text"], radius=dp(13),
                         size_hint=(None, None), size=(dp(42), dp(42)),
                         height=dp(42), **kwargs)
        ink = tuple(icon_color) if icon_color is not None else THEME["text"]
        with self.canvas.after:
            self._bar_color = Color(*ink)
            self._bar_one = RoundedRectangle(pos=(0, 0), size=(dp(4), dp(15)), radius=[dp(2)])
            self._bar_two = RoundedRectangle(pos=(0, 0), size=(dp(4), dp(15)), radius=[dp(2)])
        self.bind(pos=self._sync_pause, size=self._sync_pause)
        if callback is not None:
            self.bind(on_release=lambda *_: (play_click(), callback()))
        self._sync_pause()

    def _sync_pause(self, *_):
        x = self.center_x - dp(5)
        y = self.center_y - dp(7.5)
        self._bar_one.pos = (x, y)
        self._bar_two.pos = (x + dp(6), y)


class GearIconButton(RoundedButton):
    """Bouton engrenage (paramètres), dessiné en vectoriel."""

    def __init__(self, callback=None, fill_color=None, icon_color=None, **kwargs):
        super().__init__(text="", fill_color=fill_color or THEME["soft"],
                         text_color=icon_color or THEME["text"], radius=dp(13),
                         size_hint=(None, None), size=(dp(42), dp(42)),
                         height=dp(42), **kwargs)
        ink = tuple(icon_color) if icon_color is not None else THEME["text"]
        with self.canvas.after:
            self._gear_color = Color(*ink)
            self._body = Ellipse(pos=(0, 0), size=(dp(11), dp(11)))
            self._teeth = []
            for angle in range(0, 360, 45):
                group = InstructionGroup()
                group.add(PushMatrix())
                rot = Rotate(angle=angle, origin=(0, 0))
                group.add(rot)
                tooth = Rectangle(pos=(0, 0), size=(dp(3), dp(14)))
                group.add(tooth)
                group.add(PopMatrix())
                self.canvas.after.add(group)
                self._teeth.append((rot, tooth))
            self._hole_color = Color(*self.fill_color)
            self._hole = Ellipse(pos=(0, 0), size=(dp(4.5), dp(4.5)))
        self.bind(pos=self._sync_gear, size=self._sync_gear)
        if callback is not None:
            self.bind(on_release=lambda *_: (play_click(), callback()))
        self._sync_gear()

    def _sync_gear(self, *_):
        cx, cy = self.center
        self._body.pos = (cx - dp(5.5), cy - dp(5.5))
        for rot, tooth in self._teeth:
            rot.origin = (cx, cy)
            tooth.pos = (cx - dp(1.5), cy - dp(7))
        self._hole.pos = (cx - dp(2.25), cy - dp(2.25))
        self._hole_color.rgba = self.fill_color


class ModeIconButton(RoundedButton):
    """Bouton lune (passer en sombre) ou soleil (revenir en clair)."""

    def __init__(self, icon="moon", callback=None, fill_color=None, icon_color=None, **kwargs):
        super().__init__(text="", fill_color=fill_color or THEME["soft"],
                         text_color=icon_color or THEME["text"], radius=dp(13),
                         size_hint=(None, None), size=(dp(42), dp(42)),
                         height=dp(42), **kwargs)
        self.icon = icon
        ink = tuple(icon_color) if icon_color is not None else THEME["text"]
        with self.canvas.after:
            self._icon_color = Color(*ink)
            self._disc = Ellipse(pos=(0, 0), size=(dp(16), dp(16)))
            self._cut_color = Color(*self.fill_color)
            self._cut = Ellipse(pos=(0, 0), size=(dp(14), dp(14)))
            self._rays = [Line(points=(0, 0, 0, 0), width=dp(1.8), cap="round") for _ in range(8)]
        self.bind(pos=self._sync_mode, size=self._sync_mode)
        if callback is not None:
            self.bind(on_release=lambda *_: (play_click(), callback()))
        self._sync_mode()

    def _sync_mode(self, *_):
        cx, cy = self.center
        if self.icon == "moon":
            self._disc.pos = (cx - dp(8), cy - dp(8))
            self._disc.size = (dp(16), dp(16))
            self._cut_color.rgba = self.fill_color
            self._cut.pos = (cx - dp(2), cy - dp(5))
            self._cut.size = (dp(14), dp(14))
            for ray in self._rays:
                ray.points = (0, 0, 0, 0)
        else:
            self._disc.pos = (cx - dp(5), cy - dp(5))
            self._disc.size = (dp(10), dp(10))
            self._cut.pos = (0, 0)
            self._cut.size = (0, 0)
            for index, ray in enumerate(self._rays):
                angle = index * math.pi / 4
                inner, outer = dp(8), dp(12.5)
                ray.points = (cx + math.cos(angle) * inner, cy + math.sin(angle) * inner,
                              cx + math.cos(angle) * outer, cy + math.sin(angle) * outer)


# ---------------------------------------------------------------------------
# Textes, cartes, séparateurs
# ---------------------------------------------------------------------------
def make_label(text, size=15, height=dp(40), color=None, bold=False, halign="center",
               valign="middle", padding_x=dp(2), width=None):
    """Étiquette sur une ligne, centrée verticalement dans sa hauteur."""
    label = Label(text=text, font_size=sp(size), size_hint_y=None, height=height,
                  color=tuple(color) if color is not None else THEME["text"], bold=bold,
                  halign=halign, valign=valign)
    if width is not None:
        label.size_hint_x = None
        label.width = width

    def sync(widget, *_):
        widget.text_size = (max(dp(1), widget.width - 2 * padding_x), widget.height)

    label.bind(width=sync, height=sync)
    if width is not None:
        sync(label)
    return label


def make_paragraph(text, size=14, color=None, bold=False, halign="left"):
    """Texte qui revient à la ligne et ajuste sa hauteur tout seul."""
    label = Label(text=text, font_size=sp(size),
                  color=tuple(color) if color is not None else THEME["text"],
                  bold=bold, halign=halign, valign="top", size_hint_y=None)

    def on_width(widget, width):
        widget.text_size = (max(dp(1), width), None)

    def on_texture(widget, size):
        widget.height = max(dp(20), size[1] + dp(6))

    label.bind(width=on_width, texture_size=on_texture)
    return label


def eyebrow(text, color=None):
    """Petit titre de section en majuscules."""
    return make_label(text.upper(), 11.5, dp(18), color=color or THEME["muted"],
                      bold=True, halign="left")


class Divider(Widget):
    """Fine ligne horizontale de séparation."""

    def __init__(self, height=dp(1), color=None, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        super().__init__(height=height, **kwargs)
        with self.canvas:
            self._line_color = Color(*(tuple(color) if color is not None else THEME["border"]))
            self._rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class Card(BoxLayout):
    """Panneau arrondi. Par défaut, sa hauteur suit son contenu."""

    def __init__(self, padding=None, spacing=dp(8), fill=None, radius=dp(18),
                 auto_height=True, **kwargs):
        kwargs.setdefault("orientation", "vertical")
        explicit_height = "height" in kwargs
        if "size_hint_y" not in kwargs:
            kwargs["size_hint_y"] = None
        super().__init__(padding=padding if padding is not None else dp(14),
                         spacing=spacing, **kwargs)
        self._fill = tuple(fill) if fill is not None else THEME["surface"]
        self._radius = radius
        self._bordered = fill is None
        with self.canvas.before:
            Color(*self._fill)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[radius])
            if self._bordered:
                self._line_color = Color(*THEME["border"])
                self._line = Line(rounded_rectangle=(self.pos[0] + dp(0.5), self.pos[1] + dp(0.5),
                                                     self.size[0] - dp(1), self.size[1] - dp(1),
                                                     radius), width=dp(1))
        self.bind(pos=self._sync, size=self._sync)
        if auto_height and not explicit_height:
            self.bind(minimum_height=self.setter("height"))

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size
        if self._bordered:
            self._line.rounded_rectangle = (self.pos[0] + dp(0.5), self.pos[1] + dp(0.5),
                                            max(dp(1), self.size[0] - dp(1)),
                                            max(dp(1), self.size[1] - dp(1)), self._radius)


class RoundedInput(TextInput):
    """Champ de saisie arrondi, cohérent avec le thème."""

    def __init__(self, **kwargs):
        kwargs.setdefault("multiline", False)
        # Kivy choisit 'null' par défaut depuis la 2.1 : sur Android, certains
        # claviers ne s'ouvrent pas avec ce type. 'text' ouvre le clavier normal.
        kwargs.setdefault("input_type", "text")
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(50))
        kwargs.setdefault("font_size", sp(16))
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_active = ""
        self.background_color = (0, 0, 0, 0)
        self.foreground_color = THEME["text"]
        self.cursor_color = THEME["accent"]
        self.hint_text_color = THEME["muted"]
        self.selection_color = (THEME["accent"][0], THEME["accent"][1],
                                THEME["accent"][2], 0.30)
        self.padding = [dp(14), dp(13), dp(14), dp(12)]
        # Le fond doit passer avant les instructions de style du TextInput :
        # sinon sa dernière couleur écrase la couleur du texte saisi.
        self._bg_color = Color(*THEME["surface"])
        self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(13)])
        self._outline_color = Color(*THEME["border"])
        self._outline = Line(rounded_rectangle=(self.pos[0], self.pos[1], self.size[0],
                                                 self.size[1], dp(13)), width=dp(1))
        background = InstructionGroup()
        for instruction in (self._bg_color, self._bg, self._outline_color, self._outline):
            background.add(instruction)
        self.canvas.before.insert(0, background)
        self._clavier_natif = False
        self.bind(pos=self._sync, size=self._sync, focus=self._on_focus)

    def _bind_keyboard(self):
        super()._bind_keyboard()
        if self.focus and android_keyboard.is_active():
            self._clavier_natif = android_keyboard.show(self)

    def _unbind_keyboard(self):
        if self._clavier_natif:
            android_keyboard.hide(self)
            self._clavier_natif = False
        super()._unbind_keyboard()

    def on_touch_down(self, touch):
        already_focused = self.focus
        handled = super().on_touch_down(touch)
        # Un appui sur un champ déjà actif relance le clavier natif, par
        # exemple après l'avoir fermé avec le bouton Retour d'Android.
        if (already_focused and handled and self.collide_point(*touch.pos)
                and android_keyboard.is_active()):
            self._clavier_natif = android_keyboard.show(self)
        return handled

    def _sync(self, *_):
        x, y = self.pos
        w, h = self.size
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._outline.rounded_rectangle = (x + dp(0.5), y + dp(0.5),
                                           max(dp(1), w - dp(1)), max(dp(1), h - dp(1)), dp(13))

    def _on_focus(self, *_):
        self._outline_color.rgba = THEME["accent"] if self.focus else THEME["border"]
        self._outline.width = dp(1.6) if self.focus else dp(1)


class MeterBar(Widget):
    """Barre de progression fine et arrondie."""

    def __init__(self, value=0, maximum=1, color=None, height=dp(7), **kwargs):
        kwargs.setdefault("size_hint_y", None)
        super().__init__(height=height, **kwargs)
        self._value = 0
        self._maximum = 1
        self._color = tuple(color) if color is not None else THEME["accent"]
        self.bind(pos=self._draw, size=self._draw)
        self.set_value(value, maximum)

    def set_value(self, value, maximum):
        self._maximum = max(1, maximum)
        self._value = max(0, min(value, self._maximum))
        self._draw()

    def _draw(self, *_):
        self.canvas.clear()
        x, y = self.pos
        w, h = self.size
        if w < dp(4) or h < dp(2):
            return
        with self.canvas:
            Color(*THEME["soft"])
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[h / 2.0])
            if self._value > 0:
                ratio = self._value / float(self._maximum)
                fill_w = min(w, max(h, w * ratio))
                Color(*self._color)
                RoundedRectangle(pos=(x, y), size=(fill_w, h), radius=[h / 2.0])


class RoundedSlider(Slider):
    """Curseur arrondi dont la piste est centrée sur le bouton.

    La piste par défaut de Kivy est une image dont la ligne est décalée vers
    le bas par rapport au bouton. On la masque et on dessine une piste fine,
    exactement à la hauteur du centre du bouton, pour que la partie colorée
    et le reste de la piste soient toujours alignés.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Retire entièrement le dessin par défaut de Kivy (images décalées).
        self.canvas.clear()
        self._track_h = dp(4)
        self._knob_radius = dp(15)
        self._knob_fill_radius = dp(12)
        self._knob_dot_radius = dp(5)
        with self.canvas:
            self._track_color = Color(1, 1, 1, 0.55)
            self._track = RoundedRectangle(pos=(0, 0), size=(0, 0),
                                           radius=[self._track_h / 2.0])
            self._fill_color = Color(*THEME["accent"])
            self._fill = RoundedRectangle(pos=(0, 0), size=(0, 0),
                                          radius=[self._track_h / 2.0])
            self._knob_color = Color(*THEME["accent"])
            self._knob = Ellipse(pos=(0, 0), size=(0, 0))
            self._knob_fill_color = Color(*THEME["surface_alt"])
            self._knob_fill = Ellipse(pos=(0, 0), size=(0, 0))
            self._knob_dot_color = Color(*THEME["accent"])
            self._knob_dot = Ellipse(pos=(0, 0), size=(0, 0))
        self.bind(pos=self._sync_track, size=self._sync_track, value=self._sync_track)
        self._sync_track()

    @staticmethod
    def _track_color_rgba():
        if DARK_MODE:
            return (1, 1, 1, 0.55)
        muted = THEME["muted"]
        return (muted[0], muted[1], muted[2], 0.45)

    def _sync_track(self, *_):
        # On lit x, y, width et height directement : les alias Kivy (right,
        # center_y, value_pos) peuvent être encore périmés pendant un
        # changement de taille ou de position.
        x, y = self.x, self.y
        w, h = self.width, self.height
        if w <= 0 or h <= 0:
            return
        cy = y + h / 2.0
        pad = self.padding
        x0 = x + pad
        x1 = x + w - pad
        span = max(1.0, x1 - x0)
        if self.max == self.min:
            ratio = 0.0
        else:
            ratio = (self.value - self.min) / float(self.max - self.min)
        ratio = max(0.0, min(1.0, ratio))
        knob_x = x0 + span * ratio
        track_y = cy - self._track_h / 2.0
        accent = tuple(THEME["accent"])
        self._track_color.rgba = self._track_color_rgba()
        self._track.pos = (x0, track_y)
        self._track.size = (span, self._track_h)
        self._fill_color.rgba = accent
        fill_w = knob_x - x0
        if fill_w >= self._track_h:
            self._fill.pos = (x0, track_y)
            self._fill.size = (fill_w, self._track_h)
        else:
            self._fill.pos = (x0, track_y)
            self._fill.size = (0, 0)
        r = self._knob_radius
        rf = self._knob_fill_radius
        rd = self._knob_dot_radius
        self._knob_color.rgba = accent
        self._knob.pos = (knob_x - r, cy - r)
        self._knob.size = (2 * r, 2 * r)
        self._knob_fill_color.rgba = tuple(THEME["surface_alt"])
        self._knob_fill.pos = (knob_x - rf, cy - rf)
        self._knob_fill.size = (2 * rf, 2 * rf)
        self._knob_dot_color.rgba = accent
        self._knob_dot.pos = (knob_x - rd, cy - rd)
        self._knob_dot.size = (2 * rd, 2 * rd)


# ---------------------------------------------------------------------------
# Avatars et palettes de couleurs
# ---------------------------------------------------------------------------
class Avatar(BoxLayout):
    """Pastille ronde avec l'initiale d'un joueur."""

    def __init__(self, name="", color="#355D82", size_dp=44, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(size_dp), dp(size_dp)))
        super().__init__(**kwargs)
        self.hex_color = "#355D82"
        self._label = Label(text="?", bold=True, color=WHITE, font_size=sp(size_dp * 0.42))
        self.add_widget(self._label)
        with self.canvas.before:
            self._circle_color = Color(0.2, 0.36, 0.51, 1)
            self._circle = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)
        self.set(name, color)

    @staticmethod
    def rgb(value):
        try:
            value = str(value).lstrip("#")
            return tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)) + (1,)
        except Exception:
            return THEME["accent"]

    def set(self, name, color):
        self.hex_color = color
        rgb = self.rgb(color)
        self._label.text = (name or "?").strip()[:1].upper() or "?"
        self._label.color = contrast_text(rgb)
        self._circle_color.rgba = rgb

    def _sync(self, *_):
        self._circle.pos = self.pos
        self._circle.size = self.size


class ColorSwatch(Button):
    """Pastille de couleur cliquable pour la fiche joueur."""

    def __init__(self, hex_color, callback=None, size_dp=40, **kwargs):
        super().__init__(text="", size_hint=(None, None),
                         size=(dp(size_dp), dp(size_dp)), **kwargs)
        self.hex_color = hex_color
        self.selected = False
        self.background_normal = ""
        self.background_down = ""
        self.background_disabled_normal = ""
        self.background_disabled_down = ""
        self.background_color = (0, 0, 0, 0)
        strip_button_background(self)
        self._rgb = Avatar.rgb(hex_color)
        with self.canvas.before:
            self._ring_color = Color(*THEME["border"])
            self._ring = Line(circle=(0, 0, 0, 0, 360), width=dp(2))
            self._fill_color = Color(*self._rgb)
            self._circle = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)
        if callback is not None:
            self.bind(on_release=lambda *_: (play_click(), callback(hex_color)))
        self._sync()

    def set_selected(self, selected):
        self.selected = bool(selected)
        self._sync()

    def _sync(self, *_):
        cx = self.pos[0] + self.size[0] / 2.0
        cy = self.pos[1] + self.size[1] / 2.0
        radius = min(self.size) * 0.31
        pad = min(self.size) * 0.12
        self._circle.pos = (cx - radius, cy - radius)
        self._circle.size = (2 * radius, 2 * radius)
        self._ring.circle = (cx, cy, radius + pad * 0.55, 0, 360)
        self._ring_color.rgba = THEME["text"] if self.selected else (0, 0, 0, 0)


# ---------------------------------------------------------------------------
# Illustration d'accueil et emblème de nuit
# ---------------------------------------------------------------------------
class HomeHero(BoxLayout):
    """Bandeau illustré de l'accueil : nuit étoilée, lune et petit village."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(196))
        super().__init__(orientation="vertical", padding=[dp(20), dp(18), dp(20), dp(16)], **kwargs)
        self.add_widget(Widget())
        for text, size, height, color, bold in (
                ("JEU DE DÉDUCTION  ·  4 À 30 JOUEURS", 10.5, dp(18), (0.68, 0.78, 0.95, 1), True),
                ("LOUP-GAROU", 31, dp(44), (1, 1, 1, 1), True),
                ("La nuit tombe sur le village...", 13.5, dp(24), (0.80, 0.87, 0.97, 1), False)):
            label = Label(text=text, font_size=sp(size), bold=bold, color=color,
                          halign="left", valign="middle", size_hint_y=None, height=height)
            label.bind(size=lambda w, s: setattr(w, "text_size", (max(dp(1), s[0]), s[1])))
            self.add_widget(label)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.before.clear()
        x, y = self.pos
        w, h = self.size
        if w < dp(40) or h < dp(40):
            return
        radius = dp(22)
        top = (0.10, 0.16, 0.30, 1) if not DARK_MODE else (0.075, 0.115, 0.23, 1)
        bottom = (0.17, 0.25, 0.45, 1) if not DARK_MODE else (0.12, 0.18, 0.34, 1)
        with self.canvas.before:
            # Dégradé vertical découpé aux coins arrondis.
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
                Color(color[0], color[1], color[2], 1)
                Rectangle(pos=(x + inset, sy), size=(max(0.0, w - 2 * inset), strip + 1))
            # Étoiles.
            for fx, fy, rad, alpha in ((0.08, 0.86, 1.2, 0.75), (0.16, 0.72, 1.0, 0.65),
                                       (0.26, 0.90, 1.4, 0.90), (0.34, 0.66, 0.9, 0.60),
                                       (0.46, 0.84, 1.1, 0.80), (0.56, 0.92, 1.3, 0.90),
                                       (0.64, 0.70, 0.9, 0.60), (0.72, 0.80, 1.0, 0.70),
                                       (0.90, 0.58, 1.0, 0.65), (0.52, 0.62, 0.8, 0.55)):
                Color(1, 1, 1, alpha)
                Ellipse(pos=(x + w * fx, y + h * fy), size=(dp(rad * 2), dp(rad * 2)))
            # Lune en croissant : la découpe reprend la couleur du dégradé local.
            mx, my = x + w - dp(76), y + h - dp(78)
            Color(0.98, 0.92, 0.74, 1)
            Ellipse(pos=(mx, my), size=(dp(46), dp(46)))
            moon_t = min(1.0, max(0.0, ((my + dp(23)) - y) / h))
            cut = tuple(top[i] * (1 - moon_t) + bottom[i] * moon_t for i in range(3))
            Color(cut[0], cut[1], cut[2], 1)
            Ellipse(pos=(mx + dp(14), my + dp(8)), size=(dp(40), dp(40)))
            # Collines.
            Color(0.09, 0.14, 0.26, 1)
            Ellipse(pos=(x + dp(28), y + dp(4)), size=(w * 0.55, dp(58)))
            Color(0.07, 0.11, 0.21, 1)
            Ellipse(pos=(x + w * 0.40, y + dp(3)), size=(w * 0.55, dp(48)))
            # Maisons du village.
            house = (0.045, 0.075, 0.14, 1)
            for hx, hw, hh in ((0.75, 17, 17), (0.80, 13, 13)):
                hx_abs = x + w * hx
                hy = y + dp(26)
                Color(*house)
                Rectangle(pos=(hx_abs, hy), size=(dp(hw), dp(hh)))
                Triangle(points=(hx_abs - dp(2), hy + dp(hh),
                                 hx_abs + dp(hw) / 2.0, hy + dp(hh) + dp(hw * 0.5),
                                 hx_abs + dp(hw) + dp(2), hy + dp(hh)))
                Color(0.98, 0.82, 0.46, 0.95)
                Rectangle(pos=(hx_abs + dp(hw) * 0.36, hy + dp(hh) * 0.34),
                          size=(dp(4), dp(5)))
            # Voile progressif pour garder le sous-titre lisible sur le décor.
            # Chaque bande est rentrée dans les coins arrondis du bas.
            scrim_h = dp(64)
            scrim_steps = 12
            strip_h = scrim_h / float(scrim_steps)
            for index in range(scrim_steps):
                t = index / float(scrim_steps - 1)
                sy = y + strip_h * index
                inset = 0.0
                if sy < y + radius:
                    delta = radius - max(0.0, sy - y)
                    inset = radius - (max(0.0, radius * radius - delta * delta)) ** 0.5
                Color(0.02, 0.04, 0.08, 0.50 * (1 - t))
                Rectangle(pos=(x + inset, sy),
                          size=(max(0.0, w - 2 * inset), strip_h + 1))


class NightEmblem(Widget):
    """Pastille ronde avec un croissant de lune, pour les transitions."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(96), dp(96)))
        super().__init__(**kwargs)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.clear()
        x, y = self.pos
        w, h = self.size
        s = min(w, h)
        cx, cy = x + w / 2.0, y + h / 2.0
        with self.canvas:
            Color(*THEME["accent_soft"])
            Ellipse(pos=(cx - s / 2.0, cy - s / 2.0), size=(s, s))
            Color(0.98, 0.92, 0.74, 1)
            Ellipse(pos=(cx - s * 0.25, cy - s * 0.27), size=(s * 0.52, s * 0.52))
            Color(*THEME["accent_soft"])
            Ellipse(pos=(cx - s * 0.09, cy - s * 0.16), size=(s * 0.44, s * 0.44))
            for fx, fy, rad in ((0.22, 0.28, 1.3), (0.77, 0.24, 1.1),
                                (0.73, 0.74, 1.0), (0.26, 0.72, 0.9)):
                Color(1, 1, 1, 0.90)
                Ellipse(pos=(cx - s / 2.0 + s * fx, cy - s / 2.0 + s * fy),
                        size=(dp(rad * 2), dp(rad * 2)))


# ---------------------------------------------------------------------------
# Listes défilantes
# ---------------------------------------------------------------------------
def make_scroll(spacing=dp(10), padding=None):
    """Renvoie un ScrollView vertical et son conteneur (hauteur automatique)."""
    muted = THEME["muted"]
    scroll = ScrollView(do_scroll_x=False,
                        bar_color=(muted[0], muted[1], muted[2], 0.45),
                        bar_inactive_color=(muted[0], muted[1], muted[2], 0.15))
    box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=spacing,
                    padding=padding or [0, dp(2), dp(4), dp(6)])
    box.bind(minimum_height=box.setter("height"))
    scroll.add_widget(box)
    return scroll, box


# ---------------------------------------------------------------------------
# Dialogues
# ---------------------------------------------------------------------------
class Dialog(ModalView):
    """Fenêtre modale arrondie avec voile sombre, titre et corps défilant."""

    def __init__(self, title="", size_hint=(0.9, 0.6), **kwargs):
        kwargs.setdefault("auto_dismiss", True)
        super().__init__(size_hint=size_hint, background="", background_color=(0, 0, 0, 0),
                         overlay_color=(0, 0, 0, 0.55), **kwargs)
        self.panel = BoxLayout(orientation="vertical", spacing=dp(12),
                               padding=[dp(18), dp(18), dp(18), dp(16)])
        with self.panel.canvas.before:
            Color(*THEME["surface"])
            self.panel._bg = RoundedRectangle(pos=self.panel.pos, size=self.panel.size,
                                              radius=[dp(24)])
            self.panel._border_color = Color(*THEME["border"])
            self.panel._border = Line(rounded_rectangle=(self.panel.x + dp(0.5),
                                                         self.panel.y + dp(0.5),
                                                         max(dp(1), self.panel.width - dp(1)),
                                                         max(dp(1), self.panel.height - dp(1)),
                                                         dp(24)), width=dp(1))
        self.panel.bind(pos=self._sync_panel, size=self._sync_panel)
        self.add_widget(self.panel)
        if title:
            head = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
            label = Label(text=title, bold=True, font_size=sp(19), color=THEME["text"],
                          halign="left", valign="middle", size_hint_y=None, height=dp(30),
                          shorten=True, max_lines=1)
            label.bind(width=lambda w, v: setattr(w, "text_size", (max(dp(1), v), dp(30))))
            head.add_widget(label)
            self.panel.add_widget(head)
        self.body = BoxLayout(orientation="vertical", spacing=dp(10))
        self.panel.add_widget(self.body)
        self._sync_panel()

    def _sync_panel(self, *_):
        self.panel._bg.pos = self.panel.pos
        self.panel._bg.size = self.panel.size
        self.panel._border.rounded_rectangle = (
            self.panel.x + dp(0.5), self.panel.y + dp(0.5),
            max(dp(1), self.panel.width - dp(1)), max(dp(1), self.panel.height - dp(1)),
            dp(24))


def _estimate_height(message, minimum, maximum, base, per_line):
    # Estimation prudente : les petits écrans (320 px) coupent les lignes
    # beaucoup plus tôt que les grands, donc on compte large.
    line_count = 0
    for part in str(message).split("\n"):
        line_count += max(1, (len(part) + 23) // 24)
    return max(minimum, min(maximum, base + per_line * line_count))


def show_alert(message, on_dismiss=None):
    """Fenêtre d'information avec un seul bouton OK."""
    dialog = Dialog("Information", size_hint=(0.9, _estimate_height(message, 0.42, 0.8, 0.26, 0.045)))
    scroll, box = make_scroll(spacing=dp(6))
    scroll.size_hint_y = 1
    box.add_widget(make_paragraph(message, size=17, bold=True, halign="center"))
    dialog.body.add_widget(scroll)

    def close(*_):
        dialog.dismiss()
        if on_dismiss is not None:
            on_dismiss()

    dialog.body.add_widget(make_button("OK", close, THEME["green"], dp(50)))
    dialog.open()
    return dialog


def show_confirm(title, message, on_confirm, confirm_text="Confirmer", danger=True,
                 cancel_text="Annuler"):
    """Demande une confirmation avant une action importante."""
    dialog = Dialog(title, size_hint=(0.9, _estimate_height(message, 0.52, 0.85, 0.30, 0.05)))
    scroll, box = make_scroll(spacing=dp(6))
    scroll.size_hint_y = 1
    box.add_widget(make_paragraph(message, size=15.5, halign="center"))
    dialog.body.add_widget(scroll)

    def yes(*_):
        vibrate(35)
        dialog.dismiss()
        on_confirm()

    dialog.body.add_widget(make_button(confirm_text, yes,
                                        THEME["red"] if danger else THEME["green"], dp(50), 16))
    dialog.body.add_widget(soft_button(cancel_text, dialog.dismiss, "neutral", dp(44), 14.5))
    dialog.open()
    return dialog


def confirm_elimination(name, on_confirm, message=None):
    """Popup « Éliminer <nom> ? » avec confirmation et annulation."""
    text = message or f"Confirmer l'élimination de {name} ?"
    return show_confirm(f"Éliminer {name} ?", text, on_confirm,
                        confirm_text="Éliminer", danger=True, cancel_text="Annuler")
