"""Audio multiplateforme Kivy (Windows et Android).

Découverte automatique des fichiers .mp3, .wav et .ogg de assets/audio/ :
- ambiance de nuit  : « nuit », « night », « loup », « suspense », « ambiance »
- ambiance de jour  : « jour », « day », « village »
- musique de soirée : « soiree », « veillee », « accueil », « lobby »
- musique de victoire : « victoire », « victory », « win »
Un fichier inconnu devient une ambiance de nuit.

Plusieurs morceaux peuvent exister par catégorie : en mode automatique,
l'application les fait tourner pour varier la musique d'une nuit, d'un jour
ou d'une partie à l'autre. Un thème choisi dans les paramètres reste fixe.

Chaque effet sonore a son propre fichier ; un effet inconnu ou un fichier
manquant ne provoque aucun plantage, la partie continue sans son.
"""
import os
import random

from kivy.core.audio import SoundLoader

import profiles

CLICK_NAMES = ("classic-click.mp3",)
VICTORY_SFX_NAMES = ("Victoire.mp3", "victoire.mp3")
SFX_FILE_NAMES = {
    "death": "mort.wav",
    "vote": "vote.wav",
    "bell": "cloche.wav",
    "wake": "son_reveil.wav",
    "sleep": "son_endormir.wav",
    "wolf": "son_loup.wav",
    "seer": "son_chouette.wav",
    "potion": "son_potion.wav",
    "love": "son_coeur.wav",
    "shot": "son_tir.wav",
    "flute": "son_flute.wav",
    "dawn": "son_aube.wav",
    "nightfall": "son_nuit.wav",
    "tick": "son_timer.wav",
    "timeout": "son_temps.wav",
    "fanfare": "son_fanfare.wav",
    "gift": "son_ouverte.wav",
    "error": "son_erreur.wav",
    "soiree": "son_soiree.wav",
}
SFX_NAMES = set(SFX_FILE_NAMES.values()) | set(CLICK_NAMES)
SOUND_KEYWORDS = ("mort", "death", "vote", "cloche", "bell")
NIGHT_KEYWORDS = ("nuit", "night", "loup", "suspense", "ambiance")
DAY_KEYWORDS = ("jour", "day", "village")
VICTORY_KEYWORDS = ("victoire", "victory", "win")
LOBBY_KEYWORDS = ("soiree", "veillee", "accueil", "lobby")
AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg")

# Son joué quand un rôle se réveille (le narrateur parle en même temps).
ROLE_SFX = {
    "Voleur": "gift",
    "Cupidon": "love",
    "Salvateur": "wake",
    "Voyante": "seer",
    "Loup-Garou": "wolf",
    "Loup-Garou Blanc": "wolf",
    "Infect Père des Loups": "wolf",
    "Grand Méchant Loup": "wolf",
    "Sorcière": "potion",
    "Chasseur": "shot",
    "Petite Fille": "wake",
    "Joueur de flûte": "flute",
    "Chien-Loup": "wolf",
    "Enfant Sauvage": "wolf",
    "Renard": "seer",
    "Ange": "wake",
    "Ancien": "wake",
    "Comédien": "gift",
    "Corbeau": "wake",
    "Pyromane": "wake",
    "Gitane": "seer",
    "Bouc Émissaire": "wake",
    "Montreur d'Ours": "wake",
}


