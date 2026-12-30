"""Tests des 14 nouveaux rôles et des 36 cartes Événement (Nouvelle Lune).

Lancement : python3 -m unittest discover -s tests
"""
import os
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game import (Game, GameError, BASE_ROLES, GROUP_ROLES, UNIQUE_ROLES,  # noqa: E402
                  preset_composition, WOLF_TEAM)
import events as event_cards  # noqa: E402


def make(roles, center=None):
    center = list(center or [])
    cards = dict(Counter(list(roles) + center))
    names = [f"J{i + 1}" for i in range(len(roles))]
    g = Game(names, cards)
    for p, role in zip(g.players, roles):
        p.role = role
        p.initial_role = role
    g.center_cards = center[:]
    return g


def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except GameError:
        return True
    return False


class InventaireTest(unittest.TestCase):
    def test_33_roles_et_14_nouveaux(self):
        self.assertEqual(len(BASE_ROLES), 33)
        self.assertEqual(len(set(BASE_ROLES)), 33)
        nouveaux = ("Bouc Émissaire", "Corbeau", "Pyromane", "Montreur d'Ours",
                    "Gitane", "Deux Sœurs", "Trois Frères", "Juge Bègue",
                    "Chevalier à l'Épée Rouillée", "Comédien", "Servante Dévouée",
                    "Abominable Sectaire", "Garde Champêtre", "Villageois-Villageois")
        for role in nouveaux:
            self.assertIn(role, BASE_ROLES, role)
        self.assertEqual(GROUP_ROLES, {"Deux Sœurs": 2, "Trois Frères": 3})
        for role in ("Deux Sœurs", "Trois Frères", "Villageois-Villageois", "Loup-Garou",
                     "Villageois"):
            self.assertNotIn(role, UNIQUE_ROLES, role)

    def test_presets_valides_pour_tous_les_effectifs(self):
        for model in ("classique", "pacte"):
            for n in range(4, 31):
                counts = preset_composition(n, model)
                self.assertEqual(set(counts), set(BASE_ROLES))
                extra = 2 if counts["Voleur"] else 0
                self.assertEqual(sum(counts.values()), n + extra, (model, n))
                for role, size in GROUP_ROLES.items():
                    self.assertIn(counts[role], (0, size), (model, n, role))
                for role in UNIQUE_ROLES:
                    self.assertLessEqual(counts[role], 1, (model, n, role))
                game = Game([f"J{i + 1}" for i in range(n)], counts)
                self.assertEqual(len(game.players), n)

    def test_contraintes_des_groupes(self):
        self.assertTrue(raises(Game, ["J1", "J2", "J3", "J4"],
                               {"Deux Sœurs": 1, "Loup-Garou": 1, "Villageois": 2}))
        self.assertTrue(raises(Game, ["J1", "J2", "J3", "J4", "J5"],
                               {"Trois Frères": 2, "Loup-Garou": 1, "Villageois": 2}))
        Game(["J1", "J2", "J3", "J4", "J5"],
             {"Deux Sœurs": 2, "Loup-Garou": 1, "Villageois": 2})
        Game(["J1", "J2", "J3", "J4", "J5", "J6"],
             {"Trois Frères": 3, "Loup-Garou": 1, "Villageois": 2})

    def test_villageois_villageois_sans_pouvoir(self):
        g = make(["Villageois-Villageois", "Villageois", "Villageois", "Villageois"])
        g.start()
        self.assertIsNone(g.next_night_role())


