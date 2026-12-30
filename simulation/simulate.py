"""Simulation de parties de Loup-Garou pour mesurer et rééquilibrer le barème.

Le moteur réutilise la vraie logique du jeu (game.Game) : distribution des
cartes, ordre de nuit, pouvoirs, conditions de victoire, votes, amoureux.
Seules les décisions des joueurs sont prises par des bots simples :

- Loups-Garous : dévorent une cible vivante au hasard hors équipe loups
  (sans jamais viser l'amoureux d'un loup vivant) ;
- Loup-Garou Blanc : élimine un autre loup au hasard (nuit paire) ;
- Grand Méchant Loup : seconde victime au hasard parmi gm_targets() ;
- Infect Père des Loups : infecte toujours la première victime possible ;
- Sorcière : sauve la victime des loups si elle a sa potion de vie, et
  empoisonne au hasard un autre joueur vivant si elle a sa potion de mort ;
- Voyante : observe un joueur vivant au hasard. Si elle a vu un loup encore
  vivant, elle le fait accuser le jour et le village vote contre lui ; les
  loups apprennent alors qui elle est et la dévorent en priorité la nuit
  suivante ;
- Renard : flaire un groupe au hasard chaque nuit. S'il y a un loup dans le
  groupe, le village vote le jour pour un membre vivant de ce groupe (au
  hasard) et les loups apprennent qui est le Renard ; sinon les trois
  joueurs sont innocentes pour le vote du jour ;
- Salvateur : protège un joueur vivant au hasard (sauf le protégé de la
  veille, comme le jeu) ;
- Cupidon : choisit deux amoureux au hasard ;
- Voleur : trois politiques testées : « echange » (prend au hasard l'une
  des deux cartes centrales), « garde » (garde sa carte, sauf si les deux
  cartes centrales sont des Loups-Garous) et « aleatoire » (garde ou
  échange au hasard, 50/50, sauf obligation) ;
- Chien-Loup : choisit au hasard d'être villageois ou loup (50/50) ;
- Enfant Sauvage : choisit un modèle au hasard ;
- Joueur de flûte : charme deux joueurs au hasard parmi ceux qu'il peut
  encore charmer ;
- Chasseur : tire sur un joueur vivant au hasard (jamais son amoureux s'il
  a le choix) ;
- Vote du jour : chaque joueur vivant vote pour un autre joueur vivant,
  jamais son amoureux. Les loups votent ensemble contre un non-loup au
  hasard. Les autres joueurs votent ensemble pour le suspect désigné par
  la Voyante ou le Renard s'ils ont une information, sinon pour un joueur
  vivant au hasard. L'Idiot gracié ne vote plus. Le joueur qui recueille
  le plus de voix est éliminé (tirage au sort en cas d'égalité).

Les bots ne parlent pas entre eux au-delà de ces accusations publiques :
pas de défense, pas de mensonge, pas de stratégie sociale. Le pouvoir de
la Petite Fille (espionner les loups) n'est pas joué par les bots (voir le
rapport).

Usage :
  python3 simulation/simulate.py run --mode calibrage --parties 5000
  python3 simulation/simulate.py run --mode validation --parties 5000
  python3 simulation/simulate.py run --mode validation --classiques
  python3 simulation/simulate.py merge --mode calibrage
"""
import argparse
import csv
import json
import os
import random
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game import (Game, WOLF_ROLES, WOLF_TEAM, SOLO_ROLES, BASE_ROLES)  # noqa: E402
import statistics as bareme  # noqa: E402

# Les 19 rôles historiques du Pacte (les 14 autres rôles sont testés par
# tests/test_1000_parties.py et tests/test_nouveaux_roles.py).
ROLES_PACTE_19 = BASE_ROLES[:19]

RESULTATS = os.path.join(ROOT, "simulation", "resultats")

# Graines fixes et documentées.
# calibrage  : une graine par partie = 20_270_210 + 100_000 * numéro_de_composition + i
# validation : une graine par partie = 20_270_320 + 100_000 * numéro_de_composition + i
# Le numéro de composition est celui de compositions.json (0 à 38). Les trois
# politiques du Voleur utilisent les mêmes graines pour une même composition.
BASES_GRAINES = {"calibrage": 20270210, "validation": 20270320}
PAS_GRAINE_COMPOSITION = 100000
POLITIQUES_VOLEUR = ("echange", "garde", "aleatoire")
POLITIQUE_CLASSIQUE = "classique"      # compositions classiques : pas de Voleur
POLITIQUE_SANS_VOLEUR = "sans_voleur"  # composition représentative sans Voleur

# Limite de sécurité contre une boucle anormale.
MAX_TOURS = 150


# ---------------------------------------------------------------------------
# Compositions
# ---------------------------------------------------------------------------

def _c(joueurs, famille, description, **counts):
    counts = {role: n for role, n in counts.items() if n}
    from_voleur = 2 if counts.get("Voleur") else 0
    assert sum(counts.values()) == joueurs + from_voleur, (joueurs, counts)
    return {"joueurs": joueurs, "famille": famille, "description": description,
            "counts": counts}


