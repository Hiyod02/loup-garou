"""Tests des fonctions 1.0.0.9 : mode soirée, historique rejouable, tutoriel,
audio (découverte des musiques et sons), accessibilité et version.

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

import profiles  # noqa: E402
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
                       "camp_label", "play_victory", "role_sfx"):
            self.assertIn(marker, main, marker)

    def test_narration_consignes(self):
        narration = self._read("narration.py")
        self.assertIn("ROLE_PROMPTS", narration)
        self.assertIn("ROLE_PROMPTS.get(role)", narration)

    def test_version_1_0_0_9(self):
        spec = self._read("buildozer.spec")
        self.assertIn("version = 1.0.0.9", spec)
        self.assertIn("android.numeric_version = 102410009", spec)
        self.assertIn("otf", spec.split("source.include_exts", 1)[1].splitlines()[0])
        self.assertIn("Version 1.0.0.9", self._read("main.py"))


if __name__ == "__main__":
    unittest.main()
