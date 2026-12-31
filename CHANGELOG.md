# Journal des versions

Version officielle du jeu : 1.0.0.8. Un correctif, un équilibrage, une
simulation ou une fonctionnalité en cours de développement ne change pas ce
numéro de version.

## 1.0.0.8

### Export CSV des parties et des statistiques
- Réglages, carte « Sauvegarde et données » : deux nouveaux boutons
  « Exporter les parties (CSV) » et « Exporter les statistiques (CSV) ».
- Le fichier des parties contient une ligne par joueur et par partie : date,
  groupe, gagnant, joueur, rôle, camp, résultat et points.
- Le fichier des statistiques contient une ligne par joueur : parties,
  victoires, défaites, taux de victoire, points, points moyens, meilleure
  série et rôle préféré. Les filtres de groupe et de période sont acceptés.
- Le fichier est copié dans Téléchargements/Loup-Garou sur Android, avec le
  partage Android (type texte/CSV), ou dans Téléchargements sur ordinateur.
  Le fichier porte le BOM UTF-8 pour Excel.
- Tests : contenu et en-têtes des deux fichiers, filtres de groupe et de
  période, joueur sans partie et absence de partie vérifiés. 127 tests au
  total. Numéro de version inchangé : 1.0.0.8.

### Records dans l'écran Statistiques
- Écran Statistiques : nouvelle section « Records » sous le classement. Elle
  suit les filtres de groupe et de période et montre huit records : meilleur
  score sur une partie, plus longue série de victoires, meilleur total de
  points, plus de victoires, plus de parties jouées, meilleur taux de
  victoire, rôle le plus gagnant et camp le plus gagnant.
- Le meilleur taux et le meilleur camp demandent au moins 3 parties. Une
  tuile affiche « — » quand aucune partie ne permet le calcul.
- `profiles.stats_records` calcule ces records pour un groupe ou tous les
  joueurs, avec la période.
- Tests : les huit records, les ex æquo, les filtres de groupe et de période
  et le cas sans données sont vérifiés.
  Numéro de version inchangé : 1.0.0.8.

### Statistiques entre joueurs
- Fiche joueur : nouvelle carte « Avec les autres joueurs ». Pour chaque
  partenaire rencontré, elle donne le nombre de parties jouées ensemble, les
  victoires de chacun (avec le taux, « — » sous 3 parties) et les points
  marqués ensemble.
- `profiles.pair_stats` donne les statistiques de deux joueurs dans leurs
  parties communes. `profiles.player_partners` donne les mêmes statistiques
  pour chaque partenaire d'un joueur. Les deux acceptent les filtres de
  groupe et de période.
- Tests : parties communes, victoires de chacun, points, tri, filtres de
  groupe et de période vérifiés.
  Numéro de version inchangé : 1.0.0.8.

### Historique détaillé par joueur
- Fiche joueur : la carte « Historique des parties » remplace la liste
  « Derniers points ». Elle montre les 30 dernières parties, de la plus
  récente à la plus ancienne : date, rôle, camp, résultat (Victoire ou
  Défaite) et points.
- Si le joueur a plus de 30 parties, une ligne indique le nombre total de
  parties.
- Tests : l'ordre, le camp (Couple pour un amoureux, Solitaire, Village,
  Loups-Garous), le résultat, les points, la limite et les filtres de groupe
  et de période sont vérifiés.
  Numéro de version inchangé : 1.0.0.8.

### Courbe de progression des points et du taux de victoire
- Fiche joueur : une carte « Progression » trace les points cumulés du joueur
  partie après partie, dans l'ordre des dates. Un bouton bascule sur le taux
  de victoire cumulé.
- Écran Statistiques : la même carte trace la progression du groupe choisi
  (ou de tous les joueurs). Le total additionne les points de la partie. Le
  taux de victoire est la part des joueurs qui gagnent. Les filtres de groupe
  et de période s'appliquent.
- Sous 3 parties, le taux de victoire n'est pas tracé : un texte l'explique.
- Tests : les calculs des deux courbes sont vérifiés (tri par date, totaux
  cumulés, filtres de groupe et de période).
  Numéro de version inchangé : 1.0.0.8.

