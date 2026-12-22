"""Tests des fonctions de la version 1.0.0.8 : mode soirée, historique rejouable,
tutoriel, audio (découverte des musiques et sons), accessibilité, bilan de
soirée avec badges, statistiques par joueur, recherche, minuteur et reprise.

Lancement : python3 -m unittest discover -s tests
"""
import importlib.util
import os
import sys
import tempfile
import types
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import points_detail  # noqa: E402
import profiles  # noqa: E402
import soiree_badges  # noqa: E402
import statistics as bareme  # noqa: E402
import tutorial  # noqa: E402


class BaseProfilesTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_db = profiles.DB_PATH
        self._old_flag = profiles._POINTS_UPDATED
        profiles.DB_PATH = None
        profiles._POINTS_UPDATED = False
        profiles.configure(os.path.join(self._tmp.name, "profiles.sqlite3"))

    def tearDown(self):
        profiles.DB_PATH = self._old_db
        profiles._POINTS_UPDATED = self._old_flag
        self._tmp.cleanup()


class ModeSoireeTest(BaseProfilesTest):
    def _save(self, winner, rows, details):
        players = [{"id": pid, "role": role, "won": won, "points": points}
                   for pid, role, won, points in rows]
        return profiles.save_match(None, winner, players, details)

    def test_cumul_classement_et_reprise(self):
        ids = [profiles.add_player(name) for name in ("Alice", "Bob", "Chloé", "David")]
        soiree = profiles.create_soiree("Soirée test")
        self.assertEqual(soiree["name"], "Soirée test")
        m1 = self._save("Village", [(ids[0], "Villageois", True, 10),
                                    (ids[1], "Loup-Garou", False, 20)], {})
        m2 = self._save("Village", [(ids[0], "Villageois", True, 15),
                                    (ids[1], "Loup-Garou", False, 0)], {})
        self.assertTrue(profiles.link_soiree_match(soiree["id"], m1, 1))
        self.assertTrue(profiles.link_soiree_match(soiree["id"], m2, 2))
        rows = profiles.soiree_leaderboard(soiree["id"])
        self.assertEqual([r["id"] for r in rows], [ids[0], ids[1]])
        self.assertEqual(rows[0]["points"], 25)
        self.assertEqual(rows[1]["points"], 20)
        self.assertEqual(rows[0]["games"], 2)
        self.assertEqual(rows[0]["wins"], 2)
        info = profiles.soiree_info(soiree["id"])
        self.assertEqual(info["matches"], 2)
        self.assertEqual(profiles.favorite_role(ids[0]), "Villageois")
        self.assertEqual(profiles.favorite_role(ids[1]), "Loup-Garou")

    def test_soiree_invalide_et_reinitialisation(self):
        self.assertFalse(profiles.link_soiree_match("inconnue", "absent", 1))
        profiles.set_setting("active_soiree", {"id": "x", "name": "Test", "round": 2})
        profiles.reset_all_stats()
        self.assertIsNone(profiles.get_setting("active_soiree", None))

    def test_sauvegarde_restauration_garde_les_soirees(self):
        soiree = profiles.create_soiree("Soirée sauvegardée")
        ids = [profiles.add_player(name) for name in ("A", "B", "C", "D")]
        mid = self._save("Village", [(ids[0], "Villageois", True, 5)], {})
        profiles.link_soiree_match(soiree["id"], mid, 1)
        backup = os.path.join(self._tmp.name, "backup.sqlite3")
        profiles.backup(backup)
        profiles.create_soiree("Autre")
        profiles.restore_backup(backup)
        self.assertEqual(profiles.soiree_info(soiree["id"])["matches"], 1)


