"""Textes de narration et synthèse vocale multiplateforme (Android / Desktop).
Gère l'initialisation asynchrone du TextToSpeech Android en français
avec fallback sur plyer pour PC.

Réglages de voix (profiles.py) :
- narrator_volume : 0 à 100 % (défaut 100)
- narrator_speed : 0 à 100 % (défaut 50, vitesse normale ; 0 = 0,5×, 100 = 1,5×)
- narrator_voice : nom de la voix Android choisie (vide = voix par défaut)
L'ancienne clé voice_volume reste lue si narrator_volume est absente.
"""
import profiles
import soiree_badges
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
    "Ancien": "L'ancien se réveille.",
    "Idiot du Village": "L'idiot du village se réveille.",
    "Renard": "Le renard se réveille.",
    "Loup-Garou Blanc": "Le loup-garou blanc se réveille.",
    "Ange": "L'ange se réveille.",
    "Grand Méchant Loup": "Le grand méchant loup se réveille.",
    "Infect Père des Loups": "L'infect père des loups se réveille.",
    "Chien-Loup": "Le chien-loup se réveille.",
    "Enfant Sauvage": "L'enfant sauvage se réveille.",
    "Comédien": "Le comédien se réveille.",
    "Corbeau": "Le corbeau se réveille.",
    "Pyromane": "Le pyromane se réveille.",
    "Gitane": "La gitane se réveille.",
    "Bouc Émissaire": "Le bouc émissaire se réveille.",
    "Montreur d'Ours": "Le montreur d'ours se réveille.",
    "Deux Sœurs": "Les deux sœurs se réveillent.",
    "Trois Frères": "Les trois frères se réveillent.",
    "Juge Bègue": "Le juge bègue se réveille.",
    "Chevalier à l'Épée Rouillée": "Le chevalier à l'épée rouillée se réveille.",
    "Servante Dévouée": "La servante dévouée se réveille.",
    "Abominable Sectaire": "L'abominable sectaire se réveille.",
    "Garde Champêtre": "Le garde champêtre se réveille.",
    "Villageois-Villageois": "Le villageois se réveille.",
}