### Statistiques des cartes Événement
- À la fin de chaque partie, les cartes Événement sorties sont enregistrées
  dans l'archive de la partie (identifiant, nuit et origine).
- L'écran Statistiques ajoute une section « Cartes Événement ». Pour chaque
  carte, elle donne le nombre de tirages et, pour chaque camp, le taux de
  victoire dans les parties où la carte est sortie. Les filtres de groupe et
  de période s'appliquent. Sous 3 parties, le taux s'affiche « — ».
- Les parties archivées avant cette version n'ont pas de cartes enregistrées :
  elles ne comptent pas dans cette section.
  Numéro de version inchangé : 1.0.0.8.

### Statistiques : moyenne des rôles, période et fiabilité
- Fiche joueur : le tableau « Victoires par rôle » ajoute une colonne
  « Moyenne ». Elle donne le taux de victoire du rôle sur toutes les parties.
  On voit si un joueur réussit mieux ou moins bien que la moyenne avec ce rôle.
- Écran Statistiques : un filtre « Période » limite le classement, les
  victoires par camp et les victoires par rôle aux 7 derniers jours, aux
  30 derniers jours ou à tout l'historique. Il se cumule avec le filtre de
  groupe.
- Sous 3 parties, le taux de réussite s'affiche « — ». Une ligne sous chaque
  tableau explique « Parties » et « Victoires ». La fiche joueur et le
  classement suivent la même règle.
  Numéro de version inchangé : 1.0.0.8.

### 33 rôles, cartes Événement Nouvelle Lune et 1000 parties testées
- 14 nouveaux rôles sont ajoutés et codés : Bouc Émissaire, Corbeau, Pyromane,
  Montreur d'Ours, Gitane, Deux Sœurs, Trois Frères, Juge Bègue, Chevalier à
  l'Épée Rouillée, Comédien, Servante Dévouée, Abominable Sectaire, Garde
  Champêtre et Villageois-Villageois. L'application compte les 33 rôles du
  Pacte. Chaque rôle a ses règles dans le moteur, sa description, sa couleur,
  sa voix, son son et son barème.
- Écran Composition : des boutons de filtre affichent uniquement les rôles
  Tous, Village, Loups-Garous, Solitaires ou Ambigus. Deux Sœurs se joue par
  2 cartes (0 ou 2) et Trois Frères par 3 cartes (0 ou 3). Au lancement avec
  l'Abominable Sectaire, un écran répartit les joueurs entre les groupes A et B.
- Cartes Événement : les 36 cartes de l'extension Nouvelle Lune sont dans
  `events.py` (24 Pleine Lune, 7 Premier Croissant, 5 Nouvelle Lune, dont les
  5 cartes Spiritisme avec leurs 4 questions). Un panneau dans l'écran
  Composition demande si on veut les cartes Événement (Avec / Sans) et à quelle
  fréquence (chaque matin, 1 matin sur 2, 1 matin sur 3). Le choix est conservé.
- Le matin, à partir de la nuit 2 selon la fréquence, la carte est tirée et
  affichée avec son texte. Les effets automatiques sont appliqués : Miraculée,
  Déluge, Jour des Fous, Cueillette sylvestre, Pacte avec le Diable, Pile ou
  Face, Enthousiasme, Mécontentement, Retour de Flamme, Le Spectre, Bourreau,
  Ensevelissement, Méchant Bredin, Somnambulisme, Toucher mortel et Spiritisme.
  Les effets qui dépendent de l'âge, du sexe ou d'un matériel restent affichés
  pour le meneur.
- Nuit : le Comédien, le Corbeau, le Pyromane et la Gitane ont leur écran et
  leurs actions. Jour : l'ours du Montreur d'Ours grogne selon ses voisins,
  la question Spiritisme est posée, et des boutons gèrent le Bouc Émissaire,
  le Juge Bègue, le Bourreau, le Méchant Bredin et le Garde Champêtre. Le vote
  gère le second vote, Pile ou Face, le Pacte avec le Diable, le Déluge, la
  Servante Dévouée et les rôles cachés.