def build_compositions():
    """Toutes les compositions simulées, séparées par famille."""
    comps = []

    # 1. Classique : Villageois contre Loups-Garous, pour chaque nombre de
    #    joueurs accepté par le jeu (4 à 30). Loups = 28 % des joueurs, au moins 1.
    for n in range(4, 31):
        wolves = max(1, round(n * 0.28))
        comps.append(_c(n, "classique", f"{wolves} loup(s) pour {n - wolves} villageois",
                        **{"Loup-Garou": wolves, "Villageois": n - wolves}))

    # 2. Rôles de base (hors Pacte) avec pouvoirs, à plusieurs tailles.
    comps.append(_c(8, "base", "Voyante, Sorcière, Chasseur, Cupidon, 2 loups, 2 villageois",
                    Voyante=1, Sorcière=1, Chasseur=1, Cupidon=1,
                    **{"Loup-Garou": 2, "Villageois": 2}))
    comps.append(_c(12, "base", "Voleur, Voyante, Sorcière, Chasseur, Cupidon, Salvateur, Ancien, 3 loups",
                    Voleur=1, Voyante=1, Sorcière=1, Chasseur=1, Cupidon=1, Salvateur=1,
                    Ancien=1, **{"Loup-Garou": 3, "Villageois": 4}))
    comps.append(_c(16, "base", "Voleur, 9 rôles de base, 4 loups",
                    Voleur=1, Voyante=1, Sorcière=1, Chasseur=1, Cupidon=1, Salvateur=1,
                    **{"Petite Fille": 1, "Ancien": 1, "Idiot du Village": 1, "Renard": 1},
                    **{"Loup-Garou": 4, "Villageois": 4}))
    comps.append(_c(20, "base", "Voleur, 9 rôles de base, 5 loups",
                    Voleur=1, Voyante=1, Sorcière=1, Chasseur=1, Cupidon=1, Salvateur=1,
                    **{"Petite Fille": 1, "Ancien": 1, "Idiot du Village": 1, "Renard": 1},
                    **{"Loup-Garou": 5, "Villageois": 7}))
    comps.append(_c(26, "base", "Voleur, 9 rôles de base, 6 loups",
                    Voleur=1, Voyante=1, Sorcière=1, Chasseur=1, Cupidon=1, Salvateur=1,
                    **{"Petite Fille": 1, "Ancien": 1, "Idiot du Village": 1, "Renard": 1},
                    **{"Loup-Garou": 6, "Villageois": 12}))
    comps.append(_c(30, "base", "Voleur, 9 rôles de base, 7 loups",
                    Voleur=1, Voyante=1, Sorcière=1, Chasseur=1, Cupidon=1, Salvateur=1,
                    **{"Petite Fille": 1, "Ancien": 1, "Idiot du Village": 1, "Renard": 1},
                    **{"Loup-Garou": 7, "Villageois": 15}))

    # 3. Rôles du Pacte.
    comps.append(_c(15, "pacte", "Les 9 rôles du Pacte + Voyante, Sorcière, Joueur de flûte, 1 loup, 2 villageois",
                    **{"Ancien": 1, "Idiot du Village": 1, "Renard": 1, "Loup-Garou Blanc": 1,
                       "Ange": 1, "Grand Méchant Loup": 1, "Infect Père des Loups": 1,
                       "Chien-Loup": 1, "Enfant Sauvage": 1, "Voyante": 1, "Sorcière": 1,
                       "Joueur de flûte": 1, "Loup-Garou": 1, "Villageois": 2}))
    for joueurs, loups, villageois, description in (
            (19, 1, 3, "Les 19 rôles à la fois (17 uniques + 1 loup + 3 villageois + 2 cartes centrales)"),
            (24, 3, 6, "Les 19 rôles, 3 loups et 6 villageois"),
            (30, 5, 10, "Les 19 rôles, 5 loups et 10 villageois")):
        counts = {role: 1 for role in ROLES_PACTE_19}
        counts["Loup-Garou"] = loups
        counts["Villageois"] = villageois
        comps.append(_c(joueurs, "pacte", description, **counts))

    # 4. Focus solitaires : plus de parties avec Flûte, Loup-Garou Blanc et Ange.
    comps.append(_c(12, "solitaires", "Flûte, Ange, Loup-Garou Blanc, 2 loups, Voyante, Sorcière, Salvateur, Chasseur",
                    **{"Joueur de flûte": 1, "Ange": 1, "Loup-Garou Blanc": 1, "Loup-Garou": 2,
                       "Voyante": 1, "Sorcière": 1, "Salvateur": 1, "Chasseur": 1,
                       "Villageois": 3}))
    comps.append(_c(18, "solitaires", "Flûte, Ange, Loup-Garou Blanc, 3 loups, 7 rôles de village",
                    **{"Joueur de flûte": 1, "Ange": 1, "Loup-Garou Blanc": 1, "Loup-Garou": 3,
                       "Voyante": 1, "Sorcière": 1, "Salvateur": 1, "Chasseur": 1,
                       "Cupidon": 1, "Ancien": 1, "Idiot du Village": 1, "Villageois": 5}))

    for index, comp in enumerate(comps):
        comp["index"] = index
        comp["id"] = (f"{comp['famille']}_{comp['joueurs']}" if comp["famille"] != "classique"
                      else f"classique_{comp['joueurs']:02d}")
    assert len({c["id"] for c in comps}) == len(comps)
    return comps


