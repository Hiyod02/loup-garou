import random
from dataclasses import dataclass, field, asdict
from functools import wraps
from player import Player
import events as event_cards

# Les 33 rôles des trois extensions réunies dans Le Pacte.
BASE_ROLES = (
    "Villageois", "Loup-Garou", "Voyante", "Sorcière", "Chasseur", "Cupidon",
    "Voleur", "Petite Fille", "Salvateur", "Joueur de flûte",
    "Ancien", "Idiot du Village", "Renard",
    "Loup-Garou Blanc", "Ange", "Grand Méchant Loup", "Infect Père des Loups",
    "Chien-Loup", "Enfant Sauvage",
    # Nouveaux rôles (Nouvelle Lune, Le Village, Personnages)
    "Bouc Émissaire", "Corbeau", "Pyromane",
    # Extension Personnages
    "Montreur d'Ours", "Gitane", "Deux Sœurs", "Trois Frères", "Juge Bègue",
    "Chevalier à l'Épée Rouillée", "Comédien", "Servante Dévouée",
    "Abominable Sectaire", "Garde Champêtre", "Villageois-Villageois",
)

# Loups-Garous qui dévorent ensemble chaque nuit.
WOLF_ROLES = ("Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups")
# Le Loup-Garou Blanc dévore aussi avec la meute, mais son objectif est solitaire.
WOLF_TEAM = WOLF_ROLES + ("Loup-Garou Blanc",)
# Rôles solitaires : chacun a son propre objectif de victoire.
SOLO_ROLES = ("Joueur de flûte", "Loup-Garou Blanc", "Ange", "Abominable Sectaire")
# Rôles qui agissent la première nuit uniquement.
FIRST_NIGHT_ROLES = ("Voleur", "Cupidon", "Chien-Loup", "Enfant Sauvage")
# Pouvoirs du village perdus quand le village élimine l'Ancien.
VILLAGE_POWER_ROLES = ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur",
                       "Renard", "Corbeau", "Pyromane", "Gitane", "Comédien")
# Pouvoirs nocturnes qu'un joueur infecté par l'Infect Père des Loups conserve.
KEPT_POWER_ROLES = ("Renard", "Salvateur", "Voyante", "Sorcière", "Corbeau",
                    "Pyromane", "Gitane", "Comédien")

# Ordre de réveil des rôles pendant la nuit (ordre officiel du Pacte, p. 24).
# Comédien, Voyante, Renard, Corbeau, Pyromane, Salvateur, puis les loups
# (le Chien-Loup choisit juste avant de les rejoindre), le Loup-Garou Blanc,
# l'Infect Père des Loups, le Grand Méchant Loup, la Sorcière, la Gitane et
# le Joueur de flûte.
NIGHT_ORDER = (
    "Voleur", "Comédien", "Cupidon", "Voyante", "Renard", "Enfant Sauvage",
    "Corbeau", "Pyromane", "Salvateur", "Chien-Loup", "Loup-Garou",
    "Loup-Garou Blanc", "Infect Père des Loups", "Grand Méchant Loup",
    "Sorcière", "Gitane", "Joueur de flûte",
)
# Le Grand Méchant Loup perd sa seconde victime dès qu'un Loup-Garou, un
# Enfant Sauvage ou un Chien-Loup est éliminé (texte officiel du Pacte).
GM_STOP_ROLES = ("Chien-Loup", "Enfant Sauvage")

# Rôles uniques : un seul exemplaire par partie, comme la Voyante.
UNIQUE_ROLES = ("Voyante", "Sorcière", "Voleur", "Chasseur", "Petite Fille",
                "Cupidon", "Salvateur", "Joueur de flûte", "Ancien",
                "Idiot du Village", "Renard", "Loup-Garou Blanc", "Ange",
                "Grand Méchant Loup", "Infect Père des Loups", "Chien-Loup",
                "Enfant Sauvage", "Bouc Émissaire", "Corbeau", "Pyromane",
                "Montreur d'Ours", "Gitane", "Juge Bègue",
                "Chevalier à l'Épée Rouillée", "Comédien", "Servante Dévouée",
                "Abominable Sectaire", "Garde Champêtre")

# Rôles en plusieurs exemplaires : 0 ou exactement ce nombre de cartes.
GROUP_ROLES = {"Deux Sœurs": 2, "Trois Frères": 3}

