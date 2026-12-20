"""Analyse le calibrage et la validation, et écrit le rapport de simulation.

Entrées : simulation/resultats/calibrage.json   (12 compositions représentatives,
          3 politiques du Voleur, 140 000 parties, graines base 20270210)
          simulation/resultats/validation.json  (mêmes compositions, nouveau jeu
          de graines base 20270320, 140 000 parties + 27 compositions
          classiques en diagnostic séparé, 135 000 parties)
          simulation/resultats/bareme_propose.json
          simulation/bareme_1.0.0.6_origine.json, bareme_1.0.0.6_refuse.json
Sorties : simulation/RAPPORT.md et simulation/resultats/rapport_final.json

Usage : python3 simulation/analyser.py
"""
import json
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTATS = os.path.join(ROOT, "simulation", "resultats")
BUCKET_COUPLE = "Amoureux (couple)"
BUCKET_ANGE = "Ange"
BUCKET_ANGE_ECHEC = "Ange (objectif manqué)"
BUCKET_TRANSFORME = "Loup-Garou (transformé)"
ZONE_MIN, ZONE_MAX = 0.70, 1.30
FAMILLES = ("base", "pacte", "solitaires")
ORDRE_ROLES = [
    "Villageois", "Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur", "Petite Fille",
    "Ancien", "Idiot du Village", "Renard", "Voleur", "Chien-Loup", "Enfant Sauvage",
    "Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups", "Joueur de flûte",
    "Loup-Garou Blanc", "Ange",
]


def fmt_pct(value):
    return f"{value:.2f} %".replace(".", ",")


def fmt_moy(value):
    return f"{value:+.3f}".replace(".", ",")


def fmt_int(value):
    return f"{int(value):,}".replace(",", " ")


def fmt_bar(bareme):
    return f"+{bareme[0]} / {bareme[1]}"


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def bucket_line(key, bp):
    """Couple (bonus, pénalité) appliqué à une clé de barème."""
    if key == BUCKET_COUPLE:
        return tuple(bp["couple"])
    if key == BUCKET_ANGE:
        return tuple(bp["ange"]["objectif"])
    if key == BUCKET_ANGE_ECHEC:
        return (bp["ange"]["victoire_converti"], bp["ange"]["objectif"][1])
    if key == BUCKET_TRANSFORME:
        return tuple(bp["loup_garou_transforme"])
    return tuple(bp["roles"].get(key, bp["defaut"]))


def bucket_points(key, n, w, bp):
    win, loss = bucket_line(key, bp)
    return w * win + (n - w) * loss


def merge_cross(dst, src):
    for role, cells in src.items():
        target = dst.setdefault(role, {})
        for key, cell in cells.items():
            add = target.setdefault(key, {"parties": 0, "victoires": 0})
            add["parties"] += cell["parties"]
            add["victoires"] += cell["victoires"]


def merge_buckets(dst, src):
    for key, cell in src.items():
        add = dst.setdefault(key, {"parties": 0, "victoires": 0})
        add["parties"] += cell["parties"]
        add["victoires"] += cell["victoires"]


def role_stats(croise, role, bp):
    """Statistiques d'un rôle distribué : parties, victoires, points, moyenne."""
    cells = croise.get(role, {})
    n = wins = points = 0
    for key, cell in cells.items():
        n += cell["parties"]
        wins += cell["victoires"]
        points += bucket_points(key, cell["parties"], cell["victoires"], bp)
    return {"parties": n, "victoires": wins,
            "taux_victoire": 100.0 * wins / n if n else 0.0,
            "points": points, "moyenne": points / n if n else 0.0}


def bucket_stats(buckets, key, bp):
    cell = buckets.get(key)
    if not cell or not cell["parties"]:
        return None
    pts = bucket_points(key, cell["parties"], cell["victoires"], bp)
    return {"parties": cell["parties"], "victoires": cell["victoires"],
            "taux_victoire": 100.0 * cell["victoires"] / cell["parties"],
            "moyenne": pts / cell["parties"], "points": pts}


def effective_label(role, bp):
    r = bp["roles"]
    t = bp["loup_garou_transforme"]
    a = bp["ange"]
    if role == "Chien-Loup":
        return (f"{fmt_bar(r['Chien-Loup'])} resté villageois ; {fmt_bar(t)} devenu Loup-Garou")
    if role == "Enfant Sauvage":
        return (f"{fmt_bar(r['Enfant Sauvage'])} non transformé ; {fmt_bar(t)} transformé")
    if role == "Voleur":
        return (f"{fmt_bar(r['Voleur'])} s'il garde sa carte ; barème de la carte prise "
                f"({fmt_bar(r['Loup-Garou'])} pour la carte Loup-Garou ; {fmt_bar(t)} s'il est "
                f"infecté après avoir gardé sa carte)")
    if role == "Ange":
        return (f"+{a['objectif'][0]} objectif ; +{a['victoire_converti']} / {a['objectif'][1]} "
                f"après transformation")
    return fmt_bar(r.get(role, bp["defaut"]))


def zone_text(moyenne):
    if ZONE_MIN <= moyenne <= ZONE_MAX:
        return "oui"
    return "non (" + ("trop bas" if moyenne < ZONE_MIN else "trop haut") + ")"


# ---------------------------------------------------------------------------
# Simulation simplifiée de classement (effet du +30 des amoureux)
# ---------------------------------------------------------------------------

def simuler_classement(bp, gv, groupes=12000, joueurs=6, parties=20, graine=20261220):
    """Simule des classements de groupes avec les fréquences mesurées.

    Chaque partie d'un joueur tire une ligne de barème et un résultat selon
    les fréquences de validation. On compare le classement avec le couple à
    +30/0, avec un couple à +10/0 et sans gain de couple, pour mesurer
    l'effet du +30 sur la tête du classement.
    """
    rng = random.Random(graine)
    buckets = gv["roles_finaux_bareme"]
    total = sum(b["parties"] for b in buckets.values())
    cles, poids, gains, pertes, taux = [], [], [], [], []
    for key, stat in buckets.items():
        if not stat["parties"]:
            continue
        win, loss = bucket_line(key, bp)
        cles.append(key)
        poids.append(stat["parties"] / total)
        gains.append(win)
        pertes.append(loss)
        taux.append(stat["taux_victoire"] / 100.0)
    couple_index = cles.index(BUCKET_COUPLE)

    def points_du_tirage(index):
        win = rng.random() < taux[index]
        pts = gains[index] if win else pertes[index]
        est_couple = (index == couple_index and win)
        return pts, est_couple

    def gagnant(scores):
        return max(range(len(scores)), key=lambda i: (scores[i], -i))

    stats = {"groupes": groupes, "joueurs": joueurs, "parties": parties,
             "tete_avec_plus_30": 0, "tete_change_sans_couple": 0,
             "tete_change_couple_10": 0, "tete_change_si_pas_de_30": 0,
             "tete_points_plus_30_moyens": 0.0, "tete_score_moyen": 0.0,
             "part_points_couple": 0.0}
    total_points = 0
    total_couple = 0
    for _ in range(groupes):
        scores = [0] * joueurs
        scores10 = [0] * joueurs
        sans = [0] * joueurs
        a30 = [False] * joueurs
        for j in range(joueurs):
            tirages = rng.choices(range(len(cles)), cum_weights=None, weights=poids, k=parties)
            for index in tirages:
                pts, est_couple = points_du_tirage(index)
                scores[j] += pts
                sans[j] += 0 if est_couple else pts
                if est_couple:
                    a30[j] = True
                    scores10[j] += 10
                else:
                    scores10[j] += pts
                total_points += pts
                if est_couple:
                    total_couple += pts
        g = gagnant(scores)
        g_sans = gagnant(sans)
        g10 = gagnant(scores10)
        stats["tete_avec_plus_30"] += int(a30[g])
        stats["tete_change_sans_couple"] += int(g_sans != g)
        stats["tete_change_couple_10"] += int(g10 != g)
        stats["tete_points_plus_30_moyens"] += 30 if a30[g] else 0
        stats["tete_score_moyen"] += scores[g]
    stats["part_tete_avec_plus_30"] = round(100.0 * stats["tete_avec_plus_30"] / groupes, 2)
    stats["part_tete_change_sans_couple"] = round(100.0 * stats["tete_change_sans_couple"] / groupes, 2)
    stats["part_tete_change_couple_10"] = round(100.0 * stats["tete_change_couple_10"] / groupes, 2)
    stats["tete_score_moyen"] = round(stats["tete_score_moyen"] / groupes, 2)
    stats["part_points_couple"] = round(100.0 * total_couple / total_points, 2) if total_points else 0.0
    stats["tete_points_plus_30_moyens"] = round(stats["tete_points_plus_30_moyens"] / groupes, 2)
    return stats