- Tests : 45 tests unitaires des nouveaux rôles et des 36 cartes, et une série
  de 1000 parties simulées avec le vrai moteur (`tests/test_1000_parties.py`)
  vérifiant que les 33 rôles et les 36 cartes ont joué sans incohérence.
- Statistiques « Victoires par camp » et « Victoires par rôle » : les colonnes
  Parties et Victoires comptent les parties (une partie compte une fois par
  camp et par rôle), et non plus le nombre de joueurs. L'Abominable Sectaire
  est rangé dans le camp Solitaire.
  114 tests au total. Numéro de version inchangé : 1.0.0.8.

### Bilan de soirée avec badges
- À la fin d'une soirée, le téléphone annonce à voix haute le classement
  final, puis décerne trois titres : Survivant (le plus de parties terminées
  en vie), Meilleur détective (loups démasqués grâce à la Voyante et au
  Renard) et Loup le plus discret (le loup resté le plus souvent en vie).
- Un écran « Bilan de la soirée » affiche le vainqueur, le classement complet
  et les titres, avec un bouton « Partager le bilan ».
- Les titres sont calculés uniquement à partir des parties archivées de la
  soirée. Aucun rôle ni barème modifié.
- Version de l'application et `buildozer.spec` mises à jour : 1.0.0.8
  (`android.numeric_version = 102410008`).

### Bilans consultables, détail des points, invités et records
- Historique : un onglet « Bilans de soirée » liste les soirées terminées
  avec leur vainqueur. « Voir le bilan » rouvre le classement et les titres,
  sans annonce vocale, et le retour ramène à l'historique. La fiche d'une
  partie archivée propose aussi « Voir le bilan de la soirée ».