# Les 3 pouvoirs que le Comédien peut utiliser (une fois chacun).
COMEDIEN_POWERS = ("Voyante", "Renard", "Salvateur")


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
                  "Ange", "Bouc Émissaire", "Corbeau", "Pyromane",
                  "Montreur d'Ours", "Gitane", "Juge Bègue",
                  "Chevalier à l'Épée Rouillée", "Comédien", "Servante Dévouée",
                  "Abominable Sectaire", "Garde Champêtre", "Deux Sœurs",
                  "Trois Frères")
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
    used_slots = 0
    for role in priority:
        if used_slots >= max_uniques:
            break
        need = GROUP_ROLES.get(role, 1)
        if used_slots + need > max_uniques:
            continue
        counts[role] = need
        used_slots += need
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
    # Extension Nouvelle Lune : cartes Événement et rôles ajoutés.
    events_enabled: bool = False
    event_frequency: int = 1
    event_deck: list[str] = field(default_factory=list)
    event_discard: list[str] = field(default_factory=list)
    event_history: list[dict] = field(default_factory=list)
    current_event: dict | None = None
    last_event_draw: int = 0
    vote_cancelled_today: bool = False
    lovers_hate_today: bool = False
    hide_wolf_victim_roles: bool = False
    somnambulisme: bool = False
    toucher_mortel: bool = False
    bourreau: str | None = None
    bourreau_required: bool = False
    hide_vote_role: bool = False
    bredin_ally: str | None = None
    bredin_pending: bool = False
    pile_ou_face_active: bool = False
    pacte_du_diable_active: bool = False
    pacte_debtors: list[str] = field(default_factory=list)
    second_vote_if_wolf: bool = False
    second_vote_if_not_wolf: bool = False
    retour_de_flamme_next_night: bool = False
    spectre_next_night: bool = False
    nuit_des_fous_next_night: bool = False
    dernier_elimine: str | None = None
    death_causes: dict = field(default_factory=dict)
    last_wolf_victim: str | None = None
    spirite_today: str | None = None
    spirit_card_today: int | None = None
    spirit_question_today: int | None = None
    spirit_answer_today: str | None = None
    gitane_deck: list[int] = field(default_factory=lambda: [1, 2, 3, 4, 5])
    gitane_pending: dict | None = None
    bouc_voters_pending: bool = False
    allowed_voters: list[str] | None = None
    allowed_voters_day: int | None = None
    corbeau_done: bool = False
    corbeau_target: str | None = None
    pyro_done: bool = False
    pyro_used: bool = False
    pyro_target: str | None = None
    comedien_done: bool = False
    comedien_used: list[str] = field(default_factory=list)
    gitane_done: bool = False
    juge_used: bool = False
    juge_second_vote_requested: bool = False
    second_vote_pending: bool = False
    second_vote_reason: str | None = None
    chevalier_curse: str | None = None
    servante_used: bool = False
    servante_taken_from: str | None = None
    sectaire_groups: dict | None = None
    garde_hand: list[str] = field(default_factory=list)
    garde_used_today: bool = False
    seer_public_result: str | None = None
    seer_public_night: int = 0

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
        for role, size in GROUP_ROLES.items():
            if counts[role] not in (0, size):
                raise GameError(f"Il faut 0 ou {size} cartes {role}.")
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
        if self.events_enabled and not self.event_deck and not self.event_history:
            self.event_deck = event_cards.shuffled_deck()
        if any(p.role == "Garde Champêtre" for p in self.players) and not self.garde_hand:
            self.init_garde_hand()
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

    # ------------------------------------------------------------------
    # Voisinage et camps (ordre du cercle = ordre des joueurs)
    # ------------------------------------------------------------------
    def living_names(self):
        return [p.pseudo for p in self.players if p.alive]

    def _living_after(self, name):
        """Joueurs vivants après `name` en tournant dans le sens du cercle (gauche)."""
        names = self.living_names()
        if not names:
            return []
        if name in names:
            idx = names.index(name)
            return names[idx + 1:] + names[:idx]
        seat = next((i for i, p in enumerate(self.players) if p.pseudo == name), -1)
        if seat < 0:
            return list(names)
        after = [p.pseudo for p in self.players[seat + 1:] if p.alive]
        before = [p.pseudo for p in self.players[:seat + 1] if p.alive]
        return after + before

    def _living_before(self, name):
        """Joueurs vivants avant `name` (droite)."""
        names = self.living_names()
        if not names:
            return []
        if name in names:
            idx = names.index(name)
            return list(reversed(names[:idx])) + list(reversed(names[idx + 1:]))
        seat = next((i for i, p in enumerate(self.players) if p.pseudo == name), -1)
        if seat < 0:
            return list(reversed(names))
        before = [p.pseudo for p in reversed(self.players[:seat]) if p.alive]
        after = [p.pseudo for p in reversed(self.players[seat:]) if p.alive]
        return before + after

    def _next_living_after(self, name, direction=1):
        order = self._living_after(name) if direction >= 0 else self._living_before(name)
        return order[0] if order else (self.living_names()[0] if self.living_names() else None)

    def first_wolf_left_of(self, name, wolf_roles=None):
        """Premier Loup-Garou vivant à gauche (sens du cercle) de `name`."""
        wolf_roles = wolf_roles or WOLF_TEAM
        for candidate in self._living_after(name):
            if self.player(candidate).role in wolf_roles:
                return candidate
        return None

    def first_wolf_right_of(self, name, wolf_roles=None):
        """Premier Loup-Garou vivant à droite de `name`."""
        wolf_roles = wolf_roles or WOLF_TEAM
        for candidate in self._living_before(name):
            if self.player(candidate).role in wolf_roles:
                return candidate
        return None

    def neighbor_left(self, name):
        living = self.living_names()
        if name not in living or len(living) < 2:
            return None
        return living[(living.index(name) + 1) % len(living)]

    def neighbor_right(self, name):
        living = self.living_names()
        if name not in living or len(living) < 2:
            return None
        return living[(living.index(name) - 1) % len(living)]

    # ------------------------------------------------------------------
    # Nouveaux rôles : Bouc Émissaire, Corbeau, Pyromane, Montreur d'Ours,
    # Gitane, Juge Bègue, Chevalier, Comédien, Servante, Sectaire, Garde.
    # ------------------------------------------------------------------
    def alive_holders(self, role):
        """Joueurs vivants qui détiennent ce rôle ou son pouvoir conservé."""
        return [p for p in self.players if p.alive
                and (p.role == role or self.kept_power_role(p) == role)]

    def comedien_powers_left(self):
        return [p for p in COMEDIEN_POWERS if p not in self.comedien_used]

    @_undoable
    def comedien_act(self, power=None, target=None):
        """Le Comédien utilise une de ses 3 cartes-pouvoirs (une fois chacune)."""
        if self.comedien_done:
            raise GameError("Le Comédien a déjà agi cette nuit.")
        if not self.has_night_role("Comédien"):
            raise GameError("Le Comédien est indisponible.")
        if power is None:
            self.comedien_done = True
            self.action_log.append({"night": self.night_number, "action": "Comédien",
                                    "result": "passe"})
            return None
        if power not in COMEDIEN_POWERS:
            raise GameError("Pouvoir du Comédien inconnu.")
        if power in self.comedien_used:
            raise GameError("Cette carte du Comédien a déjà été utilisée.")
        result = {"power": power}
        if power == "Voyante":
            p = self.player(target)
            if not p.alive:
                raise GameError("Ce joueur est éliminé.")
            result.update({"target": target, "role": p.role})
            detail = f"rôle de {target} : {p.role}"
        elif power == "Renard":
            group = self._renard_group(target)
            found = any(self.player(name).role in WOLF_TEAM for name in group)
            result.update({"target": target, "group": group, "found": found})
            detail = f"groupe {', '.join(group)} : {'un loup' if found else 'aucun loup'}"
        else:  # Salvateur
            p = self.player(target)
            if not p.alive:
                raise GameError("Ce joueur est éliminé.")
            self.protected = target
            result.update({"target": target, "protected": target})
            detail = f"{target} est protégé cette nuit"
        self.comedien_used.append(power)
        self.comedien_done = True
        self.action_log.append({"night": self.night_number, "action": "Comédien",
                                "target": power, "result": detail, "detail": result})
        result["message"] = detail
        return result

    @_undoable
    def corbeau_choose(self, target=None):
        """Le Corbeau désigne un joueur : +2 voix au prochain vote."""
        if self.corbeau_done:
            raise GameError("Le Corbeau a déjà agi cette nuit.")
        if not self.has_night_role("Corbeau"):
            raise GameError("Le Corbeau est indisponible.")
        if target is None:
            self.corbeau_done = True
            self.action_log.append({"night": self.night_number, "action": "Corbeau",
                                    "result": "passe"})
            return None
        p = self.player(target)
        if not p.alive:
            raise GameError("Ce joueur est éliminé.")
        self.corbeau_done = True
        self.corbeau_target = target
        self.action_log.append({"night": self.night_number, "action": "Corbeau",
                                "target": target, "result": "+2 voix au prochain vote"})
        return target

    @_undoable
    def pyro_choose(self, target=None):
        """Le Pyromane désigne une maison (une seule fois dans la partie)."""
        if self.pyro_done:
            raise GameError("Le Pyromane a déjà agi cette nuit.")
        if not self.has_night_role("Pyromane"):
            raise GameError("Le Pyromane est indisponible.")
        if self.pyro_used:
            self.pyro_done = True
            raise GameError("Le Pyromane a déjà utilisé son pouvoir.")
        if target is None:
            self.pyro_done = True
            self.action_log.append({"night": self.night_number, "action": "Pyromane",
                                    "result": "passe"})
            return None
        p = self.player(target)
        if not p.alive:
            raise GameError("Ce joueur est éliminé.")
        self.pyro_done = True
        self.pyro_used = True
        self.pyro_target = target
        self.action_log.append({"night": self.night_number, "action": "Pyromane",
                                "target": target, "result": "maison désignée"})
        return target

    @_undoable
    def gitane_act(self, card=None, question=None, target=None):
        """La Gitane choisit une carte Spiritisme, une question et un Spirite."""
        if self.gitane_done:
            raise GameError("La Gitane a déjà agi cette nuit.")
        if not self.has_night_role("Gitane"):
            raise GameError("La Gitane est indisponible.")
        if card is None:
            self.gitane_done = True
            self.action_log.append({"night": self.night_number, "action": "Gitane",
                                    "result": "passe"})
            return None
        try:
            card = int(card)
            question = int(question)
        except (TypeError, ValueError):
            raise GameError("Carte ou question invalide.")
        if card not in self.gitane_deck:
            raise GameError("Cette carte Spiritisme a déjà été utilisée.")
        if question not in range(4):
            raise GameError("Question invalide.")
        p = self.player(target)
        if not p.alive:
            raise GameError("Ce joueur est éliminé.")
        self.gitane_deck.remove(card)
        self.gitane_pending = {"card": card, "question": question, "target": target}
        self.gitane_done = True
        self.action_log.append({"night": self.night_number, "action": "Gitane",
                                "card": card, "question": question, "target": target,
                                "result": "Spirite désigné pour le matin"})
        return dict(self.gitane_pending)

    def gitane_answer(self, answer):
        """Enregistre la réponse (oui/non) du défunt à la question Spiritisme."""
        if not self.spirite_today:
            raise GameError("Aucune question Spiritisme en cours.")
        self.spirit_answer_today = "oui" if answer else "non"
        self.action_log.append({"night": self.night_number, "action": "Spiritisme",
                                "target": self.spirite_today, "result": self.spirit_answer_today})

    def vote_tie(self):
        """Égalité au vote : le Bouc Émissaire est éliminé s'il est en vie."""
        if self.phase != "day":
            raise GameError("Action disponible seulement le jour.")
        bouc = next((p for p in self.players if p.alive and p.role == "Bouc Émissaire"), None)
        if bouc:
            self._kill(bouc.pseudo, "vote")
            self.action_log.append({"night": self.night_number, "action": "Vote",
                                    "target": bouc.pseudo,
                                    "result": "égalité : Bouc Émissaire éliminé"})
            self._check_winner()
            return bouc.pseudo
        self.action_log.append({"night": self.night_number, "action": "Vote",
                                "result": "égalité : personne n'est éliminé"})
        return None

    def bouc_set_voters(self, names):
        """Le Bouc Émissaire désigne les joueurs qui voteront au prochain jour."""
        if not self.bouc_voters_pending:
            raise GameError("Le Bouc Émissaire n'a pas de prérogative à exercer.")
        living = {p.pseudo for p in self.living}
        chosen = []
        for name in names:
            if name in living and name not in chosen:
                chosen.append(name)
        if not chosen:
            raise GameError("Désigne au moins un joueur vivant.")
        self.allowed_voters = chosen
        self.allowed_voters_day = self.night_number + 1
        self.bouc_voters_pending = False
        self.action_log.append({"night": self.night_number, "action": "Bouc Émissaire",
                                "voters": list(chosen), "result": "votants du lendemain"})
        return list(chosen)

    def juge_trigger(self):
        """Le Juge Bègue exige un second vote immédiat (une fois par partie)."""
        if self.phase != "day":
            raise GameError("Le Juge Bègue agit pendant le vote du jour.")
        juge = next((p for p in self.players if p.alive and p.role == "Juge Bègue"), None)
        if not juge:
            raise GameError("Le Juge Bègue est indisponible.")
        if self.juge_used:
            raise GameError("Le Juge Bègue a déjà utilisé son pouvoir.")
        self.juge_used = True
        self.juge_second_vote_requested = True
        self.action_log.append({"night": self.night_number, "action": "Juge Bègue",
                                "result": "second vote demandé"})
        return True

    def montreur_holder(self):
        for p in self.players:
            if not p.alive:
                continue
            if p.role == "Montreur d'Ours" or self._gm_stop_card(p) == "Montreur d'Ours":
                return p
        return None

    def bear_growl(self):
        """L'ours grogne chaque matin si un loup est son voisin vivant ou s'il est infecté."""
        holder = self.montreur_holder()
        if not holder:
            return False
        if holder.role in WOLF_TEAM:
            return True
        for name in (self.neighbor_left(holder.pseudo), self.neighbor_right(holder.pseudo)):
            if name and self.player(name).role in WOLF_TEAM:
                return True
        return False

    def servante_can_take(self, victim):
        servante = next((p for p in self.players if p.alive and p.role == "Servante Dévouée"), None)
        if not servante or self.servante_used:
            return False
        if servante.lover or getattr(servante, "bredin", False):
            return False
        try:
            v = self.player(victim)
        except GameError:
            return False
        if v.pseudo == servante.pseudo or v.alive:
            return False
        if v.role == "Servante Dévouée":
            return False
        return True

    @_undoable
    def servante_take(self, victim):
        """La Servante Dévouée prend la carte du dernier éliminé, sans la révéler."""
        if not self.servante_can_take(victim):
            raise GameError("La Servante Dévouée ne peut pas prendre ce rôle.")
        servante = next(p for p in self.players if p.alive and p.role == "Servante Dévouée")
        new_role = self.player(victim).role
        if new_role == "Chasseur" and victim in self.pending_hunters:
            self.pending_hunters.remove(victim)
        servante.role = new_role
        # Capacité du nouveau rôle réinitialisée comme à la première nuit.
        flags = {"Voyante": "seer_done", "Renard": "renard_done",
                 "Salvateur": "salvateur_done", "Joueur de flûte": "flute_done",
                 "Corbeau": "corbeau_done", "Pyromane": "pyro_done",
                 "Gitane": "gitane_done", "Comédien": "comedien_done",
                 "Infect Père des Loups": "infect_done",
                 "Grand Méchant Loup": "gm_done", "Loup-Garou Blanc": "white_done",
                 "Sorcière": "witch_done", "Chien-Loup": "chien_done",
                 "Enfant Sauvage": "enfant_done", "Cupidon": "cupid_done"}
        if new_role in flags:
            setattr(self, flags[new_role], False)
        if new_role == "Sorcière":
            self.witch_life = True
            self.witch_death = True
        if new_role == "Renard":
            self.renard_power = True
        if new_role == "Pyromane":
            self.pyro_used = False
        if new_role == "Juge Bègue":
            self.juge_used = False
        self.servante_used = True
        self.servante_taken_from = victim
        self.action_log.append({"night": self.night_number, "action": "Servante Dévouée",
                                "player": servante.pseudo, "target": victim,
                                "result": f"prend le rôle {new_role} (carte non révélée)"})
        # Si elle prend la carte du dernier loup, le village n'a pas encore gagné.
        self._check_winner()
        return new_role

    def set_sectaire_groups(self, groups):
        """Définit les deux groupes de l'Abominable Sectaire (0 et 1)."""
        if not isinstance(groups, dict):
            raise GameError("Groupes du Sectaire invalides.")
        names = {p.pseudo for p in self.players}
        if set(groups) != names:
            raise GameError("Chaque joueur doit être dans un groupe.")
        if set(groups.values()) != {0, 1}:
            raise GameError("Il faut deux groupes non vides.")
        self.sectaire_groups = {name: int(group) for name, group in groups.items()}
        self.action_log.append({"night": self.night_number, "action": "Abominable Sectaire",
                                "result": "groupes définis"})
        return dict(self.sectaire_groups)

    def _sectaire_wins(self):
        sectaire = next((p for p in self.players if p.alive and p.role == "Abominable Sectaire"), None)
        if not sectaire or not self.sectaire_groups:
            return False
        own = self.sectaire_groups.get(sectaire.pseudo)
        hated = [p for p in self.players if p.pseudo in self.sectaire_groups
                 and self.sectaire_groups.get(p.pseudo) != own]
        return bool(hated) and all(not p.alive for p in hated)

    def init_garde_hand(self, rng=None, count=3):
        """Le Garde Champêtre reçoit 3 cartes Événement (hors Spiritisme)."""
        rng = rng or random
        if not self.garde_hand:
            pool = event_cards.non_spirit_ids()
            rng.shuffle(pool)
            self.garde_hand = pool[:count]
        return self.garde_hand

    @_undoable
    def garde_announce(self, card_id):
        """Le Garde Champêtre annonce une carte de sa main pendant la journée."""
        if self.phase != "day":
            raise GameError("Le Garde Champêtre annonce pendant la journée.")
        if not any(p.alive and p.role == "Garde Champêtre" for p in self.players):
            raise GameError("Le Garde Champêtre est indisponible.")
        if self.garde_used_today:
            raise GameError("Le Garde Champêtre a déjà annoncé un événement aujourd'hui.")
        card = event_cards.get_event(card_id)
        if not card or card.get("spirit"):
            raise GameError("Le Garde Champêtre ne peut pas annoncer cette carte.")
        if card["id"] not in self.garde_hand:
            raise GameError("Cette carte n'est pas dans la main du Garde Champêtre.")
        self.garde_hand.remove(card["id"])
        self.garde_used_today = True
        return self.apply_event(card["id"], source="garde")

    @_undoable
    def set_bredin_ally(self, name):
        """Désigne l'allié secret des Loups-Garous (événement Méchant Bredin)."""
        if not self.bredin_pending:
            raise GameError("Aucun allié à désigner.")
        p = self.player(name)
        if not p.alive or p.role in WOLF_TEAM or getattr(p, "bredin", False):
            raise GameError("L'allié doit être un joueur non Loup-Garou en vie.")
        p.bredin = True
        self.bredin_ally = name
        self.bredin_pending = False
        self.action_log.append({"night": self.night_number, "action": "Méchant Bredin",
                                "target": name, "result": "allié secret des Loups-Garous"})
        return name

    @_undoable
    def set_bourreau(self, name):
        """Élit le Bourreau (événement Bourreau)."""
        if not self.bourreau_required:
            raise GameError("Aucun Bourreau à élire.")
        p = self.player(name)
        if not p.alive:
            raise GameError("Le Bourreau doit être en vie.")
        self.bourreau = name
        self.bourreau_required = False
        self.hide_vote_role = True
        self.action_log.append({"night": self.night_number, "action": "Bourreau",
                                "target": name, "result": "élu Bourreau"})
        return name

    # ------------------------------------------------------------------
    # Cartes Événement (extension Nouvelle Lune)
    # ------------------------------------------------------------------
    def init_events(self, enabled=None, frequency=None, rng=None):
        if enabled is not None:
            self.events_enabled = bool(enabled)
        if frequency is not None:
            self.event_frequency = max(1, int(frequency))
        if self.events_enabled and not self.event_deck and not self.event_history:
            self.event_deck = event_cards.shuffled_deck(rng)
        return self.event_deck

    def event_due(self, night=None):
        """Vrai si une carte doit être tirée le matin de cette nuit."""
        if not self.events_enabled:
            return False
        night = self.night_number if night is None else night
        freq = max(1, int(self.event_frequency or 1))
        return night > 1 and (night - 2) % freq == 0

    def _draw_event_id(self, rng=None):
        rng = rng or random
        if not self.event_deck:
            pool = list(self.event_discard) or event_cards.shuffled_deck(rng)
            rng.shuffle(pool)
            self.event_deck = pool
            self.event_discard = []
        return self.event_deck.pop(0)

    def draw_morning_event(self, rng=None):
        """Tire et applique la carte du matin selon la fréquence choisie."""
        if not self.events_enabled or self.last_event_draw == self.night_number:
            return None
        if self.current_event and self.current_event.get("night") == self.night_number:
            return self.current_event
        if not self.event_due():
            self.last_event_draw = self.night_number
            return None
        self.last_event_draw = self.night_number
        card_id = self._draw_event_id(rng)
        return self.apply_event(card_id, source="pioche", rng=rng)

    def apply_event(self, card_id, source="manuel", rng=None):
        """Applique une carte Événement (par identifiant ou par nom)."""
        card = event_cards.get_event(card_id)
        if not card:
            raise GameError("Carte Événement inconnue.")
        if card["id"] in self.event_deck:
            self.event_deck.remove(card["id"])
        if card["id"] not in self.event_discard:
            self.event_discard.append(card["id"])
        result = self._apply_event_effect(card, rng=rng)
        record = {"night": self.night_number, "id": card["id"], "name": card["name"],
                  "moon": card["moon"], "timing": card["timing"], "source": source,
                  "text": card["text"], "result": result,
                  "auto": bool(card.get("auto")), "manual": bool(card.get("manual")),
                  "spirit": card.get("spirit")}
        self.current_event = record
        self.event_history.append(record)
        self.action_log.append({"night": self.night_number, "action": "Événement",
                                "target": card["name"], "result": result})
        return record

    def _apply_event_effect(self, card, rng=None):
        cid = card["id"]
        rng = rng or random
        if cid == "miraculée":
            victim = self.last_wolf_victim
            if victim:
                p = self.player(victim)
                if not p.alive and p.role != "Ange":
                    p.alive = True
                    self.deaths = [n for n in self.deaths if n != victim]
                    if victim in self.pending_hunters:
                        self.pending_hunters.remove(victim)
                    p.role = "Villageois"
                    self.death_causes.pop(victim, None)
                    if self.history and self.history[-1].get("night") == self.night_number:
                        self.history[-1]["deaths"] = [n for n in self.history[-1].get("deaths", [])
                                                      if n != victim]
                    return f"{victim} revient dans la partie comme Simple Villageois."
            return "Aucune victime des Loups-Garous à sauver : aucun effet."
        if cid == "deluge":
            if len(self.living) >= 6:
                self.vote_cancelled_today = True
                return "Le vote du village est supprimé aujourd'hui."
            return "Moins de 6 joueurs en jeu : la carte ne s'applique pas."
        if cid == "jour_des_fous":
            self.lovers_hate_today = True
            return ("Les Amoureux se détestent aujourd'hui : si l'un meurt, l'autre reste en vie. "
                    "Échangez les pouvoirs Sorcière/Voyante, Chasseur/Petite Fille et "
                    "Salvateur/Ancien pour la journée.")
        if cid == "cueillette_sylvestre":
            if not self.witch_life:
                self.witch_life = True
                return "La Sorcière récupère une potion de vie."
            if not self.witch_death:
                self.witch_death = True
                return "La Sorcière récupère une potion de mort."
            return "La Sorcière n'a aucune potion utilisée à récupérer."
        if cid == "pacte_avec_le_diable":
            self.pacte_du_diable_active = True
            return "Après le vote, le condamné peut faire un pacte avec le diable."
        if cid == "pile_ou_face":
            self.pile_ou_face_active = True
            return "Après le vote, le meneur tire à pile ou face la grâce du condamné (bouton au moment du vote)."
        if cid == "enthousiasme":
            self.second_vote_if_wolf = True
            return "Si le prochain éliminé par le village est un Loup-Garou, un second vote aura lieu."
        if cid == "mecontentement":
            self.second_vote_if_not_wolf = True
            return "Si le prochain éliminé par le village n'est pas un Loup-Garou, un second vote aura lieu."
        if cid == "retour_de_flamme":
            self.retour_de_flamme_next_night = True
            return "Effet actif pour la nuit suivante."
        if cid == "le_spectre":
            self.spectre_next_night = True
            return "Effet actif pour la nuit suivante."
        if cid == "nuit_des_fous":
            self.nuit_des_fous_next_night = True
            return "Nuit des Fous active pour la nuit suivante (pouvoirs échangés, voir le texte)."
        if cid == "ensevelissement":
            self.hide_wolf_victim_roles = True
            return "Les rôles des victimes des Loups-Garous ne seront plus dévoilés."
        if cid == "somnambulisme":
            self.somnambulisme = True
            return "À partir de maintenant, le rôle découvert par la Voyante est annoncé à voix haute."
        if cid == "toucher_mortel":
            self.toucher_mortel = True
            return "Règle permanente : la victime des Loups-Garous doit être touchée par un loup."
        if cid == "bourreau":
            self.bourreau_required = True
            return "Élisez un Bourreau (bouton sur l'écran du jour)."
        if cid == "mechant_bredin":
            self.bredin_pending = True
            return "Désignez l'allié secret des Loups-Garous (bouton sur l'écran du jour)."
        if card.get("spirit"):
            dead = self.dernier_elimine
            spirite = self._next_living_after_dead(dead) if dead else (
                self.living_names()[0] if self.living_names() else None)
            self.spirite_today = spirite
            self.spirit_card_today = card["spirit"]
            self.spirit_question_today = None
            self.spirit_answer_today = None
            if spirite:
                return (f"Spirite : {spirite}. Lisez les 4 questions de la carte, "
                        "puis le Spirite en pose une au premier joueur éliminé.")
            return "Aucun joueur vivant pour être Spirite."
        if card.get("manual"):
            return "À appliquer par le meneur."
        return "Aucun effet particulier : tour normal."

    def _next_living_after_dead(self, dead):
        order = self._living_after(dead)
        if order:
            return order[0]
        names = self.living_names()
        return names[0] if names else None

    def death_role_visible(self, name):
        """Faux si l'identité de ce mort doit rester cachée."""
        cause = self.death_causes.get(name)
        if cause in ("wolves", "grand_méchant_loup") and self.hide_wolf_victim_roles:
            return False
        if cause == "vote" and self.hide_vote_role:
            return False
        if name == self.servante_taken_from:
            return False
        return True

    def death_role_label(self, name):
        return self.player(name).role if self.death_role_visible(name) else None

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
                 "Sorcière": self.witch_done, "Joueur de flûte": self.flute_done,
                 "Comédien": self.comedien_done, "Corbeau": self.corbeau_done,
                 "Pyromane": self.pyro_done, "Gitane": self.gitane_done}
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
            if flags.get(role):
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
            elif role == "Comédien":
                if not self.comedien_powers_left():
                    self.comedien_done = True
                    continue
            elif role == "Pyromane":
                if self.pyro_used:
                    self.pyro_done = True
                    continue
            elif role == "Gitane":
                if not self.gitane_deck:
                    self.gitane_done = True
                    continue
            self.current_night_role = role
            return role
        self.current_night_role = None
        return None

    def _renard_group(self, center):
        center_player = self.player(center)
        if not center_player.alive:
            raise GameError("Ce joueur est éliminé.")
        living = [p.pseudo for p in self.players if p.alive]
        index = living.index(center)
        total = len(living)
        return list(dict.fromkeys((living[(index - 1) % total], living[index],
                                    living[(index + 1) % total])))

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
        if self.somnambulisme:
            self.seer_public_result = p.role
            self.seer_public_night = self.night_number
            self.action_log.append({"night": self.night_number, "action": "Somnambulisme",
                                    "result": p.role})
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
        self.death_causes[p.pseudo] = cause
        self.dernier_elimine = p.pseudo
        # Règle officielle du Pacte : la seconde victime du Grand Méchant Loup
        # est perdue dès qu'un Loup-Garou, un Enfant Sauvage ou un Chien-Loup
        # est éliminé (même resté du côté du village).
        if p.role in WOLF_TEAM or self._gm_stop_card(p) in GM_STOP_ROLES:
            self.wolf_dead_ever = True
        if p.role == "Chasseur" and not self.village_powers_lost \
                and p.pseudo not in self.pending_hunters:
            self.pending_hunters.append(p.pseudo)
        if p.role == "Bouc Émissaire":
            self.bouc_voters_pending = True
        if p.role == "Chevalier à l'Épée Rouillée" and cause in ("wolves", "grand_méchant_loup"):
            wolf = self.first_wolf_left_of(p.pseudo)
            if wolf:
                self.chevalier_curse = wolf
                self.action_log.append({"night": self.night_number,
                                        "action": "Chevalier à l'Épée Rouillée",
                                        "target": wolf,
                                        "result": "contaminé : mourra au début de la nuit suivante"})
        if self.bourreau == p.pseudo:
            self.bourreau = None
            if any(q.alive for q in self.players):
                self.bourreau_required = True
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
        if p.lover and not self.lovers_hate_today:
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
        """Applique une mort causée par les loups la nuit. Renvoie True si tué."""
        p = self.player(victim)
        # La protection du Salvateur ne fonctionne pas sur la Petite Fille.
        if victim == self.protected and p.role != "Petite Fille":
            self.action_log.append({"night": self.night_number, "action": "Salvateur",
                                    "target": victim, "result": "protection réussie"})
            return False
        if p.role == "Ancien" and self.ancien_resist:
            self.ancien_resist = False
            self.action_log.append({"night": self.night_number, "action": "Ancien",
                                    "target": victim, "result": "résiste à sa première morsure"})
            return False
        self._kill(victim, cause)
        return True

    def finish_night(self):
        # Pyromane : si sa maison est celle des loups, le premier loup à droite
        # de la victime est carbonisé et il n'y a aucune victime.
        if self.pyro_target and self.wolf_victim == self.pyro_target:
            victim = self.player(self.pyro_target)
            if victim.alive and victim.role not in WOLF_TEAM:
                wolf = self.first_wolf_right_of(self.pyro_target)
                self.wolf_victim = None
                self.gm_victim = None
                if wolf:
                    self._kill(wolf, "pyromane")
                self.action_log.append({"night": self.night_number, "action": "Pyromane",
                                        "target": self.pyro_target,
                                        "result": (f"la maison de la victime brûle : {wolf} carbonisé"
                                                   if wolf else "la maison de la victime brûle")})
        # Retour de Flamme (Premier Croissant).
        if self.retour_de_flamme_next_night:
            self.retour_de_flamme_next_night = False
            if self.wolf_victim:
                victim = self.player(self.wolf_victim)
                if victim.role == "Villageois":
                    victim.role = "Loup-Garou"
                    self.wolf_victim = None
                    self.action_log.append({"night": self.night_number, "action": "Retour de Flamme",
                                            "target": victim.pseudo, "result": "devient Loup-Garou"})
                else:
                    wolf = self.first_wolf_left_of(victim.pseudo)
                    self.wolf_victim = None
                    if wolf:
                        self._kill(wolf, "retour_de_flamme")
                    self.action_log.append({"night": self.night_number, "action": "Retour de Flamme",
                                            "target": victim.pseudo,
                                            "result": (f"{wolf} foudroyé" if wolf else "aucun loup à foudroyer")})
            else:
                self.action_log.append({"night": self.night_number, "action": "Retour de Flamme",
                                        "result": "aucune victime"})
        # Le Spectre (Premier Croissant).
        if self.spectre_next_night:
            self.spectre_next_night = False
            if self.wolf_victim:
                victim = self.player(self.wolf_victim)
                old_wolf = self.first_wolf_left_of(victim.pseudo)
                victim.role = "Loup-Garou"
                self.wolf_victim = None
                self.action_log.append({"night": self.night_number, "action": "Le Spectre",
                                        "target": victim.pseudo, "result": "devient Loup-Garou"})
                if old_wolf:
                    self._kill(old_wolf, "spectre")
                    self.action_log[-1]["result"] = f"devient Loup-Garou ; {old_wolf} éliminé"
        if self.nuit_des_fous_next_night:
            self.nuit_des_fous_next_night = False
        wolf_victim_name = None
        if self.wolf_victim:
            if self._night_wolf_kill(self.wolf_victim, "wolves"):
                wolf_victim_name = self.wolf_victim
        self.last_wolf_victim = wolf_victim_name
        if self.gm_victim:
            self._night_wolf_kill(self.gm_victim, "grand_méchant_loup")
        self.wolf_victim = None
        self.gm_victim = None
        self.infected_target = None
        self.pyro_target = None
        # Gitane : la question Spiritisme est posée le matin suivant.
        if self.gitane_pending:
            self.spirite_today = self.gitane_pending["target"]
            self.spirit_card_today = self.gitane_pending["card"]
            self.spirit_question_today = self.gitane_pending["question"]
            self.spirit_answer_today = None
            self.gitane_pending = None
        self.phase = "day"
        # Carte Événement du matin avant de décider la victoire : Miraculée
        # peut sauver la dernière victime et relancer la partie.
        self.draw_morning_event()
        result = list(dict.fromkeys(self.deaths))
        self.history.append({"night": self.night_number, "deaths": result[:]})
        self._check_winner()
        return result

    @_undoable
    def vote(self, target, second=None):
        """Vote du village. Renvoie False si l'Idiot du Village est gracié."""
        p = self.player(target)
        if self.phase != "day" or not p.alive:
            raise GameError("Vote invalide.")
        if second is None:
            second = bool(self.second_vote_pending)
        if second:
            self.second_vote_pending = False
            self.second_vote_reason = None
        if p.role == "Idiot du Village" and not self.idiot_revealed:
            self.idiot_revealed = True
            self.corbeau_target = None
            self.action_log.append({"night": self.night_number, "action": "Vote", "target": target,
                                    "result": "Idiot du Village gracié"})
            return False
        self._kill(target, "vote")
        self.action_log.append({"night": self.night_number, "action": "Vote", "target": target,
                                "second": bool(second)})
        if not second:
            self.corbeau_target = None
            self.pacte_du_diable_active = False
        if not second and self.winner is None:
            reason = None
            if self.juge_second_vote_requested:
                reason = "Juge Bègue"
                self.juge_second_vote_requested = False
            if self.second_vote_if_wolf:
                if p.role in WOLF_TEAM:
                    reason = reason or "Enthousiasme"
                self.second_vote_if_wolf = False
            if self.second_vote_if_not_wolf:
                if p.role not in WOLF_TEAM:
                    reason = reason or "Mécontentement"
                self.second_vote_if_not_wolf = False
            if reason:
                self.second_vote_pending = True
                self.second_vote_reason = reason
                self.action_log.append({"night": self.night_number, "action": "Second vote",
                                        "result": reason})
        self._check_winner()
        return True

    def flip_pile_ou_face(self, coin=None):
        """Tire à pile ou face (une fois) pour l'événement Pile ou Face."""
        if not self.pile_ou_face_active:
            return None
        self.pile_ou_face_active = False
        coin = coin if coin in ("pile", "face") else random.choice(("pile", "face"))
        self.action_log.append({"night": self.night_number, "action": "Pile ou Face",
                                "target": None, "result": coin})
        return coin

    def vote_pile_ou_face(self, target, coin=None):
        """Résout le vote avec Pile ou Face. Renvoie 'pile' ou 'face'."""
        coin = self.flip_pile_ou_face(coin)
        if coin == "pile":
            self.action_log.append({"night": self.night_number, "action": "Vote",
                                    "target": target, "result": "gracié par Pile ou Face"})
            return "pile"
        self.vote(target)
        return "face"

    def vote_pacte(self, target):
        """Le condamné survit par un pacte avec le diable et devient débiteur."""
        p = self.player(target)
        if self.phase != "day" or not p.alive:
            raise GameError("Vote invalide.")
        self.pacte_du_diable_active = False
        if target not in self.pacte_debtors:
            self.pacte_debtors.append(target)
        self.corbeau_target = None
        self.action_log.append({"night": self.night_number, "action": "Pacte avec le Diable",
                                "target": target, "result": "survit"})
        return target

    def _check_winner(self):
        # L'Ange vainqueur au premier tour garde sa victoire définitive.
        if self.winner == "Ange":
            self.phase = "finished"
            return
        # On recalcule la victoire : un Chasseur qui tire après un vote peut
        # changer le résultat (les morts ne sont pas encore tous appliqués).
        self.winner = None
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
        elif self._sectaire_wins():
            self.winner = "Abominable Sectaire"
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
        self.corbeau_done = self.pyro_done = self.comedien_done = self.gitane_done = False
        self.corbeau_target = None
        self.garde_used_today = False
        self.juge_second_vote_requested = False
        self.second_vote_pending = False
        self.second_vote_reason = None
        self.vote_cancelled_today = False
        self.lovers_hate_today = False
        self.pile_ou_face_active = False
        self.pacte_du_diable_active = False
        self.current_event = None
        self.spirite_today = None
        self.spirit_card_today = None
        self.spirit_question_today = None
        self.spirit_answer_today = None
        self.seer_public_result = None
        self.last_wolf_victim = None
        if self.allowed_voters and self.allowed_voters_day and self.allowed_voters_day < self.night_number:
            self.allowed_voters = None
            self.allowed_voters_day = None
        self.last_protected = self.protected
        self.protected = None
        self.current_night_role = None
        self.phase = "night"
        # Chevalier à l'Épée Rouillée : le loup contaminé meurt au début de la nuit.
        if self.chevalier_curse:
            cursed = self.chevalier_curse
            self.chevalier_curse = None
            if self.player(cursed).alive:
                self._kill(cursed, "chevalier")
                self.action_log.append({"night": self.night_number,
                                        "action": "Chevalier à l'Épée Rouillée",
                                        "target": cursed,
                                        "result": "meurt au début de la nuit"})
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
                    "wolf_dead_ever": False, "undo_stack": [],
                    "events_enabled": False, "event_frequency": 1,
                    "event_deck": [], "event_discard": [], "event_history": [],
                    "current_event": None, "last_event_draw": 0,
                    "vote_cancelled_today": False, "lovers_hate_today": False,
                    "hide_wolf_victim_roles": False, "somnambulisme": False,
                    "toucher_mortel": False, "bourreau": None,
                    "bourreau_required": False, "hide_vote_role": False,
                    "bredin_ally": None, "bredin_pending": False,
                    "pile_ou_face_active": False, "pacte_du_diable_active": False,
                    "pacte_debtors": [], "second_vote_if_wolf": False,
                    "second_vote_if_not_wolf": False,
                    "retour_de_flamme_next_night": False, "spectre_next_night": False,
                    "nuit_des_fous_next_night": False, "dernier_elimine": None,
                    "death_causes": {}, "last_wolf_victim": None,
                    "spirite_today": None, "spirit_card_today": None,
                    "spirit_question_today": None, "spirit_answer_today": None,
                    "gitane_deck": [1, 2, 3, 4, 5], "gitane_pending": None,
                    "bouc_voters_pending": False, "allowed_voters": None,
                    "allowed_voters_day": None, "corbeau_done": False,
                    "corbeau_target": None, "pyro_done": False, "pyro_used": False,
                    "pyro_target": None, "comedien_done": False,
                    "comedien_used": [], "gitane_done": False, "juge_used": False,
                    "juge_second_vote_requested": False, "second_vote_pending": False,
                    "second_vote_reason": None, "chevalier_curse": None,
                    "servante_used": False, "servante_taken_from": None,
                    "sectaire_groups": None, "garde_hand": [],
                    "garde_used_today": False, "seer_public_result": None,
                    "seer_public_night": 0}
        for key, value in defaults.items():
            if not hasattr(obj, key) or getattr(obj, key) is None:
                if isinstance(value, dict):
                    value = dict(value)
                elif isinstance(value, list):
                    value = list(value)
                setattr(obj, key, value)
        if not isinstance(getattr(obj, "charmed", None), list):
            obj.charmed = []
        if not isinstance(getattr(obj, "undo_stack", None), list):
            obj.undo_stack = []
        obj.lovers = tuple(data["lovers"]) if data.get("lovers") else None
        obj.pending_hunters = data.get("pending_hunters", [])
        return obj