class BilanSoireeTest(BaseProfilesTest):
    def _match(self, soiree, round_no, winner, players, journal, deaths):
        rows = [{"id": pid, "role": role, "won": won, "points": points}
                for pid, name, role, alive, won, points in players]
        details = {
            "players": [{"id": pid, "pseudo": name, "role": role,
                         "initial_role": role, "alive": alive}
                        for pid, name, role, alive, won, points in players],
            "deaths": deaths, "journal": journal,
        }
        mid = profiles.save_match(None, winner, rows, details)
        self.assertTrue(profiles.link_soiree_match(soiree["id"], mid, round_no))
        return mid

    def test_titres_survivant_detective_loup_discret(self):
        ids = {name: profiles.add_player(name)
               for name in ("Alice", "Bob", "Chloé", "David")}
        soiree = profiles.create_soiree("Soirée des titres")
        self._match(soiree, 1, "Village", [
            (ids["Alice"], "Alice", "Voyante", True, True, 5),
            (ids["Bob"], "Bob", "Loup-Garou", False, False, -1),
            (ids["Chloé"], "Chloé", "Villageois", True, True, 6),
            (ids["David"], "David", "Villageois", True, True, 6),
        ], journal=[{"night": 1, "action": "Voyante", "target": "Bob",
                     "result": "Loup-Garou"},
                    {"night": 1, "action": "Vote", "target": "Bob"}],
           deaths=["Bob"])
        self._match(soiree, 2, "Loups-Garous", [
            (ids["Alice"], "Alice", "Voyante", False, False, -1),
            (ids["Bob"], "Bob", "Loup-Garou", True, True, 3),
            (ids["Chloé"], "Chloé", "Villageois", False, False, -1),
            (ids["David"], "David", "Loup-Garou", True, True, 3),
        ], journal=[{"night": 1, "action": "Voyante", "target": "David",
                     "result": "Loup-Garou"},
                    {"night": 2, "action": "Voyante", "target": "Chloé",
                     "result": "Villageois"}],
           deaths=["Alice", "Chloé"])
        matches = profiles.soiree_match_details(soiree["id"])
        self.assertEqual([m["round"] for m in matches], [1, 2])
        self.assertEqual(matches[0]["details"]["players"][0]["pseudo"], "Alice")
        badges = {b["key"]: b for b in soiree_badges.compute_badges(matches)}
        self.assertEqual(badges["survivant"]["player_name"], "David")
        self.assertIn("2 parties sur 2", badges["survivant"]["detail"])
        self.assertEqual(badges["detective"]["player_name"], "Alice")
        self.assertIn("2 loups démasqués", badges["detective"]["detail"])
        self.assertEqual(badges["loup_discret"]["player_name"], "Bob")
        self.assertIn("1 partie sur 2", badges["loup_discret"]["detail"])
        rows = profiles.soiree_leaderboard(soiree["id"])
        spoken = soiree_badges.announcement_text(soiree["name"], rows,
                                                 list(badges.values()))
        self.assertIn("remporte le classement", spoken)
        self.assertIn("Survivant", spoken)
        self.assertIn("Meilleur détective", spoken)
        self.assertIn("Loup le plus discret", spoken)
        self.assertIn("David", spoken)
        shared = soiree_badges.share_text(soiree["name"], rows, list(badges.values()))
        self.assertIn("Classement :", shared)
        self.assertIn("Titres :", shared)

    def test_detective_sans_enquete_et_archive_ancienne(self):
        ids = {name: profiles.add_player(name) for name in ("Alice", "Bob")}
        soiree = profiles.create_soiree("Ancienne soirée")
        rows = [{"id": ids["Alice"], "role": "Villageois", "won": True, "points": 6},
                {"id": ids["Bob"], "role": "Loup-Garou", "won": False, "points": -1}]
        mid = profiles.save_match(None, "Village", rows, {})
        profiles.link_soiree_match(soiree["id"], mid, 1)
        badges = {b["key"]: b for b in
                  soiree_badges.compute_badges(profiles.soiree_match_details(soiree["id"]))}
        self.assertEqual(badges["detective"]["player_name"], "Alice")
        self.assertIn("victoire", badges["detective"]["detail"])
        self.assertEqual(badges["loup_discret"]["player_name"], "Bob")
        self.assertEqual(soiree_badges.compute_badges([]), [])
        self.assertIn("Aucune partie enregistrée",
                      soiree_badges.announcement_text("Vide", [], []))


class HistoriqueRejouableTest(BaseProfilesTest):
    def test_rejeu_composition_moderne(self):
        names = ["Alice", "Bob", "Chloé", "David"]
        ids = [profiles.add_player(name) for name in names]
        details = {
            "players": [{"id": pid, "pseudo": name, "role": "Villageois",
                         "initial_role": "Villageois"} for pid, name in zip(ids, names)],
            "role_counts": {"Villageois": 2, "Loup-Garou": 1, "Voyante": 1},
        }
        profiles.save_match(None, "Village",
                            [{"id": pid, "role": "Villageois", "won": True, "points": 5} for pid in ids],
                            details)
        item = profiles.history()[0]
        data = profiles.match_replay_data(item)
        self.assertEqual(data["names"], names)
        self.assertEqual(data["ids"], ids)
        self.assertEqual(data["composition"], details["role_counts"])

    def test_rejeu_ancienne_archive_sans_composition(self):
        names = ["Alice", "Bob", "Chloé", "David"]
        ids = [profiles.add_player(name) for name in names]
        roles = ["Voleur", "Loup-Garou", "Villageois", "Voyante"]
        details = {"players": [{"id": pid, "pseudo": name, "role": role,
                                "initial_role": role}
                               for pid, name, role in zip(ids, names, roles)]}
        profiles.save_match(None, "Village", [], details)
        data = profiles.match_replay_data(profiles.history()[0])
        composition = data["composition"]
        self.assertEqual(composition.get("Voleur"), 1)
        self.assertEqual(sum(composition.values()), len(names) + 2)


