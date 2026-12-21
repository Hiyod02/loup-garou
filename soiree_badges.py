"""Bilan de fin de soirée : titres (badges) et textes du résumé.

Le module lit uniquement les parties archivées d'une soirée (matches.details
et match_players). Il ne modifie ni les rôles ni le barème des points.
"""
from game import WOLF_ROLES, WOLF_TEAM, SOLO_ROLES

WOLVES = set(WOLF_TEAM)

BADGE_INFO = {
    "survivant": ("Survivant", "Le plus de parties terminées en vie"),
    "detective": ("Meilleur détective",
                  "Loups démasqués grâce à la Voyante et au Renard"),
    "loup_discret": ("Loup le plus discret", "Le loup resté le plus souvent en vie"),
}


def _plural(count, singular, plural=None):
    if count <= 1:
        return singular
    return plural if plural is not None else singular + "s"


def _camp(role, is_lover):
    if is_lover:
        return "Couple"
    if role in WOLF_ROLES:
        return "Loups-Garous"
    if role in SOLO_ROLES:
        return "Solitaire"
    return "Village"


def _match_entries(match):
    """Joueurs d'une partie archivée : rôle final, survie, victoire, points."""
    details = match.get("details") if isinstance(match.get("details"), dict) else {}
    extra_players = {}
    for player in details.get("players") or []:
        if isinstance(player, dict) and player.get("id"):
            extra_players[player["id"]] = player
    deaths = details.get("deaths")
    entries = []
    for row in match.get("players") or []:
        if not isinstance(row, dict) or not row.get("id"):
            continue
        extra = extra_players.get(row["id"], {})
        name = row.get("name") or extra.get("pseudo") or "Joueur"
        role = extra.get("role") or row.get("role") or ""
        if "alive" in extra:
            alive = bool(extra.get("alive"))
        elif isinstance(deaths, list):
            alive = name not in deaths
        else:
            alive = None
        entries.append({
            "id": row["id"],
            "name": name,
            "role": role,
            "initial_role": extra.get("initial_role") or role,
            "alive": alive,
            "won": bool(row.get("won")),
            "points": int(row.get("points") or 0),
        })
    if entries:
        return entries
    # Archive très ancienne sans lignes match_players : on lit details.players.
    for pid, player in extra_players.items():
        entries.append({
            "id": pid,
            "name": player.get("pseudo") or "Joueur",
            "role": player.get("role") or "",
            "initial_role": player.get("initial_role") or player.get("role") or "",
            "alive": bool(player.get("alive")) if "alive" in player else None,
            "won": False,
            "points": 0,
        })
    return entries


def _investigator(entries, role_name):
    """Joueur qui a utilisé le pouvoir de Voyante ou de Renard dans la partie."""
    for entry in entries:
        if entry["role"] == role_name:
            return entry
    for entry in entries:
        if entry["initial_role"] == role_name:
            return entry
    return None


def _aggregate(matches):
    players = {}
    for match in matches or []:
        if not isinstance(match, dict):
            continue
        entries = _match_entries(match)
        if not entries:
            continue
        details = match.get("details") if isinstance(match.get("details"), dict) else {}
        lovers = {str(x) for x in (details.get("lovers") or [])}
        winner = match.get("winner") or ""
        for entry in entries:
            record = players.setdefault(entry["id"], {
                "id": entry["id"], "name": entry["name"], "matches": 0, "alive": 0,
                "wins": 0, "points": 0, "village_matches": 0, "village_wins": 0,
                "wolves_found": 0, "wolf_matches": 0, "wolf_alive": 0,
                "wolf_wins": 0,
            })
            record["name"] = entry["name"]
            record["matches"] += 1
            if entry["alive"] is True:
                record["alive"] += 1
            if entry["won"]:
                record["wins"] += 1
            record["points"] += entry["points"]
            camp = _camp(entry["role"], entry["id"] in lovers)
            if camp == "Village":
                record["village_matches"] += 1
                if entry["won"]:
                    record["village_wins"] += 1
            if entry["role"] in WOLVES:
                record["wolf_matches"] += 1
                if entry["alive"] is True:
                    record["wolf_alive"] += 1
                wolf_win = ((winner == "Loups-Garous" and entry["role"] in WOLF_ROLES)
                            or (winner == "Loup-Garou Blanc"
                                and entry["role"] == "Loup-Garou Blanc"))
                if entry["won"] and wolf_win:
                    record["wolf_wins"] += 1
        for action in details.get("journal") or []:
            if not isinstance(action, dict):
                continue
            kind = action.get("action")
            if kind == "Voyante" and action.get("result") in WOLVES:
                who = _investigator(entries, "Voyante")
            elif kind == "Renard" and action.get("result") == "loup":
                who = _investigator(entries, "Renard")
            else:
                continue
            if who is not None:
                players[who["id"]]["wolves_found"] += 1
    return list(players.values())