- Détail des points : le bouton « Voir le détail des points » (fin de partie
  et fiche d'une partie archivée) explique, pour chaque joueur, la ligne de
  barème appliquée, le résultat et les points gagnés ou perdus. Le barème
  n'est pas modifié.
- Invités de dernière minute : en mode soirée, le bouton « Ajouter un
  joueur (soirée) » ajoute un joueur entre deux parties. Il commence avec
  0 point, la composition suivante gagne un Villageois et le classement
  affiche le nombre de parties jouées par chacun.
- Records du groupe : chaque carte de groupe affiche le meilleur score,
  la plus longue série de victoires, le rôle le plus souvent gagnant et
  le nombre de parties jouées.
- Interface : les boutons arrondis retirent le fond rectangulaire par défaut
  de Kivy (y compris pressé et désactivé), les fenêtres ont une bordure fine,
  les coins de la bannière d'accueil sont nets, l'écran de préparation
  explique le rôle du téléphone et le bilan détaille les parties de chacun.

### Statistiques détaillées par joueur
- La fiche « Stats » d'un joueur affiche le taux de victoire, les points
  moyens par partie, le meilleur score, la meilleure série, la série en
  cours et la plus longue série de défaites.
- Un tableau « Victoires par rôle » donne, pour chaque rôle joué, le nombre
  de parties, de victoires et le taux de réussite.
- La liste des joueurs montre un résumé (parties, taux de victoire, points)
  sans ouvrir la fiche.

### Reprise de soirée, aide-mémoire, recherche et minuteur de débat
- Reprise de soirée : « Continuer la soirée » retrouve les joueurs et la
  dernière composition enregistrée, puis ouvre directement l'écran de
  composition, même après la fermeture de l'application.
- Aide-mémoire des règles : la fenêtre ouverte depuis la pause affiche
  d'abord les rôles présents dans la partie en cours, avec leur nombre.
- Historique : une barre de recherche filtre les parties par joueur, rôle,
  date, vainqueur, groupe ou soirée. Le nombre de parties trouvées s'affiche
  et le bouton « Effacer » retire le filtre.
- Minuteur de débat : durée réglable (désactivé, 1, 2, 3 ou 5 min) dans
  Paramètres → Partie ou avec le bouton « Régler » de l'écran du jour. Le
  bouton lance un compte à rebours, permet de l'arrêter, puis joue une
  alerte sonore et vibre à la fin du temps.

### Le téléphone meneur automatique, encore plus complet
- Mode soirée : enchaîne plusieurs parties avec les mêmes joueurs, cumule
  les points par partie et affiche le classement général final. La soirée
  en cours se reprend depuis l'accueil.
- Historique rejouable : chaque partie archivée garde la date, la soirée
  éventuelle et sa composition ; le bouton « Rejouer cette composition »
  relance les mêmes joueurs avec les mêmes rôles. Les anciennes archives
  restent lisibles.
- Classement des joueurs enrichi : rôle préféré (filtré par groupe), nombre
  de parties et réussite.
- Tutoriel du meneur : 8 étapes courtes, conseils non bloquants au premier
  passage sur chaque écran, écran dédié et réinitialisation dans Paramètres.
- Accessibilité : police OpenDyslexic optionnelle, contraste renforcé
  (clair et sombre) et symboles de camp (V), (L), (S), (C), (A) en plus
  des couleurs.
- Audio : 6 ambiances de nuit, 4 de jour, 2 de soirée et 4 musiques de
  victoire ; en mode automatique, les morceaux tournent d'une partie à
  l'autre. 16 effets sonores dédiés aux rôles et aux moments clés
  (réveil, endormissement, loup, chouette, potion, tir, flûte, aube,
  minuteur, temps écoulé, fanfare...).
- Narration : chaque rôle entend une consigne courte en plus de son appel.

### Correctif : clavier Android natif
- Les champs de saisie (`RoundedInput`) utilisent un champ Android caché
  (`EditText`) pour ouvrir le clavier du système. Le texte saisi est recopié
  dans le champ Kivy.
- Le clavier s'ouvre avec `requestFocus`, `InputMethodManager.showSoftInput`
  et, sur Android 11+, `WindowInsetsController.show(ime())`. Une seconde
  tentative a lieu après 0,3 s si le clavier n'est pas encore ouvert.
- Un appui sur un champ déjà actif relance le clavier, par exemple après
  l'avoir fermé avec le bouton Retour d'Android.
- Le changement de champ ne referme plus le clavier qui vient de s'ouvrir.
- Le clavier SDL de Kivy est désactivé quand le clavier natif est prêt. En cas
  d'échec, l'application revient au clavier SDL habituel et écrit un message
  clair dans le journal Android (`AndroidKeyboard: ...`).
- Le champ actif reste visible au-dessus du clavier : la fenêtre Kivy est
  réduite au-dessus du clavier (Android 15+) et la liste défile jusqu'au champ
  si nécessaire.

### Correctif : curseurs des réglages
- La piste des curseurs (volumes, vitesse de la voix) est maintenant dessinée
  par l'application : la partie colorée et le reste de la piste sont centrés
  sur le bouton rond et alignés, sur tous les écrans.

## 1.0.0.7

### Nouvelles fonctions
- Compositions automatiques : boutons « Modèle Classique » et « Modèle
  Pacte » dans l'écran des rôles, valides de 4 à 30 joueurs (le Voleur ajoute
  deux cartes centrales).
- Minuteur par rôle : réglage propre à chaque rôle dans Paramètres → Partie
  (0 = pas de minuteur), avec retour aux durées par défaut.
- Aide-mémoire des règles : bouton dans l'écran de pause (ordre de la nuit et
  les 19 rôles).
- Annulation de la dernière action du meneur : vote, pouvoir, tir du Chasseur
  ou action de nuit, depuis la pause, le résultat d'une action ou l'écran de
  victoire. L'historique d'annulation est conservé dans la sauvegarde.
- Groupes : « Partir d'un groupe enregistré » depuis Nouvelle partie (noms
  préremplis) et depuis Groupes. La composition est enregistrée avec le
  groupe et rechargée automatiquement avec lui.
- Fin de partie : bouton « Partager » (récapitulatif texte : vainqueur,
  camps, rôles, groupe, date) et bouton « Rejouer » (mêmes joueurs et même
  composition).
- Sauvegarde : « Partager la sauvegarde » copie le fichier dans
  Téléchargements/Loup-Garou (Android 10+) et ouvre le partage Android ;
  « Restaurer une sauvegarde » ouvre le sélecteur de fichiers Android
  (Téléchargements, Drive, etc.) ou un fichier local sur ordinateur.