class TutorielTest(BaseProfilesTest):
    def test_etapes_conseils_et_reinitialisation(self):
        self.assertEqual(tutorial.count(), 8)
        keys = [step["key"] for step in tutorial.STEPS]
        self.assertEqual(keys, ["home", "setup", "names", "roles",
                                "reveal", "night", "day", "victory"])
        tutorial.reset()
        tutorial.set_enabled(True)
        self.assertTrue(tutorial.should_show("home"))
        step = tutorial.step_for("home")
        self.assertEqual(step["number"], 1)
        self.assertEqual(step["total"], 8)
        self.assertIn("téléphone", step["text"].lower())
        tutorial.mark_seen("home")
        self.assertFalse(tutorial.should_show("home"))
        self.assertTrue(tutorial.should_show("night"))
        tutorial.set_enabled(False)
        self.assertFalse(tutorial.should_show("night"))
        tutorial.set_enabled(True)
        tutorial.reset()
        self.assertTrue(tutorial.should_show("home"))


class AudioTest(BaseProfilesTest):
    @classmethod
    def setUpClass(cls):
        cls.audio_dir = os.path.join(ROOT, "assets", "audio")
        kivy_mod = types.ModuleType("kivy")
        core_mod = types.ModuleType("kivy.core")
        audio_mod = types.ModuleType("kivy.core.audio")

        class FakeSoundLoader:
            @staticmethod
            def load(path):
                return None

        audio_mod.SoundLoader = FakeSoundLoader
        saved = {name: sys.modules.get(name) for name in ("kivy", "kivy.core", "kivy.core.audio")}
        sys.modules["kivy"] = kivy_mod
        sys.modules["kivy.core"] = core_mod
        sys.modules["kivy.core.audio"] = audio_mod
        try:
            spec = importlib.util.spec_from_file_location("audio_test_module",
                                                          os.path.join(ROOT, "audio.py"))
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            cls.audio = module
        finally:
            for name, value in saved.items():
                if value is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = value

    def _manager(self):
        manager = self.audio.AudioManager.__new__(self.audio.AudioManager)
        manager.root = self.audio_dir
        manager.tracks = {}
        manager.cache = {}
        manager.current_key = None
        manager.current_sound = None
        manager.current_mode = None
        manager.discover()
        return manager

    def test_plusieurs_musiques_par_categorie(self):
        manager = self._manager()
        tracks = manager.tracks
        self.assertGreaterEqual(len(tracks["night"]), 6)
        self.assertGreaterEqual(len(tracks["day"]), 4)
        self.assertGreaterEqual(len(tracks["lobby"]), 2)
        self.assertGreaterEqual(len(tracks["victory"]), 4)
        self.assertGreaterEqual(len(manager.list_themes()), 15)
        for bucket in tracks.values():
            for name in bucket:
                self.assertFalse(name.startswith("son_"), name)
                self.assertTrue(os.path.isfile(os.path.join(self.audio_dir, name)))

    def test_effets_sonores_et_sons_de_role(self):
        for key, filename in self.audio.SFX_FILE_NAMES.items():
            self.assertTrue(os.path.isfile(os.path.join(self.audio_dir, filename)), key)
        self.assertGreaterEqual(len(self.audio.SFX_FILE_NAMES), 16)
        self.assertEqual(self.audio.ROLE_SFX["Voyante"], "seer")
        self.assertEqual(self.audio.ROLE_SFX["Loup-Garou"], "wolf")
        for sfx in self.audio.ROLE_SFX.values():
            self.assertIn(sfx, self.audio.SFX_FILE_NAMES)

    def test_rotation_automatique(self):
        profiles.set_setting("music_theme", "")
        manager = self._manager()
        night = manager.tracks["night"]
        manager.current_key = os.path.join(self.audio_dir, night[0])
        picked = manager._pick_theme("night", advance=True)
        self.assertNotEqual(picked, night[0])
        self.assertIn(picked, night)
        profiles.set_setting("music_theme", night[1])
        self.assertEqual(manager._pick_theme("day"), night[1])


