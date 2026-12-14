from datetime import datetime
from storage import load_stats, save_stats

VILLAGE_POINTS = (5, -3)
WOLF_POINTS = (5, -3)
COUPLE_POINTS = (10, -2)
FLUTE_POINTS = (10, -3)
ROLE_POINTS = {
    "Villageois": VILLAGE_POINTS,
    "Voyante": VILLAGE_POINTS,
    "Sorcière": VILLAGE_POINTS,
    "Chasseur": VILLAGE_POINTS,
    "Cupidon": VILLAGE_POINTS,
    "Petite Fille": VILLAGE_POINTS,
    "Voleur": VILLAGE_POINTS,
    "Salvateur": VILLAGE_POINTS,
    "Loup-Garou": WOLF_POINTS,
    "Joueur de flûte": FLUTE_POINTS,
}
DEFAULT_ROLE_POINTS = VILLAGE_POINTS

def record_game(game):
    data = load_stats(); winner = game.winner or "Inconnue"
    lovers = set(game.lovers or ())
    for p in game.players:
        row = data["players"].setdefault(p.pseudo, {})
        defaults = {"games": 0, "wins": 0, "losses": 0, "deaths": 0,
                    "lover_wins": 0, "lover_losses": 0, "points": 0,
                    "couple_games": 0, "couple_wins": 0, "couple_losses": 0}
        for key, value in defaults.items():
            row.setdefault(key, value)
            if row[key] is None: row[key] = value
        row["games"] += 1
        if not p.alive: row["deaths"] += 1
        is_lover = p.pseudo in lovers
        won = ((is_lover and winner == "Amoureux") or
               (not is_lover and winner == "Village" and p.role not in ("Loup-Garou", "Joueur de flûte")) or
               (not is_lover and winner == "Loups-Garous" and p.role == "Loup-Garou") or
               (not is_lover and winner == "Joueur de flûte" and p.role == "Joueur de flûte"))
        if p.pseudo in lovers:
            win_points, loss_points = COUPLE_POINTS
            row["couple_games"] += 1
            if won: row["couple_wins"] += 1
            else: row["couple_losses"] += 1
        else:
            effective_role = p.role if p.role != "Voleur" else "Voleur"
            win_points, loss_points = ROLE_POINTS.get(effective_role, DEFAULT_ROLE_POINTS)
        if won:
            row["wins"] += 1; row["points"] += win_points
            if winner == "Amoureux": row["lover_wins"] += 1
        else:
            row["losses"] += 1; row["points"] += loss_points
            if p.pseudo in lovers: row["lover_losses"] += 1
    data["history"].append({"date": datetime.now().isoformat(timespec="seconds"),
        "winner": winner, "players": [p.to_dict() for p in game.players],
        "lovers": list(game.lovers or ()), "journal": list(getattr(game,"action_log",[]))})
    save_stats(data); return data

def leaderboard():
    data = load_stats()
    return sorted(data["players"].items(),
        key=lambda x: (x[1].get("points", 0), x[1].get("wins", 0)), reverse=True)
