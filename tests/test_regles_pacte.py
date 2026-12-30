"""Tests des règles du Pacte (game.py) : ordre de nuit, Voleur, Renard
infecté, Grand Méchant Loup, Idiot du Village, partie sans survivant,
sauvegardes.

Lancement : python3 -m unittest discover -s tests
"""
import json
import os
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game import Game, GameError, BASE_ROLES, NIGHT_ORDER, GM_STOP_ROLES  # noqa: E402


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


class OrdreDeNuitTest(unittest.TestCase):
    def test_ordre_officiel(self):
        self.assertEqual(NIGHT_ORDER, (
            "Voleur", "Comédien", "Cupidon", "Voyante", "Renard", "Enfant Sauvage",
            "Corbeau", "Pyromane", "Salvateur", "Chien-Loup", "Loup-Garou",
            "Loup-Garou Blanc", "Infect Père des Loups", "Grand Méchant Loup",
            "Sorcière", "Gitane", "Joueur de flûte"))

    def test_ordre_joue_par_le_moteur(self):
        # J1 Villageois, J2 Loup-Garou, J3 Voyante, J4 Sorcière, J5 Chasseur,
        # J6 Cupidon, J7 Voleur, J8 Petite Fille, J9 Salvateur, J10 Flûte,
        # J11 Ancien, J12 Idiot, J13 Renard, J14 LGB, J15 Ange, J16 GM,
        # J17 Infect, J18 Chien-Loup, J19 Enfant Sauvage, J20 Comédien,
        # J21 Corbeau, J22 Pyromane, J23 Gitane.
        roles = ["Villageois", "Loup-Garou", "Voyante", "Sorcière", "Chasseur",
                 "Cupidon", "Voleur", "Petite Fille", "Salvateur",
                 "Joueur de flûte", "Ancien", "Idiot du Village", "Renard",
                 "Loup-Garou Blanc", "Ange", "Grand Méchant Loup",
                 "Infect Père des Loups", "Chien-Loup", "Enfant Sauvage",
                 "Comédien", "Corbeau", "Pyromane", "Gitane"]
        g = make(roles, center=["Villageois", "Loup-Garou"])
        g.start()
        self.assertEqual(g.next_night_role(), "Voleur")
        g.thief_choose("J7", 0)
        self.assertEqual(g.next_night_role(), "Comédien")
        g.comedien_act("Voyante", "J16")
        self.assertEqual(g.next_night_role(), "Cupidon")
        g.cupid_choose("J8", "J11")
        self.assertEqual(g.next_night_role(), "Voyante")
        g.seer_reveal("J16")
        self.assertEqual(g.next_night_role(), "Renard")
        g.renard_choose("J2")
        self.assertEqual(g.next_night_role(), "Enfant Sauvage")
        g.enfant_choose("J10")
        self.assertEqual(g.next_night_role(), "Corbeau")
        g.corbeau_choose("J4")
        self.assertEqual(g.next_night_role(), "Pyromane")
        g.pyro_choose("J5")
        self.assertEqual(g.next_night_role(), "Salvateur")
        g.salvateur_protect("J20")
        self.assertEqual(g.next_night_role(), "Chien-Loup")
        g.chien_choose("village")
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J7")
        self.assertEqual(g.next_night_role(), "Infect Père des Loups")
        g.infect_act(False)
        self.assertEqual(g.next_night_role(), "Grand Méchant Loup")
        g.gm_choose("J12")
        self.assertEqual(g.next_night_role(), "Sorcière")
        g.witch_act()
        self.assertEqual(g.next_night_role(), "Gitane")
        g.gitane_act(1, 0, "J9")
        self.assertEqual(g.next_night_role(), "Joueur de flûte")
        g.flute_choose("J5", "J6")
        self.assertIsNone(g.next_night_role())


