"""Barème des points et calcul du résultat d'une partie.

Un seul barème sert partout : l'affichage des statistiques, le classement,
l'historique, les fiches des joueurs et l'archive enregistrée dans la base
de sauvegarde (profiles.sqlite3). Tous les points sont recalculés avec ce
barème au démarrage de l'application.

Barème actuel (version officielle du jeu : 1.0.0.6) : rééquilibré par
simulation sur les 12 compositions représentatives du jeu réel (base, Pacte,
solitaires), avec les trois choix du Voleur (garder, échanger, choix
aléatoire). Voir simulation/RAPPORT.md.
Chaque rôle doit rapporter en moyenne environ +1 point par partie, qu'il
soit avantagé ou désavantagé par le tirage. Un barème unique ne peut pas
équilibrer toutes les familles de compositions : les écarts sont chiffrés
dans le rapport (le Grand Méchant Loup et l'Infect Père des Loups restent
positifs mais bas, car ils n'existent que dans les parties du Pacte).

Règles particulières :
- un joueur amoureux suit le barème du couple, sauf un rôle solitaire qui
  gagne avec son propre objectif : il garde son barème ;
- un joueur devenu Loup-Garou par changement de camp ou infection
  (Chien-Loup ou Enfant Sauvage transformé, joueur infecté) suit le barème
  « Loup-Garou (transformé) », distinct de celui d'un Loup-Garou distribué
  au départ ;
- le Voleur qui garde sa carte suit sa ligne ; quand il échange, il suit le
  barème de la carte prise (carte Loup-Garou = ligne Loup-Garou) ;
- le Chien-Loup qui reste villageois suit sa propre ligne ; un joueur qui a
  reçu la carte Ange suit la ligne Ange pendant toute la partie ;
- un rôle final inconnu utilise +5 / -3 par défaut.
"""
DEFAULT_ROLE_POINTS = (5, -3)

# Amoureux : taux de victoire mesuré 2,3 %. Pour viser +1, il faudrait un
# bonus d'environ +43 avec une pénalité de 0 (ou davantage avec -1 ou -2).
# Le bonus est plafonné à +30 : +30 / 0 est le couple le plus proche de +1
# dans les limites fixées. Justification (moyenne, fréquence, variance et
# effet sur le classement) dans simulation/RAPPORT.md.
COUPLE_POINTS = (30, 0)

# Joueur devenu Loup-Garou en cours de partie par changement de camp ou
# infection (Chien-Loup ou Enfant Sauvage transformé, joueur infecté) : le
# barème du Loup-Garou distribué au départ ne lui convient pas (son taux de
# victoire est plus bas : 28,3 %). +6/-1 donne +0,98. Le Voleur qui prend la
# carte Loup-Garou n'est pas « transformé » : il suit la ligne Loup-Garou.
TRANSFORMED_WOLF_LABEL = "Loup-Garou (transformé)"
TRANSFORMED_WOLF_POINTS = (6, -1)

# Ange : la ligne Ange s'applique à toute la partie, dès que la carte Ange
# a été distribuée. +13 s'il réussit son objectif (éliminé au premier tour).
# S'il devient Villageois : +6 (bonus du Villageois) en cas de victoire de
# son camp, -4 en cas de défaite. Ainsi, réussir son objectif rapporte
# nettement plus que devenir Villageois (+13 contre +6), et la moyenne sur
# toutes les parties où l'Ange est distribué est proche de +1 (+0,91).
ANGE_CONVERTED_WIN_POINTS = 6

