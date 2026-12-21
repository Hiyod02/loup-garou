import random
from dataclasses import dataclass, field, asdict
from functools import wraps
from player import Player

BASE_ROLES = (
    "Villageois", "Loup-Garou", "Voyante", "Sorcière", "Chasseur", "Cupidon",
    "Voleur", "Petite Fille", "Salvateur", "Joueur de flûte",
    "Ancien", "Idiot du Village", "Renard",
    "Loup-Garou Blanc", "Ange", "Grand Méchant Loup", "Infect Père des Loups",
    "Chien-Loup", "Enfant Sauvage",
)

# Loups-Garous qui dévorent ensemble chaque nuit.
WOLF_ROLES = ("Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups")
# Le Loup-Garou Blanc dévore aussi avec la meute, mais son objectif est solitaire.
WOLF_TEAM = WOLF_ROLES + ("Loup-Garou Blanc",)
# Rôles solitaires : chacun a son propre objectif de victoire.
SOLO_ROLES = ("Joueur de flûte", "Loup-Garou Blanc", "Ange")
# Rôles qui agissent la première nuit uniquement.
FIRST_NIGHT_ROLES = ("Voleur", "Cupidon", "Chien-Loup", "Enfant Sauvage")
# Pouvoirs du village perdus quand le village élimine l'Ancien.
VILLAGE_POWER_ROLES = ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur",
                       "Renard")
# Pouvoirs nocturnes qu'un joueur infecté par l'Infect Père des Loups conserve.
KEPT_POWER_ROLES = ("Renard", "Salvateur", "Voyante", "Sorcière")

# Ordre de réveil des rôles pendant la nuit (ordre officiel du Pacte, p. 24).
# Voleur, Cupidon, Voyante, Renard, Enfant Sauvage, Salvateur, puis les loups
# (le Chien-Loup choisit juste avant de les rejoindre), le Loup-Garou Blanc,
# l'Infect Père des Loups, le Grand Méchant Loup, la Sorcière et le Joueur de flûte.
NIGHT_ORDER = (
    "Voleur", "Cupidon", "Voyante", "Renard", "Enfant Sauvage", "Salvateur",
    "Chien-Loup", "Loup-Garou", "Loup-Garou Blanc", "Infect Père des Loups",
    "Grand Méchant Loup", "Sorcière", "Joueur de flûte",
)
# Le Grand Méchant Loup perd sa seconde victime dès qu'un Loup-Garou, un
# Enfant Sauvage ou un Chien-Loup est éliminé (texte officiel du Pacte).
GM_STOP_ROLES = ("Chien-Loup", "Enfant Sauvage")

# Rôles uniques : un seul exemplaire par partie, comme la Voyante.
UNIQUE_ROLES = ("Voyante", "Sorcière", "Voleur", "Chasseur", "Petite Fille",
                "Cupidon", "Salvateur", "Joueur de flûte", "Ancien",
                "Idiot du Village", "Renard", "Loup-Garou Blanc", "Ange",
                "Grand Méchant Loup", "Infect Père des Loups", "Chien-Loup",
                "Enfant Sauvage")


class GameError(Exception):
    pass


# Modèles de composition automatiques, modifiables ensuite dans l'écran
# de composition. Le Voleur ajoute deux cartes centrales : son total de
# cartes vaut donc le nombre de joueurs + 2.
CLASSIC_NON_WOLF = ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur",
                    "Petite Fille", "Voleur", "Joueur de flûte")
PACTE_NON_WOLF = ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur",
                  "Renard", "Ancien", "Idiot du Village", "Petite Fille",
                  "Chien-Loup", "Enfant Sauvage", "Joueur de flûte", "Voleur",
                  "Ange")
PACTE_WOLVES = (("Infect Père des Loups", 8), ("Grand Méchant Loup", 12),
                ("Loup-Garou Blanc", 16))