class BilansPointsRecordsTest(BaseProfilesTest):
    def _match(self, gid, winner, players, details):
        rows = [{"id": pid, "role": role, "won": won, "points": points}
                for pid, role, won, points in players]
        return profiles.save_match(gid, winner, rows, details)

    def test_soirees_liste_et_filtre_sans_partie(self):
        ids = [profiles.add_player(name) for name in ("Alice", "Bob", "Chloé", "David")]
        s1 = profiles.create_soiree("Soirée A")
        s2 = profiles.create_soiree("Soirée B")
        m1 = self._match(None, "Village", [(ids[0], "Villageois", True, 6),
                                            (ids[1], "Loup-Garou", False, -1)], {})
        m2 = self._match(None, "Village", [(ids[0], "Villageois", True, 6),
                                            (ids[1], "Loup-Garou", False, -1)], {})
        self.assertTrue(profiles.link_soiree_match(s1["id"], m1, 1))
        self.assertTrue(profiles.link_soiree_match(s1["id"], m2, 2))
        found = profiles.soirees()
        self.assertEqual([(s["id"], s["matches"]) for s in found], [(s1["id"], 2)])
        self.assertNotIn(s2["id"], [s["id"] for s in found])
        self.assertTrue(found[0]["last_date"])
        profiles.delete_match(m1)
        self.assertEqual(profiles.soirees()[0]["matches"], 1)
        profiles.delete_match(m2)
        self.assertEqual(profiles.soirees(), [])

    def test_records_groupe(self):
        ids = [profiles.add_player(name) for name in ("Alice", "Bob", "Chloé", "David")]
        gid = profiles.create_group("Veillée", ids)
        empty = {"games": 0, "best_score": None, "longest_streak": None, "best_role": None}
        self.assertEqual(profiles.group_records(gid), empty)
        self.assertEqual(profiles.group_records(None), empty)
        self._match(gid, "Village", [(ids[0], "Villageois", True, 6),
                                      (ids[1], "Voyante", True, 5),
                                      (ids[2], "Loup-Garou", False, -1),
                                      (ids[3], "Loup-Garou", False, -1)],
                    {"deaths": ["Chloé", "David"]})
        self._match(gid, "Village", [(ids[0], "Villageois", True, 6),
                                      (ids[1], "Loup-Garou", False, -1),
                                      (ids[2], "Voyante", True, 5),
                                      (ids[3], "Chasseur", True, 5)],
                    {"deaths": ["Bob"]})
        records = profiles.group_records(gid)
        self.assertEqual(records["games"], 2)
        self.assertEqual(records["best_score"]["player"], "Alice")
        self.assertEqual(records["best_score"]["points"], 6)
        self.assertEqual(records["longest_streak"], {"player": "Alice", "streak": 2})
        self.assertEqual(records["best_role"], {"role": "Villageois", "games": 2, "wins": 2})

    def test_statistiques_detaillees_par_joueur(self):
        ids = [profiles.add_player(name) for name in ("Alice", "Bob", "Chloé", "David")]
        empty_id = profiles.add_player("Emma")
        self._match(None, "Village", [(ids[0], "Villageois", True, 6),
                                       (ids[1], "Loup-Garou", False, -1),
                                       (ids[2], "Voyante", True, 5),
                                       (ids[3], "Loup-Garou", False, -1)], {})
        self._match(None, "Loups-Garous", [(ids[0], "Voyante", False, -4),
                                           (ids[1], "Loup-Garou", True, 6),
                                           (ids[2], "Loup-Garou", True, 6),
                                           (ids[3], "Villageois", False, -1)], {})
        self._match(None, "Loups-Garous", [(ids[0], "Villageois", False, -1),
                                           (ids[1], "Loup-Garou", True, 6),
                                           (ids[2], "Loup-Garou", True, 6),
                                           (ids[3], "Villageois", False, -1)], {})
        alice = profiles.player_stats(ids[0])
        self.assertEqual(alice["games"], 3)
        self.assertEqual(alice["wins"], 1)
        self.assertEqual(alice["points"], 1)
        self.assertEqual(alice["points_avg"], 0.3)
        self.assertEqual(alice["best_score"], 6)
        self.assertEqual(alice["best_streak"], 1)
        self.assertEqual(alice["best_loss_streak"], 2)
        self.assertEqual(alice["current_streak"], -2)
        self.assertEqual([row["role"] for row in alice["role_stats"]], ["Villageois", "Voyante"])
        roles = {row["role"]: row for row in alice["role_stats"]}
        self.assertEqual((roles["Villageois"]["games"], roles["Villageois"]["wins"],
                          roles["Villageois"]["losses"], roles["Villageois"]["win_rate"],
                          roles["Villageois"]["points"]), (2, 1, 1, 50.0, 5))
        self.assertEqual((roles["Voyante"]["games"], roles["Voyante"]["wins"],
                          roles["Voyante"]["win_rate"], roles["Voyante"]["points"],
                          roles["Voyante"]["points_avg"]), (1, 0, 0.0, -4, -4.0))
        bob = profiles.player_stats(ids[1])
        self.assertEqual(bob["points"], 11)
        self.assertEqual(bob["points_avg"], 3.7)
        self.assertEqual(bob["best_score"], 6)
        self.assertEqual(bob["current_streak"], 2)
        self.assertEqual(bob["best_streak"], 2)
        self.assertEqual(bob["best_loss_streak"], 1)
        self.assertEqual(len(bob["role_stats"]), 1)
        self.assertEqual(bob["role_stats"][0]["win_rate"], 66.7)
        emma = profiles.player_stats(empty_id)
        self.assertEqual(emma["games"], 0)
        self.assertEqual(emma["points_avg"], 0)
        self.assertIsNone(emma["best_score"])
        self.assertEqual(emma["role_stats"], [])
        self.assertEqual(emma["current_streak"], 0)
        self.assertEqual(emma["best_loss_streak"], 0)
        # Anciennes clés toujours présentes pour les écrans et tests existants.
        for key in ("games", "wins", "losses", "win_rate", "points", "best_streak",
                    "roles", "favorite_role", "points_history"):
            self.assertIn(key, alice)

    def test_detail_points_suit_le_bareme(self):
        cases = [
            ("Villageois", "Villageois", True, "Village", False, False),
            ("Loup-Garou", "Loup-Garou", False, "Village", False, False),
            ("Villageois", "Villageois", True, "Amoureux", True, False),
            ("Voyante", "Voyante", False, "Village", True, False),
            ("Ange", "Ange", True, "Ange", False, False),
            ("Ange", "Ange", False, "Village", False, False),
            ("Villageois", "Ange", True, "Village", False, False),
            ("Loup-Garou", "Chien-Loup", True, "Loups-Garous", False, False),
            ("Loup-Garou", "Voyante", False, "Village", False, True),
            ("Loup-Garou", "Voleur", True, "Loups-Garous", False, False),
            ("Villageois", "Chien-Loup", False, "Loups-Garous", False, False),
            ("Joueur de flûte", "Joueur de flûte", True, "Joueur de flûte", False, False),
            ("Loup-Garou Blanc", "Loup-Garou Blanc", False, "Village", False, False),
        ]
        for role, initial, won, winner, lover, infected in cases:
            expected = bareme.points_for(role, won, lover, winner, initial, infected)
            info = points_detail.explain_player(
                role, won, expected, is_lover=lover, winner=winner,
                initial_role=initial, infected=infected)
            self.assertEqual(info["expected"], expected, (role, initial, won, winner, lover, infected))
            self.assertEqual(info["points"], expected)
            self.assertTrue(info["rule"] and info["outcome"] and info["note"])
        couple = points_detail.explain_player("Villageois", True, 30, is_lover=True,
                                              winner="Amoureux")
        self.assertEqual(couple["rule"], bareme.COUPLE_LABEL)
        self.assertEqual(couple["outcome"], "Victoire du couple")
        self.assertIn("+30", couple["note"])
        ange = points_detail.explain_player("Ange", True, 13, winner="Ange")
        self.assertEqual(ange["outcome"], "Objectif réussi")
        failed = points_detail.explain_player("Villageois", False, -4,
                                              initial_role="Ange", winner="Loups-Garous")
        self.assertEqual(failed["outcome"], "Objectif manqué")
        self.assertEqual(failed["rule"], bareme.ANGE_FAILED_LABEL)
        transformed = points_detail.explain_player("Loup-Garou", True, 6,
                                                   initial_role="Chien-Loup", winner="Loups-Garous")
        self.assertEqual(transformed["rule"], "Loup-Garou (transformé)")
        self.assertIn("+6", transformed["note"])
        thief = points_detail.explain_player("Loup-Garou", True, 3,
                                             initial_role="Voleur", winner="Loups-Garous")
        self.assertIn("Voleur", thief["rule"])
        dog = points_detail.explain_player("Villageois", True, 6,
                                           initial_role="Chien-Loup", winner="Village")
        self.assertEqual(dog["rule"], "Chien-Loup resté villageois")
        self.assertEqual(points_detail.explain_player("Inconnu", True, 5)["rule"],
                         "Inconnu (rôle inconnu)")
        self.assertEqual(points_detail.signed(5), "+5")
        self.assertEqual(points_detail.signed(-1), "-1")
        self.assertEqual(points_detail.signed(0), "0")