COMPOSITIONS = build_compositions()
PAR_ID = {c["id"]: c for c in COMPOSITIONS}

# 12 compositions représentatives du jeu réel : seules utilisées pour le
# calibrage principal et la validation.
COMPOSITIONS_REPRESENTATIVES = [
    "base_8", "base_12", "base_16", "base_20", "base_26", "base_30",
    "pacte_15", "pacte_19", "pacte_24", "pacte_30",
    "solitaires_12", "solitaires_18",
]
# 27 compositions classiques (Villageois contre Loups-Garous) : diagnostic
# séparé uniquement, jamais utilisées pour fixer le barème principal.
COMPOSITIONS_CLASSIQUES = [c["id"] for c in COMPOSITIONS if c["famille"] == "classique"]
FAMILLES_REPRESENTATIVES = ("base", "pacte", "solitaires")


# ---------------------------------------------------------------------------
# Bots
# ---------------------------------------------------------------------------

def holders(g, role):
    """Joueurs vivants qui détiennent ce rôle (pouvoir conservé compris)."""
    return [p for p in g.living if p.role == role or g.kept_power_role(p) == role]


def player_camp(p, lovers):
    if p.pseudo in lovers:
        return "Couple"
    if getattr(p, "bredin", False):
        return "Loups-Garous"
    if p.role in WOLF_ROLES:
        return "Loups-Garous"
    if p.role in SOLO_ROLES:
        return "Solitaire"
    return "Village"


def bot_hunter(g):
    hunter = g.pending_hunters[0]
    hunter_p = g.player(hunter)
    targets = [p.pseudo for p in g.living if p.pseudo != hunter]
    if hunter_p.lover:
        targets = [n for n in targets if n != hunter_p.lover] or targets
    if targets:
        g.resolve_hunter(hunter, random.choice(targets))
    else:
        g.pending_hunters.remove(hunter)


def bot_night(g, role, seer_knowledge, renard_knowledge, events, exposed, voleur="echange"):
    living = g.living
    if role == "Voleur":
        p = holders(g, "Voleur")[0]
        must_swap = g.thief_must_swap()
        if voleur == "garde":
            keep = not must_swap
        elif voleur == "aleatoire":
            keep = (not must_swap) and random.random() < 0.5
        else:  # "echange"
            keep = False
        if keep:
            g.thief_choose(p.pseudo, None)
            events["voleur_garde_sa_carte"] += 1
            return
        idx = random.randrange(len(g.center_cards))
        new_role = g.thief_choose(p.pseudo, idx)
        events["voleur_choisit_" + new_role] += 1
        if must_swap:
            events["voleur_echange_oblige"] += 1
        return
    if role == "Cupidon":
        first, second = random.sample([p.pseudo for p in living], 2)
        g.cupid_choose(first, second)
        return
    if role == "Voyante":
        seer = holders(g, "Voyante")[0]
        candidates = [p.pseudo for p in living if p.pseudo != seer.pseudo]
        target = random.choice(candidates)
        seen_role = g.seer_reveal(target)
        seer_knowledge.setdefault(seer.pseudo, {})[target] = seen_role
        return
    if role == "Renard":
        fox = holders(g, "Renard")[0]
        group, found = g.renard_choose(random.choice([p.pseudo for p in living]))
        knowledge = renard_knowledge.setdefault(fox.pseudo, {"suspects": set(), "innocents": set()})
        if found:
            knowledge["suspects"] = set(group)
            events["renard_flaire_un_loup"] += 1
        else:
            knowledge["suspects"] = set()
            knowledge["innocents"].update(group)
            events["renard_perd_son_pouvoir"] += 1
        return
    if role == "Enfant Sauvage":
        child = holders(g, "Enfant Sauvage")[0]
        g.enfant_choose(random.choice([p.pseudo for p in living if p.pseudo != child.pseudo]))
        return
    if role == "Salvateur":
        candidates = [p.pseudo for p in living if p.pseudo != g.last_protected]
        g.salvateur_protect(random.choice(candidates))
        events["salvateur_protege"] += 1
        return
    if role == "Loup-Garou":
        wolves = [p for p in living if p.role in WOLF_TEAM]
        beloved = {p.lover for p in wolves if p.lover}
        candidates = [p.pseudo for p in living if p.role not in WOLF_TEAM]
        safe = [n for n in candidates if n not in beloved] or candidates
        # Les loups dévorent en priorité le rôle informé qui les a démasqués.
        revealed = [n for n in safe if n in exposed and g.player(n).alive]
        g.wolves_choose(random.choice(revealed or safe))
        return
    if role == "Loup-Garou Blanc":
        white = holders(g, "Loup-Garou Blanc")[0]
        candidates = g.white_wolf_targets()
        if white.lover in candidates and len(candidates) > 1:
            candidates = [n for n in candidates if n != white.lover]
        g.white_wolf_choose(random.choice(candidates))
        return
    if role == "Infect Père des Loups":
        message = g.infect_act(True)
        entry = g.action_log[-1]
        if entry.get("result") == "résiste : aucune infection":
            events["infect_ancien_resiste"] += 1
        else:
            events["infect_reussie"] += 1
        return
    if role == "Grand Méchant Loup":
        wolf = holders(g, "Grand Méchant Loup")[0]
        candidates = g.gm_targets()
        if wolf.lover in candidates and len(candidates) > 1:
            candidates = [n for n in candidates if n != wolf.lover]
        g.gm_choose(random.choice(candidates))
        return
    if role == "Sorcière":
        witch = holders(g, "Sorcière")[0]
        victim = g.wolf_victim
        save = bool(g.witch_life and victim)
        poison = None
        if g.witch_death:
            pool = [p.pseudo for p in living
                    if p.pseudo != witch.pseudo and not (save and p.pseudo == victim)]
            if pool:
                poison = random.choice(pool)
        g.witch_act(save=save, poison_target=poison)
        if save:
            events["sorciere_sauve"] += 1
        if poison:
            events["sorciere_empoisonne"] += 1
        return
    if role == "Joueur de flûte":
        targets = [p.pseudo for p in g.flute_targets()]
        picks = random.sample(targets, min(2, len(targets)))
        g.flute_choose(picks[0], picks[1] if len(picks) > 1 else None)
        events["flute_charme"] += len(picks)
        return
    if role == "Chien-Loup":
        choice = "loup" if random.random() < 0.5 else "village"
        g.chien_choose(choice)
        events["chien_loup_" + choice] += 1
        return
    raise RuntimeError("Rôle de nuit sans bot : " + role)


