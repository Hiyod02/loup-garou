"""Tests des fonctions ajoutées : compositions automatiques, annulation
d'une action du meneur, composition des groupes, statistiques par camp et
par rôle, restauration d'une sauvegarde en mémoire.

Lancement : python3 -m unittest discover -s tests
"""
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game import (Game, GameError, BASE_ROLES, UNIQUE_ROLES,  # noqa: E402
                  preset_composition)
import profiles  # noqa: E402


def make(roles, center=None):
    center = list(center or [])
    cards = dict(Counter(list(roles) + center))
    names = [f"J{i + 1}" for i in range(len(roles))]
    game = Game(names, cards)
    for player, role in zip(game.players, roles):
        player.role = role
        player.initial_role = role
    game.center_cards = center[:]
    return game


class CompositionAutomatiqueTest(unittest.TestCase):
    def test_tous_les_effectifs_et_les_deux_modeles(self):
        for model in ("classique", "pacte"):
            for n in range(4, 31):
                counts = preset_composition(n, model)
                self.assertEqual(set(counts), set(BASE_ROLES))
                self.assertGreaterEqual(counts["Loup-Garou"], 1)
                for role in UNIQUE_ROLES:
                    self.assertLessEqual(counts[role], 1, (model, n, role))
                extra = 2 if counts["Voleur"] else 0
                self.assertEqual(sum(counts.values()), n + extra, (model, n))
                game = Game([f"Joueur {i + 1}" for i in range(n)], counts)
                self.assertEqual(len(game.players), n)
                self.assertEqual(len(game.center_cards), extra)

    def test_classique_sans_roles_du_pacte(self):
        pacte_only = ("Ancien", "Idiot du Village", "Renard", "Loup-Garou Blanc",
                      "Ange", "Grand Méchant Loup", "Infect Père des Loups",
                      "Chien-Loup", "Enfant Sauvage")
        for n in range(4, 31):
            counts = preset_composition(n, "classique")
            for role in pacte_only:
                self.assertEqual(counts.get(role, 0), 0, (n, role))

    def test_pacte_ajoute_les_roles_du_pacte(self):
        counts = preset_composition(30, "pacte")
        for role in ("Infect Père des Loups", "Grand Méchant Loup",
                     "Loup-Garou Blanc", "Ange", "Chien-Loup",
                     "Enfant Sauvage", "Renard", "Ancien", "Idiot du Village"):
            self.assertEqual(counts[role], 1, role)
        self.assertTrue(counts["Voleur"])
        self.assertGreater(counts["Villageois"], 0)

    def test_effectif_invalide(self):
        for n in (3, 31):
            with self.assertRaises(GameError):
                preset_composition(n, "classique")
        with self.assertRaises(GameError):
            preset_composition(8, "inconnu")


class AnnulationTest(unittest.TestCase):
    def test_annuler_un_vote(self):
        game = make(["Loup-Garou", "Villageois", "Voyante", "Villageois", "Chasseur"])
        game.start()
        game.phase = "day"
        game._action_context = "day"
        self.assertTrue(game.vote("J2"))
        self.assertFalse(game.player("J2").alive)
        self.assertEqual(len(game.undo_stack), 1)
        context = game.undo()
        self.assertEqual(context, "day")
        self.assertTrue(game.player("J2").alive)
        self.assertEqual(game.phase, "day")
        self.assertEqual(game.undo_stack, [])

    def test_annuler_un_pouvoir_de_nuit(self):
        game = make(["Loup-Garou", "Villageois", "Voyante", "Villageois",
                     "Cupidon", "Chasseur", "Villageois", "Loup-Garou"])
        game.start()
        game._action_context = "night"
        game.cupid_choose("J2", "J4")
        self.assertEqual(game.lovers, ("J2", "J4"))
        self.assertTrue(game.cupid_done)
        self.assertEqual(game.undo(), "night")
        self.assertIsNone(game.lovers)
        self.assertFalse(game.cupid_done)
        self.assertIsNone(game.player("J2").lover)

    def test_annuler_un_tir_et_un_refus_du_chasseur(self):
        game = make(["Loup-Garou", "Villageois", "Chasseur", "Voyante"])
        game.start()
        game._kill("J3", "wolves")
        self.assertEqual(game.pending_hunters, ["J3"])
        game._action_context = "hunter:day"
        game.resolve_hunter("J3", "J1")
        self.assertFalse(game.player("J1").alive)
        self.assertEqual(game.undo(), "hunter:day")
        self.assertTrue(game.player("J1").alive)
        self.assertEqual(game.pending_hunters, ["J3"])
        game._action_context = "hunter:day"
        game.hunter_decline("J3")
        self.assertEqual(game.pending_hunters, [])
        self.assertEqual(game.undo(), "hunter:day")
        self.assertEqual(game.pending_hunters, ["J3"])

    def test_une_action_invalide_n_ajoute_rien(self):
        game = make(["Loup-Garou", "Villageois", "Voyante", "Villageois"])
        game.start()
        with self.assertRaises(GameError):
            game.cupid_choose("J1", "J1")  # Un joueur ne peut pas être son propre amoureux.
        self.assertEqual(game.undo_stack, [])

    def test_annulation_conservee_dans_la_sauvegarde(self):
        game = make(["Loup-Garou", "Villageois", "Voyante", "Villageois",
                     "Cupidon", "Chasseur", "Villageois", "Loup-Garou"])
        game.start()
        game._action_context = "night"
        game.cupid_choose("J2", "J4")
        game.seer_reveal("J1")
        restored = Game.from_dict(json.loads(json.dumps(game.to_dict())))
        self.assertEqual(len(restored.undo_stack), 2)
        self.assertEqual(restored.undo(), "night")
        self.assertTrue(restored.cupid_done)
        self.assertFalse(restored.seer_done)
        self.assertEqual(restored.player("J1").role, "Loup-Garou")
        self.assertEqual(restored.undo(), "night")
        self.assertFalse(restored.cupid_done)