class AccessibiliteEtVersionTest(unittest.TestCase):
    def _read(self, name):
        with open(os.path.join(ROOT, name), encoding="utf-8") as handle:
            return handle.read()

    def test_polices_et_palettes(self):
        for font in ("OpenDyslexic-Regular.otf", "OpenDyslexic-Bold.otf", "OFL.txt"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "assets", "fonts", font)), font)
        ui = self._read("ui.py")
        self.assertIn("def set_dyslexic_font", ui)
        self.assertIn("def set_high_contrast", ui)
        self.assertIn("_HIGH_CONTRAST_LIGHT", ui)
        self.assertIn("_HIGH_CONTRAST_DARK", ui)

    def test_ecrans_et_libelles(self):
        main = self._read("main.py")
        for marker in ("Mode soirée", "Continuer la soirée", "Rejouer cette composition",
                       "Partie suivante (soirée)", "Terminer la soirée",
                       "Rôle préféré :", "CONSEIL DU MENEUR", "Tutoriel du meneur",
                       "Police lisible (dyslexie)", "Contraste renforcé",
                       "camp_label", "play_victory", "role_sfx",
                       "Bilan de la soirée", "Classement final", "Titres de la soirée",
                       "Partager le bilan", "soiree_summary", "show_soiree_summary",
                       "Bilans de soirée", "Voir le bilan", "show_soiree_bilan",
                       "Détail des points", "show_points_dialog", "points_detail",
                       "Ajouter un joueur (soirée)", "add_late_player",
                       "RECORDS DU GROUPE", "group_records", "Meilleur score",
                       "Plus longue série", "Rôle le plus gagnant", "Parties jouées",
                       "Retour à l'historique", "Le total additionne les points",
                       "Points moyens", "Série en cours", "Série de défaites",
                       "Victoires par rôle", "Aucune partie jouée pour le moment.",
                       "role_stats", "_summary_text", "best_loss_streak",
                       "current_streak", "points_avg",
                       "Minuteur de débat", "discussion_seconds", "choose_discussion_dialog",
                       "Débat ·", "Temps de débat terminé", "_tick_discussion",
                       "_discussion_finished", "toggle_discussion",
                       "Rôles de cette partie", "Joueur, rôle ou date",
                       "match_matches_query", "match_search_blob", "_fill_matches",
                       "Aucune partie trouvée", "clear_search", "normalize_search",
                       "Une soirée interrompue retrouve ses joueurs"):
            self.assertIn(marker, main, marker)

    def test_boutons_arrondis_sans_fond_rectangulaire(self):
        ui = self._read("ui.py")
        self.assertIn("def strip_button_background", ui)
        self.assertIn("isinstance(instruction, BorderImage)", ui)
        self.assertIn("widget.canvas.remove(instruction)", ui)
        self.assertIn('background_disabled_normal = ""', ui)
        self.assertIn('background_disabled_down = ""', ui)
        # Chaque bouton personnalisé retire le fond par défaut de Kivy.
        for cls in ("class RoundedButton", "class ChoiceButton", "class MenuItem",
                    "class ColorSwatch"):
            self.assertIn(cls, ui)
        self.assertEqual(ui.count("strip_button_background(self)"), 4)

    def test_narration_consignes(self):
        narration = self._read("narration.py")
        self.assertIn("ROLE_PROMPTS", narration)
        self.assertIn("ROLE_PROMPTS.get(role)", narration)
        self.assertIn("def soiree_summary", narration)
        self.assertIn("announcement_text", narration)

    def test_version_1_0_0_8(self):
        spec = self._read("buildozer.spec")
        self.assertIn("version = 1.0.0.8", spec)
        self.assertIn("android.numeric_version = 102410008", spec)
        self.assertIn("otf", spec.split("source.include_exts", 1)[1].splitlines()[0])
        self.assertIn("Version 1.0.0.8", self._read("main.py"))


if __name__ == "__main__":
    unittest.main()