ROLE_PROMPTS = {
    "Voleur": "Regarde les deux cartes centrales et choisis.",
    "Cupidon": "Désigne deux joueurs à unir.",
    "Salvateur": "Choisis un joueur à protéger.",
    "Voyante": "Choisis un joueur à observer.",
    "Loup-Garou": "Choisissez votre victime.",
    "Sorcière": "Choisis si tu utilises une potion.",
    "Chasseur": "Choisis un joueur à éliminer, ou ne tire pas.",
    "Petite Fille": "Tu peux espionner les loups-garous.",
    "Joueur de flûte": "Charme deux joueurs.",
    "Chien-Loup": "Choisis ton camp pour toute la partie.",
    "Enfant Sauvage": "Choisis ton modèle.",
    "Renard": "Choisis le joueur central du groupe à flairer.",
    "Loup-Garou Blanc": "Choisis un autre loup à éliminer.",
    "Infect Père des Loups": "Choisis d'infecter la victime ou non.",
    "Grand Méchant Loup": "Choisis une seconde victime.",
    "Comédien": "Choisis une carte de pouvoir à utiliser, ou passe.",
    "Corbeau": "Désigne un joueur à accuser, ou passe.",
    "Pyromane": "Désigne une maison à brûler, ou passe.",
    "Gitane": "Choisis une carte Spiritisme, une question et un Spirite.",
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
    "Ancien": "L'ancien se rendort.",
    "Idiot du Village": "L'idiot du village se rendort.",
    "Renard": "Le renard se rendort.",
    "Loup-Garou Blanc": "Le loup-garou blanc se rendort.",
    "Ange": "L'ange se rendort.",
    "Grand Méchant Loup": "Le grand méchant loup se rendort.",
    "Infect Père des Loups": "L'infect père des loups se rendort.",
    "Chien-Loup": "Le chien-loup se rendort.",
    "Enfant Sauvage": "L'enfant sauvage se rendort.",
    "Comédien": "Le comédien se rendort.",
    "Corbeau": "Le corbeau se rendort.",
    "Pyromane": "Le pyromane se rendort.",
    "Gitane": "La gitane se rendort.",
    "Bouc Émissaire": "Le bouc émissaire se rendort.",
    "Montreur d'Ours": "Le montreur d'ours se rendort.",
    "Deux Sœurs": "Les deux sœurs se rendorment.",
    "Trois Frères": "Les trois frères se rendorment.",
    "Juge Bègue": "Le juge bègue se rendort.",
    "Chevalier à l'Épée Rouillée": "Le chevalier à l'épée rouillée se rendort.",
    "Servante Dévouée": "La servante dévouée se rendort.",
    "Abominable Sectaire": "L'abominable sectaire se rendort.",
    "Garde Champêtre": "Le garde champêtre se rendort.",
    "Villageois-Villageois": "Le villageois se rendort.",
}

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
        """Vitesse de lecture : 50 % = 1.0, de 0.5× à 1.5×."""
        try:
            value = float(profiles.get_setting("narrator_speed", 50))
        except (TypeError, ValueError):
            value = 50.0
        value = max(0.0, min(100.0, value))
        return 0.5 + value / 100.0

    def _apply_android_rate(self):
        if not self.android_tts:
            return
        try:
            self.android_tts.setSpeechRate(self.speech_rate())
        except Exception:
            pass

    def _android_voices(self):
        """Liste des voix du moteur Android (vide si indisponible)."""
        if not self.android_tts:
            return []
        try:
            voices = self.android_tts.getVoices()
            if not voices:
                return []
            iterator = voices.iterator()
            result = []
            while iterator.hasNext():
                result.append(iterator.next())
            return result
        except Exception:
            return []

    def _apply_android_settings(self):
        """Applique la vitesse et la voix choisie une fois le moteur prêt."""
        self._apply_android_rate()
        wanted = profiles.get_setting("narrator_voice", "") or ""
        if not wanted:
            return
        try:
            for voice in self._android_voices():
                if voice.getName() == wanted:
                    self.android_tts.setVoice(voice)
                    return
        except Exception:
            pass

    def set_rate(self):
        """Applique immédiatement la vitesse (réglage déjà enregistré)."""
        self._apply_android_rate()

    def set_voice(self, name):
        """Enregistre et applique la voix choisie."""
        profiles.set_setting("narrator_voice", name or "")
        self._apply_android_settings()

    def list_voices(self):
        """Voix disponibles sur Android (françaises d'abord)."""
        if platform != "android" or not self.is_android_ready:
            return []
        french, others, seen = [], [], set()
        for voice in self._android_voices():
            try:
                name = voice.getName() or ""
                if not name or name in seen:
                    continue
                seen.add(name)
                label, lang = name, ""
                try:
                    locale = voice.getLocale()
                    if locale is not None:
                        lang = (locale.getLanguage() or "").lower()
                        label = f"{locale.getDisplayName() or name} — {name}"
                except Exception:
                    pass
                target = french if lang == "fr" else others
                target.append({"name": name, "label": label})
            except Exception:
                continue
        french.sort(key=lambda item: item["label"].lower())
        others.sort(key=lambda item: item["label"].lower())
        return french + others

    def voice_label(self, name=None):
        if not name:
            return "Automatique"
        for voice in self.list_voices():
            if voice["name"] == name:
                return voice["label"]
        return name

    # ---------- initialisation ----------
    def _init_android_tts(self):
        try:
            from jnius import autoclass, PythonJavaClass, java_method, cast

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
                        self.outer.is_android_ready = True
                        self.outer.available = True
                        self.outer._apply_android_settings()

                        # Prononce les messages demandés pendant l'initialisation
                        while self.outer.pending_queue:
                            text = self.outer.pending_queue.pop(0)
                            self.outer._speak_android(text)

            self.listener = TTSInitListener(self)
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            context = cast("android.content.Context", PythonActivity.mActivity)
            self.android_tts = TextToSpeech(context, self.listener)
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
        text = ROLE_WAKE.get(role, f"Le rôle {role} se réveille.")
        prompt = ROLE_PROMPTS.get(role)
        if prompt:
            text = f"{text} {prompt}"
        return self.say(text)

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
                    role = (game.death_role_label(name)
                            if hasattr(game, "death_role_label") else game.player(name).role)
                    if role:
                        self.announce_role(name, role)
                    else:
                        self.say(f"{name} a été éliminé.")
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

    def soiree_summary(self, name, rows, badges):
        """Annonce le classement final et les titres de la soirée."""
        return self.say(soiree_badges.announcement_text(name, rows, badges))

    def announce_winner(self, winner):
        phrases = {
            "Village": "Les villageois ont triomphé. Le village est sauvé !",
            "Loups-Garous": "Les loups-garous ont remporté la partie. Le village est tombé.",
            "Amoureux": "L'amour a triomphé. Le couple remporte la partie !",
            "Joueur de flûte": "Le joueur de flûte a charmé tout le village. Il gagne seul !",
            "Loup-Garou Blanc": "Le loup-garou blanc est le dernier survivant. Il gagne seul !",
            "Ange": "L'ange a été éliminé au premier tour. Il gagne seul !",
            "Abominable Sectaire": "L'abominable sectaire a éliminé tous ceux qu'il détestait. Il gagne seul !",
            "Aucun": "Il n'y a aucun survivant. Aucun camp ne remporte la victoire.",
        }
        return self.say(phrases.get(winner, f"Victoire du camp {winner}."))