class ProfilsTest(unittest.TestCase):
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

    @staticmethod
    def _fiche(pid, nom, role):
        return {"id": pid, "pseudo": nom, "role": role, "initial_role": role}

    def test_composition_enregistree_avec_le_groupe(self):
        ids = [profiles.add_player(name) for name in ("Alice", "Bob", "Chloé", "David")]
        gid = profiles.create_group("Veillée", ids)
        group = next(g for g in profiles.groups() if g["id"] == gid)
        self.assertIsNone(group["composition"])
        composition = {"Loup-Garou": 1, "Villageois": 2, "Voyante": 1}
        profiles.save_group_composition(gid, composition)
        group = next(g for g in profiles.groups() if g["id"] == gid)
        self.assertEqual(group["composition"], composition)

    def test_statistiques_par_camp_et_par_role(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        gid = profiles.create_group("Veillée", [a, b])
        profiles.save_match(gid, "Village", [
            {"id": a, "role": "Voyante", "won": True, "points": 5},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Voyante"),
                                       self._fiche(b, "Bob", "Loup-Garou")]})
        profiles.save_match(None, "Loups-Garous", [
            {"id": a, "role": "Villageois", "won": False, "points": -1},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 3}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Villageois"),
                                       self._fiche(b, "Bob", "Loup-Garou")]})
        profiles.save_match(gid, "Amoureux", [
            {"id": a, "role": "Villageois", "won": True, "points": 30},
            {"id": b, "role": "Villageois", "won": True, "points": 30}],
            {"lovers": [a, b], "players": [self._fiche(a, "Alice", "Villageois"),
                                           self._fiche(b, "Bob", "Villageois")]})

        # Chaque partie compte une seule fois par camp et par rôle.
        group = profiles.statistics_by_camp_and_role(gid)
        camps = {row["label"]: row for row in group["camps"]}
        self.assertEqual((camps["Village"]["games"], camps["Village"]["wins"]), (1, 1))
        self.assertEqual((camps["Loups-Garous"]["games"], camps["Loups-Garous"]["wins"]), (1, 0))
        self.assertEqual((camps["Couple"]["games"], camps["Couple"]["wins"]), (1, 1))
        roles = {row["label"]: row for row in group["roles"]}
        self.assertEqual((roles["Voyante"]["games"], roles["Voyante"]["wins"]), (1, 1))
        self.assertEqual((roles["Villageois"]["games"], roles["Villageois"]["wins"]), (1, 1))

        global_stats = profiles.statistics_by_camp_and_role()
        camps = {row["label"]: row for row in global_stats["camps"]}
        self.assertEqual((camps["Village"]["games"], camps["Village"]["wins"]), (2, 1))
        self.assertEqual((camps["Loups-Garous"]["games"], camps["Loups-Garous"]["wins"]), (2, 1))
        roles = {row["label"]: row for row in global_stats["roles"]}
        self.assertEqual((roles["Loup-Garou"]["games"], roles["Loup-Garou"]["wins"]), (2, 1))
        self.assertEqual((roles["Villageois"]["games"], roles["Villageois"]["wins"]), (2, 1))
        # Moyenne des rôles : une partie compte une fois par rôle.
        averages = profiles.role_averages()
        self.assertEqual(averages["Voyante"], {"games": 1, "wins": 1, "rate": 100.0})
        self.assertEqual(averages["Loup-Garou"], {"games": 2, "wins": 1, "rate": 50.0})
        self.assertEqual(averages["Villageois"], {"games": 2, "wins": 1, "rate": 50.0})

    def test_filtre_par_periode_et_fiabilite(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        gid = profiles.create_group("Veillée", [a, b])
        # Ancienne partie de groupe (il y a 20 jours).
        profiles.save_match(gid, "Loups-Garous", [
            {"id": a, "role": "Voyante", "won": False, "points": -4},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Voyante"),
                                       self._fiche(b, "Bob", "Loup-Garou")]})
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as c:
            c.execute("UPDATE matches SET date=? WHERE group_id=?", (old, gid))
        # Partie récente, sans groupe.
        profiles.save_match(None, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6},
            {"id": b, "role": "Villageois", "won": True, "points": 6}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Villageois"),
                                       self._fiche(b, "Bob", "Villageois")]})

        since = profiles.period_since(7)
        since30 = profiles.period_since(30)
        self.assertIsNotNone(since)
        self.assertIsNone(profiles.period_since(None))

        # 7 derniers jours : seule la partie récente compte.
        recent = {r["name"]: (int(r["games"]), int(r["wins"]), int(r["points"]))
                  for r in profiles.global_leaderboard(since)}
        self.assertEqual(recent, {"Alice": (1, 1, 6), "Bob": (1, 1, 6)})
        group_recent = {r["name"]: int(r["games"])
                        for r in profiles.group_leaderboard(gid, since)}
        self.assertEqual(group_recent, {"Alice": 0, "Bob": 0})
        recent_stats = profiles.statistics_by_camp_and_role(since=since)
        camps = {r["label"]: (r["games"], r["wins"]) for r in recent_stats["camps"]}
        self.assertEqual(camps, {"Village": (1, 1)})
        roles = {r["label"]: (r["games"], r["wins"]) for r in recent_stats["roles"]}
        self.assertEqual(roles, {"Villageois": (1, 1)})
        self.assertEqual(profiles.role_averages(since=since)["Villageois"],
                         {"games": 1, "wins": 1, "rate": 100.0})
        self.assertNotIn("Loup-Garou", profiles.role_averages(since=since))
        self.assertEqual(profiles.favorite_role(b, since=since), "Villageois")

        # 30 derniers jours : les deux parties comptent.
        recent30 = {r["name"]: int(r["games"])
                    for r in profiles.global_leaderboard(since30)}
        self.assertEqual(recent30, {"Alice": 2, "Bob": 2})
        group30 = {r["name"]: int(r["games"])
                   for r in profiles.group_leaderboard(gid, since30)}
        self.assertEqual(group30, {"Alice": 1, "Bob": 1})
        self.assertEqual(profiles.role_averages(since=since30)["Loup-Garou"],
                         {"games": 1, "wins": 1, "rate": 100.0})
        self.assertEqual(profiles.role_averages()["Villageois"],
                         {"games": 1, "wins": 1, "rate": 100.0})
        # Sans période, Bob a autant de parties avec chaque rôle : Loup-Garou
        # arrive avant Villageois dans l'ordre alphabétique.
        self.assertEqual(profiles.favorite_role(b), "Loup-Garou")

        # Fiabilité : « — » sous 3 parties, pourcentage ensuite.
        self.assertEqual(profiles.rate_label(2, 2), "—")
        self.assertEqual(profiles.rate_label(0, 0), "—")
        self.assertEqual(profiles.rate_label(1, 3), "33 %")
        self.assertEqual(profiles.rate_label(2, 3), "67 %")

    def test_statistiques_des_cartes_evenement(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        gid = profiles.create_group("Veillée", [a, b])
        # Partie de groupe : le Village gagne, deux cartes sortent.
        profiles.save_match(gid, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1}],
            {"lovers": [],
             "events": [{"id": "deluge", "night": 2, "source": "pioche"},
                        {"id": "bal_du_samedi_soir", "night": 3, "source": "pioche"}],
             "players": [self._fiche(a, "Alice", "Villageois"),
                         self._fiche(b, "Bob", "Loup-Garou")]})
        # Partie sans groupe : les Loups-Garous gagnent, Déluge sort deux fois.
        profiles.save_match(None, "Loups-Garous", [
            {"id": a, "role": "Villageois", "won": False, "points": -1},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6}],
            {"lovers": [],
             "events": [{"id": "deluge", "night": 2, "source": "pioche"},
                        {"id": "deluge", "night": 4, "source": "pioche"}],
             "players": [self._fiche(a, "Alice", "Villageois"),
                         self._fiche(b, "Bob", "Loup-Garou")]})
        # Partie sans carte : elle ne compte pas dans les statistiques des cartes.
        profiles.save_match(None, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Villageois"),
                                       self._fiche(b, "Bob", "Loup-Garou")]})

        stats = profiles.statistics_by_events()
        self.assertEqual([entry["id"] for entry in stats],
                         ["deluge", "bal_du_samedi_soir"])
        deluge = stats[0]
        self.assertEqual(deluge["name"], "Déluge")
        self.assertEqual(deluge["draws"], 3)
        # Deux parties avec Déluge : le Village en gagne une, les Loups-Garous une.
        self.assertEqual(deluge["camps"], [
            {"label": "Village", "games": 2, "wins": 1},
            {"label": "Loups-Garous", "games": 2, "wins": 1}])
        bal = stats[1]
        self.assertEqual(bal["name"], "Bal du samedi soir")
        self.assertEqual(bal["draws"], 1)
        self.assertEqual(bal["camps"], [
            {"label": "Village", "games": 1, "wins": 1},
            {"label": "Loups-Garous", "games": 1, "wins": 0}])

        # Filtre de groupe : seule la partie du groupe compte.
        group_stats = {entry["id"]: entry for entry in profiles.statistics_by_events(gid)}
        self.assertEqual(group_stats["deluge"]["draws"], 1)
        self.assertEqual(group_stats["deluge"]["camps"], [
            {"label": "Village", "games": 1, "wins": 1},
            {"label": "Loups-Garous", "games": 1, "wins": 0}])
        self.assertEqual(group_stats["bal_du_samedi_soir"]["draws"], 1)

        # Filtre de période : la partie sans groupe datant de 20 jours ne compte plus.
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as c:
            c.execute("UPDATE matches SET date=? WHERE group_id IS NULL "
                      "AND winner='Loups-Garous'", (old,))
        since = profiles.period_since(7)
        recent = {entry["id"]: entry for entry in profiles.statistics_by_events(since=since)}
        self.assertEqual(recent["deluge"]["draws"], 1)
        self.assertEqual(recent["deluge"]["camps"], [
            {"label": "Village", "games": 1, "wins": 1},
            {"label": "Loups-Garous", "games": 1, "wins": 0}])
        # Sous 3 parties, le taux affiché reste « — ».
        self.assertEqual(profiles.rate_label(recent["deluge"]["camps"][0]["wins"],
                                             recent["deluge"]["camps"][0]["games"]), "—")

    def test_archive_des_cartes_dans_main(self):
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        self.assertIn('"events": [{"id": e.get("id"), "night": e.get("night"),', main)
        self.assertIn("game.event_history", main)
        self.assertIn("Cartes Événement", main)
        self.assertIn("statistics_by_events", main)

    def test_historique_detaille_par_joueur(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        empty = profiles.add_player("Chloé")
        gid = profiles.create_group("Veillée", [a, b])
        profiles.save_match(gid, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Villageois"),
                                       self._fiche(b, "Bob", "Loup-Garou")]})
        profiles.save_match(None, "Amoureux", [
            {"id": a, "role": "Villageois", "won": True, "points": 30},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 30}],
            {"lovers": [a, b], "players": [self._fiche(a, "Alice", "Villageois"),
                                           self._fiche(b, "Bob", "Loup-Garou")]})
        profiles.save_match(gid, "Loups-Garous", [
            {"id": a, "role": "Joueur de flûte", "won": False, "points": -1},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Joueur de flûte"),
                                       self._fiche(b, "Bob", "Loup-Garou")]})

        history = profiles.player_history(a)
        self.assertEqual(len(history), 3)
        # La partie la plus récente arrive en premier.
        self.assertEqual([e["role"] for e in history],
                         ["Joueur de flûte", "Villageois", "Villageois"])
        self.assertEqual([e["camp"] for e in history], ["Solitaire", "Couple", "Village"])
        self.assertEqual([e["won"] for e in history], [False, True, True])
        self.assertEqual([e["result"] for e in history], ["Défaite", "Victoire", "Victoire"])
        self.assertEqual([e["points"] for e in history], [-1, 30, 6])
        self.assertEqual([e["winner"] for e in history],
                         ["Loups-Garous", "Amoureux", "Village"])
        self.assertTrue(all(e["date"] and e["match_id"] for e in history))
        # Limite : les parties les plus récentes seulement.
        self.assertEqual([e["role"] for e in profiles.player_history(a, limit=2)],
                         ["Joueur de flûte", "Villageois"])
        # Filtre de groupe : parties 1 et 3.
        group_history = profiles.player_history(a, gid)
        self.assertEqual([e["role"] for e in group_history], ["Joueur de flûte", "Villageois"])
        self.assertEqual([e["camp"] for e in group_history], ["Solitaire", "Village"])
        # Joueur sans partie.
        self.assertEqual(profiles.player_history(empty), [])
        # Filtre de période : la partie 1 date de 20 jours.
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as c:
            c.execute("UPDATE matches SET date=? WHERE group_id=? AND winner='Village'", (old, gid))
        since = profiles.period_since(7)
        recent = profiles.player_history(a, since=since)
        self.assertEqual([e["camp"] for e in recent], ["Solitaire", "Couple"])
        self.assertEqual(len(profiles.player_history(a, gid, since=since)), 1)

    def test_historique_detaille_dans_main(self):
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        for marker in ("Historique des parties", "player_history", "short_history_date",
                       "Les {len(history)} dernières parties sur {total_games}."):
            self.assertIn(marker, main, marker)

    def test_statistiques_entre_joueurs(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        c = profiles.add_player("Chloé")
        solo = profiles.add_player("David")
        gid = profiles.create_group("Veillée", [a, b, c])
        names = {a: "Alice", b: "Bob", c: "Chloé"}

        def archive(group, winner, rows):
            profiles.save_match(group, winner, rows, {
                "lovers": [],
                "players": [self._fiche(r["id"], names[r["id"]], r["role"]) for r in rows]})

        # Partie 1 : Alice et Chloé gagnent, Bob perd.
        archive(gid, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1},
            {"id": c, "role": "Voyante", "won": True, "points": 5}])
        # Partie 2 : Alice et Bob gagnent (amoureux), Chloé perd.
        archive(None, "Amoureux", [
            {"id": a, "role": "Villageois", "won": True, "points": 30},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 30},
            {"id": c, "role": "Villageois", "won": False, "points": -2}])
        # Partie 3 : Bob gagne sans Chloé.
        archive(gid, "Loups-Garous", [
            {"id": a, "role": "Villageois", "won": False, "points": -1},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6}])
        # Partie 4 : Alice et Chloé gagnent sans Bob.
        archive(gid, "Village", [
            {"id": a, "role": "Voyante", "won": True, "points": 6},
            {"id": c, "role": "Villageois", "won": True, "points": 6}])

        # Deux joueurs : parties communes, victoires de chacun, points.
        self.assertEqual(profiles.pair_stats(a, b), {
            "games": 3, "wins_a": 2, "wins_b": 2,
            "points_a": 35, "points_b": 35, "points_total": 70})
        self.assertEqual(profiles.pair_stats(a, c), {
            "games": 3, "wins_a": 3, "wins_b": 2,
            "points_a": 42, "points_b": 9, "points_total": 51})
        self.assertEqual(profiles.pair_stats(b, c), {
            "games": 2, "wins_a": 1, "wins_b": 1,
            "points_a": 29, "points_b": 3, "points_total": 32})
        # Aucune partie commune.
        self.assertEqual(profiles.pair_stats(a, solo), {
            "games": 0, "wins_a": 0, "wins_b": 0,
            "points_a": 0, "points_b": 0, "points_total": 0})
        # Filtre de groupe : parties 1, 3 et 4.
        self.assertEqual(profiles.pair_stats(a, b, gid), {
            "games": 2, "wins_a": 1, "wins_b": 1,
            "points_a": 5, "points_b": 5, "points_total": 10})

        # Chaque partenaire d'Alice, trié par parties puis par points.
        partners = profiles.player_partners(a)
        self.assertEqual([p["partner_name"] for p in partners], ["Bob", "Chloé"])
        self.assertEqual(partners[0], {
            "partner_id": b, "partner_name": "Bob", "games": 3,
            "wins_me": 2, "wins_partner": 2, "points_me": 35,
            "points_partner": 35, "points_total": 70})
        self.assertEqual(partners[1], {
            "partner_id": c, "partner_name": "Chloé", "games": 3,
            "wins_me": 3, "wins_partner": 2, "points_me": 42,
            "points_partner": 9, "points_total": 51})
        group_partners = profiles.player_partners(a, gid)
        self.assertEqual([p["partner_name"] for p in group_partners], ["Chloé", "Bob"])
        self.assertEqual((group_partners[0]["games"], group_partners[0]["points_me"],
                          group_partners[0]["points_partner"], group_partners[0]["points_total"]),
                         (2, 12, 11, 23))
        self.assertEqual((group_partners[1]["games"], group_partners[1]["wins_me"],
                          group_partners[1]["wins_partner"], group_partners[1]["points_total"]),
                         (2, 1, 1, 10))
        # Joueur sans partie avec un autre joueur.
        self.assertEqual(profiles.player_partners(solo), [])

        # Filtre de période : la partie 1 date de 20 jours.
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as conn:
            old_id = conn.execute(
                "SELECT id FROM matches WHERE group_id=? AND winner='Village' "
                "ORDER BY rowid LIMIT 1", (gid,)).fetchone()["id"]
            conn.execute("UPDATE matches SET date=? WHERE id=?", (old, old_id))
        since = profiles.period_since(7)
        self.assertEqual(profiles.pair_stats(a, b, since=since), {
            "games": 2, "wins_a": 1, "wins_b": 2,
            "points_a": 29, "points_b": 36, "points_total": 65})
        recent = profiles.player_partners(a, since=since)
        self.assertEqual([p["partner_name"] for p in recent], ["Bob", "Chloé"])
        self.assertEqual((recent[0]["games"], recent[0]["wins_me"], recent[0]["wins_partner"],
                          recent[0]["points_me"], recent[0]["points_partner"],
                          recent[0]["points_total"]), (2, 1, 2, 29, 36, 65))
        self.assertEqual((recent[1]["games"], recent[1]["wins_me"], recent[1]["wins_partner"],
                          recent[1]["points_me"], recent[1]["points_partner"],
                          recent[1]["points_total"]), (2, 2, 1, 36, 4, 40))

    def test_statistiques_entre_joueurs_dans_main(self):
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        for marker in ("Avec les autres joueurs", "player_partners",
                       "Ensemble : {points_amount_text(points)}",
                       "V : victoires dans les parties jouées avec ce joueur."):
            self.assertIn(marker, main, marker)

    def test_records_statistiques(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        c = profiles.add_player("Chloé")
        profiles.add_player("David")
        gid = profiles.create_group("Veillée", [a, b, c])
        names = {a: "Alice", b: "Bob", c: "Chloé"}

        def archive(group, winner, rows, lovers=()):
            profiles.save_match(group, winner, rows, {
                "lovers": list(lovers),
                "players": [self._fiche(r["id"], names[r["id"]], r["role"]) for r in rows]})

        archive(gid, "Village", [
            {"id": a, "role": "Voyante", "won": True, "points": 5},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1},
            {"id": c, "role": "Villageois", "won": True, "points": 6}])
        archive(None, "Loups-Garous", [
            {"id": a, "role": "Villageois", "won": False, "points": -1},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6},
            {"id": c, "role": "Villageois", "won": False, "points": -1}])
        archive(gid, "Village", [
            {"id": a, "role": "Voyante", "won": True, "points": 5},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1},
            {"id": c, "role": "Loup-Garou", "won": False, "points": -1}])
        archive(gid, "Amoureux", [
            {"id": a, "role": "Villageois", "won": True, "points": 30},
            {"id": c, "role": "Loup-Garou", "won": True, "points": 30}], lovers=(a, c))
        archive(gid, "Loups-Garous", [
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6},
            {"id": c, "role": "Villageois", "won": False, "points": -1}])

        # Tous les joueurs, tout l'historique.
        records = profiles.stats_records()
        self.assertEqual(records["games"], 5)
        self.assertEqual(records["best_score"]["player"], "Alice")
        self.assertEqual(records["best_score"]["points"], 30)
        self.assertEqual(records["best_score"]["role"], "Villageois")
        self.assertEqual(records["best_score"]["player_id"], a)
        self.assertEqual((records["longest_streak"]["player"],
                          records["longest_streak"]["streak"]), ("Alice", 2))
        self.assertEqual((records["best_total"]["player"], records["best_total"]["points"]),
                         ("Alice", 39))
        self.assertEqual((records["most_wins"]["player"], records["most_wins"]["wins"],
                          records["most_wins"]["games"]), ("Alice", 3, 4))
        self.assertEqual((records["most_games"]["player"], records["most_games"]["games"]),
                         ("Chloé", 5))
        self.assertEqual((records["best_rate"]["player"], records["best_rate"]["wins"],
                          records["best_rate"]["games"], records["best_rate"]["rate"]),
                         ("Alice", 3, 4, 75.0))
        self.assertEqual(records["best_role"], {"role": "Loup-Garou", "games": 6, "wins": 3})
        self.assertEqual((records["best_camp"]["label"], records["best_camp"]["wins"],
                          records["best_camp"]["games"], records["best_camp"]["rate"]),
                         ("Village", 2, 4, 50.0))

        # Filtre de groupe : parties 1, 3, 4 et 5.
        group = profiles.stats_records(gid)
        self.assertEqual(group["games"], 4)
        self.assertEqual((group["best_score"]["player"], group["best_score"]["points"]),
                         ("Alice", 30))
        self.assertEqual((group["longest_streak"]["player"],
                          group["longest_streak"]["streak"]), ("Alice", 3))
        self.assertEqual((group["best_total"]["player"], group["best_total"]["points"]),
                         ("Alice", 40))
        self.assertEqual((group["most_wins"]["player"], group["most_wins"]["wins"]),
                         ("Alice", 3))
        self.assertEqual((group["most_games"]["player"], group["most_games"]["games"]),
                         ("Chloé", 4))
        self.assertEqual((group["best_rate"]["player"], group["best_rate"]["rate"]),
                         ("Alice", 100.0))
        self.assertEqual(group["best_role"], {"role": "Voyante", "games": 2, "wins": 2})
        self.assertEqual((group["best_camp"]["label"], group["best_camp"]["rate"]),
                         ("Village", 66.7))

        # Filtre de période : la partie 1 date de 20 jours.
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as conn:
            old_id = conn.execute(
                "SELECT id FROM matches WHERE group_id=? AND winner='Village' "
                "ORDER BY rowid LIMIT 1", (gid,)).fetchone()["id"]
            conn.execute("UPDATE matches SET date=? WHERE id=?", (old, old_id))
        since = profiles.period_since(7)
        recent = profiles.stats_records(since=since)
        self.assertEqual(recent["games"], 4)
        self.assertEqual((recent["best_total"]["player"], recent["best_total"]["points"]),
                         ("Alice", 34))
        # Alice et Bob ont 2 victoires en 3 parties : Alice passe devant.
        self.assertEqual((recent["best_rate"]["player"], recent["best_rate"]["wins"],
                          recent["best_rate"]["games"], recent["best_rate"]["rate"]),
                         ("Alice", 2, 3, 66.7))
        self.assertEqual(recent["most_wins"]["player"], "Alice")
        self.assertEqual((recent["best_role"]["role"], recent["best_role"]["games"],
                          recent["best_role"]["wins"]), ("Loup-Garou", 5, 3))
        self.assertEqual((recent["best_camp"]["label"], recent["best_camp"]["rate"]),
                         ("Loups-Garous", 66.7))

        # Groupe avec une seule partie : pas de meilleur taux ni de meilleur camp.
        small = profiles.create_group("Petit groupe", [a])
        archive(small, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1}])
        tiny = profiles.stats_records(small)
        self.assertEqual(tiny["games"], 1)
        self.assertEqual(tiny["best_score"]["player"], "Alice")
        self.assertEqual(tiny["longest_streak"]["streak"], 1)
        self.assertIsNone(tiny["best_rate"])
        self.assertEqual(tiny["best_role"], {"role": "Villageois", "games": 1, "wins": 1})
        self.assertIsNone(tiny["best_camp"])

        # Aucune partie pour ce filtre.
        empty = profiles.stats_records(since="2999-01-01T00:00:00")
        self.assertEqual(empty["games"], 0)
        self.assertIsNone(empty["best_score"])
        self.assertIsNone(empty["best_rate"])
        self.assertEqual(profiles.stats_records("groupe-inconnu")["games"], 0)

    def test_records_statistiques_dans_main(self):
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        for marker in ('make_label("Records", 17', "stats_records", "record_tile",
                       '"Meilleur score"', '"Plus longue série"', '"Meilleur total"',
                       '"Plus de victoires"', '"Plus de parties"', '"Meilleur taux"',
                       '"Rôle le plus gagnant"', '"Camp le plus gagnant"'):
            self.assertIn(marker, main, marker)

    def test_export_csv(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        c = profiles.add_player("Chloé")
        gid = profiles.create_group("Veillée", [a, b, c])
        names = {a: "Alice", b: "Bob"}

        def archive(group, winner, rows, lovers=()):
            profiles.save_match(group, winner, rows, {
                "lovers": list(lovers),
                "players": [self._fiche(r["id"], names[r["id"]], r["role"]) for r in rows]})

        archive(gid, "Village", [
            {"id": a, "role": "Voyante", "won": True, "points": 5},
            {"id": b, "role": "Loup-Garou", "won": False, "points": -1}])
        archive(None, "Amoureux", [
            {"id": a, "role": "Villageois", "won": True, "points": 30},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 30}], lovers=(a, b))
        archive(gid, "Loups-Garous", [
            {"id": a, "role": "Villageois", "won": False, "points": -1},
            {"id": b, "role": "Loup-Garou", "won": True, "points": 6}])

        # Export des parties : une ligne par joueur et par partie.
        matches_csv = profiles.export_matches_csv()
        table = list(csv.reader(io.StringIO(matches_csv)))
        self.assertEqual(table[0], ["date", "groupe", "gagnant", "joueur", "role", "camp",
                                    "resultat", "points"])
        self.assertEqual(len(table), 7)
        rows = [dict(zip(table[0], line)) for line in table[1:]]
        self.assertTrue(all(row["date"] for row in rows))
        keyed = {(row["joueur"], row["role"], row["resultat"]): row for row in rows}
        alice_win = keyed[("Alice", "Voyante", "Victoire")]
        self.assertEqual((alice_win["groupe"], alice_win["gagnant"], alice_win["camp"],
                          alice_win["points"]), ("Veillée", "Village", "Village", "5"))
        self.assertEqual(keyed[("Bob", "Loup-Garou", "Défaite")]["camp"], "Loups-Garous")
        self.assertEqual(keyed[("Bob", "Loup-Garou", "Défaite")]["points"], "-1")
        # Partie 2 : couple, sans groupe.
        couple_alice = [row for row in rows if row["joueur"] == "Alice" and row["camp"] == "Couple"]
        couple_bob = [row for row in rows if row["joueur"] == "Bob" and row["camp"] == "Couple"]
        self.assertEqual((len(couple_alice), couple_alice[0]["groupe"], couple_alice[0]["gagnant"],
                          couple_alice[0]["resultat"], couple_alice[0]["points"]),
                         (1, "", "Amoureux", "Victoire", "30"))
        self.assertEqual((len(couple_bob), couple_bob[0]["camp"], couple_bob[0]["points"]),
                         (1, "Couple", "30"))
        # Filtre de groupe : parties 1 et 3.
        group_lines = list(csv.reader(io.StringIO(profiles.export_matches_csv(gid))))
        self.assertEqual(len(group_lines), 5)
        self.assertTrue(all(line[1] == "Veillée" for line in group_lines[1:]))

        # Export des statistiques : une ligne par joueur.
        stats_csv = profiles.export_stats_csv()
        stats_table = list(csv.DictReader(io.StringIO(stats_csv)))
        self.assertEqual(stats_csv.splitlines()[0],
                         "joueur,parties,victoires,defaites,taux_victoire,points,"
                         "points_moyens,meilleure_serie,role_prefere")
        by_name = {row["joueur"]: row for row in stats_table}
        self.assertEqual([row["joueur"] for row in stats_table], ["Alice", "Bob", "Chloé"])
        self.assertEqual((by_name["Alice"]["parties"], by_name["Alice"]["victoires"],
                          by_name["Alice"]["defaites"], by_name["Alice"]["taux_victoire"],
                          by_name["Alice"]["points"], by_name["Alice"]["points_moyens"],
                          by_name["Alice"]["meilleure_serie"], by_name["Alice"]["role_prefere"]),
                         ("3", "2", "1", "66.7", "34", "11.3", "2", "Villageois"))
        self.assertEqual((by_name["Bob"]["parties"], by_name["Bob"]["victoires"],
                          by_name["Bob"]["points"], by_name["Bob"]["points_moyens"],
                          by_name["Bob"]["meilleure_serie"], by_name["Bob"]["role_prefere"]),
                         ("3", "2", "35", "11.7", "2", "Loup-Garou"))
        self.assertEqual((by_name["Chloé"]["parties"], by_name["Chloé"]["victoires"],
                          by_name["Chloé"]["defaites"], by_name["Chloé"]["taux_victoire"],
                          by_name["Chloé"]["points"], by_name["Chloé"]["meilleure_serie"],
                          by_name["Chloé"]["role_prefere"]),
                         ("0", "0", "0", "0.0", "0", "0", ""))
        # Filtre de groupe : parties 1 et 3.
        group_stats = {row["joueur"]: row for row in csv.DictReader(io.StringIO(
            profiles.export_stats_csv(gid)))}
        self.assertEqual([row for row in group_stats], ["Alice", "Bob", "Chloé"])
        self.assertEqual((group_stats["Alice"]["parties"], group_stats["Alice"]["victoires"],
                          group_stats["Alice"]["points"], group_stats["Alice"]["points_moyens"],
                          group_stats["Alice"]["meilleure_serie"],
                          group_stats["Alice"]["role_prefere"]),
                         ("2", "1", "4", "2.0", "1", "Villageois"))
        self.assertEqual((group_stats["Bob"]["parties"], group_stats["Bob"]["victoires"],
                          group_stats["Bob"]["points"], group_stats["Bob"]["points_moyens"],
                          group_stats["Bob"]["meilleure_serie"]),
                         ("2", "1", "5", "2.5", "1"))
        self.assertEqual(group_stats["Chloé"]["parties"], "0")

        # Filtre de période : la partie 1 date de 20 jours.
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as conn:
            old_id = conn.execute(
                "SELECT id FROM matches WHERE group_id=? AND winner='Village' "
                "ORDER BY rowid LIMIT 1", (gid,)).fetchone()["id"]
            conn.execute("UPDATE matches SET date=? WHERE id=?", (old, old_id))
        since = profiles.period_since(7)
        recent_matches = list(csv.reader(io.StringIO(profiles.export_matches_csv(since=since))))
        self.assertEqual(len(recent_matches), 5)
        recent_stats = {row["joueur"]: row for row in csv.DictReader(io.StringIO(
            profiles.export_stats_csv(since=since)))}
        self.assertEqual((recent_stats["Alice"]["parties"], recent_stats["Alice"]["victoires"],
                          recent_stats["Alice"]["points"], recent_stats["Alice"]["points_moyens"],
                          recent_stats["Alice"]["meilleure_serie"]),
                         ("2", "1", "29", "14.5", "1"))
        self.assertEqual((recent_stats["Bob"]["parties"], recent_stats["Bob"]["victoires"],
                          recent_stats["Bob"]["points"], recent_stats["Bob"]["points_moyens"],
                          recent_stats["Bob"]["meilleure_serie"]),
                         ("2", "2", "36", "18.0", "2"))
        self.assertEqual(recent_stats["Chloé"]["parties"], "0")
        # Aucune partie : seulement l'en-tête.
        self.assertEqual(len(list(csv.reader(io.StringIO(
            profiles.export_matches_csv(since="2999-01-01T00:00:00"))))) , 1)

    def test_export_csv_dans_main(self):
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        for marker in ("Exporter les parties (CSV)", "Exporter les statistiques (CSV)",
                       "def export_csv", "export_matches_csv", "export_stats_csv",
                       '"text/csv"', '"utf-8-sig"'):
            self.assertIn(marker, main, marker)
        with open(os.path.join(ROOT, "platform_tools.py"), encoding="utf-8") as handle:
            tools = handle.read()
        self.assertIn("def export_backup(filename, source_path, mime=None, title=None):",
                      tools)

    def test_courbe_de_progression(self):
        a = profiles.add_player("Alice")
        b = profiles.add_player("Bob")
        gid = profiles.create_group("Veillée", [a, b])

        def archive(group, winner, a_won, b_won, a_points, b_points):
            profiles.save_match(group, winner, [
                {"id": a, "role": "Villageois", "won": a_won, "points": a_points},
                {"id": b, "role": "Loup-Garou", "won": b_won, "points": b_points}],
                {"lovers": [], "players": [self._fiche(a, "Alice", "Villageois"),
                                           self._fiche(b, "Bob", "Loup-Garou")]})

        archive(gid, "Village", True, False, 6, -1)
        archive(None, "Loups-Garous", False, True, -1, 6)
        archive(gid, "Village", True, False, 6, -1)

        # Progression d'Alice, partie après partie.
        series = profiles.player_progress(a)
        self.assertEqual([entry["total"] for entry in series], [6, 5, 11])
        self.assertEqual([entry["points"] for entry in series], [6, -1, 6])
        self.assertEqual([entry["games"] for entry in series], [1, 2, 3])
        self.assertEqual([entry["wins"] for entry in series], [1, 1, 2])
        self.assertEqual([entry["win_rate"] for entry in series], [100.0, 50.0, 66.7])
        self.assertEqual([entry["rate_wins"] for entry in series], [1, 1, 2])
        self.assertEqual([entry["rate_games"] for entry in series], [1, 2, 3])
        self.assertTrue(all(entry["date"] for entry in series))
        # Filtre de groupe : parties 1 et 3 seulement.
        group_series = profiles.player_progress(a, gid)
        self.assertEqual([entry["total"] for entry in group_series], [6, 12])
        self.assertEqual([entry["games"] for entry in group_series], [1, 2])
        self.assertEqual([entry["win_rate"] for entry in group_series], [100.0, 100.0])

        # Progression du groupe : points de la partie et taux des joueurs.
        group = profiles.group_progress()
        self.assertEqual([entry["total"] for entry in group], [5, 10, 15])
        self.assertEqual([entry["points"] for entry in group], [5, 5, 5])
        self.assertEqual([entry["games"] for entry in group], [1, 2, 3])
        self.assertEqual([entry["players"] for entry in group], [2, 2, 2])
        self.assertEqual([entry["wins"] for entry in group], [1, 2, 3])
        self.assertEqual([entry["participations"] for entry in group], [2, 4, 6])
        self.assertEqual([entry["win_rate"] for entry in group], [50.0, 50.0, 50.0])
        self.assertEqual(group[-1]["rate_wins"], 3)
        self.assertEqual(group[-1]["rate_games"], 6)
        self.assertTrue(all(entry["date"] and entry["match_id"] for entry in group))
        # Le taux de victoire n'est affiché qu'à partir de 3 parties.
        self.assertEqual(profiles.MIN_RELIABLE_GAMES, 3)
        self.assertLess(len(group_series), profiles.MIN_RELIABLE_GAMES)
        self.assertEqual(len(series), profiles.MIN_RELIABLE_GAMES)
        # Filtre de groupe.
        only_group = profiles.group_progress(gid)
        self.assertEqual([entry["total"] for entry in only_group], [5, 10])
        self.assertEqual([entry["games"] for entry in only_group], [1, 2])
        self.assertEqual([entry["win_rate"] for entry in only_group], [50.0, 50.0])

        # Filtre de période : la partie sans groupe datant de 20 jours ne compte plus.
        old = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        with profiles.connect() as c:
            c.execute("UPDATE matches SET date=? WHERE group_id IS NULL", (old,))
        since = profiles.period_since(7)
        recent = profiles.group_progress(since=since)
        self.assertEqual([entry["total"] for entry in recent], [5, 10])
        self.assertEqual([entry["games"] for entry in recent], [1, 2])
        self.assertEqual([entry["wins"] for entry in recent], [1, 2])
        self.assertEqual([entry["participations"] for entry in recent], [2, 4])
        self.assertEqual(profiles.group_progress(gid, since=since), recent)
        recent_player = profiles.player_progress(a, since=since)
        self.assertEqual([entry["total"] for entry in recent_player], [6, 12])
        self.assertEqual([entry["games"] for entry in recent_player], [1, 2])
        self.assertEqual(profiles.player_progress(a, gid, since), recent_player)
        # 30 jours : la partie ancienne revient, en première position.
        recent30 = profiles.player_progress(a, since=profiles.period_since(30))
        self.assertEqual([entry["total"] for entry in recent30], [-1, 5, 11])

    def test_courbe_de_progression_dans_main(self):
        with open(os.path.join(ROOT, "main.py"), encoding="utf-8") as handle:
            main = handle.read()
        for marker in ("ProgressionCard", "ProgressChart", "player_progress", "group_progress",
                       "Points cumulés", "Taux de victoire",
                       "Le taux de victoire s'affiche à partir de 3 parties."):
            self.assertIn(marker, main, marker)

    def test_restaurer_une_sauvegarde_en_memoire(self):
        a = profiles.add_player("Alice")
        profiles.save_match(None, "Village", [
            {"id": a, "role": "Villageois", "won": True, "points": 6}],
            {"lovers": [], "players": [self._fiche(a, "Alice", "Villageois")]})
        backup_path = os.path.join(self._tmp.name, "backup.sqlite3")
        profiles.backup(backup_path)
        with open(backup_path, "rb") as handle:
            data = handle.read()
        profiles.reset_all_stats()
        profiles.add_player("Intrus")
        profiles.restore_backup_bytes(data)
        self.assertEqual([p["name"] for p in profiles.players()], ["Alice"])
        self.assertEqual(len(profiles.history()), 1)


if __name__ == "__main__":
    unittest.main()