def _alive_holders(g, role):
    """Titulaires vivants du rôle, sans compter un joueur infecté devenu loup."""
    return [p for p in g.living if p.role == role]


def village_information(g, seer_knowledge, renard_knowledge):
    """Suspect désigné par la Voyante ou le Renard pour le vote du jour.

    Renvoie (accusateur, cible, motif). La cible est None si aucun rôle informé
    n'a de piste vivante : le village vote alors au hasard.
    """
    living = g.living
    # 1. Une Voyante encore villageoise qui a vu un loup vivant.
    for seer in _alive_holders(g, "Voyante"):
        for target, seen_role in seer_knowledge.get(seer.pseudo, {}).items():
            tp = g.player(target)
            if tp.alive and seen_role in WOLF_TEAM and tp.pseudo != seer.lover:
                return seer.pseudo, tp.pseudo, "voyante"
    # 2. Un Renard encore villageois qui a flairé un loup dans son groupe.
    for fox in _alive_holders(g, "Renard"):
        suspects = [n for n in renard_knowledge.get(fox.pseudo, {}).get("suspects", ())
                    if g.player(n).alive and n != fox.lover]
        if suspects:
            return fox.pseudo, random.choice(suspects), "renard"
    return None, None, None


def village_candidate_pool(g, renard_knowledge):
    """Joueurs que le village sans piste peut encore soupçonner."""
    living = g.living
    foxes = _alive_holders(g, "Renard")
    innocents = set()
    for fox in foxes:
        known = renard_knowledge.get(fox.pseudo)
        if known and not known["suspects"]:
            innocents.update(n for n in known["innocents"] if g.player(n).alive)
    pool = [p.pseudo for p in living
            if p.pseudo not in innocents and p.pseudo not in {f.pseudo for f in foxes}]
    return pool or [p.pseudo for p in living]


def choose_vote(g, seer_knowledge, renard_knowledge):
    """Vote du jour par les bots. Renvoie (cible, informateur démasqué ou None)."""
    living = g.living
    if not living:
        return None, None
    # L'Idiot gracié a perdu son droit de vote.
    voters = [p for p in living
              if not (g.idiot_revealed and p.role == "Idiot du Village")]
    if not voters:
        return None, None
    accuser, candidate, kind = village_information(g, seer_knowledge, renard_knowledge)
    if candidate is None:
        candidate = random.choice(village_candidate_pool(g, renard_knowledge))
    votes = Counter()
    wolves = [p for p in voters if p.role in WOLF_TEAM]
    non_wolves = [p for p in voters if p.role not in WOLF_TEAM]
    if wolves:
        # Les loups se reconnaissent et votent ensemble contre un non-loup.
        beloved = {p.lover for p in wolves if p.lover}
        pool = [p.pseudo for p in living
                if p.role not in WOLF_TEAM and p.pseudo not in beloved]
        if not pool:
            pool = [p.pseudo for p in living if p.role not in WOLF_TEAM] or [p.pseudo for p in living]
        wolf_target = random.choice(pool)
        for wolf in wolves:
            votes[wolf_target] += 1
    for voter in non_wolves:
        target = candidate
        if target == voter.pseudo or (voter.lover and target == voter.lover):
            # Un joueur ne vote pas pour lui-même au tirage au sort et
            # personne ne vote contre son amoureux.
            pool = [p.pseudo for p in living
                    if p.pseudo != voter.pseudo and p.pseudo != voter.lover]
            target = random.choice(pool) if pool else voter.pseudo
        votes[target] += 1
    if not votes:
        return None, None
    best = max(votes.values())
    chosen = random.choice([name for name, count in votes.items() if count == best])
    exposed = None
    if accuser and kind in ("voyante", "renard") and chosen == candidate:
        exposed = accuser
    return chosen, exposed


