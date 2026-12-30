"""Série de 1000 parties simulées pour vérifier tous les rôles et les 36 cartes.

Chaque partie utilise le vrai moteur (game.Game) : distribution, ordre de nuit,
pouvoirs des 33 rôles, cartes Événement, votes, conditions de victoire.
Seules les décisions des joueurs sont aléatoires (bots).

Lancement : python3 -m unittest tests.test_1000_parties
"""
import os
import random
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game import (Game, GameError, BASE_ROLES, GROUP_ROLES, WOLF_TEAM,  # noqa: E402
                  SOLO_ROLES, preset_composition)
import events as event_cards  # noqa: E402
import statistics as bareme  # noqa: E402

NB_PARTIES = 1000
VALID_WINNERS = {"Village", "Loups-Garous", "Joueur de flûte", "Loup-Garou Blanc",
                 "Ange", "Amoureux", "Aucun", "Abominable Sectaire"}


class FastGame(Game):
    """Même moteur, sans copie d'annulation : la série de 1000 parties reste rapide."""

    def _state_dict(self):
        return {}


def build_compositions():
    """Compositions couvrant les 33 rôles (les 3 groupes compris)."""
    complet = {role: 1 for role in BASE_ROLES if role not in GROUP_ROLES}
    groupes = {"Deux Sœurs": 2, "Trois Frères": 3, "Loup-Garou": 2, "Villageois": 2,
               "Voleur": 1, "Voyante": 1, "Sorcière": 1, "Chasseur": 1,
               "Corbeau": 1, "Pyromane": 1, "Gitane": 1, "Comédien": 1,
               "Servante Dévouée": 1, "Garde Champêtre": 1, "Bouc Émissaire": 1,
               "Juge Bègue": 1, "Chevalier à l'Épée Rouillée": 1,
               "Montreur d'Ours": 1, "Abominable Sectaire": 1}
    pacte_12 = preset_composition(12, "pacte")
    pacte_16 = preset_composition(16, "pacte")
    return [("complet", complet), ("groupes", groupes),
            ("pacte_12", pacte_12), ("pacte_16", pacte_16)]


def _resolve_hunters(g, stats):
    while g.pending_hunters:
        hunter = g.pending_hunters[0]
        targets = [p.pseudo for p in g.living if p.pseudo != hunter]
        if targets and random.random() < 0.85:
            g.resolve_hunter(hunter, random.choice(targets))
            stats["chasseur_tire"] += 1
        else:
            g.hunter_decline(hunter)


def _bot_night(g, role, stats):
    living = g.living
    names = [p.pseudo for p in living]
    if role == "Voleur":
        p = next(p for p in living if p.role == "Voleur")
        if g.thief_must_swap():
            g.thief_choose(p.pseudo, random.randrange(len(g.center_cards)))
        else:
            pick = random.choice([None, 0, 1])
            if pick is None:
                g.thief_choose(p.pseudo, None)
            else:
                g.thief_choose(p.pseudo, min(pick, len(g.center_cards) - 1))
    elif role == "Comédien":
        left = g.comedien_powers_left()
        if not left or random.random() < 0.1:
            g.comedien_act(None)
        else:
            g.comedien_act(random.choice(left), random.choice(names))
        stats["comedien"] += 1
    elif role == "Cupidon":
        first, second = random.sample(names, 2)
        g.cupid_choose(first, second)
    elif role == "Voyante":
        g.seer_reveal(random.choice(names))
    elif role == "Renard":
        g.renard_choose(random.choice(names))
    elif role == "Enfant Sauvage":
        child = next(p for p in living if p.role == "Enfant Sauvage")
        candidates = [n for n in names if n != child.pseudo] or names
        g.enfant_choose(random.choice(candidates))
    elif role == "Corbeau":
        g.corbeau_choose(random.choice([None] + names))
        stats["corbeau"] += 1
    elif role == "Pyromane":
        g.pyro_choose(random.choice([None] + names))
        stats["pyromane"] += 1
    elif role == "Salvateur":
        candidates = [n for n in names if n != g.last_protected]
        if candidates:
            g.salvateur_protect(random.choice(candidates))
        else:
            g.salvateur_done = True
    elif role == "Chien-Loup":
        g.chien_choose(random.choice(["village", "loup"]))
    elif role == "Loup-Garou":
        candidates = [p.pseudo for p in living if p.role not in WOLF_TEAM]
        if candidates:
            g.wolves_choose(random.choice(candidates))
        else:
            g.wolf_done = True
    elif role == "Loup-Garou Blanc":
        candidates = g.white_wolf_targets()
        if candidates:
            white = next((p for p in living if p.role == "Loup-Garou Blanc"), None)
            if white and white.lover in candidates and len(candidates) > 1:
                candidates = [n for n in candidates if n != white.lover]
            g.white_wolf_choose(random.choice(candidates))
        else:
            g.white_done = True
    elif role == "Infect Père des Loups":
        if g.wolf_victim and not g.infect_used and random.random() < 0.5:
            g.infect_act(True)
        else:
            g.infect_act(False)
    elif role == "Grand Méchant Loup":
        targets = g.gm_targets()
        if targets:
            g.gm_choose(random.choice(targets))
        else:
            g.gm_done = True
    elif role == "Sorcière":
        victim = g.wolf_victim
        save = bool(victim and g.witch_life and random.random() < 0.4)
        poison = None
        if g.witch_death and random.random() < 0.35:
            pool = [p.pseudo for p in living if not (save and p.pseudo == victim)]
            if pool:
                poison = random.choice(pool)
        if save or poison:
            g.witch_act(save=save, poison_target=poison)
        else:
            g.witch_done = True
    elif role == "Gitane":
        card = random.choice(list(g.gitane_deck))
        g.gitane_act(card, random.randrange(4), random.choice(names))
        stats["gitane"] += 1
    elif role == "Joueur de flûte":
        targets = [p.pseudo for p in g.flute_targets()]
        if targets:
            picks = random.sample(targets, min(2, len(targets)))
            g.flute_choose(picks[0], picks[1] if len(picks) > 1 else None)
        else:
            g.flute_done = True
    else:
        raise AssertionError("Rôle de nuit sans bot : " + role)