class AudioManager:
    def __init__(self):
        self.root = os.path.join(os.path.dirname(__file__), "assets", "audio")
        self.tracks = {"night": [], "day": [], "victory": [], "lobby": []}
        self.cache = {}
        self.current_key = None
        self.current_sound = None
        self.current_mode = None
        self.discover()
        if profiles.get_setting("music_enabled", True):
            self.play_music("lobby")

    # ---------- découverte des fichiers ----------
    def discover(self):
        """Scanne assets/audio/ et classe les musiques par ambiance."""
        self.tracks = {"night": [], "day": [], "victory": [], "lobby": []}
        try:
            names = sorted(os.listdir(self.root))
        except OSError:
            names = []
        for name in names:
            if not name.lower().endswith(AUDIO_EXTENSIONS):
                continue
            if name in SFX_NAMES:
                continue
            low = name.casefold()
            if any(word in low for word in SOUND_KEYWORDS):
                # Les effets sonores (mort, vote, cloche) ne sont pas des ambiances.
                continue
            if any(word in low for word in VICTORY_KEYWORDS):
                bucket = "victory"
            elif any(word in low for word in NIGHT_KEYWORDS):
                bucket = "night"
            elif any(word in low for word in DAY_KEYWORDS):
                bucket = "day"
            elif any(word in low for word in LOBBY_KEYWORDS):
                bucket = "lobby"
            else:
                bucket = "night"
            self.tracks[bucket].append(name)
        return self.tracks

    def list_themes(self):
        """Thèmes musicaux disponibles pour l'ambiance."""
        self.discover()
        themes = []
        for bucket in ("night", "day", "lobby", "victory"):
            for name in self.tracks.get(bucket, []):
                if name not in themes:
                    themes.append(name)
        return themes

    def _path(self, name):
        return os.path.join(self.root, name)

    def _load_sound(self, path):
        if path in self.cache:
            return self.cache[path]
        sound = None
        if os.path.isfile(path):
            try:
                sound = SoundLoader.load(path)
            except Exception as exc:
                print(f"[AUDIO] Impossible de charger {path}: {exc}")
            if sound is None:
                print(f"[AUDIO] Aucun lecteur Kivy compatible pour {path}. Sous Windows, installer ffpyplayer.")
        else:
            print(f"[AUDIO] Fichier introuvable: {path}")
        self.cache[path] = sound
        return sound

    def _first_existing(self, names):
        for name in names:
            if name and os.path.isfile(self._path(name)):
                return name
        return None

    # ---------- musique ----------
    def _pick_theme(self, mode, advance=False):
        """Choisit un thème. En automatique, passe au morceau suivant."""
        if mode not in self.tracks:
            mode = "night"
        choice = profiles.get_setting("music_theme", "")
        if choice and os.path.isfile(self._path(choice)):
            return choice
        current = os.path.basename(self.current_key) if self.current_key else ""
        for bucket in (mode, "lobby", "night", "day"):
            names = [n for n in (self.tracks.get(bucket) or [])
                     if os.path.isfile(self._path(n))]
            if not names:
                continue
            if current in names:
                if not advance or len(names) == 1:
                    return current
                return names[(names.index(current) + 1) % len(names)]
            return random.choice(names)
        return None

    def _music_volume(self):
        try:
            return max(0.0, min(1.0, float(profiles.get_setting("music_volume", 0.35))))
        except (TypeError, ValueError):
            return 0.35

    def play_music(self, mode=None, fresh=False):
        """Joue une musique. fresh=True change de morceau dans la catégorie."""
        if not self._enabled("music_enabled", True):
            self.stop_music()
            return
        mode = mode if mode in self.tracks else "lobby"
        try:
            if (not fresh and self.current_mode == mode
                    and self.current_sound and self.current_sound.state == "play"):
                self.current_sound.volume = self._music_volume()
                return
        except Exception:
            pass
        name = self._pick_theme(mode, advance=fresh)
        if not name:
            # Aucun fichier : on coupe proprement, sans erreur.
            self.stop_music()
            return
        path = self._path(name)
        try:
            if (self.current_key == path and self.current_mode == mode
                    and self.current_sound and self.current_sound.state == "play"):
                self.current_sound.volume = self._music_volume()
                return
        except Exception:
            pass
        self.stop_music()
        sound = self._load_sound(path)
        if not sound:
            return
        try:
            sound.loop = True
            sound.volume = self._music_volume()
            sound.play()
            self.current_key = path
            self.current_sound = sound
            self.current_mode = mode
        except Exception as exc:
            print(f"[AUDIO] Lecture impossible de {name}: {exc}")

    def play_victory(self):
        """Coupe l'ambiance et lance une musique de victoire (une seule fois)."""
        self.stop_music()
        names = [n for n in self.tracks.get("victory", [])
                 if os.path.isfile(self._path(n))]
        if self._enabled("music_enabled", True) and names:
            name = random.choice(names)
            sound = self._load_sound(self._path(name))
            if sound:
                try:
                    sound.loop = False
                    sound.volume = self._music_volume()
                    sound.play()
                    self.current_key = self._path(name)
                    self.current_sound = sound
                    self.current_mode = "victory"
                    return
                except Exception:
                    pass
        self.sfx("victory")

    def stop_music(self):
        if self.current_sound:
            try:
                self.current_sound.stop()
            except Exception:
                pass
        self.current_key = None
        self.current_sound = None
        self.current_mode = None

    def set_music_theme(self, name):
        profiles.set_setting("music_theme", name or "")
        self.stop_music()
        self.play_music("lobby")

    # ---------- effets ----------
    def _enabled(self, key, default=True):
        return bool(profiles.get_setting(key, default))

    def _sfx_volume(self):
        try:
            return max(0.0, min(1.0, float(profiles.get_setting("sfx_volume", 0.8))))
        except (TypeError, ValueError):
            return 0.8

    def _sfx_name(self, key):
        if key == "click":
            return self._first_existing(CLICK_NAMES)
        if key == "victory":
            name = self._first_existing(VICTORY_SFX_NAMES)
            if name:
                return name
            victory = self.tracks.get("victory") or []
            return victory[0] if victory else None
        if key in SFX_FILE_NAMES:
            name = SFX_FILE_NAMES[key]
            return name if os.path.isfile(self._path(name)) else None
        return None

    def sfx(self, key):
        if not self._enabled("sfx_enabled", True):
            return
        name = self._sfx_name(key)
        if not name:
            return
        sound = self._load_sound(self._path(name))
        if not sound:
            return
        try:
            sound.stop()
            sound.volume = self._sfx_volume()
            sound.play()
        except Exception:
            pass

    def role_sfx(self, role):
        """Joue le son associé au réveil d'un rôle."""
        self.sfx(ROLE_SFX.get(role, "wake"))

    # ---------- réglages ----------
    def set_music_enabled(self, enabled):
        profiles.set_setting("music_enabled", bool(enabled))
        if enabled:
            self.play_music("lobby")
        else:
            self.stop_music()

    def set_sfx_enabled(self, enabled):
        profiles.set_setting("sfx_enabled", bool(enabled))

    def set_music_volume(self, value):
        value = max(0.0, min(1.0, float(value)))
        profiles.set_setting("music_volume", value)
        if self.current_sound:
            try:
                self.current_sound.volume = value
            except Exception:
                pass

    def set_sfx_volume(self, value):
        value = max(0.0, min(1.0, float(value)))
        profiles.set_setting("sfx_volume", value)