def play_game(counts, seed, voleur="echange"):
    """Joue une partie complète et renvoie l'état final (Game) et les événements."""
    random.seed(seed)
    players = sum(counts.values()) - (2 if counts.get("Voleur") else 0)
    names = [f"J{i + 1}" for i in range(players)]
    g = Game(names, counts)
    g.start()
    seer_knowledge = {}
    renard_knowledge = {}
    exposed = set()
    events = Counter()
    turns = 0
    while g.winner is None:
        turns += 1
        if turns > MAX_TOURS:
            raise RuntimeError(f"Partie sans fin (graine {seed})")
        # ----- NUIT -----
        while True:
            if g.pending_hunters:
                bot_hunter(g)
                continue
            if g.winner:
                break
            role = g.next_night_role()
            if role is None:
                break
            bot_night(g, role, seer_knowledge, renard_knowledge, events, exposed, voleur)
        if g.winner is None and not g.pending_hunters:
            # Tous les rôles de la nuit ont joué : application des morts.
            g.finish_night()
            while g.pending_hunters:
                bot_hunter(g)
        if g.winner is not None:
            break
        # ----- JOUR : vote du village -----
        target, informant = choose_vote(g, seer_knowledge, renard_knowledge)
        if target is not None:
            g.vote(target)
            if informant:
                exposed.add(informant)
            while g.pending_hunters:
                bot_hunter(g)
        if g.winner is not None:
            break
        g.next_day()
    return g, events


# ---------------------------------------------------------------------------
# Accumulation des résultats
# ---------------------------------------------------------------------------

def _new_stat():
    return {"parties": 0, "victoires": 0, "survie": 0, "points": 0}


def new_bucket():
    return {
        "parties": 0,
        "nuits_total": 0,
        "victoires": Counter(),
        "roles_initial": {},       # rôle distribué -> {parties, victoires, survie, points}
        "roles_finaux_bareme": {}, # rôle final dont le barème s'applique (ou Couple) -> {parties, victoires, points}
        # Table croisée : rôle distribué -> barème appliqué -> {parties, victoires}
        "roles_initial_par_bareme": {},
        "camps": {},               # Village / Loups-Garous / Solitaire / Couple
        "transitions": {},         # changements de rôle / de camp suivis
        "amoureux_types": {},      # même camp / camps opposés / solitaire
        "evenements": Counter(),
    }


def new_lover_stat():
    return {"parties": 0, "victoires": 0, "points": 0, "gains_plus_30": 0,
            "victoires_objectif_solitaire": 0}


def lover_category(players, lovers):
    """Type de couple : solitaire, même camp ou camps opposés.

    Le camp est le rôle reçu à la distribution : Village (y compris Voleur,
    Chien-Loup et Enfant Sauvage, ambigus au départ), Loups-Garous ou
    Solitaire (Joueur de flûte, Loup-Garou Blanc, Ange).
    """
    roles = [p.initial_role for p in players if p.pseudo in lovers]
    if any(role in SOLO_ROLES for role in roles):
        return "solitaire"
    wolves = sum(1 for role in roles if role in WOLF_ROLES)
    if wolves == 0 or wolves == len(roles):
        return "même camp"
    return "camps opposés"


def add_stats(bucket, key, won, points, alive=None, extra=None):
    entry = bucket.setdefault(key, _new_stat())
    entry["parties"] += 1
    entry["victoires"] += int(bool(won))
    entry["points"] += int(points)
    if alive is not None:
        entry["survie"] += int(bool(alive))
    if extra is not None:
        extra[key] = entry