- Statistiques : filtre par groupe et tableaux « Victoires par camp » et
  « Victoires par rôle ».
- Sons : musique du jour, cloche à l'aube, effet de vote et effet de mort.
- Voix du narrateur : vitesse réglable (50 = vitesse normale) et choix de la
  voix parmi celles du moteur Android.
- Confort : taille du texte (Petit, Normal, Grand), vibration sur les
  confirmations et les révélations (permission Android VIBRATE ajoutée), écran
  maintenu allumé pendant une partie.

Aucun rôle ni barème modifié.

### Correctif : clavier Android sur les champs de saisie
- Les champs de saisie (`RoundedInput`) demandent le clavier de type `text`.
  Kivy utilise `null` par défaut depuis la 2.1, ce qui empêche le clavier de
  s'ouvrir sur certains téléphones Android.
- Le clavier virtuel du système est forcé au démarrage
  (`keyboard_mode = system`, `keyboard_layout = ''`).
- `Window.softinput_mode` passe de `below_target` à `pan` : le système déplace
  la fenêtre au-dessus du clavier, sans les pertes de focus de `below_target`
  sur Android 15 avec les versions récentes de Kivy.
- Version de l'application et `buildozer.spec` mises à jour : 1.0.0.7
  (`android.numeric_version = 102410007`). Aucun rôle ni barème modifié.

## 1.0.0.6

### En cours de développement (version officielle : 1.0.0.6)

#### Règles et textes des 19 rôles alignés sur le texte officiel du Pacte
- Ordre de nuit officiel : Voleur, Cupidon, Voyante, Renard, Enfant Sauvage,
  Salvateur, Chien-Loup, Loup-Garou, Loup-Garou Blanc, Infect Père des Loups,
  Grand Méchant Loup, Sorcière, Joueur de flûte.
- Grand Méchant Loup : la seconde victime est perdue dès qu'un Loup-Garou, un
  Enfant Sauvage ou un Chien-Loup est éliminé, même resté du côté du village
  (ou une carte prise par le Voleur).
- Idiot du Village : une fois gracié, il n'y a pas de nouveau vote le même
  jour ; il perd son droit de vote et la nuit suivante démarre.
- Voleur : il peut garder sa carte, sauf si les deux cartes centrales sont des
  Loups-Garous ; son camp affiché devient « Ambigus ».
- Renard : son pouvoir fonctionne aussi s'il a été infecté et devenu
  Loup-Garou.
- Chasseur : s'il ne reste aucun survivant, aucun camp ne gagne (« Aucune
  victoire »).
- Descriptions des 19 rôles réécrites d'après le Pacte.

#### Correctifs après test des 19 rôles
- Infect Père des Loups : un joueur infecté (Voyante, Sorcière, Salvateur ou
  Renard) garde son pouvoir nocturne et continue de se réveiller chaque nuit,
  en plus de dévorer avec les loups. Le Joueur de flûte infecté devient simple
  Loup-Garou et abandonne son objectif. Les sauvegardes en cours restent
  compatibles.
- Sorcière : une cible de poison invalide ne consomme plus la potion de vie
  ni la victime des loups.
- Ange : s'il est encore en jeu quand le village gagne au premier tour (avant
  l'aube suivante), il devient bien simple Villageois.
- Ange et Joueur de flûte amoureux : s'ils gagnent avec leur propre objectif,
  ils sont comptés gagnants et gardent leur barème dans les statistiques et
  l'écran de victoire.
- Loup-Garou Blanc et Ange : la partie passe directement à l'écran de victoire
  si l'un d'eux gagne en pleine nuit (y compris après un tir du Chasseur), et
  le tour des loups est sauté quand il ne reste que des loups.
- Ancien : message plus clair quand le village perd ses pouvoirs.

