"""Textes de narration et synthèse vocale multiplateforme (Android / Desktop).
Gère l'initialisation asynchrone du TextToSpeech Android en français
avec fallback sur plyer pour PC.

Réglages de voix (profiles.py) :
- narrator_volume : 0 à 100 % (défaut 100, plus fort que la version 1.0.0.4)
- narrator_speed  : 0 à 100 % (défaut 55, soit une vitesse normale)
L'ancienne clé voice_volume reste lue si narrator_volume est absente.
"""
import profiles
from kivy.utils import platform

ROLE_WAKE = {
    "Voleur": "Le voleur se réveille.",
    "Cupidon": "Cupidon se réveille.",
    "Salvateur": "Le salvateur se réveille.",
    "Voyante": "La voyante se réveille.",
    "Loup-Garou": "Les loups-garous se réveillent.",
    "Sorcière": "La sorcière se réveille.",
    "Chasseur": "Le chasseur se réveille.",
    "Petite Fille": "La petite fille se réveille.",
    "Joueur de flûte": "Le joueur de flûte se réveille.",
    "Villageois": "Les villageois se réveillent.",
}

ROLE_SLEEP = {
    "Voleur": "Le voleur se rendort.",
    "Cupidon": "Cupidon se rendort.",
    "Salvateur": "Le salvateur se rendort.",
    "Voyante": "La voyante se rendort.",
    "Loup-Garou": "Les loups-garous se rendorment.",
    "Sorcière": "La sorcière se rendort.",
    "Chasseur": "Le chasseur se rendort.",
    "Petite Fille": "La petite fille se rendort.",
    "Joueur de flûte": "Le joueur de flûte se rendort.",
    "Villageois": "Les villageois se rendorment.",
}

SPEECH_RATE_MIN = 0.5
SPEECH_RATE_MAX = 2.0