def record_game(bucket, g, events):
    bucket["parties"] += 1
    bucket["nuits_total"] += g.night_number
    bucket["victoires"][g.winner] += 1
    for key, value in events.items():
        bucket["evenements"][key] += value
    lovers = set(g.lovers or ())
    categorie_amoureux = lover_category(g.players, lovers) if g.lovers else None
    if g.lovers:
        bucket["evenements"]["parties_avec_amoureux"] += 1
        if g.winner == "Amoureux":
            bucket["evenements"]["victoires_amoureux"] += 1
        else:
            bucket["evenements"]["defaites_amoureux"] += 1
    if g.action_log:
        for entry in g.action_log:
            if entry.get("action") == "Ancien" and entry.get("result") == "les pouvoirs du village sont perdus":
                bucket["evenements"]["ancien_pouvoirs_perdus"] += 1
    infectes = {e.get("target") for e in g.action_log
                if e.get("action") == "Infect Père des Loups"
                and e.get("result") == "infecté, devient Loup-Garou"}
    for p in g.players:
        is_lover = p.pseudo in lovers
        infected = p.pseudo in infectes
        camp = player_camp(p, lovers)
        won = bareme.camp_won(camp, g.winner, p.role)
        points = bareme.points_for(p.role, won, is_lover, g.winner, p.initial_role, infected)
        add_stats(bucket["roles_initial"], p.initial_role, won, points, p.alive)
        # Barème réellement appliqué à ce joueur (ligne ou couple).
        solo_win = won and g.winner == p.role and p.role in bareme.SOLO_WINNERS
        bareme_key = bareme.bareme_key(p.role, p.initial_role, g.winner, is_lover, won, infected)
        add_stats(bucket["roles_finaux_bareme"], bareme_key, won, points, p.alive)
        if is_lover and categorie_amoureux:
            amour = bucket["amoureux_types"].setdefault(categorie_amoureux, new_lover_stat())
            amour["parties"] += 1
            amour["victoires"] += int(bool(won))
            amour["points"] += int(points)
            if int(points) == bareme.COUPLE_POINTS[0]:
                amour["gains_plus_30"] += 1
            if solo_win:
                amour["victoires_objectif_solitaire"] += 1
        cross = bucket["roles_initial_par_bareme"].setdefault(p.initial_role, {})
        cell = cross.setdefault(bareme_key, {"parties": 0, "victoires": 0})
        cell["parties"] += 1
        cell["victoires"] += int(bool(won))
        add_stats(bucket["camps"], camp, won, points, p.alive)
        if is_lover and solo_win:
            bucket["evenements"]["solitaire_amoureux_gagne_" + p.role] += 1
        if p.initial_role == "Chien-Loup":
            add_stats(bucket["transitions"], "Chien-Loup → " + p.role, won, points, p.alive)
        elif p.initial_role == "Enfant Sauvage":
            if p.role == "Loup-Garou":
                add_stats(bucket["transitions"], "Enfant Sauvage → Loup-Garou", won, points, p.alive)
            else:
                add_stats(bucket["transitions"], "Enfant Sauvage → reste Enfant Sauvage", won, points, p.alive)
        elif p.initial_role == "Voleur":
            card = "garde sa carte"
            for entry in g.action_log:
                if entry.get("action") == "Voleur" and entry.get("player") == p.pseudo:
                    result = entry.get("result")
                    card = "garde sa carte" if result == "Voleur" else result
            add_stats(bucket["transitions"], "Voleur → " + card, won, points, p.alive)


def politiques_pour(comp):
    """Séries à simuler pour une composition."""
    if comp["famille"] == "classique":
        return [POLITIQUE_CLASSIQUE]
    if "Voleur" not in comp["counts"]:
        return [POLITIQUE_SANS_VOLEUR]
    return list(POLITIQUES_VOLEUR)


def run_composition(comp, mode, parties, outdir, voleur="echange"):
    if comp["famille"] == "classique":
        voleur = POLITIQUE_CLASSIQUE
    elif "Voleur" not in comp["counts"]:
        voleur = POLITIQUE_SANS_VOLEUR
    bot_voleur = voleur if voleur in POLITIQUES_VOLEUR else "echange"
    base = BASES_GRAINES[mode] + PAS_GRAINE_COMPOSITION * comp["index"]
    bucket = new_bucket()
    first, last = base, base + parties - 1
    for i in range(parties):
        seed = base + i
        g, events = play_game(comp["counts"], seed, bot_voleur)
        record_game(bucket, g, events)
    result = {
        "id": comp["id"],
        "famille": comp["famille"],
        "description": comp["description"],
        "joueurs": comp["joueurs"],
        "counts": comp["counts"],
        "mode": mode,
        "politique_voleur": voleur,
        "graines": {"debut": first, "fin": last, "pas": 1, "nb": parties},
        "parties": parties,
        "resultats": bucket,
    }
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, comp["id"] + "__" + voleur + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1, sort_keys=True)
    return result


# ---------------------------------------------------------------------------
# Fusion, agrégats et export CSV
# ---------------------------------------------------------------------------

def _to_plain(obj):
    if isinstance(obj, Counter):
        return dict(obj)
    return obj


def merge_bucket(dst, src):
    dst["parties"] += src["parties"]
    dst["nuits_total"] += src["nuits_total"]
    for key in ("victoires", "evenements"):
        for name, value in src[key].items():
            dst[key][name] += value
    for section in ("roles_initial", "roles_finaux_bareme", "camps", "transitions"):
        for name, stat in src[section].items():
            add = dst[section].setdefault(name, _new_stat())
            for field in ("parties", "victoires", "survie", "points"):
                add[field] += stat[field]
    for initial, cells in src["roles_initial_par_bareme"].items():
        target = dst["roles_initial_par_bareme"].setdefault(initial, {})
        for key, cell in cells.items():
            add = target.setdefault(key, {"parties": 0, "victoires": 0})
            add["parties"] += cell["parties"]
            add["victoires"] += cell["victoires"]
    for categorie, stat in src.get("amoureux_types", {}).items():
        add = dst["amoureux_types"].setdefault(categorie, new_lover_stat())
        for field in ("parties", "victoires", "points", "gains_plus_30",
                      "victoires_objectif_solitaire"):
            add[field] += stat.get(field, 0)


def _rate(wins, n):
    return round(100.0 * wins / n, 2) if n else 0.0