#### Barème des points rééquilibré par simulation
- Calibrage refait uniquement sur les 12 compositions représentatives du jeu
  réel (`base_8` à `base_30`, `pacte_15` à `pacte_30`, `solitaires_12` et
  `solitaires_18`), avec les trois comportements du Voleur (toujours garder,
  toujours échanger, choix aléatoire) : 140 000 parties de calibrage (graines
  base 20270210) et 140 000 parties de validation avec un nouveau jeu de
  graines (base 20270320). Les 27 compositions classiques (135 000 parties)
  restent un diagnostic séparé et ne fixent pas le barème. Détail complet dans
  `simulation/RAPPORT.md`.
- Nouveau barème :
  - Villageois : +6 / -1 ; Voleur qui garde sa carte : +5 / -1 ; Voyante,
    Sorcière, Chasseur, Cupidon, Salvateur : +5 / -1 ; Petite Fille, Ancien,
    Idiot du Village, Renard : +6 / -1.
  - Loup-Garou, Grand Méchant Loup et Infect Père des Loups : même ligne
    +3 / -1 (dans une même partie du Pacte, un loup plus puissant n'est pas
    mieux payé que le Loup-Garou ordinaire).
  - Joueur devenu Loup-Garou par changement de camp ou infection (Chien-Loup,
    Enfant Sauvage, joueur infecté) : ligne distincte « Loup-Garou
    (transformé) » +6 / -1.
  - Chien-Loup resté villageois : +7 / -1 ; Enfant Sauvage non transformé :
    +8 / -1 ; Voleur qui échange : barème de la carte prise (la carte
    Loup-Garou donne la ligne Loup-Garou +3 / -1 ; le Voleur resté Voleur
    puis infecté suit la ligne Loup-Garou (transformé)).
  - Joueur de flûte : +3 / 0 ; Loup-Garou Blanc : +9 / 0.
  - Ange : +13 / -4 sur toute la partie. +13 s'il réussit son objectif ;
    s'il devient Villageois : +6 en cas de victoire du village, -4 en cas de
    défaite. Réussir son objectif rapporte nettement plus que devenir
    Villageois.
  - Amoureux (couple) : +30 / 0 (moyenne, fréquence des gains et effet sur le
    classement chiffrés dans le rapport).
  - Rôle final inconnu : +5 / -3 (inchangé).
- Le Voleur qui garde sa carte est désormais simulé (51 104 parties mesurées).
- Recalcul complet : au démarrage et après restauration d'une sauvegarde,
  tous les points archivés (historique, fiches joueurs, statistiques par rôle
  et par camp, classements de groupe et global) sont recalculés avec le
  nouveau barème ; aucun ancien point ne reste. Test dédié dans
  `tests/test_bareme.py`.
- Un barème unique ne peut pas équilibrer toutes les familles de compositions
  (écarts chiffrés par famille et par nombre de joueurs dans le rapport) :
  le Grand Méchant Loup et l'Infect Père des Loups restent positifs mais bas
  (+0,03 environ) ; une piste de barème par famille est proposée dans le
  rapport, non appliquée.
- Outils ajoutés : `simulation/simulate.py`, `simulation/calibrer_bareme.py`,
  `simulation/analyser.py`, `simulation/bareme_1.0.0.6_origine.json`,
  `simulation/bareme_1.0.0.6_refuse.json`,
  `simulation/bareme_1.0.0.6_reequilibre.json`, `simulation/RAPPORT.md`,
  `tests/test_bareme.py`, `tests/test_regles_pacte.py`.

### Version publiée : le Pacte
- Neuf rôles ajoutés : **Ancien**, **Idiot du Village**, **Renard**,
  **Loup-Garou Blanc**, **Ange**, **Grand Méchant Loup**,
  **Infect Père des Loups**, **Chien-Loup** et **Enfant Sauvage**.
- Chaque rôle a sa carte illustrée (`assets/roles/<role>.png`), sa couleur,
  son camp, sa description et son compteur dans la composition. Nouveau camp
  « Ambigus » pour le Chien-Loup et l'Enfant Sauvage.