class Narrator:
    def __init__(self):
        self.available = False
        self.android_tts = None
        self.is_android_ready = False
        self.pending_queue = []

        if platform == "android":
            self._init_android_tts()
        else:
            self._init_plyer_tts()

    # ---------- réglages ----------
    def voice_volume(self):
        """Volume de la voix entre 0.0 et 1.0."""
        value = profiles.get_setting("narrator_volume", None)
        if value is None:
            value = float(profiles.get_setting("voice_volume", 1.0)) * 100.0
        try:
            return max(0.0, min(1.0, float(value) / 100.0))
        except (TypeError, ValueError):
            return 1.0

    def speech_rate(self):
        """Vitesse de lecture entre SPEECH_RATE_MIN et SPEECH_RATE_MAX."""
        try:
            percent = float(profiles.get_setting("narrator_speed", 55))
        except (TypeError, ValueError):
            percent = 55.0
        percent = max(0.0, min(100.0, percent))
        return SPEECH_RATE_MIN + (SPEECH_RATE_MAX - SPEECH_RATE_MIN) * (percent / 100.0)

    def apply_settings(self):
        """Réapplique volume et vitesse sur le moteur Android déjà initialisé."""
        if platform == "android" and self.android_tts and self.is_android_ready:
            try:
                self.android_tts.setSpeechRate(self.speech_rate())
            except Exception:
                pass

    # ---------- initialisation ----------
    def _init_android_tts(self):
        try:
            from jnius import autoclass, PythonJavaClass, java_method
            from android import activity

            TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
            Locale = autoclass("java.util.Locale")

            class TTSInitListener(PythonJavaClass):
                __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]
                __javacontext__ = "app"

                def __init__(self, outer):
                    super().__init__()
                    self.outer = outer

                @java_method("(I)V")
                def onInit(self, status):
                    if status == TextToSpeech.SUCCESS:
                        try:
                            # Définition de la voix française
                            res = self.outer.android_tts.setLanguage(Locale.FRENCH)
                            if res in (TextToSpeech.LANG_MISSING_DATA, TextToSpeech.LANG_NOT_SUPPORTED):
                                self.outer.android_tts.setLanguage(Locale.getDefault())
                        except Exception:
                            pass
                        try:
                            self.outer.android_tts.setSpeechRate(self.outer.speech_rate())
                        except Exception:
                            pass
                        self.outer.is_android_ready = True
                        self.outer.available = True

                        # Prononce les messages demandés pendant l'initialisation
                        while self.outer.pending_queue:
                            text = self.outer.pending_queue.pop(0)
                            self.outer._speak_android(text)

            self.listener = TTSInitListener(self)
            self.android_tts = TextToSpeech(activity, self.listener)
        except Exception:
            self._init_plyer_tts()

    def _init_plyer_tts(self):
        try:
            from plyer import tts
            self.tts = tts
            self.available = True
        except Exception:
            self.available = False

    # ---------- lecture ----------
    def _android_params(self):
        """Bundle Android avec le volume de la voix (KEY_PARAM_VOLUME)."""
        try:
            from jnius import autoclass
            TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
            Bundle = autoclass("android.os.Bundle")
            params = Bundle()
            key = getattr(getattr(TextToSpeech, "Engine", TextToSpeech), "KEY_PARAM_VOLUME", "volume")
            params.putFloat(key, float(self.voice_volume()))
            return params
        except Exception:
            return None

    def _speak_android(self, text):
        from jnius import autoclass
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        self.apply_settings()
        self.android_tts.speak(text, TextToSpeech.QUEUE_FLUSH, self._android_params(), "LG_NARRATOR")

    def _speak_desktop(self, text):
        volume = self.voice_volume()
        try:
            self.tts.speak(message=text, volume=volume)
            return
        except Exception:
            pass
        try:
            self.tts.speak(message=text)
        except Exception:
            try:
                self.tts.speak(text)
            except Exception:
                pass

    def say(self, text, private=False):
        if private or not profiles.get_setting("voice", True):
            return text

        if platform == "android" and self.android_tts:
            if self.is_android_ready:
                try:
                    self._speak_android(text)
                except Exception:
                    pass
            else:
                self.pending_queue.append(text)
        elif self.available and hasattr(self, "tts") and self.tts:
            try:
                self._speak_desktop(text)
            except Exception:
                pass
        return text

    # ---------- textes de partie ----------
    def night_start(self):
        return self.say("La nuit tombe sur le village. Tout le monde ferme les yeux.")

    def wake(self, role):
        return self.say(ROLE_WAKE.get(role, f"Le rôle {role} se réveille."))

    def sleep(self, role):
        return self.say(ROLE_SLEEP.get(role, f"Le rôle {role} se rendort."))

    def lovers_reveal(self):
        self.say("Tout le monde se réveille pour découvrir les deux amoureux.")
        return self.say("Tout le monde se rendort.")

    def night_end(self):
        return self.say("La nuit est terminée. Le village va se réveiller.")

    def village_wakes(self):
        return self.say("Le jour se lève sur le village.")

    def morning(self, deaths, game=None):
        if not deaths:
            return self.say("Cette nuit, personne n'a été éliminé.")
        if len(deaths) == 1:
            self.say("Cette nuit, un habitant a perdu la vie.")
        else:
            self.say("Cette nuit, plusieurs habitants ont perdu la vie.")
        if game:
            for name in deaths:
                try:
                    self.announce_role(name, game.player(name).role)
                except Exception:
                    pass

    def announce_role(self, name, role):
        return self.say(f"{name}, qui était {role}, a été éliminé.")

    def vote_start(self):
        return self.say("Le village doit maintenant désigner un suspect.")

    def vote_end(self):
        return self.say("Le vote est terminé.")

    def hunter_prompt(self):
        return self.say("Le chasseur peut utiliser son dernier pouvoir et éliminer un joueur.")

    def hunter_done(self):
        return self.say("Le pouvoir du chasseur a été utilisé.")

    def protect_result(self, name):
        return self.say(f"{name} est protégé cette nuit.")

    def charm_result(self, names):
        if not names:
            return self.say("Le joueur de flûte n'a charmé personne cette nuit.")
        return self.say("Le joueur de flûte a charmé " + " et ".join(names) + ".")

    def announce_winner(self, winner):
        phrases = {
            "Village": "Les villageois ont triomphé. Le village est sauvé !",
            "Loups-Garous": "Les loups-garous ont remporté la partie. Le village est tombé.",
            "Amoureux": "L'amour a triomphé. Le couple remporte la partie !",
            "Joueur de flûte": "Le joueur de flûte a charmé tout le village. Il gagne seul !",
        }
        return self.say(phrases.get(winner, f"Victoire du camp {winner}."))