ROLE_POINTS = {
    # Village (simple) : 29,1 % de victoires. +6/-1 donne +1,03 ; en
    # moyenne par rôle distribué (Pacte compris) : +0,97.
    "Villageois": (6, -1),
    # Voleur qui garde sa carte (mesuré avec les trois choix du Voleur) :
    # 31,7 % de victoires (51 104 parties simulées). +5/-1 donne +0,90.
    "Voleur": (5, -1),
    # Rôles du village à 32 % de victoires (groupe). +5/-1 donne +0,92.
    "Voyante": (5, -1),
    "Sorcière": (5, -1),
    "Chasseur": (5, -1),
    "Cupidon": (5, -1),
    "Salvateur": (5, -1),
    # Rôles du village à 29,4 % de victoires (groupe). +6/-1 donne +1,06.
    "Petite Fille": (6, -1),
    "Ancien": (6, -1),
    "Idiot du Village": (6, -1),
    "Renard": (6, -1),
    # Les trois loups de la meute partagent le même barème : dans une même
    # partie du Pacte, le Grand Méchant Loup et l'Infect Père des Loups ont
    # le même taux de victoire que le Loup-Garou ordinaire. Le barème est
    # calculé sur leur taux de victoire regroupé (48,6 %, Voleur devenu
    # Loup-Garou par la carte compris) : +3/-1 donne +0,95. Le Loup-Garou
    # distribué sort à +1,14 ; le Grand Méchant Loup et l'Infect Père des
    # Loups à +0,03 (ils n'existent que dans le Pacte).
    "Loup-Garou": (3, -1),
    "Grand Méchant Loup": (3, -1),
    "Infect Père des Loups": (3, -1),
    # Enfant Sauvage resté non transformé : 21,9 % de victoires. +8/-1
    # donne +0,97.
    "Enfant Sauvage": (8, -1),
    # Chien-Loup resté villageois : 25,3 % de victoires. +7/-1 donne +1,03.
    "Chien-Loup": (7, -1),
    # Joueur de flûte : 35,0 % de victoires, +3/0 donne +1,05.
    "Joueur de flûte": (3, 0),
    # Loup-Garou Blanc : 11,1 % de victoires, +9/0 donne +1,00.
    "Loup-Garou Blanc": (9, 0),
    # Ange : +13 s'il réussit son objectif, -4 s'il échoue (devient
    # Villageois ou est infecté). Voir ANGE_CONVERTED_WIN_POINTS pour une
    # victoire de son camp après transformation.
    "Ange": (13, -4),
    # Rôles ajoutés (Nouvelle Lune, Le Village, Personnages) : même logique
    # que les rôles villageois existants. Le Sectaire est solitaire.
    "Bouc Émissaire": (6, -1),
    "Corbeau": (5, -1),
    "Pyromane": (5, -1),
    "Montreur d'Ours": (6, -1),
    "Gitane": (5, -1),
    "Deux Sœurs": (6, -1),
    "Trois Frères": (6, -1),
    "Juge Bègue": (6, -1),
    "Chevalier à l'Épée Rouillée": (6, -1),
    "Comédien": (5, -1),
    "Servante Dévouée": (5, -1),
    "Garde Champêtre": (6, -1),
    "Villageois-Villageois": (6, -1),
    "Abominable Sectaire": (13, -4),
}

SOLO_WINNERS = ("Joueur de flûte", "Loup-Garou Blanc", "Ange", "Abominable Sectaire")

COUPLE_LABEL = "Amoureux (couple)"
ANGE_LABEL = "Ange"
ANGE_FAILED_LABEL = "Ange (objectif manqué)"


def _solo_win(role, won, winner):
    return bool(won and winner is not None and winner == role
                and role in SOLO_WINNERS)


def bareme_key(role, initial_role=None, winner=None, is_lover=False, won=False,
               infected=False):
    """Ligne de barème appliquée à un joueur (ou « Amoureux (couple) »).

    role est le rôle final, initial_role le rôle reçu à la distribution
    (par défaut le même). infected : le joueur a été infecté par l'Infect
    Père des Loups (utile pour distinguer le Voleur qui a pris la carte
    Loup-Garou, qui suit la ligne Loup-Garou, du Voleur infecté). Cette clé
    sert aux statistiques par rôle et par camp ; elle ne remplace pas
    points_for.
    """
    initial = initial_role or role
    if is_lover and not _solo_win(role, won, winner):
        return COUPLE_LABEL
    # La Servante Dévouée qui prend un rôle suit le barème de son nouveau rôle.
    if initial == "Servante Dévouée" and role != initial:
        initial = role
    if initial == "Ange":
        return ANGE_LABEL if role == "Ange" else ANGE_FAILED_LABEL
    if role == "Loup-Garou" and initial != "Loup-Garou":
        if initial == "Voleur" and not infected:
            return "Loup-Garou"
        return TRANSFORMED_WOLF_LABEL
    if role == "Villageois" and initial == "Chien-Loup":
        return "Chien-Loup"
    return role


def points_for(role, won, is_lover=False, winner=None, initial_role=None,
               infected=False):
    """Points gagnés ou perdus par un joueur à la fin d'une partie.

    role : rôle final. initial_role : rôle reçu au départ (facultatif, pour
    les archives anciennes). infected : joueur infecté par l'Infect Père des
    Loups. Un rôle solitaire qui gagne avec son propre objectif garde son
    barème, même s'il fait partie des amoureux ; sinon un amoureux suit le
    barème du couple.
    """
    initial = initial_role or role
    if initial == "Servante Dévouée" and role != initial:
        initial = role
    solo_win = _solo_win(role, won, winner)
    if initial == "Ange":
        if role == "Ange":
            win_points, loss_points = ROLE_POINTS["Ange"]
        elif is_lover and not solo_win:
            win_points, loss_points = COUPLE_POINTS
        else:
            win_points = ANGE_CONVERTED_WIN_POINTS
            loss_points = ROLE_POINTS["Ange"][1]
        return win_points if won else loss_points
    if is_lover and not solo_win:
        win_points, loss_points = COUPLE_POINTS
    else:
        key = bareme_key(role, initial, winner, False, won, infected)
        if key == TRANSFORMED_WOLF_LABEL:
            win_points, loss_points = TRANSFORMED_WOLF_POINTS
        else:
            win_points, loss_points = ROLE_POINTS.get(key, DEFAULT_ROLE_POINTS)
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