class BoucEmissaireTest(unittest.TestCase):
    def test_egalite_elimine_le_bouc_puis_votants(self):
        g = make(["Bouc Émissaire", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        g.phase = "day"
        self.assertEqual(g.vote_tie(), "J1")
        self.assertFalse(g.player("J1").alive)
        self.assertTrue(g.bouc_voters_pending)
        g.bouc_set_voters(["J2", "J3"])
        self.assertEqual(g.allowed_voters, ["J2", "J3"])
        g.next_day()
        self.assertEqual(g.allowed_voters, ["J2", "J3"])
        self.assertEqual(g.allowed_voters_day, 2)
        g.next_day()
        self.assertIsNone(g.allowed_voters)

    def test_egalite_sans_bouc_n_elimine_personne(self):
        g = make(["Villageois", "Loup-Garou", "Villageois", "Voyante"])
        g.start()
        g.phase = "day"
        self.assertIsNone(g.vote_tie())
        self.assertTrue(all(p.alive for p in g.players))


class CorbeauTest(unittest.TestCase):
    def test_accusation_et_reinitialisation(self):
        g = make(["Corbeau", "Loup-Garou", "Villageois", "Voyante"])
        g.start()
        self.assertEqual(g.corbeau_choose("J2"), "J2")
        self.assertEqual(g.corbeau_target, "J2")
        self.assertTrue(g.corbeau_done)
        self.assertTrue(raises(g.corbeau_choose, "J3"))
        g.next_day()
        self.assertFalse(g.corbeau_done)
        self.assertIsNone(g.corbeau_target)

    def test_passe(self):
        g = make(["Corbeau", "Loup-Garou", "Villageois", "Voyante"])
        g.start()
        self.assertIsNone(g.corbeau_choose(None))
        self.assertTrue(g.corbeau_done)
        self.assertIsNone(g.corbeau_target)


class PyromaneTest(unittest.TestCase):
    def test_maison_de_la_victime_brule(self):
        g = make(["Pyromane", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        g.pyro_choose("J3")
        self.assertTrue(g.pyro_used)
        g.wolves_choose("J3")
        deaths = g.finish_night()
        self.assertTrue(g.player("J3").alive)
        self.assertFalse(g.player("J2").alive)
        self.assertIn("J2", deaths)

    def test_autre_maison_victime_normale(self):
        g = make(["Pyromane", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        g.pyro_choose("J3")
        g.wolves_choose("J4")
        deaths = g.finish_night()
        self.assertIn("J4", deaths)
        self.assertTrue(g.player("J2").alive)
        self.assertTrue(g.player("J3").alive)

    def test_une_seule_utilisation(self):
        g = make(["Pyromane", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        g.pyro_choose("J3")
        g.pyro_done = False
        self.assertTrue(raises(g.pyro_choose, "J4"))
        g.next_day()
        self.assertNotEqual(g.next_night_role(), "Pyromane")


class MontreurDOursTest(unittest.TestCase):
    def test_grognement_selon_les_voisins(self):
        g = make(["Montreur d'Ours", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        self.assertTrue(g.bear_growl())
        g2 = make(["Montreur d'Ours", "Villageois", "Loup-Garou", "Villageois", "Voyante"])
        g2.start()
        self.assertFalse(g2.bear_growl())
        # Infecté, il devient Loup-Garou : l'ours grogne toujours.
        g2.player("J1").role = "Loup-Garou"
        self.assertTrue(g2.bear_growl())

    def test_voisin_mort_non_compte(self):
        g = make(["Montreur d'Ours", "Loup-Garou", "Villageois", "Villageois", "Villageois"])
        g.start()
        self.assertTrue(g.bear_growl())
        g.player("J2").alive = False
        self.assertFalse(g.bear_growl())


class GitaneTest(unittest.TestCase):
    def test_carte_question_et_spirite(self):
        g = make(["Gitane", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        res = g.gitane_act(2, 1, "J3")
        self.assertEqual(res, {"card": 2, "question": 1, "target": "J3"})
        self.assertNotIn(2, g.gitane_deck)
        self.assertTrue(raises(g.gitane_act, 3, 0, "J4"))
        g.finish_night()
        self.assertEqual(g.spirite_today, "J3")
        self.assertEqual(g.spirit_card_today, 2)
        self.assertEqual(g.spirit_question_today, 1)
        g.gitane_answer(True)
        self.assertEqual(g.spirit_answer_today, "oui")
        g.next_day()
        self.assertIsNone(g.spirite_today)
        # Une carte Spiritisme défaussée ne peut plus servir.
        self.assertTrue(raises(g.gitane_act, 2, 0, "J4"))
        self.assertFalse(raises(g.gitane_act, 1, 0, "J4"))

    def test_questions_officielles(self):
        self.assertEqual(len(event_cards.SPIRIT_CARDS), 5)
        for num in range(1, 6):
            self.assertEqual(len(event_cards.SPIRIT_CARDS[num]), 4, num)


class JugeBegueTest(unittest.TestCase):
    def test_second_vote_immediat(self):
        g = make(["Juge Bègue", "Loup-Garou", "Loup-Garou", "Voyante", "Villageois"])
        g.start()
        g.phase = "day"
        self.assertTrue(g.juge_trigger())
        self.assertTrue(raises(g.juge_trigger))
        self.assertTrue(g.vote("J2"))
        self.assertTrue(g.second_vote_pending)
        self.assertEqual(g.second_vote_reason, "Juge Bègue")
        self.assertTrue(g.vote("J3"))
        self.assertFalse(g.second_vote_pending)
        self.assertFalse(g.player("J3").alive)


class ChevalierTest(unittest.TestCase):
    def test_loup_a_gauche_meurt_la_nuit_suivante(self):
        g = make(["Chevalier à l'Épée Rouillée", "Loup-Garou", "Villageois",
                  "Voyante", "Villageois"])
        g.start()
        g.wolves_choose("J1")
        g.finish_night()
        self.assertFalse(g.player("J1").alive)
        self.assertEqual(g.chevalier_curse, "J2")
        g.next_day()
        self.assertFalse(g.player("J2").alive)
        self.assertEqual(g.death_causes.get("J2"), "chevalier")
        self.assertIn("J2", g.deaths)

    def test_pas_de_malediction_si_vote(self):
        g = make(["Chevalier à l'Épée Rouillée", "Loup-Garou", "Villageois",
                  "Voyante", "Villageois"])
        g.start()
        g.phase = "day"
        g.vote("J1")
        self.assertIsNone(g.chevalier_curse)


class ComedienTest(unittest.TestCase):
    def test_trois_cartes_une_fois_chacune(self):
        g = make(["Comédien", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        res = g.comedien_act("Voyante", "J2")
        self.assertEqual(res["role"], "Loup-Garou")
        self.assertEqual(g.comedien_used, ["Voyante"])
        self.assertTrue(g.comedien_done)
        self.assertTrue(raises(g.comedien_act, "Renard", "J3"))
        g.next_day()
        self.assertTrue(raises(g.comedien_act, "Voyante", "J3"))
        res = g.comedien_act("Salvateur", "J1")
        self.assertEqual(g.protected, "J1")
        self.assertEqual(g.comedien_used, ["Voyante", "Salvateur"])
        g.next_day()
        res = g.comedien_act("Renard", "J2")
        self.assertIn("found", res)
        self.assertEqual(g.comedien_used, ["Voyante", "Salvateur", "Renard"])
        g.next_day()
        self.assertEqual(g.comedien_powers_left(), [])
        self.assertNotEqual(g.next_night_role(), "Comédien")

    def test_carte_invalide(self):
        g = make(["Comédien", "Loup-Garou", "Villageois", "Voyante"])
        g.start()
        self.assertTrue(raises(g.comedien_act, "Chasseur", "J2"))
        self.assertFalse(g.comedien_done)


class ServanteDevoueeTest(unittest.TestCase):
    def test_prend_la_carte_sans_la_reveler(self):
        g = make(["Servante Dévouée", "Loup-Garou", "Voyante", "Villageois", "Villageois"])
        g.start()
        g.phase = "day"
        g.vote("J3")
        self.assertTrue(g.servante_can_take("J3"))
        self.assertEqual(g.servante_take("J3"), "Voyante")
        self.assertEqual(g.player("J1").role, "Voyante")
        self.assertTrue(g.servante_used)
        self.assertFalse(g.death_role_visible("J3"))
        self.assertFalse(g.seer_done)
        g.next_day()
        self.assertEqual(g.next_night_role(), "Voyante")
        self.assertEqual(g.seer_reveal("J2"), "Loup-Garou")

    def test_pas_si_amoureuse(self):
        g = make(["Servante Dévouée", "Loup-Garou", "Voyante", "Villageois", "Villageois"])
        g.start()
        g.phase = "day"
        g.player("J1").lover = "J4"
        g.vote("J3")
        self.assertFalse(g.servante_can_take("J3"))
        self.assertTrue(raises(g.servante_take, "J3"))

    def test_annule_le_tir_du_chasseur(self):
        g = make(["Servante Dévouée", "Chasseur", "Loup-Garou", "Villageois", "Villageois"])
        g.start()
        g.phase = "day"
        g.vote("J2")
        self.assertIn("J2", g.pending_hunters)
        g.servante_take("J2")
        self.assertNotIn("J2", g.pending_hunters)
        self.assertEqual(g.player("J1").role, "Chasseur")


class AbominableSectaireTest(unittest.TestCase):
    def test_victoire_quand_l_autre_groupe_est_elimine(self):
        g = make(["Abominable Sectaire", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        g.phase = "day"
        g.set_sectaire_groups({"J1": 0, "J2": 0, "J3": 1, "J4": 1, "J5": 0})
        self.assertTrue(raises(g.set_sectaire_groups, {"J1": 0}))
        self.assertTrue(raises(g.set_sectaire_groups,
                               {"J1": 0, "J2": 0, "J3": 0, "J4": 0, "J5": 0}))
        g.vote("J3")
        self.assertIsNone(g.winner)
        g.vote("J4")
        self.assertEqual(g.winner, "Abominable Sectaire")

    def test_infecte_devient_loup(self):
        g = make(["Abominable Sectaire", "Infect Père des Loups", "Loup-Garou",
                  "Villageois", "Villageois"])
        g.start()
        g.wolves_choose("J1")
        g.infect_act(True)
        self.assertEqual(g.player("J1").role, "Loup-Garou")
        self.assertIsNone(g.winner)


class GardeChampetreTest(unittest.TestCase):
    def test_main_de_trois_cartes_hors_spiritisme(self):
        g = make(["Garde Champêtre", "Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        self.assertEqual(len(g.garde_hand), 3)
        for card_id in g.garde_hand:
            self.assertFalse(event_cards.EVENT_BY_ID[card_id].get("spirit"))
        g.phase = "day"
        card_id = g.garde_hand[0]
        record = g.garde_announce(card_id)
        self.assertEqual(record["source"], "garde")
        self.assertTrue(g.garde_used_today)
        self.assertEqual(len(g.garde_hand), 2)
        self.assertTrue(raises(g.garde_announce, g.garde_hand[0]))
        self.assertTrue(raises(g.garde_announce, "spiritisme_1"))


class CartesEvenementTest(unittest.TestCase):
    def setUp(self):
        self.game = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Ancien",
                          "Chasseur"])
        self.game.start()

    def test_inventaire_des_36_cartes(self):
        cards = event_cards.EVENT_CARDS
        self.assertEqual(len(cards), 36)
        self.assertEqual(len({c["id"] for c in cards}), 36)
        self.assertEqual(len({c["name"] for c in cards}), 36)
        self.assertEqual(Counter(c["moon"] for c in cards),
                         {"pleine": 24, "croissant": 7, "nouvelle": 5})
        self.assertEqual(sum(1 for c in cards if c.get("spirit")), 5)
        for card in cards:
            self.assertTrue(card["name"].strip(), card["id"])
            self.assertGreater(len(card["text"]), 40, card["id"])
            self.assertIn(card["moon"], event_cards.MOON_LABELS)
            self.assertIn(card["timing"], event_cards.TIMING_LABELS)
            self.assertIs(event_cards.get_event(card["id"]), card)
            self.assertIs(event_cards.get_event(card["name"].casefold()), card)

    def test_chaque_carte_s_applique_sans_erreur(self):
        for card in event_cards.EVENT_CARDS:
            g = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Ancien", "Chasseur"])
            g.start()
            g.dernier_elimine = "J6"
            g.event_deck = [c["id"] for c in event_cards.EVENT_CARDS]
            record = g.apply_event(card["id"])
            self.assertEqual(record["id"], card["id"])
            self.assertEqual(g.current_event["id"], card["id"])
            self.assertIn(card["id"], [e["id"] for e in g.event_history])
            self.assertIn(card["id"], g.event_discard)
            self.assertNotIn(card["id"], g.event_deck)

    def test_frequence_de_tirage(self):
        for freq, expected in ((1, {2, 3, 4, 5, 6}), (2, {2, 4, 6}), (3, {2, 5})):
            g = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière"])
            g.events_enabled = True
            g.event_frequency = freq
            for night in range(1, 7):
                g.night_number = night
                self.assertEqual(g.event_due(night), night in expected, (freq, night))
        g = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière"])
        self.assertFalse(g.event_due(2))

    def test_tirage_du_matin(self):
        g = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière"])
        g.init_events(enabled=True, frequency=2)
        g.start()
        self.assertEqual(len(g.event_deck), 36)
        self.assertIsNone(g.draw_morning_event())
        g.next_day()  # nuit 2 : tirage
        first = g.draw_morning_event()
        self.assertIsNotNone(first)
        self.assertEqual(first["night"], 2)
        self.assertIsNone(g.draw_morning_event())
        g.next_day()  # nuit 3 : pas de tirage
        self.assertIsNone(g.draw_morning_event())
        g.next_day()  # nuit 4 : tirage
        second = g.draw_morning_event()
        self.assertIsNotNone(second)
        self.assertNotEqual(first["id"], second["id"])

    def test_miraculée(self):
        g = self.game
        g.wolves_choose("J1")
        deaths = g.finish_night()
        self.assertIn("J1", deaths)
        g.apply_event("miraculée")
        self.assertTrue(g.player("J1").alive)
        self.assertEqual(g.player("J1").role, "Villageois")
        self.assertNotIn("J1", g.deaths)

    def test_deluge(self):
        g = self.game
        g.event_deck = [c["id"] for c in event_cards.EVENT_CARDS]
        g.apply_event("deluge")
        self.assertTrue(g.vote_cancelled_today)
        g2 = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Villageois"])
        g2.start()
        g2.apply_event("deluge")
        self.assertFalse(g2.vote_cancelled_today)

    def test_jour_des_fous(self):
        g = self.game
        g.apply_event("jour_des_fous")
        self.assertTrue(g.lovers_hate_today)
        g.lovers = ("J1", "J3")
        g.player("J1").lover = "J3"
        g.player("J3").lover = "J1"
        g._kill("J1", "vote")
        self.assertTrue(g.player("J3").alive)
        g.next_day()
        self.assertFalse(g.lovers_hate_today)

    def test_cueillette_sylvestre(self):
        g = self.game
        g.witch_life = False
        g.apply_event("cueillette_sylvestre")
        self.assertTrue(g.witch_life)
        g.witch_life = False
        g.witch_death = True
        g.apply_event("cueillette_sylvestre")
        self.assertTrue(g.witch_life)

    def test_pile_ou_face(self):
        g = self.game
        g.phase = "day"
        g.apply_event("pile_ou_face")
        self.assertEqual(g.vote_pile_ou_face("J1", coin="pile"), "pile")
        self.assertTrue(g.player("J1").alive)
        g.apply_event("pile_ou_face")
        self.assertEqual(g.vote_pile_ou_face("J1", coin="face"), "face")
        self.assertFalse(g.player("J1").alive)

    def test_pacte_avec_le_diable(self):
        g = self.game
        g.phase = "day"
        g.apply_event("pacte_avec_le_diable")
        g.vote_pacte("J1")
        self.assertTrue(g.player("J1").alive)
        self.assertIn("J1", g.pacte_debtors)
        self.assertFalse(g.pacte_du_diable_active)

    def test_enthousiasme_et_mecontentement(self):
        g = self.game
        g.phase = "day"
        g.apply_event("enthousiasme")
        g.vote("J2")
        self.assertTrue(g.second_vote_pending)
        self.assertEqual(g.second_vote_reason, "Enthousiasme")
        g2 = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Ancien", "Chasseur"])
        g2.start()
        g2.phase = "day"
        g2.apply_event("mecontentement")
        g2.vote("J1")
        self.assertTrue(g2.second_vote_pending)
        self.assertEqual(g2.second_vote_reason, "Mécontentement")

    def test_retour_de_flamme(self):
        g = self.game
        g.apply_event("retour_de_flamme")
        g.wolves_choose("J1")
        g.finish_night()
        self.assertTrue(g.player("J1").alive)
        self.assertEqual(g.player("J1").role, "Loup-Garou")
        g2 = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Ancien", "Chasseur"])
        g2.start()
        g2.apply_event("retour_de_flamme")
        g2.wolves_choose("J3")
        g2.finish_night()
        self.assertTrue(g2.player("J3").alive)
        self.assertFalse(g2.player("J2").alive)

    def test_le_spectre(self):
        g = self.game
        g.apply_event("le_spectre")
        g.wolves_choose("J1")
        g.finish_night()
        self.assertEqual(g.player("J1").role, "Loup-Garou")
        self.assertTrue(g.player("J1").alive)
        self.assertFalse(g.player("J2").alive)

    def test_ensevelissement_et_bourreau(self):
        g = self.game
        g.apply_event("ensevelissement")
        g.wolves_choose("J1")
        g.finish_night()
        self.assertFalse(g.death_role_visible("J1"))
        g2 = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Ancien", "Chasseur"])
        g2.start()
        g2.phase = "day"
        g2.apply_event("bourreau")
        g2.set_bourreau("J3")
        g2.vote("J1")
        self.assertFalse(g2.death_role_visible("J1"))

    def test_mechant_bredin(self):
        g = self.game
        g.apply_event("mechant_bredin")
        self.assertTrue(g.bredin_pending)
        g.set_bredin_ally("J1")
        self.assertTrue(g.player("J1").bredin)
        self.assertEqual(g.bredin_ally, "J1")
        self.assertFalse(g.bredin_pending)

    def test_somnambulisme(self):
        g = self.game
        g.apply_event("somnambulisme")
        g.seer_reveal("J2")
        self.assertEqual(g.seer_public_result, "Loup-Garou")
        self.assertEqual(g.seer_public_night, 1)

    def test_toucher_mortel(self):
        g = self.game
        g.apply_event("toucher_mortel")
        self.assertTrue(g.toucher_mortel)

    def test_spiritisme(self):
        g = self.game
        g.dernier_elimine = "J2"
        record = g.apply_event("spiritisme_2")
        self.assertEqual(g.spirit_card_today, 2)
        self.assertEqual(g.spirite_today, "J3")
        self.assertIn("Spirite : J3", record["result"])
        g.gitane_answer(False)
        self.assertEqual(g.spirit_answer_today, "non")

    def test_sauvegarde_avec_evenements(self):
        g = make(["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Bouc Émissaire",
                  "Abominable Sectaire", "Corbeau"])
        g.init_events(enabled=True, frequency=2)
        g.start()
        g.set_sectaire_groups({p.pseudo: i % 2 for i, p in enumerate(g.players)})
        g.corbeau_choose("J2")
        g.apply_event("deluge")
        g.bouc_voters_pending = True
        g.bouc_set_voters(["J1", "J3"])
        g2 = Game.from_dict(g.to_dict())
        self.assertTrue(g2.events_enabled)
        self.assertEqual(g2.event_frequency, 2)
        self.assertTrue(g2.vote_cancelled_today)
        self.assertEqual(g2.corbeau_target, "J2")
        self.assertEqual(g2.allowed_voters, ["J1", "J3"])
        self.assertEqual(g2.sectaire_groups, g.sectaire_groups)
        self.assertEqual(g2.event_deck, g.event_deck)


if __name__ == "__main__":
    unittest.main()
