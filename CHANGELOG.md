# Journal des versions

## 1.0.0.7

### Correctifs après test des 19 rôles
- Infect Père des Loups : un joueur infecté (Voyante, Sorcière, Salvateur ou
  Renard) garde son pouvoir nocturne et continue de se réveiller chaque nuit,
  en plus de dévorer avec les loups. Le Joueur de flûte infecté devient simple
  Loup-Garou et abandonne son objectif. Les sauvegardes en cours restent
  compatibles.
- Grand Méchant Loup : la seconde victime ne se désactive plus quand un
  Chien-Loup resté villageois ou un Enfant Sauvage non transformé meurt ;
  seuls les vrais loups éliminés comptent.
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
- Idiot du Village : après sa grâce, le village refait un vote le même jour
  au lieu de passer à la nuit ; s'il est de nouveau désigné, il est éliminé.
- Ancien : message plus clair quand le village perd ses pouvoirs.

## 1.0.0.6

### Nouveaux rôles : le Pacte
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
