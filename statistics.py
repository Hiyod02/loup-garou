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
# Le Loup-Garou Blanc doit rester le seul survivant.
WHITE_WOLF_POINTS = (12, -2)
ANGE_POINTS = (10, -2)

ROLE_POINTS = {
    "Villageois": VILLAGE_POINTS,
    "Voyante": VILLAGE_POINTS,
    "Sorcière": VILLAGE_POINTS,
    "Chasseur": VILLAGE_POINTS,
    "Cupidon": VILLAGE_POINTS,
    "Petite Fille": VILLAGE_POINTS,
    "Voleur": VILLAGE_POINTS,
    "Salvateur": VILLAGE_POINTS,
    "Ancien": VILLAGE_POINTS,
    "Idiot du Village": VILLAGE_POINTS,
    "Renard": VILLAGE_POINTS,
    "Chien-Loup": VILLAGE_POINTS,
    "Enfant Sauvage": VILLAGE_POINTS,
    "Loup-Garou": WOLF_POINTS,
    "Grand Méchant Loup": WOLF_POINTS,
    "Infect Père des Loups": WOLF_POINTS,
    "Joueur de flûte": FLUTE_POINTS,
    "Loup-Garou Blanc": WHITE_WOLF_POINTS,
    "Ange": ANGE_POINTS,
}
DEFAULT_ROLE_POINTS = VILLAGE_POINTS

SOLO_WINNERS = ("Joueur de flûte", "Loup-Garou Blanc", "Ange")


def points_for(role, won, is_lover=False, winner=None):
    """Points gagnés ou perdus par un joueur à la fin d'une partie.

    Un rôle solitaire qui gagne avec son propre objectif garde son barème,
    même s'il fait partie des amoureux ; sinon un amoureux suit le barème
    du couple.
    """
    solo_win = (won and winner is not None and winner == role
                and role in SOLO_WINNERS)
    if is_lover and not solo_win:
        win_points, loss_points = COUPLE_POINTS
    else:
        win_points, loss_points = ROLE_POINTS.get(role, DEFAULT_ROLE_POINTS)
    return win_points if won else loss_points


def camp_won(camp, winner, role=None):
    """Vrai si ce camp a gagné la partie.

    role précise le rôle final du joueur : les rôles solitaires ont chacun
    leur propre victoire (Joueur de flûte, Loup-Garou Blanc, Ange).
    """
    # Un rôle solitaire garde sa propre victoire même s'il est amoureux.
    if role in SOLO_WINNERS and winner == role:
        return True
    if camp == "Couple":
        return winner == "Amoureux"
    if camp == "Solitaire":
        if role is not None:
            return winner == role
        return winner in SOLO_WINNERS
    return camp == winner