def main():
    with open(os.path.join(RESULTATS, "calibrage.json"), "r", encoding="utf-8") as f:
        calibrage = json.load(f)
    with open(os.path.join(RESULTATS, "validation.json"), "r", encoding="utf-8") as f:
        validation = json.load(f)
    with open(os.path.join(RESULTATS, "bareme_propose.json"), "r", encoding="utf-8") as f:
        bp = json.load(f)
    with open(os.path.join(ROOT, "simulation", "bareme_1.0.0.6_origine.json"), "r",
              encoding="utf-8") as f:
        origine = json.load(f)
    with open(os.path.join(ROOT, "simulation", "bareme_1.0.0.6_refuse.json"), "r",
              encoding="utf-8") as f:
        refuse = json.load(f)

    gc = calibrage["resume_global"]
    gv = validation["resume_global"]
    cout = calibrage["graines"]
    vout = validation["graines"]
    diag = validation.get("diagnostic_classique")

    # ------------------------------------------------------- agrégats par famille / comp
    fam_cross = {f: {} for f in FAMILLES}
    fam_buckets = {f: {} for f in FAMILLES}
    par_comp = {}
    classic_comps = []
    for comp in validation["compositions"]:
        res = comp["resume"]
        if comp["famille"] == "classique":
            classic_comps.append(comp)
            continue
        merge_cross(fam_cross[comp["famille"]], res["roles_initial_par_bareme"])
        merge_buckets(fam_buckets[comp["famille"]], res["roles_finaux_bareme"])
        entry = par_comp.setdefault(comp["id"], {
            "id": comp["id"], "famille": comp["famille"], "joueurs": comp["joueurs"],
            "description": comp["description"], "parties": 0, "cross": {}, "buckets": {}})
        entry["parties"] += res["parties"]
        merge_cross(entry["cross"], res["roles_initial_par_bareme"])
        merge_buckets(entry["buckets"], res["roles_finaux_bareme"])

    # ------------------------------------------------------- barèmes
    lignes_bareme = []
    for role in ORDRE_ROLES:
        proposé = bp["roles"][role]
        if role == "Chien-Loup":
            proposé_txt = f"{fmt_bar(proposé)} (reste villageois)"
        elif role == "Ange":
            proposé_txt = (f"{fmt_bar(bp['ange']['objectif'])} (objectif) ; +"
                           f"{bp['ange']['victoire_converti']} après transformation")
        else:
            proposé_txt = fmt_bar(proposé)
        lignes_bareme.append([
            role, fmt_bar(origine["roles"][role]), fmt_bar(refuse["roles"][role]), proposé_txt,
        ])
    lignes_bareme.append(["Loup-Garou (transformé)", "— (rôle final)",
                          "— (rôle final)", fmt_bar(bp["loup_garou_transforme"])])
    lignes_bareme.append(["Ange (après transformation, victoire)", "—", "—",
                          f"+{bp['ange']['victoire_converti']} (victoire) / "
                          f"{bp['ange']['objectif'][1]} (défaite)"])
    lignes_bareme.append(["Amoureux (couple)", fmt_bar(origine["couple"]),
                          fmt_bar(refuse["couple"]), fmt_bar(bp["couple"])])

    # ------------------------------------------------------- calibrage par groupe
    groupe_rows = []
    groupe_fam_rows = []
    for d in bp["groupes"]:
        refus = d.get("bareme_refuse")
        refus_txt = fmt_bar(refus) if refus else "—"
        if d["famille"] == "ange":
            groupe_rows.append([
                "Ange (toutes les parties où l'Ange est distribué)", d["parties"],
                fmt_pct(d["taux_victoire"]), "—", refus_txt,
                fmt_bar(d["nouveau_bareme"]) + f" ; +{bp['ange']['victoire_converti']} "
                f"si devient Villageois (victoire)", fmt_moy(d["moyenne_nouvelle_theorique"]),
                fmt_moy(d["ecart_a_plus_un"]),
            ])
            continue
        groupe_rows.append([
            d["groupe"], d["parties"], fmt_pct(d["taux_victoire"]),
            fmt_bar(d["ancien_bareme_origine"]) if d["groupe"] != "Loup-Garou (transformé : "
                    "changement de camp ou infection)" else "—",
            refus_txt, fmt_bar(d["nouveau_bareme"]),
            fmt_moy(d["moyenne_nouvelle_theorique"]), fmt_moy(d["ecart_a_plus_un"]),
        ])
        row = [d["groupe"]]
        for f in FAMILLES:
            v = d["moyenne_par_famille"].get(f)
            row.append(f"{fmt_pct(v['taux_victoire'])} → {fmt_moy(v['moyenne_nouvelle'])}"
                       if v and v["parties"] else "—")
        groupe_fam_rows.append(row)

    # ------------------------------------------------------- 19 rôles (validation)
    roles_rows = []
    roles_data = []
    croise_val = gv["roles_initial_par_bareme"]
    croise_cal = gc["roles_initial_par_bareme"]
    for role in ORDRE_ROLES:
        st = role_stats(croise_val, role, bp)
        st_cal = role_stats(croise_cal, role, bp)
        roles_rows.append([
            role, st["parties"], fmt_pct(st["taux_victoire"]), effective_label(role, bp),
            fmt_moy(st["moyenne"]), fmt_moy(st["moyenne"] - 1.0), zone_text(st["moyenne"]),
        ])
        fam_vals = {}
        for f in FAMILLES:
            fs = role_stats(fam_cross[f], role, bp)
            fam_vals[f] = fs if fs["parties"] else None
        roles_data.append({
            "role": role, "parties_validation": st["parties"],
            "taux_victoire_validation": round(st["taux_victoire"], 2),
            "bareme_effectif": effective_label(role, bp),
            "moyenne_validation": round(st["moyenne"], 3),
            "moyenne_calibrage": round(st_cal["moyenne"], 3),
            "par_famille": {f: ({"parties": v["parties"], "taux_victoire": round(v["taux_victoire"], 2),
                                 "moyenne": round(v["moyenne"], 3)} if v else None)
                            for f, v in fam_vals.items()},
            "hors_zone": not (ZONE_MIN <= st["moyenne"] <= ZONE_MAX),
        })

    fam_role_rows = []
    for role in ORDRE_ROLES:
        row = [role]
        for f in FAMILLES:
            fs = role_stats(fam_cross[f], role, bp)
            row.append(f"{fmt_pct(fs['taux_victoire'])} → {fmt_moy(fs['moyenne'])}"
                       if fs["parties"] else "—")
        fam_role_rows.append(row)

    # ------------------------------------------------------- par nombre de joueurs
    comps_tries = sorted(par_comp.values(), key=lambda e: (FAMILLES.index(e["famille"]), e["joueurs"]))

    def _pct1(value):
        return f"{value:.1f} %".replace(".", ",")

    def comp_cell(entry, role):
        st = role_stats(entry["cross"], role, bp)
        if not st["parties"]:
            return "—"
        return f"{fmt_moy(st['moyenne'])} ({_pct1(st['taux_victoire'])})"

    def comp_bucket_cell(entry, key):
        st = bucket_stats(entry["buckets"], key, bp)
        if not st:
            return "—"
        return f"{fmt_moy(st['moyenne'])} ({_pct1(st['taux_victoire'])})"

    def comp_p(cid, role):
        entry = par_comp.get(cid)
        if not entry:
            return 0.0
        return role_stats(entry["cross"], role, bp)["taux_victoire"]

    comp_village_rows = []
    comp_loup_rows = []
    for e in comps_tries:
        base = [f"`{e['id']}`", e["joueurs"], e["parties"]]
        comp_village_rows.append(base + [
            comp_cell(e, "Villageois"), comp_cell(e, "Voyante"), comp_cell(e, "Renard")])
        comp_loup_rows.append(base + [
            comp_cell(e, "Loup-Garou"), comp_cell(e, "Grand Méchant Loup"),
            comp_cell(e, "Infect Père des Loups"),
            comp_bucket_cell(e, BUCKET_TRANSFORME), comp_cell(e, "Joueur de flûte"),
            comp_cell(e, "Loup-Garou Blanc")])

    # ------------------------------------------------------- cohérence des loups
    coherence_wolf_rows = []
    for e in comps_tries:
        if e["famille"] != "pacte":
            continue
        row = [f"`{e['id']}`", e["joueurs"]]
        for role in ("Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups"):
            st = role_stats(e["cross"], role, bp)
            row.append(f"{fmt_pct(st['taux_victoire'])} → {fmt_moy(st['moyenne'])}")
        coherence_wolf_rows.append(row)

    # ------------------------------------------------------- Chien-Loup / Enfant Sauvage
    def transitions_role(croise, role):
        cells = croise.get(role, {})
        rows = []
        total_n = total_pts = total_w = 0
        for key in dict.fromkeys((role, "Chien-Loup", BUCKET_TRANSFORME, BUCKET_COUPLE)):
            cell = cells.get(key)
            if not cell or not cell["parties"]:
                continue
            pts = bucket_points(key, cell["parties"], cell["victoires"], bp)
            total_n += cell["parties"]; total_pts += pts; total_w += cell["victoires"]
            rows.append({"cle": key, "parties": cell["parties"], "victoires": cell["victoires"],
                         "taux_victoire": 100.0 * cell["victoires"] / cell["parties"],
                         "points": pts, "moyenne": pts / cell["parties"],
                         "bareme": fmt_bar(bucket_line(key, bp))})
        if len(cells) > 1 or True:
            # cellules éventuelles non listées (ne devrait pas arriver)
            for key, cell in cells.items():
                if key in (role, "Chien-Loup", BUCKET_TRANSFORME, BUCKET_COUPLE):
                    continue
                pts = bucket_points(key, cell["parties"], cell["victoires"], bp)
                total_n += cell["parties"]; total_pts += pts; total_w += cell["victoires"]
                rows.append({"cle": key, "parties": cell["parties"], "victoires": cell["victoires"],
                             "taux_victoire": 100.0 * cell["victoires"] / cell["parties"],
                             "points": pts, "moyenne": pts / cell["parties"],
                             "bareme": fmt_bar(bucket_line(key, bp))})
        return rows, {"parties": total_n, "victoires": total_w,
                      "taux_victoire": 100.0 * total_w / total_n if total_n else 0.0,
                      "moyenne": total_pts / total_n if total_n else 0.0}

    noms_branche = {
        "Chien-Loup": {"Chien-Loup": "resté villageois (a choisi village)",
                       BUCKET_TRANSFORME: "devenu Loup-Garou (a choisi loup)",
                       BUCKET_COUPLE: "amoureux (barème du couple)"},
        "Enfant Sauvage": {"Enfant Sauvage": "resté Enfant Sauvage (non transformé)",
                           BUCKET_TRANSFORME: "devenu Loup-Garou (modèle éliminé)",
                           BUCKET_COUPLE: "amoureux (barème du couple)"},
    }
    transition_data = {}
    transition_rows = []
    for role in ("Chien-Loup", "Enfant Sauvage"):
        for source_nom, croise in (("Calibrage", croise_cal), ("Validation", croise_val)):
            rows, total = transitions_role(croise, role)
            if source_nom == "Validation":
                transition_data[role] = {"branches": rows, "total": total}
            for r in rows:
                transition_rows.append([
                    source_nom, role, noms_branche[role].get(r["cle"], r["cle"]), r["parties"],
                    fmt_pct(r["taux_victoire"]), r["bareme"], fmt_moy(r["moyenne"]),
                ])
            transition_rows.append([
                source_nom, role, "**total du rôle tiré au sort**", total["parties"],
                fmt_pct(total["taux_victoire"]), "—", fmt_moy(total["moyenne"]),
            ])
    transition_fam_rows = []
    for role in ("Chien-Loup", "Enfant Sauvage"):
        for f in FAMILLES:
            if not fam_cross[f].get(role):
                continue
            rows, total = transitions_role(fam_cross[f], role)
            for r in rows:
                transition_fam_rows.append([
                    role, f, noms_branche[role].get(r["cle"], r["cle"]), r["parties"],
                    fmt_pct(r["taux_victoire"]), fmt_moy(r["moyenne"]),
                ])
            transition_fam_rows.append([role, f, "**total**", total["parties"],
                                        fmt_pct(total["taux_victoire"]), fmt_moy(total["moyenne"])])

    # ------------------------------------------------------- Ange
    ange_detail = {}
    for nom, croise in (("calibrage", croise_cal), ("validation", croise_val)):
        cells = croise.get("Ange", {})
        obj = cells.get(BUCKET_ANGE, {"parties": 0, "victoires": 0})
        ech = cells.get(BUCKET_ANGE_ECHEC, {"parties": 0, "victoires": 0})
        cpl = cells.get(BUCKET_COUPLE, {"parties": 0, "victoires": 0})
        n = obj["parties"] + ech["parties"] + cpl["parties"]
        pts = (bucket_points(BUCKET_ANGE, obj["parties"], obj["victoires"], bp)
               + bucket_points(BUCKET_ANGE_ECHEC, ech["parties"], ech["victoires"], bp)
               + bucket_points(BUCKET_COUPLE, cpl["parties"], cpl["victoires"], bp))
        wins = obj["victoires"] + ech["victoires"] + cpl["victoires"]
        ange_detail[nom] = {
            "n": n, "wins": wins, "taux_victoire": 100.0 * wins / n if n else 0.0,
            "objectif_n": obj["parties"], "objectif_p": 100.0 * obj["parties"] / n if n else 0.0,
            "echec_n": ech["parties"],
            "echec_taux": 100.0 * ech["victoires"] / ech["parties"] if ech["parties"] else 0.0,
            "echec_moyenne": bucket_points(BUCKET_ANGE_ECHEC, ech["parties"], ech["victoires"], bp)
            / ech["parties"] if ech["parties"] else 0.0,
            "couple_n": cpl["parties"],
            "couple_moyenne": bucket_points(BUCKET_COUPLE, cpl["parties"], cpl["victoires"], bp)
            / cpl["parties"] if cpl["parties"] else 0.0,
            "moyenne": pts / n if n else 0.0,
        }
    ange_rows = []
    for nom in ("calibrage", "validation"):
        a = ange_detail[nom]
        ange_rows.append([
            nom, a["n"], a["objectif_n"], fmt_pct(a["objectif_p"]),
            f"+{bp['ange']['objectif'][0]}",
            a["echec_n"], fmt_pct(a["echec_taux"]), fmt_moy(a["echec_moyenne"]),
            a["couple_n"], fmt_moy(a["couple_moyenne"]), fmt_moy(a["moyenne"]),
        ])

    # ------------------------------------------------------- Voleur
    voleur_rows = []
    voleur_data = {}
    for politique, resume_p in list(validation["par_politique"].items()):
        croise_p = resume_p["roles_initial_par_bareme"].get("Voleur", {})
        st = role_stats(resume_p["roles_initial_par_bareme"], "Voleur", bp)
        garde = croise_p.get("Voleur", {"parties": 0, "victoires": 0})
        lg = croise_p.get("Loup-Garou", {"parties": 0, "victoires": 0})
        nb_garde = garde["parties"]
        nb_echange = st["parties"] - nb_garde
        voleur_rows.append([
            politique, st["parties"], fmt_pct(100.0 * nb_garde / st["parties"]) if st["parties"] else "—",
            fmt_pct(100.0 * nb_echange / st["parties"]) if st["parties"] else "—",
            fmt_pct(st["taux_victoire"]), fmt_moy(st["moyenne"]),
            nb_garde, fmt_pct(100.0 * garde["victoires"] / nb_garde) if nb_garde else "—",
            fmt_moy(bucket_points("Voleur", nb_garde, garde["victoires"], bp) / nb_garde)
            if nb_garde else "—",
        ])
        voleur_data[politique] = {"parties": st["parties"], "taux_victoire": st["taux_victoire"],
                                  "moyenne": st["moyenne"], "garde": nb_garde,
                                  "garde_taux": 100.0 * garde["victoires"] / nb_garde if nb_garde else 0.0,
                                  "garde_moyenne": (bucket_points("Voleur", nb_garde, garde["victoires"], bp)
                                                    / nb_garde) if nb_garde else 0.0,
                                  "loup_garou_n": lg["parties"]}
    st_voleur = role_stats(croise_val, "Voleur", bp)
    voleur_pool = {"parties": st_voleur["parties"], "taux_victoire": st_voleur["taux_victoire"],
                   "moyenne": st_voleur["moyenne"]}
    voleur_garde = croise_val.get("Voleur", {}).get("Voleur", {"parties": 0, "victoires": 0})
    voleur_lg = croise_val.get("Voleur", {}).get("Loup-Garou", {"parties": 0, "victoires": 0})
    voleur_card_rows = []
    for key, cell in sorted(croise_val.get("Voleur", {}).items(), key=lambda kv: -kv[1]["parties"]):
        if key == "Voleur":
            label = "garde sa carte"
        elif key == BUCKET_COUPLE:
            label = "amoureux (barème du couple)"
        elif key == "Loup-Garou":
            label = "Loup-Garou (carte Loup-Garou prise)"
        elif key == BUCKET_TRANSFORME:
            label = "Loup-Garou (transformé : Voleur resté Voleur puis infecté)"
        else:
            label = key
        voleur_card_rows.append([
            label, cell["parties"], fmt_pct(100.0 * cell["victoires"] / cell["parties"]),
            fmt_bar(bucket_line(key, bp)), fmt_moy(bucket_points(key, cell["parties"],
                                                                 cell["victoires"], bp)
                                                   / cell["parties"]),
        ])

    # ------------------------------------------------------- Amoureux
    amour_rows = []
    amour_data = {}
    for nom, resume in (("calibrage", gc), ("validation", gv)):
        for categorie, s in resume.get("amoureux_types", {}).items():
            amour_rows.append([
                nom, categorie, s["parties"], fmt_pct(s["taux_victoire"]),
                s["gains_plus_30"], fmt_pct(s["frequence_plus_30"]),
                fmt_moy(s["points_moyens"]), s["victoires_objectif_solitaire"],
            ])
            if nom == "validation":
                amour_data[categorie] = s
    bucket_couple = bucket_stats(gv["roles_finaux_bareme"], BUCKET_COUPLE, bp)
    p_couple = gv["roles_finaux_bareme"][BUCKET_COUPLE]["taux_victoire"] / 100.0
    var_couple = p_couple * (1 - p_couple) * bp["couple"][0] ** 2
    total_points_val = sum(
        bucket_points(key, s["parties"], s["victoires"], bp)
        for key, s in gv["roles_finaux_bareme"].items())
    couple_points_val = bucket_points(BUCKET_COUPLE, gv["roles_finaux_bareme"][BUCKET_COUPLE]["parties"],
                                      gv["roles_finaux_bareme"][BUCKET_COUPLE]["victoires"], bp)
    part_points_couple = 100.0 * couple_points_val / total_points_val if total_points_val else 0.0
    # Écart-type des lignes ordinaires (pour comparer la variance du couple)
    ecarts_types = {}
    for cle in ("Villageois", "Voyante", "Renard", "Loup-Garou", "Joueur de flûte",
                "Loup-Garou Blanc"):
        b = bucket_stats(gv["roles_finaux_bareme"], cle, bp)
        if b:
            win, loss = bucket_line(cle, bp)
            p = b["taux_victoire"] / 100.0
            ecarts_types[cle] = (p * (1 - p)) ** 0.5 * (win - loss)
    classement = simuler_classement(bp, gv)

    # ------------------------------------------------------- diagnostic classique
    classique_rows = []
    if diag:
        for comp in sorted(classic_comps, key=lambda c: c["joueurs"]):
            res = comp["resume"]
            def cells_of(role):
                cc = res["roles_initial_par_bareme"].get(role, {})
                st = role_stats(res["roles_initial_par_bareme"], role, bp)
                return st
            v = cells_of("Villageois")
            l = cells_of("Loup-Garou")
            if comp["id"] in ("classique_04", "classique_08", "classique_12", "classique_19",
                              "classique_30"):
                classique_rows.append([
                    f"`{comp['id']}`", comp["joueurs"], v["parties"],
                    fmt_moy(v["moyenne"]), fmt_moy(l["moyenne"]),
                ])
    classic_data = None
    if diag:
        c_cross = {}
        for comp in classic_comps:
            merge_cross(c_cross, comp["resume"]["roles_initial_par_bareme"])
        cv = role_stats(c_cross, "Villageois", bp)
        cl = role_stats(c_cross, "Loup-Garou", bp)
        classic_data = {"parties": diag["parties"], "compositions": len(classic_comps),
                        "villageois": cv, "loup_garou": cl}

    # ------------------------------------------------------- proposition par famille
    prop_fam_rows = []
    noms_lignes = [d["groupe"] for d in bp["groupes"] if d["famille"] == "village_loup"]
    for nom in noms_lignes:
        row = [nom]
        for f in FAMILLES:
            v = bp["proposition_par_famille"].get(f, {}).get(nom)
            if not v:
                row.append("—")
                continue
            row.append(f"{fmt_pct(v['taux_victoire'])} : {fmt_bar(v['bareme_famille'])} "
                       f"(compromis {fmt_bar(v['bareme_compromis'])})")
        prop_fam_rows.append(row)

    # ------------------------------------------------------- texte
    md = []
    A = md.append
    A("# Rapport de simulation et de barème (version officielle : 1.0.0.6)\n")
    A("Version officielle du jeu : **1.0.0.6**. Ce rapport décrit un changement en cours de "
      "développement dans la 1.0.0.6 : le barème des points. Aucun pouvoir de rôle n'a été "
      "modifié.\n")
    A("Le barème est calculé par `simulation/calibrer_bareme.py` à partir de "
      "`simulation/resultats/calibrage.json`, puis vérifié sur un nouveau jeu de graines par "
      "`simulation/analyser.py` à partir de `simulation/resultats/validation.json`.\n")

    A("## 1. Méthode et graines\n")
    A(f"- **Calibrage** : 12 compositions représentatives du jeu réel (`base_8`, `base_12`, "
      f"`base_16`, `base_20`, `base_26`, `base_30`, `pacte_15`, `pacte_19`, `pacte_24`, "
      f"`pacte_30`, `solitaires_12`, `solitaires_18`), 5 000 parties par série, "
      f"**{fmt_int(calibrage['resume_global']['parties'])} parties** au total. Graine de la partie i de la "
      f"composition n = **{cout['base']} + 100000 × n + i** (n = numéro dans "
      f"`simulation/resultats/compositions.json`, de 0 à 38).")
    A("- **Trois politiques du Voleur** quand la composition contient un Voleur (base_12 à "
      "base_30, pacte_19, pacte_24, pacte_30) : `echange` (toujours échanger, carte centrale au "
      "hasard), `garde` (toujours garder sa carte, sauf si les deux cartes centrales sont des "
      "Loups-Garous) et `aleatoire` (garder ou échanger au hasard, 50/50, sauf obligation). "
      "Les trois politiques utilisent les mêmes graines pour une même composition (comparaison "
      "appariée). `base_8`, `pacte_15`, `solitaires_12` et `solitaires_18` n'ont pas de Voleur "
      "et ne sont jouées qu'une fois.")
    A(f"- **Validation** : les mêmes 12 compositions et les mêmes politiques, avec un **nouveau "
      f"jeu de graines** : graine = **{vout['base']} + 100000 × n + i**, "
      f"**{fmt_int(validation['resume_global']['parties'])} parties**.")
    if diag:
        A(f"- **Diagnostic classique séparé** : les 27 compositions classiques (Villageois contre "
          f"Loups-Garous, 4 à 30 joueurs), 5 000 parties chacune, **{fmt_int(diag['parties'])} parties**, "
          f"mêmes graines de validation. Elles **ne servent pas** à fixer le barème principal ; "
          f"elles ne sont pas comptées dans les moyennes des 19 rôles ci-dessous.")
    A("- Bots inchangés : la vraie logique `game.Game` est utilisée ; les bots votent au hasard "
      "ou suivent l'accusation publique de la Voyante et du Renard (voir les limites).\n")

    A("## 2. Barèmes : origine, refusé, proposé\n")
    A(table(["Ligne", "Barème d'origine (1.0.0.6 publié)", "Barème refusé",
             "Barème proposé (1.0.0.6 en préparation)"], lignes_bareme))
    A("\n- **Barème d'origine** : `simulation/bareme_1.0.0.6_origine.json` (+5/-3 pour presque "
      "tous les rôles, couple +10/-2).")
    A("- **Barème refusé** : `simulation/bareme_1.0.0.6_refuse.json` (premier rééquilibrage : "
      "Villageois +8/-1, Loup-Garou +3/-5, Grand Méchant Loup et Infect +6/-1, Ange +1, "
      "Loup-Garou Blanc +9/0, Flûte +3/0, couple +30/0). Il mélangeait les 27 compositions "
      "classiques avec les compositions réelles, réglait l'Ange sur ses seules victoires et ne "
      "simulait jamais le Voleur qui garde sa carte.")
    A("- **Barème proposé** : calculé uniquement sur les 12 compositions représentatives "
      "(`simulation/bareme_1.0.0.6_reequilibre.json`, appliqué dans `statistics.py`).\n")

    A("## 3. Calibrage par groupe (12 compositions représentatives)\n")
    A(table(["Groupe", "Parties", "Taux victoire", "Origine", "Refusé", "Proposé",
             "Moyenne attendue", "Écart à +1"], groupe_rows))
    A("\nMoyenne attendue par famille de compositions (taux de victoire → moyenne avec le barème "
      "proposé) :\n")
    A(table(["Groupe", "base", "pacte", "solitaires"], groupe_fam_rows))
    A("\nL'Ange n'est distribué que dans les familles `pacte` et `solitaires` ; sa moyenne par "
      "famille est donnée en section 5.\n")
    A("### Ange\n")
    A(bp["ange_detail"]["note"])
    A(f"Mesures du calibrage : {bp['ange_detail']['parties_distribuees']} parties où l'Ange est "
      f"distribué, objectif réussi {bp['ange_detail']['parties_objectif_reussi']} fois "
      f"({fmt_pct(bp['ange_detail']['taux_objectif'])}), échec (devient Villageois ou est "
      f"infecté) {bp['ange_detail']['parties_echec']} fois avec {fmt_pct(bp['ange_detail']['taux_victoire_echec'])} "
      f"de victoires et une moyenne de {fmt_moy(bp['ange_detail']['moyenne_echec'])} ; "
      f"{bp['ange_detail']['parties_amoureux']} parties d'Ange amoureux (barème du couple). "
      f"Moyenne totale : {fmt_moy(bp['ange_detail']['moyenne_totale'])}.\n")
    A("Avec le barème refusé (+1 pour l'objectif, puis +8/-1 en devenant Villageois), l'Ange "
      "gagnait +1 en réussissant son objectif contre +8 en simple victoire de Villageois : "
      "réussir son objectif rapportait moins que devenir Villageois. C'est refusé.\n")
    A("### Amoureux (couple)\n")
    A(bp["couple_detail"]["note"])
    A(f"Fréquence des gains de +30 : {fmt_pct(bp['couple_detail']['frequence_gain_plus_30'])} "
      f"des parties jouées par un amoureux ; écart-type {bp['couple_detail']['ecart_type']:.2f} "
      f"(détail et effet sur le classement en section 11).\n")

    A("## 4. Résultats des 19 rôles (validation, nouveau jeu de graines)\n")
    A("Rôle tiré au sort : une ligne par joueur et par partie. « Barème effectif » rappelle les "
      "lignes qui s'appliquent selon l'issue. La zone visée est **+0,70 à +1,30 point par "
      "partie**.\n")
    A(table(["Rôle", "Parties distribuées", "Taux de victoire", "Barème effectif",
             "Points moyens", "Écart à +1", "Dans la zone 0,70–1,30 ?"], roles_rows))
    A("")
    hors_zone = [r for r in roles_data if r["hors_zone"]]
    if hors_zone:
        A("**Rôles hors de la zone :**\n")
        for r in hors_zone:
            fam = ", ".join(f"{f} {fmt_moy(r['par_famille'][f]['moyenne'])}"
                            for f in FAMILLES if r["par_famille"].get(f))
            A(f"- **{r['role']}** : {fmt_moy(r['moyenne_validation'])} par partie (moyennes par "
              f"famille : {fam}).")
        ligne_loups = fmt_bar(bp["roles"]["Loup-Garou"])
        pooled_wolf = 0.0
        for d in bp["groupes"]:
            if "Loup-Garou" in d["cles"] and "Grand Méchant Loup" in d["cles"]:
                pooled_wolf = d["taux_victoire"]
        par_role_val = {r["role"]: r for r in roles_data}
        lg = par_role_val.get("Loup-Garou", {})
        A(f"- Explication : les trois loups de la meute partagent volontairement le même barème "
          f"({ligne_loups}, taux de victoire regroupé {fmt_pct(pooled_wolf)}) pour qu'un loup plus "
          f"puissant ne soit pas mieux payé que le Loup-Garou ordinaire dans une même partie du "
          f"Pacte. Le Loup-Garou distribué apparaît aussi dans les compositions `base` (où les "
          f"loups gagnent souvent) et `solitaires` (où ils gagnent rarement), alors que le Grand "
          f"Méchant Loup et l'Infect Père des Loups n'existent que dans les compositions du Pacte. "
          f"Avec un barème unique par rôle, impossible de mettre les trois à +1 : {ligne_loups} "
          f"est le couple qui rapproche le groupe de +1 tout en gardant les trois loups positifs "
          f"(le Loup-Garou distribué ressort à {fmt_moy(lg.get('moyenne_validation', 0.0))}, "
          f"dans la zone). Voir la section 13 pour les écarts chiffrés et la proposition alternative.")
        A("")
    A("Aucun rôle ne reste systématiquement négatif sur l'ensemble des 12 compositions "
      "représentatives. Par famille, les loups restent légèrement négatifs dans `solitaires` "
      "et dans `pacte_15` et `pacte_19` (Loup-Garou distribué) : voir le tableau de la section 6, "
      "c'est la conséquence chiffrée du barème unique (section 13).\n")

    A("## 5. Résultats par famille de compositions (validation)\n")
    A("Chaque cellule : taux de victoire → points moyens par partie.\n")
    A(table(["Rôle", "base (6 compositions)", "pacte (4 compositions)",
             "solitaires (2 compositions)"], fam_role_rows))
    A("")

    A("## 6. Résultats par nombre de joueurs (validation, moyennes par partie et taux de victoire)\n")
    A("Chaque cellule : moyenne (taux de victoire). Les séries d'une même composition sont "
      "regroupées (trois politiques du Voleur, ou une seule sans Voleur).\n")
    A("### Rôles du village\n")
    A(table(["Composition", "Joueurs", "Parties", "Villageois", "Voyante", "Renard (groupe)"],
            comp_village_rows))
    A("\n### Loups-Garous, transformés et solitaires\n")
    A(table(["Composition", "Joueurs", "Parties", "Loup-Garou", "Grand Méchant Loup",
             "Infect Père des Loups", "Loup-Garou (transformé)", "Joueur de flûte",
             "Loup-Garou Blanc"], comp_loup_rows))
    A("")

    A("## 7. Cohérence dans une même partie\n")
    A("### Loup-Garou, Grand Méchant Loup et Infect Père des Loups\n")
    A(f"Les trois loups de la meute partagent la **même ligne** ({fmt_bar(bp['roles']['Loup-Garou'])}), "
      f"calculée sur leur taux de victoire regroupé ({fmt_pct(pooled_wolf)} sur les 12 "
      "compositions). Dans une même partie du Pacte, les trois ont le même taux de victoire et "
      "reçoivent donc exactement les mêmes points : aucun loup plus puissant n'est mieux payé "
      "que le Loup-Garou ordinaire.\n")
    A(table(["Composition du Pacte", "Joueurs", "Loup-Garou", "Grand Méchant Loup",
             "Infect Père des Loups"], coherence_wolf_rows))
    A("\nConséquence du barème unique : sur l'ensemble des 12 compositions, le Loup-Garou "
      f"distribué sort à {fmt_moy(lg.get('moyenne_validation', 0.0))}, dans la zone +0,70 à +1,30, "
      "tandis que le Grand Méchant Loup et l'Infect Père des Loups restent positifs mais bas "
      f"({fmt_moy(par_role_val.get('Grand Méchant Loup', {}).get('moyenne_validation', 0.0))} et "
      f"{fmt_moy(par_role_val.get('Infect Père des Loups', {}).get('moyenne_validation', 0.0))}) : "
      "ils ne sortent que dans les compositions du Pacte, où les loups gagnent moins souvent. "
      "C'est un compromis assumé, détaillé en section 13.\n")
    A(f"### Loup-Garou (transformé)\n")
    A(f"Les joueurs devenus Loup-Garou par changement de camp ou infection (Chien-Loup ou "
      f"Enfant Sauvage transformé, joueur infecté) suivent une ligne distincte "
      f"**{fmt_bar(bp['loup_garou_transforme'])}** ; le Voleur qui prend la carte Loup-Garou suit "
      f"la ligne Loup-Garou {fmt_bar(bp['roles']['Loup-Garou'])}, comme un Loup-Garou distribué. "
      f"La ligne Loup-Garou (transformé) est plus favorable que la ligne Loup-Garou parce que le "
      f"taux de victoire d'un transformé est bien plus bas ({fmt_pct(bucket_stats(gv['roles_finaux_bareme'], BUCKET_TRANSFORME, bp)['taux_victoire'])} contre "
      f"{fmt_pct(bucket_stats(gv['roles_finaux_bareme'], 'Loup-Garou', bp)['taux_victoire'])}). "
      f"Conséquence dans une même partie du Pacte : un transformé et un Loup-Garou qui gagnent "
      f"ensemble touchent respectivement +{bp['loup_garou_transforme'][0]} et "
      f"+{bp['roles']['Loup-Garou'][0]}. C'est le barème distinct demandé pour les changements de "
      f"camp, qui permet au Chien-Loup et à l'Enfant Sauvage de finir proches de +1.\n")
    A("### Villageois et rôles spéciaux du Village\n")
    A("Aucun rôle spécial du village n'a un barème plus favorable que le Villageois : "
      f"Villageois {fmt_bar(bp['roles']['Villageois'])} ; Renard, Idiot du Village, Petite Fille "
      f"et Ancien {fmt_bar(bp['roles']['Renard'])} ; Voyante, Sorcière, Chasseur, Cupidon et "
      f"Salvateur {fmt_bar(bp['roles']['Voyante'])}. Les lignes sont calculées sur les mêmes 12 "
      "compositions, par groupe de taux de victoire proches (écart inférieur à 3 points de "
      "pourcentage à l'intérieur d'un groupe). Dans une même composition, les écarts de points "
      "entre ces rôles viennent uniquement de leur taux de victoire mesuré, pas de leur "
      "composition d'origine.\n")

    A("## 8. Chien-Loup et Enfant Sauvage\n")
    A("Un joueur devenu Loup-Garou par changement de camp ou infection (Chien-Loup ou Enfant "
      "Sauvage transformé, joueur infecté) suit un barème distinct : "
      f"**{fmt_bar(bp['loup_garou_transforme'])}**. Un Chien-Loup resté villageois suit sa "
      f"ligne {fmt_bar(bp['roles']['Chien-Loup'])} ; un Enfant Sauvage non transformé suit "
      f"{fmt_bar(bp['roles']['Enfant Sauvage'])}. Le Voleur qui prend la carte Loup-Garou suit "
      f"la ligne Loup-Garou {fmt_bar(bp['roles']['Loup-Garou'])}.\n")
    A(table(["Source", "Rôle", "Issue", "Parties", "Taux de victoire", "Barème",
             "Points moyens"], transition_rows))
    A("\nPar famille de compositions (validation) :\n")
    A(table(["Rôle", "Famille", "Issue", "Parties", "Taux de victoire", "Points moyens"],
            transition_fam_rows))
    A("")

    A("## 9. Ange\n")
    gain_ange = bp["ange"]["objectif"][0]
    malus_ange = bp["ange"]["echec_penalite"]
    A("L'Ange est calibré sur **toutes** les parties où l'Ange est distribué, pas seulement ses "
      f"victoires. La ligne Ange s'applique à toute la partie : +{gain_ange} s'il réussit son "
      f"objectif (éliminé au 1er tour), {malus_ange} s'il échoue ; s'il devient Villageois (ou est "
      f"infecté), une victoire de son camp rapporte +{bp['ange']['victoire_converti']} (bonus du "
      f"Villageois) et une défaite {malus_ange}.\n")
    A(table(["Source", "Parties avec Ange", "Objectif réussi", "% objectif", "Gain objectif",
             "Échec (devient Villageois)", "Taux victoire après échec", "Moyenne après échec",
             "Ange amoureux", "Moyenne amoureux", "Moyenne totale"], ange_rows))
    A(f"\nRéussir son objectif rapporte +{gain_ange}, contre +{bp['ange']['victoire_converti']} "
      f"pour une victoire de Villageois (et {malus_ange} en cas de défaite) : c'est nettement "
      "plus que devenir Villageois. La moyenne totale de l'Ange est proche de +1.\n")

    A("## 10. Voleur\n")
    A("Trois comportements du Voleur sont simulés (validation, séries séparées) :\n")
    A(table(["Politique du Voleur", "Parties avec Voleur", "% garde sa carte", "% échange",
             "Taux de victoire", "Points moyens", "Garde sa carte : parties", "Garde : taux de "
             "victoire", "Garde : points moyens"], voleur_rows))
    A(f"\nEnsemble des trois politiques : {voleur_pool['parties']} parties avec un Voleur, taux "
      f"de victoire {fmt_pct(voleur_pool['taux_victoire'])}, moyenne "
      f"{fmt_moy(voleur_pool['moyenne'])}. Le barème du Voleur qui garde sa carte "
      f"({fmt_bar(bp['roles']['Voleur'])}) repose sur {voleur_garde['parties']} parties simulées "
      f"où il garde sa carte (taux de victoire {fmt_pct(100.0 * voleur_garde['victoires'] / voleur_garde['parties'] if voleur_garde['parties'] else 0)}). "
      f"Quand il échange, il suit le barème de la carte prise : la carte Loup-Garou donne la "
      f"ligne Loup-Garou {fmt_bar(bp['roles']['Loup-Garou'])} ({fmt_int(voleur_lg['parties'])} parties, "
      f"taux de victoire {fmt_pct(100.0 * voleur_lg['victoires'] / voleur_lg['parties']) if voleur_lg['parties'] else '—'}). "
      f"S'il garde sa carte de Voleur puis est infecté par l'Infect Père des Loups, il suit la "
      f"ligne Loup-Garou (transformé).\n")
    A("Détail des issues du Voleur (trois politiques regroupées, validation) :\n")
    A(table(["Issue", "Parties", "Taux de victoire", "Barème appliqué", "Points moyens"],
            voleur_card_rows))
    A("")

    A("## 11. Amoureux\n")
    A("Le barème du couple est +30 / 0 : un amoureux gagne +30 si le couple gagne, 0 sinon. "
      "Un rôle solitaire amoureux qui gagne avec son propre objectif garde son propre barème "
      "(il n'est pas compté dans les gains de +30).\n")
    A(table(["Source", "Type d'amoureux", "Parties jouées (2 par couple)", "Taux de victoire",
             "Gains de +30", "Fréquence des +30", "Points moyens", "Victoires objectif solitaire"],
            amour_rows))
    A(f"\n- **Moyenne** du barème du couple : {fmt_moy(bucket_couple['moyenne'])} par partie "
      f"(taux de victoire {fmt_pct(bucket_couple['taux_victoire'])}, plafond +30 oblige).")
    A(f"- **Fréquence des gains de +30** : {fmt_pct(p_couple * 100)} des parties jouées par un "
      f"amoureux (soit environ {str(round(100.0 * couple_points_val / total_points_val if total_points_val else 0, 1)).replace('.', ',')} % "
      f"des points distribués au total, pour {str(round(100.0 * gv['roles_finaux_bareme'][BUCKET_COUPLE]['parties'] / sum(s['parties'] for s in gv['roles_finaux_bareme'].values()), 1)).replace('.', ',')} % "
      f"des lignes jouées).")
    A(f"- **Variance** : écart-type {var_couple ** 0.5:.2f} pour le couple (gain +30 ou 0), "
      f"contre {', '.join(f'{k} {v:.2f}' for k, v in ecarts_types.items())} pour les lignes "
      f"ordinaires. Le +30 est un gain rare et élevé : c'est le prix à payer pour approcher "
      f"+1 avec un taux de victoire de {fmt_pct(p_couple * 100)} ; sans lui (barème 0/0) le "
      f"couple vaudrait 0 point.")
    A(f"- **Effet sur le classement** (simulation simplifiée : {classement['groupes']} groupes de "
      f"{classement['joueurs']} joueurs, {classement['parties']} parties chacun, tirages selon "
      f"les fréquences mesurées en validation) : la tête du classement a au moins un gain de +30 "
      f"dans {fmt_pct(classement['part_tete_avec_plus_30'])} des groupes ; retirer les gains du "
      f"couple changerait le premier dans {fmt_pct(classement['part_tete_change_sans_couple'])} "
      f"des groupes ; les ramener à +10 changerait le premier dans "
      f"{fmt_pct(classement['part_tete_change_couple_10'])} des groupes. Le gain de +30 reste "
      f"donc un événement rare qui pèse sur le classement. **Le +30 / 0 est conservé** : c'est "
      f"le seul moyen, avec un plafond à +30, d'approcher +1 pour un amoureux (moyenne "
      f"{fmt_moy(bucket_couple['moyenne'])} ; sans gain, 0 point) ; son écart-type "
      f"({var_couple ** 0.5:.2f}) reste du même ordre que celui de la ligne Villageois ; il ne "
      f"domine pas le classement (pas de gain de +30 chez la tête dans "
      f"{fmt_pct(100 - classement['part_tete_avec_plus_30'])} des groupes) et il est symétrique "
      f"pour les deux amoureux. Un montant plus faible (par exemple +10) réduirait l'effet sur "
      f"le classement mais éloignerait la moyenne de +1.\n")

    A("## 12. Diagnostic classique séparé (non utilisé pour le barème)\n")
    if classic_data:
        A(f"{fmt_int(classic_data['parties'])} parties ({classic_data['compositions']} compositions "
          f"classiques, 5 000 chacune). Avec le barème proposé, le Villageois distribué y marque "
          f"{fmt_moy(classic_data['villageois']['moyenne'])} (taux de victoire "
          f"{fmt_pct(classic_data['villageois']['taux_victoire'])}) et le Loup-Garou distribué "
          f"{fmt_moy(classic_data['loup_garou']['moyenne'])} (taux de victoire "
          f"{fmt_pct(classic_data['loup_garou']['taux_victoire'])}). Ces compositions ne "
          f"contiennent aucun pouvoir : elles montrent surtout que le barème unique ne peut pas "
          f"être juste à la fois dans le jeu classique et dans le jeu réel.\n")
        A(table(["Composition classique", "Joueurs", "Parties avec Villageois",
                 "Moyenne Villageois", "Moyenne Loup-Garou"], classique_rows))
        A("")

    A("## 13. Un barème unique ne peut pas équilibrer toutes les tailles de partie\n")
    A("Les taux de victoire dépendent fortement de la famille de compositions et du nombre de "
      f"joueurs : par exemple le Loup-Garou distribué gagne {fmt_pct(comp_p('base_8', 'Loup-Garou'))} "
      f"en `base_8`, {fmt_pct(comp_p('base_30', 'Loup-Garou'))} en `base_30`, "
      f"{fmt_pct(comp_p('pacte_15', 'Loup-Garou'))} en `pacte_15` et "
      f"{fmt_pct(comp_p('solitaires_12', 'Loup-Garou'))} en `solitaires_12` ; le Villageois gagne "
      f"{fmt_pct(comp_p('base_8', 'Villageois'))} en `base_8` et "
      f"{fmt_pct(comp_p('pacte_15', 'Villageois'))} en `pacte_15`. À taille presque égale, deux "
      "familles diffèrent donc autant qu'entre deux tailles : un barème par tranche de joueurs ne "
      "réglerait pas le problème. **Un barème unique par rôle ne peut pas mettre tous les rôles "
      "dans la zone +0,70 à +1,30 dans toutes les familles.** Le barème proposé est le compromis "
      "le moins mauvais sur les 12 compositions représentatives (chaque partie pèse pareil) ; ses "
      "écarts sont chiffrés aux sections 3, 4, 5 et 6. Les sections 5 et 6 montrent les familles "
      "où un rôle sort de la zone (notamment les loups en `base`, `pacte` et le Loup-Garou en "
      "`solitaires`).\n")
    A("**Proposition alternative (non appliquée dans la 1.0.0.6)** : un barème par famille de "
      "compositions. Calculé séparément sur chaque famille avec la même méthode, il donnerait :\n")
    A(table(["Groupe", "base", "pacte", "solitaires"], prop_fam_rows))
    A("\nCette piste demande de connaître la famille de la partie au moment de l'archivage "
      "(information absente des sauvegardes actuelles) ; elle n'est donc pas retenue pour "
      "l'instant. Le compromis proposé reste dans les limites fixées (+3 à +8 et -1 à -5 pour "
      "le village et les loups ; Ange : +12 à +30 et pénalité jusqu'à -10 ; autres solitaires : "
      "0 à -2 ; +30 maximum pour le couple).\n")

    A("## 14. Recalcul complet des points\n")
    A("À chaque changement de barème, `profiles._recalculate_points()` recalcule tous les points "
      "archivés (table `match_players`) avec `statistics.points_for` et le rôle d'origine lu dans "
      "`matches.details`. Comme l'historique, les fiches joueurs, les statistiques par rôle et "
      "par camp et les classements lisent tous `match_players`, aucun ancien point ne reste. Le "
      "recalcul est lancé à l'ouverture de la base et après la restauration d'une sauvegarde. "
      "Le test `tests/test_bareme.py::ArchivageTest::test_recalcul_complet_des_parties_archivees` "
      "crée des parties archivées avec d'anciens points et vérifie que l'historique, les "
      "statistiques des joueurs, les statistiques par rôle et les classements de groupe et "
      "global utilisent uniquement le nouveau barème, sans incohérence.\n")

    A("## 15. Limites\n")
    A("\n".join([
        "- Les bots ne parlent pas, ne se défendent pas, ne mentent pas et ne déduisent rien "
        "hors des accusations publiques de la Voyante et du Renard : dès qu'un informateur est "
        "démasqué, les loups le dévorent en priorité. Les taux de victoire mesurés dépendent "
        "donc fortement de ces conventions.",
        "- La Petite Fille ne joue pas son pouvoir d'espionnage (le jeu n'a pas de mécanique "
        "d'espionnage ; elle est choisie comme les autres par les loups).",
        "- Le Chasseur tire au hasard ; la Sorcière sauve toujours puis empoisonne au hasard ; "
        "l'Infect Père des Loups infecte dès que possible ; le Chien-Loup choisit 50/50 ; "
        "l'Enfant Sauvage choisit un modèle au hasard ; l'Ancien et l'Idiot du Village ne "
        "jouent aucune stratégie particulière.",
        "- Les compositions classiques (27 compositions, 135 000 parties) sont un diagnostic "
        "séparé : elles ne servent pas à fixer le barème.",
        "- La simulation de classement de la section 11 est un modèle simplifié (tirages "
        "indépendants selon les fréquences mesurées), pas une simulation complète de parties "
        "entre joueurs.",
        "- Les bots ne produisent jamais de partie sans survivant : la règle « Aucun » n'est "
        "vérifiée que par les tests.",
        "- Aucun test sur téléphone réel ni compilation d'APK n'a été fait dans cet "
        "environnement.",
        "- Les simulations ne remplacent pas des parties réelles entre joueurs : le barème est "
        "un point de départ à confirmer avec de vraies parties.",
    ]))
    A("")

    with open(os.path.join(ROOT, "simulation", "RAPPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    rapport = {
        "version_officielle": "1.0.0.6",
        "graines": {"calibrage": calibrage["graines"], "validation": validation["graines"]},
        "bareme_origine": origine, "bareme_refuse": refuse, "bareme_propose": bp,
        "roles_19": roles_data,
        "calibrage": {"parties": calibrage["resume_global"]["parties"],
                      "groupes": bp["groupes"], "ange": bp["ange_detail"],
                      "couple": bp["couple_detail"]},
        "validation": {"parties": validation["resume_global"]["parties"],
                       "par_politique": validation.get("par_politique"),
                       "diagnostic_classique": diag},
        "transitions": transition_data,
        "ange": ange_detail,
        "voleur": {"par_politique": voleur_data, "ensemble": voleur_pool},
        "amoureux": {"par_type": amour_data, "couple": bucket_couple,
                     "variance": var_couple, "ecarts_types": ecarts_types,
                     "part_points_pourcent": part_points_couple, "classement": classement},
        "proposition_par_famille": bp["proposition_par_famille"],
        "diagnostic_classique": classic_data,
    }
    with open(os.path.join(RESULTATS, "rapport_final.json"), "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=1, sort_keys=True)
    print("Écrit : simulation/RAPPORT.md et simulation/resultats/rapport_final.json")


if __name__ == "__main__":
    main()