def preset_composition(player_count, model="classique"):
    """Composition conseillée pour un nombre de joueurs (4 à 30).

    Le modèle « Classique » utilise les rôles de base ; le modèle « Pacte »
    ajoute les rôles du Pacte dès que le nombre de joueurs le permet. Le
    résultat est un dictionnaire de compteurs valide pour Game.
    """
    n = int(player_count)
    if not 4 <= n <= 30:
        raise GameError("Il faut entre 4 et 30 joueurs.")
    key = str(model or "classique").strip().lower()
    if key not in ("classique", "pacte"):
        raise GameError("Modèle de composition inconnu.")
    counts = {role: 0 for role in BASE_ROLES}
    wolf_total = max(1, n // 4)
    named_wolves = []
    if key == "pacte":
        for role, threshold in PACTE_WOLVES:
            if n >= threshold and len(named_wolves) < wolf_total - 1:
                named_wolves.append(role)
    counts["Loup-Garou"] = max(1, wolf_total - len(named_wolves))
    for role in named_wolves:
        counts[role] = 1
    wolf_cards = sum(counts[role] for role in WOLF_TEAM)
    remaining_players = n - wolf_cards
    priority = PACTE_NON_WOLF if key == "pacte" else CLASSIC_NON_WOLF
    # Garde au moins un Villageois simple pour ne pas transformer la partie
    # en liste de pouvoirs uniques à petit effectif.
    villagers_reserve = max(1, n // 6)
    max_uniques = max(0, remaining_players - villagers_reserve)
    for role in priority[:max_uniques]:
        counts[role] = 1
    extra = 2 if counts["Voleur"] else 0
    counts["Villageois"] = n + extra - sum(counts.values())
    return counts


def _undoable(method):
    """Enregistre l'état du jeu juste avant une action du meneur."""
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        snapshot = self._state_dict()
        context = getattr(self, "_action_context", "night")
        result = method(self, *args, **kwargs)
        self.undo_stack.append({"state": snapshot, "context": context})
        if len(self.undo_stack) > 25:
            del self.undo_stack[:-25]
        return result
    return wrapper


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
    # Rôles du Pacte : Grand Méchant Loup, Infect Père des Loups, Loup-Garou Blanc.
    gm_victim: str | None = None
    infected_target: str | None = None
    infect_used: bool = False
    infect_done: bool = False
    gm_done: bool = False
    white_done: bool = False
    # Renard.
    renard_done: bool = False
    renard_power: bool = True
    # Chien-Loup et Enfant Sauvage (première nuit).
    chien_done: bool = False
    enfant_done: bool = False
    # Ancien.
    ancien_resist: bool = True
    village_powers_lost: bool = False
    # Idiot du Village.
    idiot_revealed: bool = False
    # Vrai dès qu'un joueur réellement loup a été éliminé.
    wolf_dead_ever: bool = False
    # Historique d'annulation : chaque entrée contient l'état avant une
    # action du meneur (pouvoir, élimination, vote, tir du Chasseur).
    undo_stack: list[dict] = field(default_factory=list)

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

    def alive_with_role(self, role):
        return [p for p in self.players if p.alive and p.role == role]

    def kept_power_role(self, p):
        """Pouvoir nocturne conservé par un joueur infecté (règle du Pacte)."""
        if p.role != "Loup-Garou" or not self.infect_used:
            return None
        if not any(e.get("action") == "Infect Père des Loups" and e.get("target") == p.pseudo
                   and e.get("result") == "infecté, devient Loup-Garou"
                   for e in self.action_log):
            return None
        role = p.initial_role
        if role == "Voleur":
            # Le Voleur a pu prendre un rôle à pouvoir nocturne la première nuit.
            for e in self.action_log:
                if e.get("action") == "Voleur" and e.get("player") == p.pseudo:
                    role = e.get("result")
        return role if role in KEPT_POWER_ROLES else None

    def has_night_role(self, role):
        """Vrai si un joueur vivant détient ce rôle ou son pouvoir conservé."""
        return any(p.alive and (p.role == role or self.kept_power_role(p) == role)
                   for p in self.players)

    def flute_targets(self):
        """Joueurs vivants que le Joueur de flûte peut encore charmer."""
        return [p for p in self.living
                if p.role != "Joueur de flûte" and p.pseudo not in self.charmed]

    def gm_targets(self):
        """Victimes possibles pour la seconde proie du Grand Méchant Loup."""
        return [p.pseudo for p in self.living
                if p.role not in WOLF_TEAM and p.pseudo != self.wolf_victim
                and p.pseudo != self.infected_target]

    def white_wolf_targets(self):
        """Autres loups que le Loup-Garou Blanc peut éliminer."""
        return [p.pseudo for p in self.living if p.role in WOLF_ROLES]

    def next_night_role(self):
        if self.winner or self.phase == "finished":
            self.current_night_role = None
            return None
        flags = {"Voleur": self.thief_done, "Cupidon": self.cupid_done,
                 "Chien-Loup": self.chien_done, "Enfant Sauvage": self.enfant_done,
                 "Renard": self.renard_done, "Salvateur": self.salvateur_done,
                 "Voyante": self.seer_done, "Loup-Garou": self.wolf_done,
                 "Infect Père des Loups": self.infect_done,
                 "Grand Méchant Loup": self.gm_done,
                 "Loup-Garou Blanc": self.white_done,
                 "Sorcière": self.witch_done, "Joueur de flûte": self.flute_done}
        for role in NIGHT_ORDER:
            if role in FIRST_NIGHT_ROLES and self.night_number > 1:
                continue
            if role in VILLAGE_POWER_ROLES and self.village_powers_lost:
                continue
            if role == "Loup-Garou":
                if not any(p.alive and p.role in WOLF_TEAM for p in self.players):
                    continue
                # S'il ne reste que des loups vivants, la meute n'a aucune
                # cible : on saute son tour au lieu d'afficher un écran vide.
                if not any(p.alive and p.role not in WOLF_TEAM for p in self.players):
                    self.wolf_done = True
                    continue
            elif not self.has_night_role(role):
                continue
            if flags[role]:
                continue
            if role == "Sorcière":
                can_save = self.witch_life and bool(self.wolf_victim)
                can_poison = self.witch_death
                if not can_save and not can_poison:
                    self.witch_done = True
                    continue
            elif role == "Joueur de flûte":
                if not self.flute_targets():
                    self.flute_done = True
                    continue
            elif role == "Infect Père des Loups":
                if self.infect_used or not self.wolf_victim:
                    self.infect_done = True
                    continue
            elif role == "Grand Méchant Loup":
                if self.wolf_dead_ever or not self.gm_targets():
                    self.gm_done = True
                    continue
            elif role == "Loup-Garou Blanc":
                # Une nuit sur deux (nuits paires) et seulement s'il reste un loup.
                if self.night_number % 2 != 0 or not self.white_wolf_targets():
                    self.white_done = True
                    continue
            elif role == "Renard":
                if not self.renard_power:
                    self.renard_done = True
                    continue
            self.current_night_role = role
            return role
        self.current_night_role = None
        return None

    def thief_must_swap(self):
        """Vrai si les deux cartes centrales sont des Loups-Garous."""
        return len(self.center_cards) == 2 and all(r in WOLF_TEAM for r in self.center_cards)

    @_undoable
    def thief_choose(self, player_name, center_index=None):
        """Le Voleur échange sa carte contre une carte centrale, ou la garde."""
        thief = self.player(player_name)
        if thief.role != "Voleur" or self.night_number != 1 or self.thief_done:
            raise GameError("Action du Voleur indisponible.")
        if len(self.center_cards) != 2:
            raise GameError("Carte centrale invalide.")
        if center_index is None:
            # Règle officielle : si les deux cartes centrales sont des
            # Loups-Garous, le Voleur est obligé d'en prendre une.
            if self.thief_must_swap():
                raise GameError("Les deux cartes centrales sont des Loups-Garous : le Voleur doit en prendre une.")
            self.thief_done = True
            self.action_log.append({"night": self.night_number, "action": "Voleur",
                                    "player": player_name, "result": "Voleur"})
            return "Voleur"
        if center_index not in (0, 1):
            raise GameError("Carte centrale invalide.")
        thief.role, self.center_cards[center_index] = self.center_cards[center_index], thief.role
        self.thief_done = True
        self.action_log.append({"night": self.night_number, "action": "Voleur", "player": player_name, "result": thief.role})
        return thief.role

    @_undoable
    def cupid_choose(self, first, second):
        if self.night_number != 1 or self.cupid_done or first == second:
            raise GameError("Sélection des amoureux invalide.")
        self.player(first); self.player(second)
        self.lovers = (first, second)
        self.player(first).lover = second
        self.player(second).lover = first
        self.cupid_done = True
        self.action_log.append({"night": self.night_number, "action": "Cupidon", "couple": [first, second]})

    @_undoable
    def seer_reveal(self, target):
        if self.seer_done:
            raise GameError("La Voyante a déjà utilisé son pouvoir cette nuit.")
        p = self.player(target)
        if not p.alive:
            raise GameError("Ce joueur est éliminé.")
        self.seer_done = True
        self.action_log.append({"night": self.night_number, "action": "Voyante", "target": target, "result": p.role})
        return p.role

    @_undoable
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

    @_undoable
    def wolves_choose(self, target):
        p = self.player(target)
        if not p.alive or p.role in WOLF_TEAM:
            raise GameError("Cible des Loups invalide.")
        self.wolf_victim = target
        self.wolf_done = True
        self.action_log.append({"night": self.night_number, "action": "Loups-Garous", "target": target})
        if target == self.protected:
            self.action_log.append({"night": self.night_number, "action": "Salvateur",
                                    "target": target, "result": "protégé"})

    @_undoable
    def infect_act(self, infect=True):
        """L'Infect Père des Loups transforme (ou non) la victime des loups."""
        if self.infect_done:
            raise GameError("L'Infect Père des Loups a déjà agi cette nuit.")
        if not any(p.alive and p.role == "Infect Père des Loups" for p in self.players):
            raise GameError("L'Infect Père des Loups est indisponible.")
        if not infect:
            self.infect_done = True
            return None
        if self.infect_used:
            raise GameError("L'Infect Père des Loups a déjà utilisé son pouvoir.")
        victim = self.wolf_victim
        if not victim:
            raise GameError("Aucune victime des Loups à infecter.")
        p = self.player(victim)
        self.infect_done = True
        self.infect_used = True
        if p.role == "Ancien" and self.ancien_resist:
            # L'Ancien n'est pas affecté par sa première morsure.
            self.ancien_resist = False
            self.wolf_victim = None
            self.action_log.append({"night": self.night_number, "action": "Infect Père des Loups",
                                    "target": victim, "result": "résiste : aucune infection"})
            return f"{victim} résiste à la morsure : il n'est pas infecté."
        p.role = "Loup-Garou"
        self.infected_target = victim
        self.wolf_victim = None
        self.action_log.append({"night": self.night_number, "action": "Infect Père des Loups",
                                "target": victim, "result": "infecté, devient Loup-Garou"})
        return f"{victim} est infecté : il devient Loup-Garou."

    @_undoable
    def gm_choose(self, target):
        """Seconde victime du Grand Méchant Loup."""
        if self.gm_done:
            raise GameError("Le Grand Méchant Loup a déjà agi cette nuit.")
        if self.wolf_dead_ever:
            raise GameError("Le Grand Méchant Loup ne peut plus dévorer de seconde victime.")
        if not any(p.alive and p.role == "Grand Méchant Loup" for p in self.players):
            raise GameError("Le Grand Méchant Loup est indisponible.")
        victim = self.player(target)
        if (not victim.alive or victim.role in WOLF_TEAM
                or target == self.wolf_victim or target == self.infected_target):
            raise GameError("Cible du Grand Méchant Loup invalide.")
        self.gm_victim = target
        self.gm_done = True
        self.action_log.append({"night": self.night_number, "action": "Grand Méchant Loup",
                                "target": target})
        return target

    @_undoable
    def white_wolf_choose(self, target):
        """Le Loup-Garou Blanc élimine un autre loup, une nuit sur deux."""
        if self.white_done:
            raise GameError("Le Loup-Garou Blanc a déjà agi cette nuit.")
        if self.night_number % 2 != 0:
            raise GameError("Le Loup-Garou Blanc n'agit qu'une nuit sur deux.")
        if not any(p.alive and p.role == "Loup-Garou Blanc" for p in self.players):
            raise GameError("Le Loup-Garou Blanc est indisponible.")
        victim = self.player(target)
        if not victim.alive or victim.role not in WOLF_ROLES:
            raise GameError("Le Loup-Garou Blanc doit éliminer un autre Loup-Garou.")
        self.white_done = True
        self.action_log.append({"night": self.night_number, "action": "Loup-Garou Blanc",
                                "target": target, "result": "éliminé"})
        self._kill(target, "white_wolf")
        self._check_winner()
        return target

    @_undoable
    def renard_choose(self, center):
        """Le Renard flaire le joueur central et ses deux voisins vivants."""
        if self.renard_done:
            raise GameError("Le Renard a déjà flairé cette nuit.")
        # has_night_role couvre aussi le Renard infecté qui garde son pouvoir.
        if not self.has_night_role("Renard"):
            raise GameError("Le Renard est indisponible.")
        if not self.renard_power:
            raise GameError("Le Renard a perdu son pouvoir.")
        center_player = self.player(center)
        if not center_player.alive:
            raise GameError("Ce joueur est éliminé.")
        living = [p.pseudo for p in self.players if p.alive]
        index = living.index(center)
        total = len(living)
        group = list(dict.fromkeys((living[(index - 1) % total], living[index],
                                    living[(index + 1) % total])))
        found = any(self.player(name).role in WOLF_TEAM for name in group)
        if not found:
            self.renard_power = False
        self.renard_done = True
        self.action_log.append({"night": self.night_number, "action": "Renard", "target": center,
                                "group": group, "result": "loup" if found else "aucun loup"})
        return group, found

    @_undoable
    def chien_choose(self, choice):
        """Choix définitif du Chien-Loup la première nuit."""
        if self.night_number != 1 or self.chien_done:
            raise GameError("Choix du Chien-Loup indisponible.")
        player = next((p for p in self.players if p.alive and p.role == "Chien-Loup"), None)
        if not player:
            raise GameError("Le Chien-Loup est indisponible.")
        if choice not in ("village", "loup"):
            raise GameError("Choix du Chien-Loup invalide.")
        new_role = "Villageois" if choice == "village" else "Loup-Garou"
        player.role = new_role
        self.chien_done = True
        self.action_log.append({"night": self.night_number, "action": "Chien-Loup",
                                "player": player.pseudo, "result": new_role})
        return new_role

    @_undoable
    def enfant_choose(self, model):
        """L'Enfant Sauvage choisit son modèle la première nuit."""
        if self.night_number != 1 or self.enfant_done:
            raise GameError("Choix de l'Enfant Sauvage indisponible.")
        child = next((p for p in self.players if p.alive and p.role == "Enfant Sauvage"), None)
        if not child:
            raise GameError("L'Enfant Sauvage est indisponible.")
        if model == child.pseudo:
            raise GameError("L'Enfant Sauvage ne peut pas se choisir lui-même.")
        target = self.player(model)
        if not target.alive:
            raise GameError("Ce joueur est éliminé.")
        child.model = model
        self.enfant_done = True
        self.action_log.append({"night": self.night_number, "action": "Enfant Sauvage",
                                "player": child.pseudo, "target": model})
        return model

    @_undoable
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

    @_undoable
    def witch_act(self, save=False, poison_target=None):
        if self.witch_done:
            raise GameError("La Sorcière a déjà agi.")
        if save and poison_target and poison_target == self.wolf_victim:
            raise GameError("La Sorcière ne peut pas sauver et empoisonner la même personne pendant la même nuit.")
        # Tout valider avant de consommer une potion : une cible invalide ne
        # doit pas faire perdre la potion de vie ni la victime des loups.
        target = None
        if save:
            if not self.witch_life or not self.wolf_victim:
                raise GameError("Potion de vie indisponible.")
        if poison_target:
            if not self.witch_death:
                raise GameError("Potion de mort indisponible.")
            target = self.player(poison_target)
            if not target.alive:
                raise GameError("La cible est déjà morte.")
        if save:
            self.witch_life = False
            self.wolf_victim = None
        if target is not None:
            self.witch_death = False
            self._kill(poison_target, "potion")
        self.witch_done = True
        self.action_log.append({"night": self.night_number, "action": "Sorcière", "save": bool(save), "poison": poison_target})

    def _gm_stop_card(self, p):
        """Carte d'origine du joueur, en tenant compte du Voleur."""
        card = p.initial_role
        if card == "Voleur":
            for e in self.action_log:
                if e.get("action") == "Voleur" and e.get("player") == p.pseudo:
                    card = e.get("result")
        return card

    def _mark_dead(self, p, cause):
        """Marque un joueur mort et applique les effets liés à cette mort."""
        p.alive = False
        if p.pseudo not in self.deaths:
            self.deaths.append(p.pseudo)
        # Règle officielle du Pacte : la seconde victime du Grand Méchant Loup
        # est perdue dès qu'un Loup-Garou, un Enfant Sauvage ou un Chien-Loup
        # est éliminé (même resté du côté du village).
        if p.role in WOLF_TEAM or self._gm_stop_card(p) in GM_STOP_ROLES:
            self.wolf_dead_ever = True
        if p.role == "Chasseur" and not self.village_powers_lost \
                and p.pseudo not in self.pending_hunters:
            self.pending_hunters.append(p.pseudo)
        if p.role == "Ancien" and cause in ("vote", "potion", "hunter"):
            self.village_powers_lost = True
            self.action_log.append({"night": self.night_number, "action": "Ancien",
                                    "target": p.pseudo,
                                    "result": "les pouvoirs du village sont perdus"})
        # L'Enfant Sauvage devient Loup-Garou dès que son modèle meurt.
        for child in self.players:
            if child.alive and child.role == "Enfant Sauvage" and child.model == p.pseudo:
                child.role = "Loup-Garou"
                self.action_log.append({"night": self.night_number, "action": "Enfant Sauvage",
                                        "player": child.pseudo,
                                        "result": f"{p.pseudo} éliminé : devient Loup-Garou"})
        # L'Ange gagne seul s'il est éliminé au premier tour.
        if p.role == "Ange" and self.night_number <= 1 and self.winner is None:
            self.winner = "Ange"
            self.phase = "finished"
            self.action_log.append({"night": self.night_number, "action": "Ange",
                                    "target": p.pseudo, "result": "gagne seul"})

    def _kill(self, name, cause):
        p = self.player(name)
        if not p.alive:
            return []
        self._mark_dead(p, cause)
        cascaded = []
        if p.lover:
            lover = self.player(p.lover)
            if lover.alive:
                self._mark_dead(lover, "lover")
                cascaded.append(lover.pseudo)
        return cascaded

    @_undoable
    def resolve_hunter(self, hunter_name, target):
        if hunter_name not in self.pending_hunters:
            raise GameError("Ce Chasseur n'a pas de tir en attente.")
        victim = self.player(target)
        if not victim.alive or victim.pseudo == hunter_name:
            raise GameError("Cible invalide.")
        self.pending_hunters.remove(hunter_name)
        self._kill(target, "hunter")
        self._check_winner()

    @_undoable
    def hunter_decline(self, hunter_name):
        """Le Chasseur choisit de ne pas tirer."""
        if hunter_name not in self.pending_hunters:
            raise GameError("Ce Chasseur n'a pas de tir en attente.")
        self.pending_hunters.remove(hunter_name)

    def _night_wolf_kill(self, victim, cause):
        """Applique une mort causée par les loups la nuit."""
        p = self.player(victim)
        if victim == self.protected:
            self.action_log.append({"night": self.night_number, "action": "Salvateur",
                                    "target": victim, "result": "protection réussie"})
            return
        if p.role == "Ancien" and self.ancien_resist:
            self.ancien_resist = False
            self.action_log.append({"night": self.night_number, "action": "Ancien",
                                    "target": victim, "result": "résiste à sa première morsure"})
            return
        self._kill(victim, cause)

    def finish_night(self):
        if self.wolf_victim:
            self._night_wolf_kill(self.wolf_victim, "wolves")
        if self.gm_victim:
            self._night_wolf_kill(self.gm_victim, "grand_méchant_loup")
        self.wolf_victim = None
        self.gm_victim = None
        self.infected_target = None
        self.phase = "day"
        result = list(dict.fromkeys(self.deaths))
        self.history.append({"night": self.night_number, "deaths": result[:]})
        self._check_winner()
        return result

    @_undoable
    def vote(self, target):
        """Vote du village. Renvoie False si l'Idiot du Village est gracié."""
        p = self.player(target)
        if self.phase != "day" or not p.alive:
            raise GameError("Vote invalide.")
        if p.role == "Idiot du Village" and not self.idiot_revealed:
            self.idiot_revealed = True
            self.action_log.append({"night": self.night_number, "action": "Vote", "target": target,
                                    "result": "Idiot du Village gracié"})
            return False
        self._kill(target, "vote")
        self.action_log.append({"night": self.night_number, "action": "Vote", "target": target})
        self._check_winner()
        return True

    def _check_winner(self):
        if self.winner:
            self.phase = "finished"
            return
        alive = self.living
        flute = next((p for p in alive if p.role == "Joueur de flûte"), None)
        others = [p for p in alive if flute is None or p.pseudo != flute.pseudo]
        white_wolf = any(p.role == "Loup-Garou Blanc" for p in alive)
        wolves = [p for p in alive if p.role in WOLF_ROLES]
        villagers = [p for p in alive
                     if p.role not in WOLF_ROLES and p.role != "Loup-Garou Blanc"]
        if not alive:
            # Pacte : s'il ne reste aucun survivant (tir du Chasseur, amoureux),
            # aucun camp ne remporte la victoire.
            self.winner = "Aucun"
        elif flute and len(alive) > 1 and others and all(p.pseudo in self.charmed for p in others):
            self.winner = "Joueur de flûte"
        elif self.lovers and len(alive) == 2 and {p.pseudo for p in alive} == set(self.lovers):
            self.winner = "Amoureux"
        elif len(alive) == 1 and alive[0].role == "Loup-Garou Blanc":
            self.winner = "Loup-Garou Blanc"
        elif not wolves and not white_wolf:
            self.winner = "Village"
            # L'Ange encore en jeu au premier tour devient simple villageois,
            # même si le village gagne avant l'aube suivante.
            for p in alive:
                if p.role == "Ange":
                    p.role = "Villageois"
                    self.action_log.append({"night": self.night_number, "action": "Ange",
                                            "player": p.pseudo,
                                            "result": "devient Villageois"})
        elif wolves and not villagers and not white_wolf:
            self.winner = "Loups-Garous"
        if self.winner:
            self.phase = "finished"

    def next_day(self):
        if self.night_number == 1:
            # L'Ange qui n'a pas gagné au premier tour devient simple Villageois.
            for p in self.players:
                if p.alive and p.role == "Ange":
                    p.role = "Villageois"
                    self.action_log.append({"night": 1, "action": "Ange", "player": p.pseudo,
                                            "result": "devient Villageois"})
        self.night_number += 1
        self.deaths = []
        self.wolf_victim = None
        self.gm_victim = None
        self.infected_target = None
        self.thief_done = self.cupid_done = self.seer_done = False
        self.wolf_done = self.witch_done = False
        self.salvateur_done = self.flute_done = False
        self.infect_done = self.gm_done = self.white_done = self.renard_done = False
        self.last_protected = self.protected
        self.protected = None
        self.current_night_role = None
        self.phase = "night"
        return "Le village s'endort. Tout le monde ferme les yeux. La nuit commence."

    def _state_dict(self):
        """État sérialisable, sans la pile d'annulation."""
        data = asdict(self)
        data.pop("undo_stack", None)
        data["players"] = [p.to_dict() for p in self.players]
        data["lovers"] = list(self.lovers) if self.lovers else None
        return data

    def to_dict(self):
        data = self._state_dict()
        data["undo_stack"] = list(self.undo_stack)
        return data

    def undo(self):
        """Restaure l'état juste avant la dernière action du meneur.

        Renvoie le contexte de l'écran d'origine ("night", "day", ou
        "hunter:..."), ou None si aucune action n'est annulable.
        """
        if not self.undo_stack:
            return None
        entry = self.undo_stack.pop()
        stack = self.undo_stack
        restored = Game.from_dict(entry.get("state") or {})
        self.__dict__.update(restored.__dict__)
        self.undo_stack = stack
        return entry.get("context") or "night"

    @classmethod
    def from_dict(cls, data):
        obj = cls.__new__(cls)
        for key, value in data.items():
            setattr(obj, key, value)
        obj.players = [Player(**p) for p in data.get("players", [])]
        # Compatibilité avec les sauvegardes antérieures à la version 1.0.0.5.
        defaults = {"timer_remaining": None, "action_log": [], "paused": False,
                    "salvateur_done": False, "flute_done": False,
                    "protected": None, "last_protected": None, "charmed": [],
                    "gm_victim": None, "infected_target": None, "infect_used": False,
                    "infect_done": False, "gm_done": False, "white_done": False,
                    "renard_done": False, "renard_power": True, "chien_done": False,
                    "enfant_done": False, "ancien_resist": True,
                    "village_powers_lost": False, "idiot_revealed": False,
                    "wolf_dead_ever": False, "undo_stack": []}
        for key, value in defaults.items():
            if not hasattr(obj, key) or getattr(obj, key) is None:
                setattr(obj, key, value if not isinstance(value, list) else list(value))
        if not isinstance(getattr(obj, "charmed", None), list):
            obj.charmed = []
        if not isinstance(getattr(obj, "undo_stack", None), list):
            obj.undo_stack = []
        obj.lovers = tuple(data["lovers"]) if data.get("lovers") else None
        obj.pending_hunters = data.get("pending_hunters", [])
        return obj