class VoleurTest(unittest.TestCase):
    def test_peut_garder_sa_carte(self):
        g = make(["Voleur", "Villageois", "Voyante", "Loup-Garou"],
                 center=["Villageois", "Loup-Garou"])
        g.start()
        self.assertEqual(g.next_night_role(), "Voleur")
        self.assertFalse(g.thief_must_swap())
        self.assertEqual(g.thief_choose("J1"), "Voleur")
        self.assertEqual(g.player("J1").role, "Voleur")
        self.assertEqual(g.center_cards, ["Villageois", "Loup-Garou"])
        self.assertEqual(g.action_log[-1]["result"], "Voleur")
        self.assertTrue(g.thief_done)
        self.assertTrue(raises(g.thief_choose, "J1"))

    def test_echange_obligatoire_si_deux_loups_au_centre(self):
        g = make(["Voleur", "Villageois", "Voyante", "Loup-Garou"],
                 center=["Loup-Garou", "Loup-Garou"])
        g.start()
        self.assertEqual(g.next_night_role(), "Voleur")
        self.assertTrue(g.thief_must_swap())
        self.assertTrue(raises(g.thief_choose, "J1"))
        self.assertFalse(g.thief_done)
        self.assertEqual(g.thief_choose("J1", 0), "Loup-Garou")
        self.assertEqual(g.player("J1").role, "Loup-Garou")
        self.assertEqual(g.center_cards[0], "Voleur")

    def test_echange_normal(self):
        g = make(["Voleur", "Villageois", "Voyante", "Loup-Garou"],
                 center=["Sorcière", "Loup-Garou"])
        g.start()
        self.assertEqual(g.thief_choose("J1", 0), "Sorcière")
        self.assertEqual(g.player("J1").role, "Sorcière")
        self.assertEqual(g.player("J1").initial_role, "Voleur")
        self.assertEqual(g.center_cards[0], "Voleur")


class RenardTest(unittest.TestCase):
    def test_renard_infecte_garde_son_pouvoir(self):
        g = make(["Renard", "Infect Père des Loups", "Loup-Garou", "Villageois",
                  "Villageois"])
        g.start()
        self.assertEqual(g.next_night_role(), "Renard")
        group, found = g.renard_choose("J4")
        self.assertTrue(found)
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J1")
        self.assertEqual(g.next_night_role(), "Infect Père des Loups")
        g.infect_act(True)
        self.assertEqual(g.player("J1").role, "Loup-Garou")
        self.assertEqual(g.kept_power_role(g.player("J1")), "Renard")
        self.assertEqual(g.finish_night(), [])
        self.assertTrue(g.player("J1").alive)
        g.next_day()
        self.assertEqual(g.next_night_role(), "Renard")
        group, found = g.renard_choose("J3")
        self.assertIn("J2", group)
        self.assertTrue(found)


class GrandMechantLoupTest(unittest.TestCase):
    def test_arrete_par_chien_loup_reste_villageois(self):
        g = make(["Chien-Loup", "Grand Méchant Loup", "Loup-Garou", "Villageois",
                  "Villageois", "Villageois", "Voyante"])
        g.start()
        self.assertEqual(g.next_night_role(), "Voyante")
        g.seer_reveal("J3")
        self.assertEqual(g.next_night_role(), "Chien-Loup")
        g.chien_choose("village")
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J4")
        self.assertEqual(g.next_night_role(), "Grand Méchant Loup")
        g.gm_choose("J5")
        g._kill("J1", "vote")
        self.assertTrue(g.wolf_dead_ever)
        g.finish_night()
        g.next_day()
        self.assertEqual(g.next_night_role(), "Voyante")
        g.seer_reveal("J3")
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J6")
        self.assertIsNone(g.next_night_role())

    def test_arrete_par_enfant_sauvage_non_transforme(self):
        self.assertIn("Enfant Sauvage", GM_STOP_ROLES)
        g = make(["Enfant Sauvage", "Grand Méchant Loup", "Loup-Garou", "Villageois",
                  "Villageois", "Voyante"])
        g.start()
        g._kill("J1", "vote")
        self.assertTrue(g.wolf_dead_ever)
        self.assertTrue(raises(g.gm_choose, "J6"))
        g.seer_done = True
        g.wolf_done = True
        self.assertIsNone(g.next_night_role())

    def test_arrete_par_enfant_sauvage_transforme(self):
        g = make(["Enfant Sauvage", "Grand Méchant Loup", "Loup-Garou", "Villageois",
                  "Villageois", "Voyante"])
        g.start()
        g.enfant_choose("J4")
        g._kill("J4", "vote")
        self.assertEqual(g.player("J1").role, "Loup-Garou")
        self.assertFalse(g.wolf_dead_ever)
        # L'Enfant Sauvage transformé est un vrai loup : sa mort arrête le GM.
        g._kill("J1", "vote")
        self.assertTrue(g.wolf_dead_ever)
        self.assertTrue(raises(g.gm_choose, "J6"))

    def test_arrete_par_chien_loup_devenu_loup(self):
        g = make(["Chien-Loup", "Grand Méchant Loup", "Loup-Garou", "Villageois",
                  "Villageois"])
        g.start()
        self.assertEqual(g.next_night_role(), "Chien-Loup")
        g.chien_choose("loup")
        g._kill("J1", "vote")
        self.assertTrue(g.wolf_dead_ever)

    def test_voleur_ayant_pris_chien_loup(self):
        g = make(["Voleur", "Grand Méchant Loup", "Loup-Garou", "Villageois",
                  "Villageois", "Villageois", "Voyante"],
                 center=["Chien-Loup", "Villageois"])
        g.start()
        self.assertEqual(g.next_night_role(), "Voleur")
        self.assertEqual(g.thief_choose("J1", 0), "Chien-Loup")
        self.assertEqual(g.next_night_role(), "Voyante")
        g.seer_reveal("J3")
        self.assertEqual(g.next_night_role(), "Chien-Loup")
        self.assertEqual(g.chien_choose("village"), "Villageois")
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J4")
        self.assertEqual(g.next_night_role(), "Grand Méchant Loup")
        g.gm_choose("J5")
        g._kill("J1", "vote")
        # Carte d'origine Chien-Loup retrouvée grâce au journal du Voleur.
        self.assertTrue(g.wolf_dead_ever)
        g.finish_night()
        g.next_day()
        self.assertEqual(g.next_night_role(), "Voyante")
        g.seer_reveal("J3")
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J6")
        self.assertIsNone(g.next_night_role())

    def test_voleur_ayant_pris_voyante_ne_bloque_pas(self):
        g = make(["Voleur", "Grand Méchant Loup", "Loup-Garou", "Villageois",
                  "Villageois", "Villageois"],
                 center=["Voyante", "Villageois"])
        g.start()
        self.assertEqual(g.next_night_role(), "Voleur")
        self.assertEqual(g.thief_choose("J1", 0), "Voyante")
        self.assertEqual(g.next_night_role(), "Voyante")
        g.seer_reveal("J3")
        self.assertEqual(g.next_night_role(), "Loup-Garou")
        g.wolves_choose("J4")
        g._kill("J1", "vote")
        self.assertFalse(g.wolf_dead_ever)