def _summary(bucket):
    """Résumé lisible d'un ensemble de parties."""
    parties = bucket["parties"]
    return {
        "parties": parties,
        "duree_moyenne_nuits": round(bucket["nuits_total"] / parties, 2) if parties else 0,
        "victoires": dict(bucket["victoires"]),
        "taux_victoire_camps_joueurs": {
            camp: {"parties_jouees": s["parties"], "victoires": s["victoires"],
                   "taux_victoire": _rate(s["victoires"], s["parties"]),
                   "points_moyens": round(s["points"] / s["parties"], 3) if s["parties"] else 0}
            for camp, s in bucket["camps"].items()},
        "roles_initial": {
            role: {"parties_jouees": s["parties"], "victoires": s["victoires"],
                   "taux_victoire": _rate(s["victoires"], s["parties"]),
                   "taux_survie": _rate(s["survie"], s["parties"]),
                   "points_moyens": round(s["points"] / s["parties"], 3) if s["parties"] else 0}
            for role, s in bucket["roles_initial"].items()},
        "roles_finaux_bareme": {
            key: {"parties": s["parties"], "victoires": s["victoires"],
                  "taux_victoire": _rate(s["victoires"], s["parties"]),
                  "points_moyens": round(s["points"] / s["parties"], 3) if s["parties"] else 0}
            for key, s in bucket["roles_finaux_bareme"].items()},
        "roles_initial_par_bareme": {
            initial: {key: {"parties": cell["parties"], "victoires": cell["victoires"],
                            "taux_victoire": _rate(cell["victoires"], cell["parties"])}
                      for key, cell in cells.items()}
            for initial, cells in bucket["roles_initial_par_bareme"].items()},
        "transitions": {
            key: {"parties": s["parties"], "victoires": s["victoires"],
                  "taux_victoire": _rate(s["victoires"], s["parties"]),
                  "taux_survie": _rate(s["survie"], s["parties"]),
                  "points_moyens": round(s["points"] / s["parties"], 3) if s["parties"] else 0}
            for key, s in bucket["transitions"].items()},
        "amoureux_types": {
            categorie: {"parties": s["parties"], "victoires": s["victoires"],
                        "taux_victoire": _rate(s["victoires"], s["parties"]),
                        "points_moyens": round(s["points"] / s["parties"], 3) if s["parties"] else 0,
                        "gains_plus_30": s["gains_plus_30"],
                        "frequence_plus_30": _rate(s["gains_plus_30"], s["parties"]),
                        "victoires_objectif_solitaire": s["victoires_objectif_solitaire"]}
            for categorie, s in bucket.get("amoureux_types", {}).items()},
        "evenements": dict(bucket["evenements"]),
    }


