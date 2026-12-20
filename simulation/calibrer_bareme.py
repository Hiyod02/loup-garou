"""Calcule le barème proposé à partir du calibrage sur les compositions réelles.

Méthode
-------
- Source : simulation/resultats/calibrage.json, qui regroupe les 12 compositions
  représentatives du jeu réel (base_8, base_12, base_16, base_20, base_26,
  base_30, pacte_15, pacte_19, pacte_24, pacte_30, solitaires_12,
  solitaires_18) avec les trois politiques du Voleur (garder, échanger,
  aléatoire) quand la composition contient un Voleur. Les 27 compositions
  classiques ne servent jamais à fixer le barème principal.
- On mesure le taux de victoire p de chaque ligne de barème là où elle
  s'applique réellement (`roles_finaux_bareme`), hors joueurs amoureux
  (qui suivent le barème du couple).
- Les rôles d'un même groupe partagent le barème calculé sur leur taux de
  victoire regroupé (écarts trop faibles pour justifier des barèmes
  différents, et cohérence dans une même partie) :
    * Village, rôles du village à 31-33 %, rôles du village à 26-29 % ;
    * les trois loups de la meute (Loup-Garou, Grand Méchant Loup, Infect
      Père des Loups) partagent la même ligne : dans une partie du Pacte,
      ils ont le même taux de victoire (~23-27 %) ; un loup plus puissant ne
      doit donc pas recevoir un barème plus favorable que le Loup-Garou ;
    * Loup-Garou (transformé) : joueur devenu Loup-Garou en cours de partie
      (Chien-Loup, Enfant Sauvage, Voleur, infecté) ;
    * Chien-Loup resté villageois ; Enfant Sauvage non transformé ;
    * Voleur qui garde sa carte (mesuré avec les trois politiques).
- Groupe Village / Loups / transformés : pénalité D entre -1 et -5, bonus W
  entre +3 et +8. Solitaires : pénalité D parmi 0, -1 et -2, bonus W entre
  +1 et +30. Pour chaque groupe, on choisit le couple (W, D) entier qui
  rapproche le plus la moyenne p*W - (1-p)*D de +1. En cas d'égalité : le
  couple le plus proche du barème d'origine, puis le bonus le plus petit.
- Ange : calibré sur TOUTES les parties où l'Ange est distribué. La ligne
  Ange s'applique à toute la partie : +W s'il réussit son objectif, -D s'il
  échoue (devient Villageois ou est infecté). S'il devient Villageois, une
  victoire de son camp rapporte le bonus du Villageois (+6). W doit être au
  moins le double du bonus du Villageois (réussir son objectif rapporte
  nettement plus que devenir Villageois) ; parmi les couples qui donnent une
  moyenne à moins de 0,10 de +1, on garde celui de plus petite variance.
- Amoureux (couple) : p mesuré sur les joueurs amoureux (hors solitaires
  gagnant leur objectif) ; plafond +30.
- Rôle final inconnu : +5/-3 (inchangé).

Version officielle du jeu : 1.0.0.6 (le barème est un changement en cours de
développement, pas une nouvelle version).

Usage : python3 simulation/calibrer_bareme.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTATS = os.path.join(ROOT, "simulation", "resultats")
BUCKET_COUPLE = "Amoureux (couple)"
BUCKET_ANGe = "Ange"
BUCKET_ANGE_ECHEC = "Ange (objectif manqué)"
BUCKET_TRANSFORME = "Loup-Garou (transformé)"
FAMILLES = ("base", "pacte", "solitaires")

GROUPES = [
    ("Village (simple)", "village_loup", ["Villageois"]),
    ("Rôles du village : Voyante, Sorcière, Chasseur, Cupidon, Salvateur",
     "village_loup", ["Voyante", "Sorcière", "Chasseur", "Cupidon", "Salvateur"]),
    ("Rôles du village : Petite Fille, Ancien, Idiot du Village, Renard",
     "village_loup", ["Petite Fille", "Ancien", "Idiot du Village", "Renard"]),
    ("Loups-Garous (Loup-Garou, Grand Méchant Loup, Infect Père des Loups)",
     "village_loup", ["Loup-Garou", "Grand Méchant Loup", "Infect Père des Loups"]),
    ("Loup-Garou (transformé : changement de camp ou infection)", "village_loup",
     [BUCKET_TRANSFORME]),
    ("Chien-Loup resté villageois", "village_loup", ["Chien-Loup"]),
    ("Enfant Sauvage non transformé", "village_loup", ["Enfant Sauvage"]),
    ("Voleur qui garde sa carte", "village_loup", ["Voleur"]),
    ("Joueur de flûte", "solitaire", ["Joueur de flûte"]),
    ("Loup-Garou Blanc", "solitaire", ["Loup-Garou Blanc"]),
]
DEFAUT_TRANSFORME = (5, -3)


def choisir_bareme(p, famille, ancien):
    """Meilleur couple (bonus, pénalité négative) pour viser une moyenne de +1."""
    candidats = []
    if famille == "village_loup":
        for penalty in range(-1, -6, -1):
            for bonus in range(3, 9):
                candidats.append((bonus, penalty))
    else:
        for penalty in (0, -1, -2):
            for bonus in range(1, 31):
                candidats.append((bonus, penalty))

    def cle(couple):
        bonus, penalty = couple
        moyenne = p * bonus + (1 - p) * penalty
        return (round(abs(moyenne - 1.0), 9),
                abs(bonus - ancien[0]) + abs(penalty - ancien[1]),
                bonus, -penalty)

    return min(candidats, key=cle)


def moyenne(p, bareme):
    return p * bareme[0] + (1 - p) * bareme[1]


def calibrer_ange(croise, bonus_villageois):
    """Ligne Ange : objectif +W, échec -D, victoire après transformation +6."""
    cellules = croise.get("Ange", {})
    objectif = cellules.get("Ange", {"parties": 0, "victoires": 0})
    echec = cellules.get(BUCKET_ANGE_ECHEC, {"parties": 0, "victoires": 0})
    couple = cellules.get(BUCKET_COUPLE, {"parties": 0, "victoires": 0})
    n_obj = objectif["parties"]
    n_echec, g_echec = echec["parties"], echec["victoires"]
    n_couple, g_couple = couple["parties"], couple["victoires"]
    n_total = n_obj + n_echec + n_couple
    meilleurs = []
    for penalite in range(1, 11):
        for bonus in range(2 * bonus_villageois, 31):
            points = (n_obj * bonus + g_echec * bonus_villageois
                      - (n_echec - g_echec) * penalite + g_couple * 30)
            moyenne_ = points / n_total
            carre = (n_obj * bonus ** 2 + g_echec * bonus_villageois ** 2
                     + (n_echec - g_echec) * penalite ** 2
                     + g_couple * 900) / n_total
            variance = carre - moyenne_ ** 2
            meilleurs.append({"objectif": (bonus, -penalite),
                              "moyenne": moyenne_, "variance": variance,
                              "ecart": abs(moyenne_ - 1.0)})
    proches = [m for m in meilleurs if m["ecart"] <= 0.10]
    if proches:
        choix = min(proches, key=lambda m: (round(m["variance"], 9), m["ecart"],
                                            m["objectif"][1], m["objectif"][0]))
    else:
        choix = min(meilleurs, key=lambda m: (m["ecart"], m["variance"],
                                              m["objectif"][1], m["objectif"][0]))
    p_objectif = n_obj / n_total if n_total else 0.0
    p_echec = g_echec / n_echec if n_echec else 0.0
    moyenne_echec = ((g_echec * bonus_villageois + (n_echec - g_echec) * choix["objectif"][1])
                     / n_echec) if n_echec else 0.0
    return {
        "objectif": choix["objectif"],
        "victoire_converti": bonus_villageois,
        "parties_distribuees": n_total,
        "parties_objectif_reussi": n_obj,
        "taux_objectif": round(100 * p_objectif, 2),
        "parties_echec": n_echec,
        "victoires_echec": g_echec,
        "taux_victoire_echec": round(100 * p_echec, 2),
        "moyenne_echec": round(moyenne_echec, 3),
        "parties_amoureux": n_couple,
        "victoires_amoureux": g_couple,
        "moyenne_totale": round(choix["moyenne"], 3),
        "variance": round(choix["variance"], 3),
        "ecart_type": round(choix["variance"] ** 0.5, 3),
        "note": ("La ligne Ange (+%d / %d) s'applique à toute la partie : +%d si l'objectif "
                 "est réussi ; s'il devient Villageois : +%d en cas de victoire, %d en cas de "
                 "défaite. Réussir son objectif rapporte %d, contre %d pour une victoire de "
                 "Villageois." % (choix["objectif"][0], choix["objectif"][1],
                                  choix["objectif"][0], bonus_villageois,
                                  choix["objectif"][1], choix["objectif"][0],
                                  bonus_villageois)),
    }


def grouper_par_famille(calibrage):
    """Somme les compteurs de roles_finaux_bareme par famille de compositions."""
    familles = {}
    for comp in calibrage["compositions"]:
        if comp["famille"] == "classique":
            continue
        cible = familles.setdefault(comp["famille"], {})
        for cle, stat in comp["resume"]["roles_finaux_bareme"].items():
            add = cible.setdefault(cle, {"parties": 0, "victoires": 0})
            add["parties"] += stat["parties"]
            add["victoires"] += stat["victoires"]
    return familles


def main():
    with open(os.path.join(RESULTATS, "calibrage.json"), "r", encoding="utf-8") as f:
        calibrage = json.load(f)
    with open(os.path.join(ROOT, "simulation", "bareme_1.0.0.6_origine.json"), "r",
              encoding="utf-8") as f:
        origine = json.load(f)
    chemin_refuse = os.path.join(ROOT, "simulation", "bareme_1.0.0.6_refuse.json")
    refuse = None
    if os.path.isfile(chemin_refuse):
        with open(chemin_refuse, "r", encoding="utf-8") as f:
            refuse = json.load(f)

    resume = calibrage["resume_global"]
    buckets = resume["roles_finaux_bareme"]
    croise = resume["roles_initial_par_bareme"]
    familles = grouper_par_famille(calibrage)

    nouveaux = {}
    details = []
    for nom, famille, cles in GROUPES:
        n = sum(buckets.get(cle, {}).get("parties", 0) for cle in cles)
        victoires = sum(buckets.get(cle, {}).get("victoires", 0) for cle in cles)
        if not n:
            raise SystemExit("Aucune mesure pour le groupe : " + nom)
        p = victoires / n
        if len(cles) == 1 and cles[0] in origine["roles"]:
            ancien_bareme = tuple(origine["roles"][cles[0]])
        else:
            ancien_bareme = DEFAUT_TRANSFORME
        nouveau = choisir_bareme(p, famille, ancien_bareme)
        for cle in cles:
            nouveaux[cle] = nouveau
        detail = {
            "groupe": nom, "famille": famille, "cles": cles,
            "parties": n, "victoires": victoires, "taux_victoire": round(100 * p, 2),
            "ancien_bareme_origine": list(ancien_bareme),
            "nouveau_bareme": list(nouveau),
            "moyenne_origine_theorique": round(moyenne(p, ancien_bareme), 3),
            "moyenne_nouvelle_theorique": round(moyenne(p, nouveau), 3),
            "ecart_a_plus_un": round(moyenne(p, nouveau) - 1.0, 3),
            "taux_par_cle": {cle: round(100 * buckets[cle]["victoires"] / buckets[cle]["parties"], 2)
                             for cle in cles if buckets.get(cle, {}).get("parties")},
            "moyenne_par_famille": {},
        }
        if refuse is not None:
            ref_cle = cles[0]
            detail["bareme_refuse"] = list(refuse["roles"].get(ref_cle, []))
        for famille_nom, fam_buckets in familles.items():
            fn = sum(fam_buckets.get(cle, {}).get("parties", 0) for cle in cles)
            fv = sum(fam_buckets.get(cle, {}).get("victoires", 0) for cle in cles)
            fp = fv / fn if fn else 0.0
            detail["moyenne_par_famille"][famille_nom] = {
                "parties": fn, "taux_victoire": round(100 * fp, 2),
                "moyenne_nouvelle": round(moyenne(fp, nouveau), 3) if fn else None,
            }
        details.append(detail)

    # Ange : ligne propre, calibrée sur toutes les parties où l'Ange est distribué.
    ange = calibrer_ange(croise, nouveaux["Villageois"][0])
    nouveaux["Ange"] = ange["objectif"]
    details.append({
        "groupe": "Ange", "famille": "ange", "cles": ["Ange"],
        "bareme_refuse": list(refuse["roles"].get("Ange", [])) if refuse else None,
        "parties": ange["parties_distribuees"],
        "victoires": ange["parties_objectif_reussi"] + ange["victoires_echec"] + ange["victoires_amoureux"],
        "taux_victoire": round(100 * (ange["parties_objectif_reussi"] + ange["victoires_echec"]
                                      + ange["victoires_amoureux"]) / ange["parties_distribuees"], 2),
        "nouveau_bareme": list(ange["objectif"]),
        "bareme_outre_victoire_converti": ange["victoire_converti"],
        "moyenne_nouvelle_theorique": ange["moyenne_totale"],
        "ecart_a_plus_un": round(ange["moyenne_totale"] - 1.0, 3),
        "note": ange["note"],
    })

    # Amoureux (couple)
    v = buckets[BUCKET_COUPLE]
    p_couple = v["victoires"] / v["parties"]
    ancien_couple = tuple(origine["couple"])
    nouveau_couple = choisir_bareme(p_couple, "solitaire", ancien_couple)
    variance_couple = p_couple * (1 - p_couple) * nouveau_couple[0] ** 2
    detail_couple = {
        "parties": v["parties"], "victoires": v["victoires"],
        "taux_victoire": round(100 * p_couple, 2),
        "ancien_bareme_origine": list(ancien_couple),
        "bareme_refuse": list(refuse["couple"]) if refuse else None,
        "nouveau_bareme": list(nouveau_couple),
        "moyenne_origine_theorique": round(moyenne(p_couple, ancien_couple), 3),
        "moyenne_nouvelle_theorique": round(moyenne(p_couple, nouveau_couple), 3),
        "ecart_a_plus_un": round(moyenne(p_couple, nouveau_couple) - 1.0, 3),
        "frequence_gain_plus_30": round(100 * p_couple, 2),
        "variance": round(variance_couple, 3),
        "ecart_type": round(variance_couple ** 0.5, 3),
        "note": ("Atteindre +1 exigerait un bonus d'environ +%d (pénalité 0), au-delà du "
                 "plafond +30 : bonus plafonné à +30, moyenne %s. Écart-type %s ; le +30 est "
                 "gagné dans %s %% des parties jouées par un amoureux."
                 % (round(1 / p_couple),
                    ("%.3f" % moyenne(p_couple, nouveau_couple)).replace(".", ","),
                    ("%.2f" % (variance_couple ** 0.5)).replace(".", ","),
                    ("%.2f" % (100 * p_couple)).replace(".", ","))),
    }

    # Proposition alternative : barème calculé famille par famille (non appliqué).
    proposition_familles = {}
    for famille_nom, fam_buckets in familles.items():
        lignes = {}
        for nom, famille, cles in GROUPES:
            fn = sum(fam_buckets.get(cle, {}).get("parties", 0) for cle in cles)
            fv = sum(fam_buckets.get(cle, {}).get("victoires", 0) for cle in cles)
            if not fn:
                continue
            fp = fv / fn
            lignes[nom] = {"taux_victoire": round(100 * fp, 2), "parties": fn,
                           "bareme_famille": list(choisir_bareme(fp, famille, DEFAUT_TRANSFORME)),
                           "bareme_compromis": list(nouveaux[cles[0]])}
        proposition_familles[famille_nom] = lignes

    # Moyennes attendues par rôle distribué (calibrage), avec le nouveau barème.
    def points_moyens(role, cellules):
        total_n = total_pts = 0
        for cle, cellule in cellules.items():
            n, w = cellule["parties"], cellule["victoires"]
            if role == "Ange":
                if cle == "Ange":
                    pts = w * ange["objectif"][0] + (n - w) * ange["objectif"][1]
                elif cle == BUCKET_ANGE_ECHEC:
                    pts = w * ange["victoire_converti"] + (n - w) * ange["objectif"][1]
                else:
                    pts = w * nouveau_couple[0] + (n - w) * nouveau_couple[1]
            elif cle == BUCKET_COUPLE:
                pts = w * nouveau_couple[0] + (n - w) * nouveau_couple[1]
            else:
                bareme_cle = tuple(nouveaux.get(cle, origine["roles"].get(cle, origine["defaut"])))
                pts = w * bareme_cle[0] + (n - w) * bareme_cle[1]
            total_pts += pts
            total_n += n
        return total_pts / total_n if total_n else 0.0

    attendus = {}
    for role, cellules in croise.items():
        n = sum(c["parties"] for c in cellules.values())
        victoires = sum(c["victoires"] for c in cellules.values())
        attendus[role] = {
            "parties_jouees": n,
            "taux_victoire": round(100 * victoires / n, 2) if n else 0,
            "moyenne_nouvelle_attendue": round(points_moyens(role, cellules), 3),
        }

    roles_complets = {r: list(nouveaux.get(r, origine["roles"][r])) for r in origine["roles"]}
    bareme = {
        "commentaire": ("Barème calculé sur les 12 compositions représentatives du jeu réel "
                        "(28 séries : 3 politiques du Voleur quand un Voleur est distribué ; "
                        "%d parties de calibrage, graines base %d). Les compositions classiques "
                        "ne servent pas au calibrage." % (resume["parties"],
                                                           calibrage["graines"]["base"])),
        "version": "proposition",
        "version_officielle": "1.0.0.6",
        "graines": calibrage["graines"],
        "parties_calibrage": resume["parties"],
        "defaut": origine["defaut"],
        "couple": list(nouveau_couple),
        "loup_garou_transforme": list(nouveaux[BUCKET_TRANSFORME]),
        "ange": {"objectif": list(ange["objectif"]),
                 "victoire_converti": ange["victoire_converti"],
                 "echec_penalite": ange["objectif"][1]},
        "roles": roles_complets,
        "groupes": details,
        "ange_detail": ange,
        "couple_detail": detail_couple,
        "proposition_par_famille": proposition_familles,
        "roles_distribues_attendus": attendus,
    }

    chemin = os.path.join(RESULTATS, "bareme_propose.json")
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(bareme, f, ensure_ascii=False, indent=1, sort_keys=True)

    print("=== Barème proposé (calibrage sur les 12 compositions représentatives, %d parties) ==="
          % resume["parties"])
    for d in details:
        if d.get("famille") == "ange":
            print(f"{d['groupe']:62s} -> {d['nouveau_bareme']} (théo {d['moyenne_nouvelle_theorique']:+.3f})")
            print("    ", d["note"])
            continue
        refus = d.get("bareme_refuse")
        print(f"{d['groupe']:62s} p={d['taux_victoire']:6.2f}% n={d['parties']:6d} "
              f"origine {d['ancien_bareme_origine']} refusé {refus} -> {d['nouveau_bareme']} "
              f"(théo {d['moyenne_nouvelle_theorique']:+.3f})")
        print("     par famille : " + ", ".join(
            f"{f} {v['taux_victoire']:.2f}% -> {v['moyenne_nouvelle']:+.2f}"
            if v['moyenne_nouvelle'] is not None else f"{f} —"
            for f, v in d["moyenne_par_famille"].items()))
    print("\n=== Amoureux (couple) ===")
    print(f"p={detail_couple['taux_victoire']:.2f}% n={detail_couple['parties']} "
          f"nouveau {detail_couple['nouveau_bareme']} moyenne th\u00e9o "
          f"{detail_couple['moyenne_nouvelle_theorique']:+.3f} écart-type {detail_couple['ecart_type']:.2f}")
    print("\n=== Moyennes attendues par rôle distribué (calibrage, nouveau barème) ===")
    for role, a in sorted(attendus.items(), key=lambda kv: kv[1]["moyenne_nouvelle_attendue"]):
        print(f"{role:24s} n={a['parties_jouees']:6d} p={a['taux_victoire']:6.2f}% "
              f"nouvelle={a['moyenne_nouvelle_attendue']:+.3f}")
    print("\nÉcrit :", chemin)


if __name__ == "__main__":
    main()
