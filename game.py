import random
from dataclasses import dataclass, field, asdict
from player import Player

BASE_ROLES = ("Villageois", "Loup-Garou", "Voyante", "Sorcière",
              "Chasseur", "Cupidon", "Voleur", "Petite Fille",
              "Salvateur", "Joueur de flûte")

# Le Salvateur agit après Cupidon et avant la Voyante.
# Le Joueur de flûte agit en dernier, après la Sorcière.
NIGHT_ORDER = ("Voleur", "Cupidon", "Salvateur", "Voyante", "Loup-Garou",
               "Sorcière", "Joueur de flûte")

# Rôles uniques : un seul exemplaire par partie, comme la Voyante.
UNIQUE_ROLES = ("Voyante", "Sorcière", "Voleur", "Chasseur", "Petite Fille",
                "Cupidon", "Salvateur", "Joueur de flûte")

class GameError(Exception):
    pass

@dataclass
class Game:
    names: list[str]
    role_counts: dict[str, int]
    players: list[Player] = field(default_factory=list)
    center_cards: list[str] = field(default_factory=list)
    night_number: int = 0
    phase: str = "setup"
    lovers: tuple[str, str] | None = None
    witch_life: bool = True
    witch_death: bool = True
    wolf_victim: str | None = None
    deaths: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    winner: str | None = None
    thief_done: bool = False
    cupid_done: bool = False
    seer_done: bool = False
    wolf_done: bool = False
    witch_done: bool = False
    salvateur_done: bool = False
    flute_done: bool = False
    protected: str | None = None
    last_protected: str | None = None
    charmed: list[str] = field(default_factory=list)
    pending_hunters: list[str] = field(default_factory=list)
    current_night_role: str | None = None
    action_log: list[dict] = field(default_factory=list)
    paused: bool = False
    timer_remaining: int | None = None

    def __post_init__(self):
        if not 4 <= len(self.names) <= 30:
            raise GameError("Il faut entre 4 et 30 joueurs.")
        if any(not n.strip() for n in self.names):
            raise GameError("Les pseudos ne peuvent pas être vides.")
        if len({n.casefold() for n in self.names}) != len(self.names):
            raise GameError("Les pseudos doivent être uniques.")
        # L'ordre des joueurs est préparé dans l'écran de composition et reste stable.
        counts = {r: int(self.role_counts.get(r, 0)) for r in BASE_ROLES}
        if any(v < 0 for v in counts.values()):
            raise GameError("Un compteur de rôle ne peut pas être négatif.")
        for role in UNIQUE_ROLES:
            if counts[role] > 1:
                raise GameError(f"Un seul rôle {role} maximum par partie.")
        expected = len(self.names) + (2 if counts["Voleur"] else 0)
        if sum(counts.values()) != expected:
            raise GameError(f"La composition doit contenir {expected} cartes" +
                             (" (joueurs + 2 cartes centrales avec le Voleur)." if counts["Voleur"] else "."))
        deck = [r for r, c in counts.items() for _ in range(c)]
        # If the Voleur is part of the selected player roles, guarantee that
        # at least one copy is dealt to a player rather than accidentally
        # placing the only Voleur card among the two center cards.
        guaranteed_thief = None
        if counts["Voleur"]:
            deck.remove("Voleur")
            guaranteed_thief = "Voleur"
        random.shuffle(deck)
        dealt = [guaranteed_thief] + [deck.pop() for _ in range(len(self.names) - 1)] if guaranteed_thief else [deck.pop() for _ in self.names]
        random.shuffle(dealt)
        self.players = [Player(n, role) for n, role in zip(self.names, dealt)]
        self.center_cards = deck[:] if counts["Voleur"] else []

    @property
    def living(self):
        return [p for p in self.players if p.alive]

    def player(self, name):
        for p in self.players:
            if p.pseudo == name:
                return p
        raise GameError("Joueur introuvable.")

    def start(self):
        self.phase = "night"
        if self.night_number == 0:
            self.night_number = 1
        return "Le village s'endort. Tout le monde ferme les yeux. La nuit commence."

    def flute_targets(self):
        """Joueurs vivants que le Joueur de flûte peut encore charmer."""
        return [p for p in self.living
                if p.role != "Joueur de flûte" and p.pseudo not in self.charmed]

    def next_night_role(self):
        flags = {"Voleur": self.thief_done, "Cupidon": self.cupid_done,
                 "Salvateur": self.salvateur_done,
                 "Voyante": self.seer_done, "Loup-Garou": self.wolf_done,
                 "Sorcière": self.witch_done, "Joueur de flûte": self.flute_done}
        for role in NIGHT_ORDER:
            if role in ("Voleur", "Cupidon") and self.night_number > 1:
                continue
            if role == "Sorcière":
                can_save = self.witch_life and bool(self.wolf_victim)
                can_poison = self.witch_death
                if not can_save and not can_poison:
                    self.witch_done = True
                    continue
            if role == "Joueur de flûte":
                if not self.flute_targets():
                    self.flute_done = True
                    continue
            if any(p.alive and p.role == role for p in self.players) and not flags[role]:
                self.current_night_role = role
                return role
        self.current_night_role = None
        return None

    def thief_choose(self, player_name, center_index):
        thief = self.player(player_name)
        if thief.role != "Voleur" or self.night_number != 1 or self.thief_done:
            raise GameError("Action du Voleur indisponible.")
        if center_index not in (0, 1) or len(self.center_cards) != 2:
            raise GameError("Carte centrale invalide.")
        thief.role, self.center_cards[center_index] = self.center_cards[center_index], thief.role
        self.thief_done = True
        self.action_log.append({"night": self.night_number, "action": "Voleur", "player": player_name, "result": thief.role})
        return thief.role

    def cupid_choose(self, first, second):
        if self.night_number != 1 or self.cupid_done or first == second:
            raise GameError("Sélection des amoureux invalide.")
        self.player(first); self.player(second)
        self.lovers = (first, second)
        self.player(first).lover = second
        self.player(second).lover = first
        self.cupid_done = True
        self.action_log.append({"night": self.night_number, "action": "Cupidon", "couple": [first, second]})

    def seer_reveal(self, target):
        if self.seer_done:
            raise GameError("La Voyante a déjà utilisé son pouvoir cette nuit.")
        p = self.player(target)
        if not p.alive:
            raise GameError("Ce joueur est éliminé.")
        self.seer_done = True
        self.action_log.append({"night": self.night_number, "action": "Voyante", "target": target, "result": p.role})
        return p.role

    def salvateur_protect(self, target):
        if self.salvateur_done:
            raise GameError("Le Salvateur a déjà protégé quelqu'un cette nuit.")
        p = self.player(target)
        if not p.alive:
            raise GameError("Ce joueur est éliminé.")
        if self.last_protected and target == self.last_protected:
            raise GameError("Le Salvateur ne peut pas protéger la même personne deux nuits de suite.")
        self.protected = target
        self.salvateur_done = True
        self.action_log.append({"night": self.night_number, "action": "Salvateur", "target": target})
        return target

    def wolves_choose(self, target):
        p = self.player(target)
        if not p.alive or p.role == "Loup-Garou":
            raise GameError("Cible des Loups invalide.")
        self.wolf_victim = target
        self.wolf_done = True
        self.action_log.append({"night": self.night_number, "action": "Loups-Garous", "target": target})
        if target == self.protected:
            self.action_log.append({"night": self.night_number, "action": "Salvateur",
                                    "target": target, "result": "protégé"})

    def flute_choose(self, first, second=None):
        if self.flute_done:
            raise GameError("Le Joueur de flûte a déjà charmé cette nuit.")
        available = {p.pseudo for p in self.flute_targets()}
        picks = []
        for name in (first, second):
            if not name:
                continue
            if name in picks:
                raise GameError("Choisis deux joueurs différents.")
            if name not in available:
                raise GameError(f"{name} est déjà charmé, éliminé ou introuvable.")
            picks.append(name)
        if not picks:
            raise GameError("Choisis au moins un joueur à charmer.")
        if len(picks) < 2 and len(available) >= 2:
            raise GameError("Le Joueur de flûte doit charmer deux joueurs.")
        self.charmed.extend(picks)
        self.flute_done = True
        self.action_log.append({"night": self.night_number, "action": "Joueur de flûte", "charmed": picks})
        self._check_winner()
        return picks

    def witch_act(self, save=False, poison_target=None):
        if self.witch_done:
            raise GameError("La Sorcière a déjà agi.")
        if save and poison_target and poison_target == self.wolf_victim:
            raise GameError("La Sorcière ne peut pas sauver et empoisonner la même personne pendant la même nuit.")
        if save:
            if not self.witch_life or not self.wolf_victim:
                raise GameError("Potion de vie indisponible.")
            self.witch_life = False
            self.wolf_victim = None
        if poison_target:
            if not self.witch_death:
                raise GameError("Potion de mort indisponible.")
            target = self.player(poison_target)
            if not target.alive:
                raise GameError("La cible est déjà morte.")
            self.witch_death = False
            self._kill(poison_target, "potion")
        self.witch_done = True
        self.action_log.append({"night": self.night_number, "action": "Sorcière", "save": bool(save), "poison": poison_target})

    def _kill(self, name, cause):
        p = self.player(name)
        if not p.alive:
            return []
        p.alive = False
        if name not in self.deaths:
            self.deaths.append(name)
        if p.role == "Chasseur" and name not in self.pending_hunters:
            self.pending_hunters.append(name)
        cascaded = []
        if p.lover:
            lover = self.player(p.lover)
            if lover.alive:
                lover.alive = False
                if lover.pseudo not in self.deaths:
                    self.deaths.append(lover.pseudo)
                if lover.role == "Chasseur" and lover.pseudo not in self.pending_hunters:
                    self.pending_hunters.append(lover.pseudo)
                cascaded.append(lover.pseudo)
        return cascaded

    def resolve_hunter(self, hunter_name, target):
        if hunter_name not in self.pending_hunters:
            raise GameError("Ce Chasseur n'a pas de tir en attente.")
        victim = self.player(target)
        if not victim.alive or victim.pseudo == hunter_name:
            raise GameError("Cible invalide.")
        self.pending_hunters.remove(hunter_name)
        self._kill(target, "hunter")
        self._check_winner()

    def finish_night(self):
        if self.wolf_victim:
            if self.protected and self.wolf_victim == self.protected:
                # Le Salvateur a couvert cette victime : elle survit à la nuit.
                self.action_log.append({"night": self.night_number, "action": "Salvateur",
                                        "target": self.protected, "result": "protection réussie"})
            else:
                self._kill(self.wolf_victim, "wolves")
        self.wolf_victim = None
        self.phase = "day"
        result = list(dict.fromkeys(self.deaths))
        self.history.append({"night": self.night_number, "deaths": result[:]})
        self._check_winner()
        return result

    def vote(self, target):
        p = self.player(target)
        if self.phase != "day" or not p.alive:
            raise GameError("Vote invalide.")
        self._kill(target, "vote")
        self.action_log.append({"night": self.night_number, "action": "Vote", "target": target})
        self._check_winner()
        return target

    def _check_winner(self):
        alive = self.living
        wolves = [p for p in alive if p.role == "Loup-Garou"]
        nonwolves = [p for p in alive if p.role != "Loup-Garou"]
        flute = next((p for p in alive if p.role == "Joueur de flûte"), None)
        others = [p for p in alive if flute is None or p.pseudo != flute.pseudo]
        if flute and len(alive) > 1 and others and all(p.pseudo in self.charmed for p in others):
            self.winner = "Joueur de flûte"
        elif self.lovers and len(alive) == 2 and {p.pseudo for p in alive} == set(self.lovers):
            self.winner = "Amoureux"
        elif not wolves:
            self.winner = "Village"
        elif not nonwolves:
            self.winner = "Loups-Garous"
        if self.winner:
            self.phase = "finished"

    def next_day(self):
        self.night_number += 1
        self.deaths = []
        self.wolf_victim = None
        self.thief_done = self.cupid_done = self.seer_done = False
        self.wolf_done = self.witch_done = False
        self.salvateur_done = self.flute_done = False
        self.last_protected = self.protected
        self.protected = None
        self.current_night_role = None
        self.phase = "night"
        return "Le village s'endort. Tout le monde ferme les yeux. La nuit commence."

    def to_dict(self):
        data = asdict(self)
        data["players"] = [p.to_dict() for p in self.players]
        data["lovers"] = list(self.lovers) if self.lovers else None
        return data

    @classmethod
    def from_dict(cls, data):
        obj = cls.__new__(cls)
        for key, value in data.items():
            setattr(obj, key, value)
        obj.players = [Player(**p) for p in data.get("players", [])]
        # Compatibilité avec les sauvegardes antérieures à la version 1.0.0.5.
        defaults = {"timer_remaining": None, "action_log": [], "paused": False,
                    "salvateur_done": False, "flute_done": False,
                    "protected": None, "last_protected": None, "charmed": []}
        for key, value in defaults.items():
            if not hasattr(obj, key) or getattr(obj, key) is None:
                setattr(obj, key, value if not isinstance(value, list) else list(value))
        if not isinstance(getattr(obj, "charmed", None), list):
            obj.charmed = []
        obj.lovers = tuple(data["lovers"]) if data.get("lovers") else None
        obj.pending_hunters = data.get("pending_hunters", [])
        return obj