- Règles adaptées au téléphone unique :
  - Ancien : survit à la première morsure des loups (infection comprise) ;
    éliminé par le village ou un pouvoir, le village perd ses pouvoirs
    (Voyante, Sorcière, Chasseur, Cupidon, Salvateur, Renard).
  - Idiot du Village : le premier vote contre lui est gracié ; le deuxième
    l'élimine.
  - Renard : flaire chaque nuit le joueur central et ses deux voisins vivants ;
    sans loup dans le groupe, il perd son pouvoir. Il peut passer.
  - Loup-Garou Blanc : dévore avec la meute ; une nuit sur deux, il élimine un
    autre loup. Il gagne seul, dernier survivant.
  - Ange : gagne seul s'il est éliminé au premier tour (nuit 1 ou vote du
    jour 1) ; sinon il devient simple Villageois.
  - Grand Méchant Loup : dévore une seconde victime chaque nuit tant qu'aucun
    loup n'est mort ; il ne peut viser un loup ni la victime de la meute.
  - Infect Père des Loups : une fois par partie, transforme la victime des
    loups en Loup-Garou au lieu de la dévorer (sauf Ancien qui résiste).
  - Chien-Loup : choisit la première nuit d'être Villageois ou Loup-Garou.
  - Enfant Sauvage : choisit un modèle la première nuit ; si le modèle meurt,
    il devient Loup-Garou.
- Ordre de nuit complet : Voleur, Cupidon, Chien-Loup, Enfant Sauvage, Renard,
  Salvateur, Voyante, Loup-Garou, Infect Père des Loups, Grand Méchant Loup,
  Loup-Garou Blanc, Sorcière, Joueur de flûte.
- Écrans d'action dédiés : Chien-Loup, Enfant Sauvage, Renard, Infect Père des
  Loups, Grand Méchant Loup et Loup-Garou Blanc, avec minuteur, confirmation
  d'élimination et bouton pour passer.
- Textes de réveil, de rendormissement et de victoire ajoutés à la narration.
- Écran de victoire : titres, couleurs et images dédiés au Loup-Garou Blanc
  (`assets/victory_white_wolf.png`) et à l'Ange (`assets/victory_angel.png`).
- Statistiques : barème par rôle (Ancien, Idiot du Village, Renard, Chien-Loup,
  Enfant Sauvage, Grand Méchant Loup et Infect Père des Loups : +5 / -3 ;
  Loup-Garou Blanc : +12 / -2 ; Ange : +10 / -2). Les victoires solitaires
  sont comptées pour le bon rôle.
- Les parties sans nouveau rôle gardent les mêmes règles et le même écran de
  victoire. Les anciennes sauvegardes restent lisibles avec des valeurs par
  défaut pour les nouveaux champs.

## 1.0.0.5

### Interface
- Refonte visuelle complète : nouveau module `ui.py` (thème clair/sombre,
  boutons arrondis, cartes, champs de saisie, dialogues, barres de progression,
  avatars et pastilles de couleur).
- Accueil illustré (nuit étoilée, lune et village) avec un menu en cartes et
  l'accès direct à la reprise de partie.
- Tous les écrans repensés : configuration, noms, groupes, composition,
  révélation, amoureux, nuit, chasseur, jour, victoire, statistiques, joueurs,
  historique, paramètres et pause.
- Fenêtres d'information et de confirmation arrondies, cohérentes avec le thème.
- Mode sombre appliqué à tous les écrans et dialogues.
- Cartes de rôle : coins arrondis lissés et couleurs de camp lisibles.
- Adaptation aux petits écrans (320×480) et aux grands écrans (412×915) :
  dialogues à hauteur adaptative, listes défilantes, textes d'accueil et
  d'historique raccourcis, carte de rôle centrée.
- Aucune règle du jeu modifiée ; sauvegardes, reprise et statistiques conservées.

### Cartes de rôle
- Nouvelle carte de rôle dessinée en Kivy : fond dégradé, coins arrondis,
  pictogramme vectoriel et couleur de camp (Village, Loups-Garous, Solitaire).
- Illustration PNG utilisée automatiquement si `assets/roles/<role>.png` existe.
- Cartes affichées sur l'écran de découverte du rôle (`RevealScreen`) et sur la
  composition (`RolesScreen`), avec une phrase de description et le camp.