def merge(mode, srcdir, outdir):
    """Fusionne les fichiers d'un mode (compositions × politiques du Voleur).

    Les 12 compositions représentatives sont regroupées dans resume_global
    (les trois politiques du Voleur y ont le même poids) et dans
    par_politique. Les 27 compositions classiques, quand elles existent,
    sont regroupées à part dans diagnostic_classique.
    """
    per_comp = []
    aggregate = new_bucket()      # 12 compositions représentatives, 3 politiques
    par_politique = {p: new_bucket() for p in POLITIQUES_VOLEUR}
    classique = new_bucket()      # diagnostic séparé (27 compositions classiques)
    for comp in COMPOSITIONS:
        for politique in politiques_pour(comp):
            path = os.path.join(srcdir, comp["id"] + "__" + politique + ".json")
            if not os.path.isfile(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                result = json.load(f)
            result.setdefault("politique_voleur", politique)
            per_comp.append(result)
            if comp["famille"] == "classique":
                merge_bucket(classique, result["resultats"])
            else:
                merge_bucket(aggregate, result["resultats"])
                if politique in par_politique:
                    merge_bucket(par_politique[politique], result["resultats"])
    sortie = {
        "mode": mode,
        "bareme_utilise": {"version": "1.0.0.6",
                           "roles": {r: list(v) for r, v in bareme.ROLE_POINTS.items()},
                           "couple": list(bareme.COUPLE_POINTS),
                           "defaut": list(bareme.DEFAULT_ROLE_POINTS),
                           "loup_garou_transforme": list(bareme.TRANSFORMED_WOLF_POINTS),
                           "loup_garou_transforme_label": bareme.TRANSFORMED_WOLF_LABEL,
                           "ange_victoire_converti": bareme.ANGE_CONVERTED_WIN_POINTS,
                           "ange_echec_label": bareme.ANGE_FAILED_LABEL},
        "graines": {"formule": ("graine(partie i de la composition n) = base + %d * n + i"
                                % PAS_GRAINE_COMPOSITION),
                    "base": BASES_GRAINES[mode]},
        "politiques_voleur": list(POLITIQUES_VOLEUR),
        "compositions_représentatives": [c for c in COMPOSITIONS_REPRESENTATIVES
                                         if any(os.path.isfile(os.path.join(
                                             srcdir, c + "__" + p + ".json"))
                                             for p in politiques_pour(PAR_ID[c]))],
        "compositions_simulees": [r["id"] + "__" + r["politique_voleur"] for r in per_comp],
        "resume_global": _summary(aggregate),
        "par_politique": {p: _summary(b) for p, b in par_politique.items() if b["parties"]},
        "diagnostic_classique": _summary(classique) if classique["parties"] else None,
        "compositions": [{"id": r["id"], "famille": r["famille"], "description": r["description"],
                          "joueurs": r["joueurs"], "counts": r["counts"],
                          "politique_voleur": r["politique_voleur"], "graines": r["graines"],
                          "resume": _summary(r["resultats"])} for r in per_comp],
    }
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, f"{mode}.json"), "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=1, sort_keys=True)
    with open(os.path.join(outdir, "compositions.json"), "w", encoding="utf-8") as f:
        json.dump({"mode": mode, "compositions": [
            {k: c[k] for k in ("id", "famille", "description", "joueurs", "counts", "index")}
            for c in COMPOSITIONS]}, f, ensure_ascii=False, indent=1, sort_keys=True)
    # CSV brut : une ligne par composition, politique et rôle distribué.
    with open(os.path.join(outdir, f"{mode}.csv"), "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["mode", "composition", "politique_voleur", "famille", "joueurs",
                         "parties_composition", "role_distribue", "parties_avec_role",
                         "victoires", "taux_victoire_pct", "taux_survie_pct", "points_moyens"])
        for r in per_comp:
            for role, s in sorted(r["resultats"]["roles_initial"].items()):
                writer.writerow([mode, r["id"], r["politique_voleur"], r["famille"], r["joueurs"],
                                 r["parties"], role, s["parties"], s["victoires"],
                                 _rate(s["victoires"], s["parties"]),
                                 _rate(s["survie"], s["parties"]),
                                 round(s["points"] / s["parties"], 3) if s["parties"] else 0])
        agregats = [("TOUTES_REPRESENTATIVES", "représentatives", aggregate),
                    ("CLASSIQUE_DIAGNOSTIC", "classique", classique)]
        agregats += [("TOUTES_" + p, p, b) for p, b in par_politique.items() if b["parties"]]
        for label, politique, bucket in agregats:
            for role, s in sorted(bucket["roles_initial"].items()):
                writer.writerow([mode, label, politique, "agregat", "", bucket["parties"], role,
                                 s["parties"], s["victoires"], _rate(s["victoires"], s["parties"]),
                                 _rate(s["survie"], s["parties"]),
                                 round(s["points"] / s["parties"], 3) if s["parties"] else 0])
    return sortie


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="commande", required=True)
    run_p = sub.add_parser("run")
    run_p.add_argument("--mode", choices=("calibrage", "validation"), required=True)
    run_p.add_argument("--parties", type=int, default=None)
    run_p.add_argument("--comps", default="")
    run_p.add_argument("--representatives", action="store_true")
    run_p.add_argument("--classiques", action="store_true")
    run_p.add_argument("--voleur", choices=POLITIQUES_VOLEUR + ("toutes",), default=None,
                       help="politique du Voleur (défaut : les trois pour les compositions "
                            "représentatives)")
    run_p.add_argument("--outdir", default=None)
    merge_p = sub.add_parser("merge")
    merge_p.add_argument("--mode", choices=("calibrage", "validation"), required=True)
    merge_p.add_argument("--srcdir", default=None)
    merge_p.add_argument("--outdir", default=None)
    list_p = sub.add_parser("list")
    list_p.add_argument("--classiques", action="store_true")
    list_p.add_argument("--representatives", action="store_true")
    args = parser.parse_args()

    if args.commande == "list":
        for comp in COMPOSITIONS:
            if args.classiques and comp["famille"] != "classique":
                continue
            if args.representatives and comp["id"] not in COMPOSITIONS_REPRESENTATIVES:
                continue
            print(comp["index"], comp["id"], comp["joueurs"], comp["counts"])
        return
    if args.commande == "merge":
        srcdir = args.srcdir or os.path.join(RESULTATS, args.mode)
        outdir = args.outdir or RESULTATS
        sortie = merge(args.mode, srcdir, outdir)
        print("Fusion :", len(sortie["compositions_simulees"]), "séries,",
              sortie["resume_global"]["parties"], "parties représentatives,",
              (sortie["diagnostic_classique"] or {}).get("parties", 0), "parties classiques")
        return
    # run
    if args.comps:
        ids = [x.strip() for x in args.comps.split(",") if x.strip()]
    elif args.classiques:
        ids = list(COMPOSITIONS_CLASSIQUES)
    else:
        ids = list(COMPOSITIONS_REPRESENTATIVES)
    inconnus = [x for x in ids if x not in PAR_ID]
    if inconnus:
        parser.error("Composition inconnue : " + ", ".join(inconnus))
    outdir = args.outdir or os.path.join(RESULTATS, args.mode)
    parties = args.parties or 5000
    for cid in ids:
        comp = PAR_ID[cid]
        politiques = politiques_pour(comp)
        if (args.voleur and args.voleur != "toutes" and len(politiques) > 1
                and args.voleur in politiques):
            politiques = [args.voleur]
        for politique in politiques:
            result = run_composition(comp, args.mode, parties, outdir, politique)
            summary = _summary(result["resultats"])
            print(f"{cid} [{politique}]: {parties} parties, graines {result['graines']['debut']}.."
                  f"{result['graines']['fin']}, victoires {summary['victoires']}", flush=True)


if __name__ == "__main__":
    main()
