"""Explication des points gagnés ou perdus par un joueur.

Le calcul reste celui de statistics.points_for ; ce module ne fait que
retrouver la ligne de barème appliquée pour l'afficher clairement. Aucun
barème n'est modifié ici.
"""
import statistics as bareme


def signed(value):
    """Écrit un nombre signé : +5, -1 ou 0."""
    value = int(value)
    return f"+{value}" if value > 0 else str(value)


def _solo_win(role, won, winner):
    return bool(won and winner is not None and winner == role
                and role in bareme.SOLO_WINNERS)


def _outcome(role, won, winner, initial, is_lover, solo_win):
    if initial == "Ange":
        if role == "Ange":
            return "Objectif réussi" if won else "Objectif manqué"
        if is_lover and not solo_win:
            return "Victoire du couple" if won else "Défaite du couple"
        return "Victoire" if won else "Objectif manqué"
    if role in bareme.SOLO_WINNERS and won and winner == role:
        return "Objectif réussi"
    if is_lover and not solo_win:
        return "Victoire du couple" if won else "Défaite du couple"
    return "Victoire" if won else "Défaite"


def explain_player(role, won, points, is_lover=False, winner=None, initial_role=None,
                   infected=False):
    """Décrit la ligne de barème appliquée à un joueur.

    Renvoie un dictionnaire avec le nom de la règle, le résultat, les points
    de victoire et de défaite de la ligne, la phrase d'explication et les
    points réels du joueur.
    """
    role = role or "Inconnu"
    initial = initial_role or role
    if initial == "Servante Dévouée" and role != initial:
        initial = role
    won = bool(won)
    solo_win = _solo_win(role, won, winner)
    label = role
    win_points, loss_points = bareme.DEFAULT_ROLE_POINTS

    if initial == "Ange":
        if role == "Ange":
            win_points, loss_points = bareme.ROLE_POINTS["Ange"]
            label = "Ange"
        elif is_lover and not solo_win:
            win_points, loss_points = bareme.COUPLE_POINTS
            label = bareme.COUPLE_LABEL
        else:
            win_points = bareme.ANGE_CONVERTED_WIN_POINTS
            loss_points = bareme.ROLE_POINTS["Ange"][1]
            label = bareme.ANGE_FAILED_LABEL
    elif is_lover and not solo_win:
        win_points, loss_points = bareme.COUPLE_POINTS
        label = bareme.COUPLE_LABEL
    else:
        key = bareme.bareme_key(role, initial, winner, False, won, infected)
        if key == bareme.TRANSFORMED_WOLF_LABEL:
            win_points, loss_points = bareme.TRANSFORMED_WOLF_POINTS
            label = "Loup-Garou (transformé)"
        else:
            win_points, loss_points = bareme.ROLE_POINTS.get(key, bareme.DEFAULT_ROLE_POINTS)
            if role == "Villageois" and initial == "Chien-Loup":
                label = "Chien-Loup resté villageois"
            elif role == "Loup-Garou" and initial == "Voleur" and not infected:
                label = "Loup-Garou (carte prise par le Voleur)"
            elif key in bareme.ROLE_POINTS:
                label = key
            else:
                label = f"{role} (rôle inconnu)"

    if label == bareme.COUPLE_LABEL:
        note = (f"Barème couple : {signed(win_points)} si les amoureux gagnent, "
                f"{signed(loss_points)} sinon.")
    elif label == "Ange":
        note = (f"Barème Ange : {signed(win_points)} si l'objectif est réussi, "
                f"{signed(loss_points)} en cas d'échec.")
    elif label == bareme.ANGE_FAILED_LABEL:
        note = (f"Ange devenu Villageois : {signed(win_points)} en cas de victoire, "
                f"{signed(loss_points)} en cas de défaite.")
    else:
        note = (f"Barème {label} : {signed(win_points)} en cas de victoire, "
                f"{signed(loss_points)} en cas de défaite.")

    expected = win_points if won else loss_points
    amount = int(points) if points is not None else expected
    return {
        "rule": label,
        "win": win_points,
        "loss": loss_points,
        "expected": expected,
        "outcome": _outcome(role, won, winner, initial, is_lover, solo_win),
        "note": note,
        "points": amount,
    }