class AucunGagnantTest(unittest.TestCase):
    def test_aucun_survivant_aucun_gagnant(self):
        g = make(["Chasseur", "Loup-Garou", "Villageois", "Villageois"])
        g.start()
        g._kill("J3", "test")
        g._kill("J4", "test")
        g._kill("J1", "wolves")
        self.assertEqual(g.pending_hunters, ["J1"])
        g.resolve_hunter("J1", "J2")
        self.assertEqual(g.winner, "Aucun")
        self.assertEqual(g.phase, "finished")
        self.assertIsNone(g.next_night_role())


class IdiotTest(unittest.TestCase):
    def test_idiot_gracié_puis_elimine(self):
        g = make(["Idiot du Village", "Loup-Garou", "Villageois", "Voyante"])
        g.start()
        g.phase = "day"
        self.assertFalse(g.vote("J1"))
        self.assertTrue(g.player("J1").alive)
        self.assertTrue(g.idiot_revealed)
        self.assertEqual(g.action_log[-1]["result"], "Idiot du Village gracié")
        self.assertTrue(g.vote("J1"))
        self.assertFalse(g.player("J1").alive)


class SauvegardeTest(unittest.TestCase):
    def test_aller_retour_json(self):
        g = make(list(BASE_ROLES[:19]), center=["Villageois", "Loup-Garou"])
        g.start()
        g.thief_choose("J7")
        g.cupid_choose("J8", "J11")
        g.seer_reveal("J16")
        g.renard_choose("J2")
        g.enfant_choose("J10")
        g.salvateur_protect("J4")
        g2 = Game.from_dict(json.loads(json.dumps(g.to_dict())))
        self.assertEqual(g2.center_cards, ["Villageois", "Loup-Garou"])
        self.assertEqual(g2.player("J7").role, "Voleur")
        self.assertEqual(g2.lovers, ("J8", "J11"))
        self.assertEqual(g2.next_night_role(), "Chien-Loup")

    def test_ancienne_sauvegarde_sans_nouveaux_champs(self):
        g = make(["Loup-Garou", "Villageois", "Voyante", "Villageois"])
        g.start()
        data = g.to_dict()
        for key in ("gm_victim", "infected_target", "infect_used", "infect_done",
                    "gm_done", "white_done", "renard_done", "renard_power",
                    "chien_done", "enfant_done", "ancien_resist",
                    "village_powers_lost", "idiot_revealed", "wolf_dead_ever"):
            data.pop(key, None)
        g2 = Game.from_dict(data)
        self.assertTrue(g2.renard_power)
        self.assertTrue(g2.ancien_resist)
        self.assertFalse(g2.infect_used)
        self.assertFalse(g2.wolf_dead_ever)
        self.assertEqual(g2.night_number, 1)
        self.assertEqual(g2.next_night_role(), "Voyante")


if __name__ == "__main__":
    unittest.main()
