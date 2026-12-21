"""Audio multiplateforme Kivy (Windows et Android).

Découverte automatique des fichiers .mp3, .wav et .ogg de assets/audio/ :
- ambiance de nuit  : « nuit », « night », « loup », « suspense », « ambiance »
- ambiance de jour  : « jour », « day », « village »
- musique de victoire : « victoire », « victory », « win »
Un fichier inconnu devient une ambiance de nuit.

Noms historiques conservés : classic-click.mp3 (clic),
Musique-suspense.mp3 (ambiance de nuit), Victoire.mp3 (victoire).
Fichier manquant : aucun plantage, la partie continue sans musique.
"""
import os
from kivy.core.audio import SoundLoader
import profiles

CLICK_NAMES = ("classic-click.mp3",)
VICTORY_SFX_NAMES = ("Victoire.mp3", "victoire.mp3")
SFX_FILE_NAMES = {"death": "mort.wav", "vote": "vote.wav", "bell": "cloche.wav"}
SOUND_KEYWORDS = ("mort", "death", "vote", "cloche", "bell")
NIGHT_KEYWORDS = ("nuit", "night", "loup", "suspense", "ambiance")
DAY_KEYWORDS = ("jour", "day", "village")
VICTORY_KEYWORDS = ("victoire", "victory", "win")
AUDIO_EXTENSIONS = (".mp3", ".wav", ".ogg")

class AudioManager:
    def __init__(self):
        self.root = os.path.join(os.path.dirname(__file__), 'assets', 'audio')
        self.tracks = {"night": [], "day": [], "victory": []}
        self.cache = {}
        self.current_key = None
        self.current_sound = None
        self.discover()
        if profiles.get_setting('music_enabled', True):
            self.play_music()

    # ---------- découverte des fichiers ----------
    def discover(self):
        """Scanne assets/audio/ et classe les .mp3 par ambiance."""
        self.tracks = {"night": [], "day": [], "victory": []}
        try:
            names = sorted(os.listdir(self.root))
        except OSError:
            names = []
        for name in names:
            if not name.lower().endswith(AUDIO_EXTENSIONS):
                continue
            if name in CLICK_NAMES:
                # Le clic reste un effet sonore : ce n'est pas une ambiance.
                continue
            low = name.casefold()
            if any(word in low for word in SOUND_KEYWORDS):
                # Les effets sonores (mort, vote, cloche) ne sont pas des ambiances.
                continue
            if any(word in low for word in VICTORY_KEYWORDS):
                bucket = "victory"
            elif any(word in low for word in DAY_KEYWORDS):
                bucket = "day"
            elif any(word in low for word in NIGHT_KEYWORDS):
                bucket = "night"
            else:
                bucket = "night"
            self.tracks[bucket].append(name)
        return self.tracks

    def list_themes(self):
        """Thèmes musicaux disponibles pour l'ambiance (nuit et jour)."""
        self.discover()
        themes = list(self.tracks.get("night", []))
        for name in self.tracks.get("day", []):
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
    def _pick_theme(self, mode):
        mode = mode if mode in ("night", "day") else "night"
        choice = profiles.get_setting("music_theme", "")
        if choice and os.path.isfile(self._path(choice)):
            return choice
        for bucket in (mode, "night", "day"):
            # Un fichier supprimé depuis le démarrage ne doit pas être proposé.
            names = [n for n in (self.tracks.get(bucket) or []) if os.path.isfile(self._path(n))]
            if names:
                return names[0]
        return None

    def _music_volume(self):
        try:
            return max(0.0, min(1.0, float(profiles.get_setting('music_volume', 0.35))))
        except (TypeError, ValueError):
            return 0.35

    def play_music(self, mode=None):
        if not self._enabled('music_enabled', True):
            self.stop_music(); return
        name = self._pick_theme(mode)
        if not name:
            # Aucun fichier : on coupe proprement, sans erreur.
            self.stop_music()
            return
        path = self._path(name)
        try:
            if self.current_key == path and self.current_sound and self.current_sound.state == 'play':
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
        except Exception as exc:
            print(f"[AUDIO] Lecture impossible de {name}: {exc}")

    def stop_music(self):
        if self.current_sound:
            try:
                self.current_sound.stop()
            except Exception:
                pass
        self.current_key = None
        self.current_sound = None

    def set_music_theme(self, name):
        profiles.set_setting('music_theme', name or "")
        if self.current_sound:
            self.stop_music()
        self.play_music("night")

    # ---------- effets ----------
    def _enabled(self, key, default=True):
        return bool(profiles.get_setting(key, default))

    def _sfx_volume(self):
        try:
            return max(0.0, min(1.0, float(profiles.get_setting('sfx_volume', 0.8))))
        except (TypeError, ValueError):
            return 0.8

    def _sfx_name(self, key):
        if key == 'click':
            return self._first_existing(CLICK_NAMES)
        if key == 'victory':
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
        if not self._enabled('sfx_enabled', True):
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

    # ---------- réglages ----------
    def set_music_enabled(self, enabled):
        profiles.set_setting('music_enabled', bool(enabled))
        if enabled: self.play_music()
        else: self.stop_music()

    def set_sfx_enabled(self, enabled):
        profiles.set_setting('sfx_enabled', bool(enabled))

    def set_music_volume(self, value):
        value = max(0.0, min(1.0, float(value)))
        profiles.set_setting('music_volume', value)
        if self.current_sound:
            try:
                self.current_sound.volume = value
            except Exception:
                pass

    def set_sfx_volume(self, value):
        value = max(0.0, min(1.0, float(value)))
        profiles.set_setting('sfx_volume', value)
