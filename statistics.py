"""Barème des points et calcul du résultat d'une partie.

Un seul barème sert partout : l'affichage des statistiques, le classement
et l'archive enregistrée dans la base de sauvegarde (profiles.sqlite3).
Les points suivent la difficulté du rôle : un rôle difficile rapporte plus
de points et coûte moins cher en cas de défaite.
"""
VILLAGE_POINTS = (5, -3)
WOLF_POINTS = (5, -3)
COUPLE_POINTS = (10, -2)
# Le joueur de flûte doit charmer tout le village seul : c'est le rôle le
# plus difficile, donc la plus grosse récompense et la perte la plus faible.
FLUTE_POINTS = (15, -2)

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


def points_for(role, won, is_lover=False):
    """Points gagnés ou perdus par un joueur à la fin d'une partie."""
    if is_lover:
        win_points, loss_points = COUPLE_POINTS
    else:
        win_points, loss_points = ROLE_POINTS.get(role, DEFAULT_ROLE_POINTS)
    return win_points if won else loss_points


def camp_won(camp, winner):
    """Vrai si ce camp a gagné la partie."""
    if camp == "Couple":
        return winner == "Amoureux"
    if camp == "Solitaire":
        return winner == "Joueur de flûte"
    return camp == winner