def _bot_day_actions(g, stats):
    if g.bourreau_required:
        g.set_bourreau(random.choice([p.pseudo for p in g.living]))
    if g.bredin_pending:
        targets = [p.pseudo for p in g.living
                   if p.role not in WOLF_TEAM and not p.bredin]
        if targets:
            g.set_bredin_ally(random.choice(targets))
        else:
            g.bredin_pending = False
    if g.spirite_today and g.spirit_card_today and not g.spirit_answer_today:
        g.gitane_answer(random.choice([True, False]))
    if g.bouc_voters_pending:
        if any(p.alive and p.role == "Bouc Émissaire" for p in g.players):
            living = [p.pseudo for p in g.living]
            g.bouc_set_voters(random.sample(living, random.randint(1, len(living))))
            stats["bouc_votants"] += 1
        else:
            g.bouc_voters_pending = False
    garde = next((p for p in g.players if p.alive and p.role == "Garde Champêtre"), None)
    if garde and not g.garde_used_today and g.garde_hand and random.random() < 0.5:
        g.garde_announce(random.choice(list(g.garde_hand)))
        stats["garde_annonce"] += 1
        if g.bourreau_required:
            g.set_bourreau(random.choice([p.pseudo for p in g.living]))
        if g.bredin_pending:
            targets = [p.pseudo for p in g.living
                       if p.role not in WOLF_TEAM and not p.bredin]
            if targets:
                g.set_bredin_ally(random.choice(targets))
            else:
                g.bredin_pending = False
        if g.spirite_today and g.spirit_card_today and not g.spirit_answer_today:
            g.gitane_answer(random.choice([True, False]))


def _bot_votes(g, stats):
    if g.vote_cancelled_today:
        stats["vote_supprime"] += 1
        return
    juge = next((p for p in g.players if p.alive and p.role == "Juge Bègue"), None)
    if (juge and not g.juge_used and not g.second_vote_pending
            and random.random() < 0.25):
        g.juge_trigger()
        stats["juge"] += 1
    for second in (False, True):
        if g.winner or g.pending_hunters:
            break
        if second and not g.second_vote_pending:
            break
        living = [p.pseudo for p in g.living]
        if not living:
            break
        target = random.choice(living)
        if not second and g.pile_ou_face_active:
            coin = g.flip_pile_ou_face()
            stats["pile_ou_face_" + coin] += 1
            if coin == "pile":
                continue
            spared = g.vote(target) is False
        elif not second and g.pacte_du_diable_active and random.random() < 0.4:
            g.vote_pacte(target)
            stats["pacte_du_diable"] += 1
            continue
        else:
            spared = g.vote(target) is False
        if (not spared and g.winner is None and g.servante_can_take(target)
                and random.random() < 0.5):
            g.servante_take(target)
            stats["servante_prend"] += 1
        _resolve_hunters(g, stats)


def play_one(counts, seed, events_enabled=True, frequency=1):
    """Joue une partie complète et renvoie (Game, statistiques d'actions)."""
    random.seed(seed)
    players = sum(counts.values()) - (2 if counts.get("Voleur") else 0)
    names = [f"J{i + 1}" for i in range(players)]
    g = FastGame(names, counts)
    g.events_enabled = events_enabled
    g.event_frequency = frequency
    if counts.get("Abominable Sectaire"):
        g.set_sectaire_groups({name: i % 2 for i, name in enumerate(names)})
    g.start()
    stats = Counter()
    turns = 0
    while g.winner is None:
        turns += 1
        if turns > 60:
            raise AssertionError(f"Partie sans fin (graine {seed})")
        guard = 0
        while True:
            guard += 1
            if guard > 600:
                raise AssertionError(f"Boucle de nuit (graine {seed})")
            _resolve_hunters(g, stats)
            if g.winner:
                break
            role = g.next_night_role()
            if role is None:
                break
            _bot_night(g, role, stats)
        if g.winner:
            break
        _resolve_hunters(g, stats)
        if g.winner:
            break
        g.finish_night()
        _resolve_hunters(g, stats)
        if g.winner:
            break
        event = g.current_event
        if event and event.get("night") == g.night_number:
            stats["carte_" + event["id"]] += 1
        _bot_day_actions(g, stats)
        _bot_votes(g, stats)
        _resolve_hunters(g, stats)
        if g.winner:
            break
        g.next_day()
    return g, stats


class MillePartiesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compositions = build_compositions()
        cls.games = 0
        cls.winners = Counter()
        cls.roles_seen = Counter()
        cls.actions = Counter()
        cls.cards = Counter()
        cls.stats = Counter()
        cls.invariants = []
        cls.samples_checked = 0
        for index in range(NB_PARTIES):
            name, counts = cls.compositions[index % len(cls.compositions)]
            frequency = 2 if index % 5 == 4 else 1
            seed = 5000 + index
            g, stats = play_one(counts, seed, events_enabled=True, frequency=frequency)
            cls.games += 1
            cls.winners[g.winner] += 1
            cls.stats.update(stats)
            for p in g.players:
                cls.roles_seen[p.initial_role] += 1
            for entry in g.action_log:
                action = entry.get("action")
                if action:
                    cls.actions[action] += 1
            for entry in g.event_history:
                cls.cards[entry["id"]] += 1
            # Vérifications de cohérence de chaque partie.
            if g.winner not in VALID_WINNERS:
                cls.invariants.append(f"victoire inconnue {g.winner} (graine {seed})")
            alive = [p for p in g.players if p.alive]
            if len(alive) != len(g.living):
                cls.invariants.append(f"vivants incohérents (graine {seed})")
            if any(p.initial_role not in BASE_ROLES for p in g.players):
                cls.invariants.append(f"rôle initial inconnu (graine {seed})")
            if g.winner == "Village":
                if any(p.role in WOLF_TEAM or p.role == "Loup-Garou Blanc" for p in alive):
                    cls.invariants.append(f"victoire du village avec un loup vivant (graine {seed})")
            if g.winner == "Loups-Garous":
                if not any(p.role in WOLF_TEAM for p in alive):
                    cls.invariants.append(f"victoire des loups sans loup vivant (graine {seed})")
            for p in g.players:
                camp = ("Couple" if p.pseudo in set(g.lovers or ()) else
                        "Loups-Garous" if (p.role in WOLF_TEAM or getattr(p, "bredin", False)) else
                        "Solitaire" if p.role in SOLO_ROLES else "Village")
                won = bareme.camp_won(camp, g.winner, p.role)
                points = bareme.points_for(p.role, won, p.pseudo in set(g.lovers or ()),
                                           g.winner, p.initial_role, False)
                if not isinstance(points, int):
                    cls.invariants.append(f"points non entiers (graine {seed})")
            cls.samples_checked += 1

    def test_1000_parties_sans_incoherence(self):
        self.assertEqual(self.games, 1000)
        self.assertEqual(self.invariants, [])

    def test_tous_les_roles_ont_joue(self):
        self.assertEqual(set(self.roles_seen), set(BASE_ROLES))
        for role in BASE_ROLES:
            self.assertGreaterEqual(self.roles_seen[role], 1, role)
        for role in ("Deux Sœurs", "Trois Frères", "Villageois-Villageois",
                     "Bouc Émissaire", "Corbeau", "Pyromane", "Montreur d'Ours",
                     "Gitane", "Juge Bègue", "Chevalier à l'Épée Rouillée",
                     "Comédien", "Servante Dévouée", "Abominable Sectaire",
                     "Garde Champêtre"):
            self.assertGreaterEqual(self.roles_seen[role], 50, role)

    def test_les_36_cartes_evenement_ont_ete_tirees(self):
        self.assertEqual(set(self.cards), set(event_cards.EVENT_BY_ID))
        self.assertEqual(sum(1 for card in event_cards.EVENT_CARDS
                             if self.cards[card["id"]] > 0), 36)

    def test_actions_des_nouveaux_roles_et_evenements(self):
        for action in ("Corbeau", "Pyromane", "Gitane", "Comédien", "Bouc Émissaire",
                       "Juge Bègue", "Chevalier à l'Épée Rouillée", "Servante Dévouée",
                       "Abominable Sectaire", "Bourreau", "Méchant Bredin",
                       "Événement", "Second vote", "Pile ou Face", "Pacte avec le Diable"):
            self.assertGreaterEqual(self.actions[action], 1, action)
        for stat in ("chasseur_tire", "comedien", "corbeau", "pyromane", "gitane",
                     "servante_prend", "garde_annonce", "bouc_votants", "juge",
                     "pile_ou_face_pile", "pile_ou_face_face", "vote_supprime"):
            self.assertGreaterEqual(self.stats[stat], 1, stat)

    def test_victoires_variees(self):
        self.assertGreaterEqual(self.winners["Village"], 1)
        self.assertGreaterEqual(self.winners["Loups-Garous"], 1)
        self.assertLessEqual(len(self.winners), len(VALID_WINNERS))


if __name__ == "__main__":
    unittest.main()