- Visuels fournis pour les 8 rôles existants et les 2 nouveaux rôles.

### Confirmation avant élimination
- Popup « Éliminer <nom> ? » avec Oui / Annuler avant chaque élimination :
  victime des loups, vote du village, dernier tir du chasseur et poison de la
  sorcière.
- Annuler ferme la fenêtre et laisse la sélection intacte.
- Le style vient de `ui.confirm_elimination`, identique aux autres
  confirmations de l'application.

### Musiques
- `audio.py` découvre automatiquement les `.mp3` de `assets/audio/` et les
  classe en ambiance de nuit, ambiance de jour et victoire.
- Boucle d'ambiance et lecture sans plantage si un fichier manque.
- Nouveau choix du thème musical dans les paramètres.
- Les noms `classic-click.mp3`, `Musique-suspense.mp3` et `Victoire.mp3`
  continuent de fonctionner.

### Voix du narrateur
- Réglage de volume (0 à 100 %, défaut 100) et de vitesse de lecture (0 à 100 %,
  défaut 55) dans les paramètres.
- Android : `KEY_PARAM_VOLUME` dans le `Bundle` de `TextToSpeech` et
  `setSpeechRate`.
- PC : volume passé à plyer quand la plateforme l'accepte.
- Deux nouvelles clés de réglage : `narrator_volume` et `narrator_speed`.
  L'ancienne clé `voice_volume` reste lue si la nouvelle est absente.

### Amoureux
- L'écran des amoureux ne s'enchaîne plus tout seul : il reste affiché jusqu'à
  l'appui sur « Continuer la partie ». Aucun minuteur sur cet écran.
- Image de victoire dédiée (`assets/victory_lovers.png`) : village au
  crépuscule rose, couple main dans la main et lune.

### Nouveaux rôles
- **Salvateur** : protège un joueur de la mort des loups chaque nuit, interdit de
  protéger la même personne deux nuits de suite. Unique par partie.
- **Joueur de flûte** : charme deux joueurs par nuit et gagne seul quand tous les
  survivants sont charmés. Unique par partie.
- Compteurs dans la composition, ordre de nuit, écrans d'action, textes de
  narration, cartes de rôle et conditions de victoire.
- Points de statistiques pour les deux rôles et victoire « Joueur de flûte ».
- Image de victoire dédiée (`assets/victory_flute.png`) : village en teinte
  violette, bords fondus, comme celle des Amoureux.
- Cartes de rôle : les images ont des coins arrondis et restent dans la carte.
- Le narrateur ne dit plus à voix haute qui est protégé par le Salvateur ni
  qui a été charmé par le Joueur de flûte.
- Le réglage de vitesse de la voix est supprimé.
- Barème unique : le Joueur de flûte gagne +15 points et perd -2 points.
- Les points archivés sont recalculés au démarrage avec le barème actuel.
- Statistiques : un seul classement, lu dans la base de sauvegarde. L'import
  et l'export des statistiques sont supprimés.
- Écran des statistiques refait : tableau lisible (points, victoires, réussite,
  parties) et barème par rôle.

### Compatibilité et technique
- Les anciennes sauvegardes de partie sont chargées avec des valeurs par défaut
  pour les nouveaux champs.
- Les profils et réglages existants sont conservés, les nouvelles clés ont des
  valeurs par défaut.
- `buildozer.spec` reprend la configuration des versions précédentes :
  paquet `loupgarumobile`, domaine `fr.hiyod02`, version 1.0.0.5
  (`android.numeric_version = 102410005`), portrait, `arm64-v8a`,
  API 35, minimum 24, python-for-android `develop`.
- `android_queries.xml` déclare le service de synthèse vocale (Android 11+).
- Icône de l'application (`assets/icon.png`, 512×512) et écran de chargement
  (`assets/presplash.png`, 1080×1920) à la place de l'image Kivy par défaut.
- Compilation alignée sur l'environnement WSL2 : SDK API 35, NDK 28c,
  python-for-android `develop`.

## 1.0.0.4

- Version de référence : écrans Kivy en Python, rôles de base, statistiques,
  profils SQLite, pause et reprise de partie.