def _badge(key, player, detail):
    title, description = BADGE_INFO[key]
    return {"key": key, "title": title, "description": description,
            "player_id": player["id"], "player_name": player["name"],
            "detail": detail}


def _pick_survivor(people):
    best = min(people, key=lambda p: (-p["alive"], -p["wins"], -p["points"],
                                       p["name"].casefold()))
    alive = best["alive"]
    detail = f"A terminé {alive} {_plural(alive, 'partie')} sur {best['matches']} en vie"
    return _badge("survivant", best, detail)


def _pick_detective(people):
    hunters = [p for p in people if p["wolves_found"] > 0]
    if hunters:
        best = min(hunters, key=lambda p: (-p["wolves_found"], -p["village_wins"],
                                            -p["wins"], -p["points"], p["name"].casefold()))
        found = best["wolves_found"]
        detail = f"{found} {_plural(found, 'loup')} {_plural(found, 'démasqué', 'démasqués')}"
        return _badge("detective", best, detail)
    villagers = [p for p in people if p["village_matches"] > 0] or people
    winners = [p for p in villagers if p["village_wins"] > 0]
    best = min(winners or villagers, key=lambda p: (-p["village_wins"], -p["wins"],
                                                     -p["points"], p["name"].casefold()))
    if best["village_wins"] > 0:
        wins = best["village_wins"]
        detail = f"{wins} {_plural(wins, 'victoire')} avec le village"
    elif best["village_matches"] > 0:
        detail = (f"A défendu le village dans {best['village_matches']} "
                  f"{_plural(best['village_matches'], 'partie')}")
    else:
        detail = f"A joué {best['matches']} {_plural(best['matches'], 'partie')}"
    return _badge("detective", best, detail)


def _pick_discreet_wolf(people):
    wolves = [p for p in people if p["wolf_matches"] > 0]
    if not wolves:
        return None
    best = min(wolves, key=lambda p: (-p["wolf_alive"], -p["wolf_wins"],
                                       -p["wolf_matches"], p["name"].casefold()))
    if best["wolf_alive"] > 0:
        alive, total = best["wolf_alive"], best["wolf_matches"]
        detail = f"A survécu en loup à {alive} {_plural(alive, 'partie')} sur {total}"
    elif best["wolf_wins"] > 0:
        wins = best["wolf_wins"]
        detail = f"{wins} {_plural(wins, 'victoire')} en loup"
    else:
        total = best["wolf_matches"]
        detail = f"{total} {_plural(total, 'partie jouée', 'parties jouées')} en loup"
    return _badge("loup_discret", best, detail)


def compute_badges(matches):
    """Renvoie les titres de la soirée : survivant, meilleur détective, loup discret."""
    people = _aggregate(matches)
    if not people:
        return []
    badges = [_pick_survivor(people), _pick_detective(people)]
    wolf = _pick_discreet_wolf(people)
    if wolf:
        badges.append(wolf)
    return badges


def announcement_text(name, rows, badges):
    """Texte annoncé à voix haute à la fin de la soirée."""
    name = (name or "Soirée").strip() or "Soirée"
    if not rows:
        return f"La soirée {name} est terminée. Aucune partie enregistrée."
    parts = [f"La soirée {name} est terminée."]
    leader = rows[0]
    points = int(leader.get("points") or 0)
    parts.append(f"{leader.get('name', 'Le vainqueur')} remporte le classement "
                 f"avec {points} {_plural(points, 'point')}.")
    if len(rows) > 1:
        second = rows[1]
        second_points = int(second.get("points") or 0)
        parts.append(f"{second.get('name', 'Le deuxième')} est deuxième avec "
                     f"{second_points} {_plural(second_points, 'point')}.")
    if badges:
        parts.append("Les titres de la soirée :")
        for badge in badges:
            parts.append(f"{badge.get('title', 'Titre')} : {badge.get('player_name', '')}. "
                         f"{badge.get('detail', '')}.")
    return " ".join(parts)


def share_text(name, rows, badges):
    """Texte du bilan partagé (copie ou partage Android)."""
    name = (name or "Soirée").strip() or "Soirée"
    lines = [f"Bilan de la soirée — {name}", ""]
    if rows:
        lines.append("Classement :")
        for index, row in enumerate(rows, 1):
            points = int(row.get("points") or 0)
            wins = int(row.get("wins") or 0)
            games = int(row.get("games") or 0)
            lines.append(f"{index}. {row.get('name', '?')} — {points} {_plural(points, 'point')} "
                         f"({wins} {_plural(wins, 'victoire')} sur {games} {_plural(games, 'partie')})")
    else:
        lines.append("Aucune partie enregistrée.")
    if badges:
        lines.append("")
        lines.append("Titres :")
        for badge in badges:
            lines.append(f"- {badge.get('title', 'Titre')} : {badge.get('player_name', '')} — "
                         f"{badge.get('detail', '')}")
    return "\n".join(lines)
