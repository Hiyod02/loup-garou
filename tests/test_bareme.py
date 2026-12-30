"""Tests du barème des points (statistics.py) et de l'archivage des parties.

Lancement : python3 -m unittest discover -s tests
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import statistics as bareme  # noqa: E402  (module du projet)

ROLES_19 = {"Villageois", "Voyante", "Sorcière", "Chasseur", "Cupidon", "Petite Fille",
            "Voleur", "Salvateur", "Ancien", "Idiot du Village", "Renard", "Chien-Loup",
            "Enfant Sauvage", "Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups",
            "Joueur de flûte", "Loup-Garou Blanc", "Ange"}
# Les 14 rôles ajoutés (Le Pacte complet : 33 rôles).
ROLES_33 = ROLES_19 | {"Bouc Émissaire", "Corbeau", "Pyromane", "Montreur d'Ours",
                       "Gitane", "Deux Sœurs", "Trois Frères", "Juge Bègue",
                       "Chevalier à l'Épée Rouillée", "Comédien", "Servante Dévouée",
                       "Abominable Sectaire", "Garde Champêtre", "Villageois-Villageois"}


class BaremeTest(unittest.TestCase):
    def test_role_village(self):
        self.assertEqual(bareme.ROLE_POINTS["Villageois"], (6, -1))
        self.assertEqual(bareme.points_for("Villageois", True), 6)
        self.assertEqual(bareme.points_for("Villageois", False), -1)
        for role in ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur"):
            self.assertEqual(bareme.ROLE_POINTS[role], (5, -1), role)
            self.assertEqual(bareme.points_for(role, True), 5)
            self.assertEqual(bareme.points_for(role, False), -1)
        for role in ("Petite Fille", "Ancien", "Idiot du Village", "Renard"):
            self.assertEqual(bareme.ROLE_POINTS[role], (6, -1), role)
            self.assertEqual(bareme.points_for(role, True), 6)
            self.assertEqual(bareme.points_for(role, False), -1)
        self.assertTrue(bareme.camp_won("Village", "Village", "Voyante"))
        self.assertFalse(bareme.camp_won("Village", "Loups-Garous", "Voyante"))

    def test_role_loups_meme_ligne(self):
        # Les trois loups de la meute partagent le même barème.
        for role in ("Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups"):
            self.assertEqual(bareme.ROLE_POINTS[role], (3, -1), role)
            self.assertEqual(bareme.points_for(role, True), 3)
            self.assertEqual(bareme.points_for(role, False), -1)
        self.assertTrue(bareme.camp_won("Loups-Garous", "Loups-Garous", "Loup-Garou"))
        self.assertFalse(bareme.camp_won("Loups-Garous", "Loup-Garou Blanc",
                                          "Grand Méchant Loup"))

    def test_loup_garou_transforme(self):
        # Un joueur devenu Loup-Garou par changement de camp ou infection a son propre barème.
        self.assertEqual(bareme.TRANSFORMED_WOLF_POINTS, (6, -1))
        for initial in ("Chien-Loup", "Enfant Sauvage", "Voyante", "Villageois",
                        "Joueur de flûte"):
            self.assertEqual(bareme.points_for("Loup-Garou", True, False, "Loups-Garous", initial),
                             6, initial)
            self.assertEqual(bareme.points_for("Loup-Garou", False, False, "Village", initial),
                             -1, initial)
            self.assertEqual(bareme.bareme_key("Loup-Garou", initial, "Loups-Garous"),
                             bareme.TRANSFORMED_WOLF_LABEL, initial)
        # Un Loup-Garou distribué au départ garde la ligne des loups.
        self.assertEqual(bareme.points_for("Loup-Garou", True, False, "Loups-Garous", "Loup-Garou"), 3)
        self.assertEqual(bareme.bareme_key("Loup-Garou", "Loup-Garou", "Loups-Garous"), "Loup-Garou")
        # Un amoureux devenu loup suit le barème du couple.
        self.assertEqual(bareme.points_for("Loup-Garou", True, True, "Amoureux", "Chien-Loup"), 30)

    def test_chien_loup_et_enfant_sauvage(self):
        # Chien-Loup resté villageois : sa propre ligne.
        self.assertEqual(bareme.ROLE_POINTS["Chien-Loup"], (7, -1))
        self.assertEqual(bareme.points_for("Villageois", True, False, "Village", "Chien-Loup"), 7)
        self.assertEqual(bareme.points_for("Villageois", False, False, "Loups-Garous", "Chien-Loup"), -1)
        self.assertEqual(bareme.bareme_key("Villageois", "Chien-Loup", "Village"), "Chien-Loup")
        # Enfant Sauvage non transformé : sa propre ligne.
        self.assertEqual(bareme.ROLE_POINTS["Enfant Sauvage"], (8, -1))
        self.assertEqual(bareme.points_for("Enfant Sauvage", True), 8)
        self.assertEqual(bareme.points_for("Enfant Sauvage", False), -1)
        # Transformés : ligne Loup-Garou (transformé).
        self.assertEqual(bareme.points_for("Loup-Garou", True, False, "Loups-Garous", "Enfant Sauvage"), 6)
        self.assertEqual(bareme.points_for("Loup-Garou", False, False, "Village", "Enfant Sauvage"), -1)

    def test_voleur(self):
        # Voleur qui garde sa carte (mesuré dans les simulations).
        self.assertEqual(bareme.ROLE_POINTS["Voleur"], (5, -1))
        self.assertEqual(bareme.points_for("Voleur", True), 5)
        self.assertEqual(bareme.points_for("Voleur", False), -1)
        self.assertEqual(bareme.bareme_key("Voleur", "Voleur", "Village"), "Voleur")
        # Voleur qui échange : barème de la carte prise.
        self.assertEqual(bareme.points_for("Voyante", True, False, "Village", "Voleur"), 5)
        self.assertEqual(bareme.points_for("Voyante", False, False, "Loups-Garous", "Voleur"), -1)
        self.assertEqual(bareme.points_for("Villageois", True, False, "Village", "Voleur"), 6)
        # Carte Loup-Garou prise : ligne Loup-Garou (pas « transformé »).
        self.assertEqual(bareme.points_for("Loup-Garou", True, False, "Loups-Garous", "Voleur"), 3)
        self.assertEqual(bareme.points_for("Loup-Garou", False, False, "Village", "Voleur"), -1)
        self.assertEqual(bareme.bareme_key("Loup-Garou", "Voleur", "Loups-Garous"), "Loup-Garou")
        # Voleur qui garde sa carte puis est infecté : ligne Loup-Garou (transformé).
        self.assertEqual(bareme.points_for("Loup-Garou", True, False, "Loups-Garous", "Voleur",
                                           infected=True), 6)
        self.assertEqual(bareme.bareme_key("Loup-Garou", "Voleur", "Loups-Garous", infected=True),
                         bareme.TRANSFORMED_WOLF_LABEL)

    def test_ange(self):
        # Objectif réussi : +13, même amoureux.
        self.assertEqual(bareme.ROLE_POINTS["Ange"], (13, -4))
        self.assertEqual(bareme.points_for("Ange", True, False, "Ange", "Ange"), 13)
        self.assertEqual(bareme.points_for("Ange", True, True, "Ange", "Ange"), 13)
        # Réussir son objectif rapporte nettement plus que devenir Villageois (+6).
        self.assertEqual(bareme.ANGE_CONVERTED_WIN_POINTS, 6)
        self.assertGreater(bareme.ROLE_POINTS["Ange"][0], 2 * bareme.ANGE_CONVERTED_WIN_POINTS)
        self.assertGreater(bareme.ROLE_POINTS["Ange"][0], bareme.ROLE_POINTS["Villageois"][0])
        # Devient Villageois (ou est infecté) : +6 si son camp gagne, -4 s'il perd.
        self.assertEqual(bareme.points_for("Villageois", True, False, "Village", "Ange"), 6)
        self.assertEqual(bareme.points_for("Villageois", False, False, "Loups-Garous", "Ange"), -4)
        self.assertEqual(bareme.points_for("Loup-Garou", True, False, "Loups-Garous", "Ange"), 6)
        self.assertEqual(bareme.points_for("Loup-Garou", False, False, "Village", "Ange"), -4)
        self.assertEqual(bareme.bareme_key("Villageois", "Ange", "Village", False, True),
                         bareme.ANGE_FAILED_LABEL)
        self.assertEqual(bareme.bareme_key("Ange", "Ange", "Ange", False, True), bareme.ANGE_LABEL)
        # Amoureux et objectif manqué : barème du couple.
        self.assertEqual(bareme.points_for("Villageois", True, True, "Amoureux", "Ange"), 30)
        self.assertEqual(bareme.points_for("Villageois", False, True, "Village", "Ange"), 0)
        # Un Ange sans rôle d'origine connu (archive ancienne) suit la ligne Ange.
        self.assertEqual(bareme.points_for("Ange", True), 13)
        self.assertEqual(bareme.points_for("Ange", False), -4)
        self.assertTrue(bareme.camp_won("Solitaire", "Ange", "Ange"))
        self.assertFalse(bareme.camp_won("Solitaire", "Ange", "Villageois"))
        self.assertFalse(bareme.camp_won("Solitaire", "Joueur de flûte", "Ange"))

    def test_amoureux_ordinaire(self):
        self.assertEqual(bareme.COUPLE_POINTS, (30, 0))
        # Un amoureux suit le barème du couple, quel que soit son camp.
        self.assertTrue(bareme.camp_won("Couple", "Amoureux", "Loups-Garous"))
        self.assertTrue(bareme.camp_won("Couple", "Amoureux", "Villageois"))
        self.assertEqual(bareme.points_for("Villageois", True, True, "Amoureux"), 30)
        self.assertEqual(bareme.points_for("Loup-Garou", True, True, "Amoureux"), 30)
        self.assertEqual(bareme.points_for("Villageois", False, True, "Loups-Garous"), 0)
        self.assertEqual(bareme.points_for("Loup-Garou", False, True, "Village"), 0)
        self.assertEqual(bareme.bareme_key("Villageois", "Villageois", "Amoureux", True, True),
                         "Amoureux (couple)")
        # Le couple ne gagne pas quand un camp gagne sans lui.
        self.assertFalse(bareme.camp_won("Couple", "Village", "Villageois"))
        self.assertFalse(bareme.camp_won("Couple", "Loups-Garous", "Loup-Garou"))
        self.assertFalse(bareme.camp_won("Couple", "Ange", "Villageois"))
        self.assertEqual(bareme.points_for("Villageois", False, True, "Village"), 0)

    def test_solitaire_amoureux_gagnant(self):
        # Il gagne avec son objectif : il est gagnant et garde son barème.
        for role, bonus in (("Joueur de flûte", 3), ("Loup-Garou Blanc", 9), ("Ange", 13)):
            self.assertTrue(bareme.camp_won("Couple", role, role))
            self.assertEqual(bareme.points_for(role, True, True, role), bonus)
        # S'il gagne comme amoureux (dernier couple), il suit le barème du couple.
        self.assertEqual(bareme.points_for("Joueur de flûte", True, True, "Amoureux"), 30)
        # S'il perd, il perd comme un amoureux.
        self.assertEqual(bareme.points_for("Joueur de flûte", False, True, "Loups-Garous"), 0)

    def test_role_final_inconnu(self):
        self.assertEqual(bareme.DEFAULT_ROLE_POINTS, (5, -3))
        self.assertEqual(bareme.points_for("Rôle mystère", True), 5)
        self.assertEqual(bareme.points_for("Rôle mystère", False), -3)
        self.assertEqual(bareme.points_for("Rôle mystère", True, True, "Amoureux"), 30)
        self.assertEqual(bareme.points_for("Rôle mystère", False, True, "Village"), 0)

    def test_aucun_gagnant(self):
        for camp, role in (("Village", "Villageois"), ("Loups-Garous", "Loup-Garou"),
                           ("Solitaire", "Joueur de flûte"), ("Couple", "Villageois")):
            self.assertFalse(bareme.camp_won(camp, "Aucun", role), (camp, role))
        self.assertEqual(bareme.points_for("Villageois", False), -1)
        self.assertEqual(bareme.points_for("Loup-Garou", False), -1)
        self.assertEqual(bareme.points_for("Villageois", False, True, "Aucun"), 0)

    def test_bareme_complet_et_contraintes(self):
        self.assertEqual(set(bareme.ROLE_POINTS), ROLES_33)
        for role, (bonus, penalty) in bareme.ROLE_POINTS.items():
            self.assertIsInstance(bonus, int, role)
            self.assertIsInstance(penalty, int, role)
            self.assertGreaterEqual(bonus, 1, role)
            self.assertLessEqual(bonus, 30, role)
            self.assertLessEqual(penalty, 0, role)
        for role in (ROLES_33 - set(bareme.SOLO_WINNERS)):
            bonus, penalty = bareme.ROLE_POINTS[role]
            self.assertTrue(3 <= bonus <= 8, role)
            self.assertTrue(-5 <= penalty <= -1, role)
        for role in ("Joueur de flûte", "Loup-Garou Blanc"):
            bonus, penalty = bareme.ROLE_POINTS[role]
            self.assertIn(penalty, (0, -1, -2), role)
            self.assertTrue(1 <= bonus <= 30, role)
        bonus, penalty = bareme.ROLE_POINTS["Ange"]
        self.assertTrue(12 <= bonus <= 30)
        self.assertTrue(-10 <= penalty <= -1)
        bonus, penalty = bareme.TRANSFORMED_WOLF_POINTS
        self.assertTrue(3 <= bonus <= 8)
        self.assertTrue(-5 <= penalty <= -1)
        bonus, penalty = bareme.COUPLE_POINTS
        self.assertIn(penalty, (0, -1, -2))
        self.assertLessEqual(bonus, 30)
        self.assertEqual(bareme.DEFAULT_ROLE_POINTS, (5, -3))

    def test_coherence_dans_une_meme_partie(self):
        # Les trois loups ont exactement le même barème.
        self.assertEqual(bareme.ROLE_POINTS["Loup-Garou"], bareme.ROLE_POINTS["Grand Méchant Loup"])
        self.assertEqual(bareme.ROLE_POINTS["Loup-Garou"], bareme.ROLE_POINTS["Infect Père des Loups"])
        # Aucun rôle spécial du village n'a un barème plus favorable que le Villageois.
        village = bareme.ROLE_POINTS["Villageois"]
        for role in ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur",
                     "Petite Fille", "Ancien", "Idiot du Village", "Renard"):
            bonus, penalty = bareme.ROLE_POINTS[role]
            self.assertLessEqual(bonus, village[0], role)
            self.assertGreaterEqual(penalty, village[1], role)
        # Rôles de même groupe : même barème.
        for role in ("Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur"):
            self.assertEqual(bareme.ROLE_POINTS[role], (5, -1), role)
        for role in ("Petite Fille", "Ancien", "Idiot du Village", "Renard"):
            self.assertEqual(bareme.ROLE_POINTS[role], (6, -1), role)


class ArchivageTest(unittest.TestCase):
    def setUp(self):
        import profiles
        self.profiles = profiles
        self._tmp = tempfile.TemporaryDirectory()
        self._old_db = profiles.DB_PATH
        self._old_flag = profiles._POINTS_UPDATED
        profiles.DB_PATH = None
        profiles._POINTS_UPDATED = False
        profiles.configure(os.path.join(self._tmp.name, "profiles.sqlite3"))

    def tearDown(self):
        self.profiles.DB_PATH = self._old_db
        self.profiles._POINTS_UPDATED = self._old_flag
        self._tmp.cleanup()

    @staticmethod
    def _fiche(pid, nom, role, initial_role=None):
        return {"id": pid, "pseudo": nom, "role": role,
                "initial_role": initial_role or role}

    def test_recalcul_des_parties_archivees(self):
        profiles = self.profiles
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        # Partie 1 : l'Ange (amoureux) gagne avec son objectif ; le Loup-Garou perd.
        profiles.save_match(None, "Ange", [
            {"id": a, "role": "Ange", "won": False, "points": -2, "journal": []},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 5, "journal": []}],
            {"lovers": [a], "players": [self._fiche(a, "Alice", "Ange"),
                                        self._fiche(b, "Bob", "Loup-Garou")]})
        # Partie 2 : le Joueur de flûte (amoureux) gagne avec son objectif ; le LGB perd.
        profiles.save_match(None, "Joueur de flûte", [
            {"id": a, "role": "Joueur de flûte", "won": True, "points": 10, "journal": []},
            {"id": b, "role": "Loup-Garou Blanc", "won": True, "points": 12, "journal": []}],
            {"lovers": [a], "players": [self._fiche(a, "Alice", "Joueur de flûte"),
                                        self._fiche(b, "Bob", "Loup-Garou Blanc")]})
        profiles._POINTS_UPDATED = False
        profiles._recalculate_points()
        history = profiles.history()
        self.assertEqual(len(history), 2)
        m1 = next(m for m in history if m["winner"] == "Ange")
        p1 = {r["name"]: r for r in m1["players"]}
        self.assertEqual((p1["Alice"]["won"], p1["Alice"]["points"]), (1, 13))
        self.assertEqual((p1["Bob"]["won"], p1["Bob"]["points"]), (0, -1))
        m2 = next(m for m in history if m["winner"] == "Joueur de flûte")
        p2 = {r["name"]: r for r in m2["players"]}
        self.assertEqual((p2["Alice"]["won"], p2["Alice"]["points"]), (1, 3))
        self.assertEqual((p2["Bob"]["won"], p2["Bob"]["points"]), (0, 0))

    def test_recalcul_complet_des_parties_archivees(self):
        """Crée des parties avec d'anciens points et vérifie tout le recalcul.

        Vérifie l'historique, les statistiques de chaque joueur, les
        statistiques par rôle, les classements de groupe et global, et
        l'absence de tout ancien point.
        """
        profiles = self.profiles
        noms = ["Alice", "Bob", "Chloé", "David", "Emma"]
        ids = [profiles.add_player(n) for n in noms]
        a, b, c, d, e = ids
        gid = profiles.create_group("Veillée", ids)

        def archiver(winner, lignes, lovers=(), journal=()):
            """lignes : (id, nom, rôle final, rôle initial, ancien won, ancien points)."""
            players = [{"id": pid, "role": role, "won": won, "points": ancien, "journal": []}
                       for pid, _n, role, _init, won, ancien in lignes]
            details = {
                "lovers": list(lovers),
                "players": [self._fiche(pid, nom, role, init)
                            for pid, nom, role, init, _w, _p in lignes],
                "journal": list(journal),
            }
            profiles.save_match(gid, winner, players, details)

        # 1. Village gagne : anciens points du barème refusé (+8/-1, -5, etc.).
        archiver("Village", [
            (a, "Alice", "Villageois", "Villageois", True, 8),
            (b, "Bob", "Loup-Garou", "Loup-Garou", False, -5),
            (c, "Chloé", "Voyante", "Voyante", True, 5),
            (d, "David", "Villageois", "Chien-Loup", True, 8),       # resté villageois -> +7
            (e, "Emma", "Loup-Garou", "Enfant Sauvage", False, -5),  # transformé -> -1
        ])
        # 2. Loups gagnent : infecté, Grand Méchant Loup, Loup-Garou ordinaire, Voleur.
        archiver("Loups-Garous", [
            (a, "Alice", "Loup-Garou", "Voyante", True, 3),           # infectée -> +6
            (b, "Bob", "Grand Méchant Loup", "Grand Méchant Loup", True, 6),
            (c, "Chloé", "Villageois", "Villageois", False, -1),
            (d, "David", "Loup-Garou", "Loup-Garou", True, 3),
            (e, "Emma", "Voleur", "Voleur", False, -1),               # garde sa carte -> -1
        ])
        # 3. Ange gagne son objectif (amoureux d'Alice) ; Alice, Villageoise, perd.
        archiver("Ange", [
            (a, "Alice", "Villageois", "Villageois", False, -1),
            (e, "Emma", "Ange", "Ange", False, -2),
        ], lovers=[e, a])
        # 4. Village gagne : Ange converti qui gagne (+6), Voleur ayant pris Villageois (+6).
        archiver("Village", [
            (a, "Alice", "Villageois", "Ange", False, -1),
            (c, "Chloé", "Villageois", "Voleur", True, 8),            # carte Villageois -> +6
        ])
        # 5. Loups gagnent : Ange converti qui perd (-4).
        archiver("Loups-Garous", [
            (b, "Bob", "Villageois", "Ange", True, 6),
        ])
        # 6. Amoureux gagnent : anciens points du couple (+10/-2).
        archiver("Amoureux", [
            (a, "Alice", "Villageois", "Villageois", True, 10),
            (b, "Bob", "Loup-Garou", "Loup-Garou", True, 10),
            (c, "Chloé", "Voyante", "Voyante", False, -2),
            (d, "David", "Chasseur", "Chasseur", False, -2),
            (e, "Emma", "Villageois", "Villageois", False, -2),
        ], lovers=[a, b])
        # 7. Voleurs : carte Loup-Garou prise (+3) ; Voleur resté Voleur puis infecté (+6).
        archiver("Loups-Garous", [
            (c, "Chloé", "Loup-Garou", "Voleur", True, 5),
            (d, "David", "Loup-Garou", "Voleur", True, 5),
        ], journal=[{"action": "Infect Père des Loups", "target": "David",
                    "result": "infecté, devient Loup-Garou"}])

        # Attendus avec le nouveau barème (bilans par joueur sur les 7 parties).
        profils_attendus = {
            # Alice : 6 + 6 + 0 + 6 + 30 = 48 (4 victoires en 5 parties).
            "Alice": {"points": 48, "wins": 4, "games": 5},
            # Bob : -1 + 3 - 4 + 30 = 28 (absent des parties 3 et 4).
            "Bob": {"points": 28, "wins": 2, "games": 4},
            # Chloé : 5 - 1 + 6 + 3 - 1 = 12 (absente de la partie 3).
            "Chloé": {"points": 12, "wins": 3, "games": 5},
            # David : 7 + 3 + 6 - 1 = 15 (absent des parties 3 et 4).
            "David": {"points": 15, "wins": 3, "games": 4},
            # Emma : -1 - 1 + 13 - 1 = 10 (absente de la partie 4).
            "Emma": {"points": 10, "wins": 1, "games": 4},
        }

        # On remet les drapeaux comme au démarrage de l'application : recalcul.
        profiles._POINTS_UPDATED = False
        profiles._recalculate_points()

        # --- l'historique et toutes les lignes de l'archive
        history = profiles.history(gid)
        self.assertEqual(len(history), 7)
        par_paire = {}
        for match in history:
            for row in match["players"]:
                par_paire[(match["id"], row["player_id"])] = row
        self.assertEqual(len(par_paire), 22)
        for match in history:
            for row in match["players"]:
                is_lover = row["player_id"] in (match["details"].get("lovers") or [])
                origin = {p["id"]: p.get("initial_role") or p.get("role")
                          for p in match["details"].get("players", [])}
                init = origin.get(row["player_id"]) or row["role"]
                camp = profiles._camp(row["role"], is_lover)
                won = bareme.camp_won(camp, match["winner"], row["role"])
                infectes = {p["id"] for p in match["details"].get("players", [])
                            if p.get("pseudo") == "David"}
                points = bareme.points_for(row["role"], won, is_lover, match["winner"], init,
                                           row["player_id"] in infectes)
                self.assertEqual(row["won"], int(won), (match["winner"], row["name"]))
                self.assertEqual(row["points"], points, (match["winner"], row["name"]))
        # Valeurs précises attendues pour chaque partie (nouveau barème).
        expected_by_match = {
            "Village": [  # deux parties "Village"
                {"Alice": (1, 6), "Bob": (0, -1), "Chloé": (1, 5), "David": (1, 7), "Emma": (0, -1)},
                {"Alice": (1, 6), "Chloé": (1, 6)},
            ],
            "Loups-Garous": [
                {"Alice": (1, 6), "Bob": (1, 3), "Chloé": (0, -1), "David": (1, 3), "Emma": (0, -1)},
                {"Bob": (0, -4)},
                {"Chloé": (1, 3), "David": (1, 6)},
            ],
            "Ange": [
                {"Alice": (0, 0), "Emma": (1, 13)},
            ],
            "Amoureux": [
                {"Alice": (1, 30), "Bob": (1, 30), "Chloé": (0, -1), "David": (0, -1),
                 "Emma": (0, -1)},
            ],
        }
        vus = {k: [] for k in expected_by_match}
        for match in history:
            etat = {r["name"]: (r["won"], r["points"]) for r in match["players"]}
            vus[match["winner"]].append(etat)
        for winner, attendus_matchs in expected_by_match.items():
            for attendu in attendus_matchs:
                self.assertIn(attendu, vus[winner], (winner, vus[winner]))
        # "Ange" amoureux : Alice, Villageoise amoureuse, ne gagne pas le couple.
        ange_match = next(m for m in history if m["winner"] == "Ange")
        etat = {r["name"]: (r["won"], r["points"]) for r in ange_match["players"]}
        self.assertEqual(etat["Alice"], (0, 0))
        self.assertEqual(etat["Emma"], (1, 13))
        # Les anciens points (+8, -5, +3, -2, +10, etc.) ont tous disparu.
        tous_les_points = [row["points"] for m in history for row in m["players"]]
        for ancien in (8, -5, -2, 10):
            # +8 n'est plus un gain possible ; -5, -2 et +10 non plus.
            self.assertNotIn(ancien, tous_les_points, ancien)

        # --- statistiques de chaque joueur
        for nom, attendu in profils_attendus.items():
            pid = ids[noms.index(nom)]
            st = profiles.player_stats(pid)
            self.assertEqual(st["games"], attendu["games"], nom)
            self.assertEqual(st["wins"], attendu["wins"], nom)
            self.assertEqual(st["points"], attendu["points"], nom)
            self.assertEqual(sum(item["points"] for item in st["points_history"]),
                             st["points"], nom)
            self.assertEqual(sum(st["roles"].values()), st["games"], nom)
            # Chaque point de l'historique de points est une valeur du nouveau barème.
            self.assertTrue(all(item["points"] in (6, 5, 7, 3, 13, 30, 0, -1, -4)
                                for item in st["points_history"]), nom)

        # --- classements de groupe et global : cohérents avec les fiches
        total_groupe = 0
        for row in profiles.group_leaderboard(gid):
            nom = row["name"]
            st = profiles.player_stats(row["id"])
            self.assertEqual(int(row["points"]), st["points"], nom)
            self.assertEqual(int(row["wins"]), st["wins"], nom)
            self.assertEqual(int(row["games"]), st["games"], nom)
            total_groupe += int(row["points"])
        self.assertEqual(total_groupe, sum(a["points"] for a in profils_attendus.values()))
        for row in profiles.global_leaderboard():
            nom = row["name"]
            st = profiles.player_stats(row["id"])
            self.assertEqual(int(row["points"]), st["points"], nom)
            self.assertEqual(int(row["wins"]), st["wins"], nom)
        # Classement trié par points décroissants.
        ordre = [r["name"] for r in profiles.group_leaderboard(gid)]
        self.assertEqual(ordre, sorted(ordre, key=lambda n: -profils_attendus[n]["points"]))
        self.assertEqual(ordre[0], "Alice")

        # --- statistiques par rôle et par camp (somme des points de l'archive)
        par_role, par_camp = {}, {}
        for match in history:
            for row in match["players"]:
                is_lover = row["player_id"] in (match["details"].get("lovers") or [])
                par_role[row["role"]] = par_role.get(row["role"], 0) + row["points"]
                camp = profiles._camp(row["role"], is_lover)
                par_camp[camp] = par_camp.get(camp, 0) + row["points"]
        self.assertEqual(sum(par_role.values()), total_groupe)
        self.assertEqual(sum(par_camp.values()), total_groupe)
        # Rôle final « Villageois » : 6 + 7 - 1 + 0 + 6 + 6 - 4 + 30 - 1 = 49
        # (dont le Chien-Loup resté villageois à +7 et les Anges convertis à +6 / -4).
        self.assertEqual(par_role["Villageois"], 49)
        self.assertEqual(par_camp["Couple"], 73)        # 0 + 13 + 30 + 30
        self.assertEqual(par_camp["Loups-Garous"], 19)  # -1 - 1 + 6 + 3 + 3 + 3 + 6
        self.assertEqual(par_camp.get("Solitaire", 0), 0)  # l'Ange du match 3 est amoureux
        self.assertEqual(par_camp["Village"], 21)       # 18 - 2 + 12 - 3 - 4

        # --- restauration d'une sauvegarde : les anciens points sont recalculés
        sauvegarde = os.path.join(self._tmp.name, "backup.sqlite3")
        profiles.backup(sauvegarde)
        with profiles.connect() as conn:
            conn.execute("UPDATE match_players SET points = 999, won = 0")
        prof = profiles.player_stats(a)
        self.assertEqual(prof["points"], 999 * 5)
        profiles._POINTS_UPDATED = True  # comme si le recalcul avait déjà tourné
        profiles.restore_backup(sauvegarde)
        self.assertEqual(profiles.player_stats(a)["points"], profils_attendus["Alice"]["points"])
        self.assertEqual(profiles.player_stats(a)["wins"], profils_attendus["Alice"]["wins"])
        self.assertEqual(profiles.group_leaderboard(gid)[0]["name"], "Alice")
        self.assertEqual(int(profiles.group_leaderboard(gid)[0]["points"]),
                         profils_attendus["Alice"]["points"])


if __name__ == "__main__":
    unittest.main()
