# Rapport de simulation et de barème (version officielle : 1.0.0.6)

Version officielle du jeu : **1.0.0.6**. Ce rapport décrit un changement en cours de développement dans la 1.0.0.6 : le barème des points. Aucun pouvoir de rôle n'a été modifié.

Le barème est calculé par `simulation/calibrer_bareme.py` à partir de `simulation/resultats/calibrage.json`, puis vérifié sur un nouveau jeu de graines par `simulation/analyser.py` à partir de `simulation/resultats/validation.json`.

## 1. Méthode et graines

- **Calibrage** : 12 compositions représentatives du jeu réel (`base_8`, `base_12`, `base_16`, `base_20`, `base_26`, `base_30`, `pacte_15`, `pacte_19`, `pacte_24`, `pacte_30`, `solitaires_12`, `solitaires_18`), 5 000 parties par série, **140 000 parties** au total. Graine de la partie i de la composition n = **20270210 + 100000 × n + i** (n = numéro dans `simulation/resultats/compositions.json`, de 0 à 38).
- **Trois politiques du Voleur** quand la composition contient un Voleur (base_12 à base_30, pacte_19, pacte_24, pacte_30) : `echange` (toujours échanger, carte centrale au hasard), `garde` (toujours garder sa carte, sauf si les deux cartes centrales sont des Loups-Garous) et `aleatoire` (garder ou échanger au hasard, 50/50, sauf obligation). Les trois politiques utilisent les mêmes graines pour une même composition (comparaison appariée). `base_8`, `pacte_15`, `solitaires_12` et `solitaires_18` n'ont pas de Voleur et ne sont jouées qu'une fois.
- **Validation** : les mêmes 12 compositions et les mêmes politiques, avec un **nouveau jeu de graines** : graine = **20270320 + 100000 × n + i**, **140 000 parties**.
- **Diagnostic classique séparé** : les 27 compositions classiques (Villageois contre Loups-Garous, 4 à 30 joueurs), 5 000 parties chacune, **135 000 parties**, mêmes graines de validation. Elles **ne servent pas** à fixer le barème principal ; elles ne sont pas comptées dans les moyennes des 19 rôles ci-dessous.
- Bots inchangés : la vraie logique `game.Game` est utilisée ; les bots votent au hasard ou suivent l'accusation publique de la Voyante et du Renard (voir les limites).

## 2. Barèmes : origine, refusé, proposé

| Ligne | Barème d'origine (1.0.0.6 publié) | Barème refusé | Barème proposé (1.0.0.6 en préparation) |
|---|---|---|---|
| Villageois | +5 / -3 | +8 / -1 | +6 / -1 |
| Voyante | +5 / -3 | +5 / -1 | +5 / -1 |
| Sorcière | +5 / -3 | +5 / -1 | +5 / -1 |
| Chasseur | +5 / -3 | +5 / -1 | +5 / -1 |
| Cupidon | +5 / -3 | +5 / -1 | +5 / -1 |
| Salvateur | +5 / -3 | +5 / -1 | +5 / -1 |
| Petite Fille | +5 / -3 | +6 / -1 | +6 / -1 |
| Ancien | +5 / -3 | +6 / -1 | +6 / -1 |
| Idiot du Village | +5 / -3 | +6 / -1 | +6 / -1 |
| Renard | +5 / -3 | +6 / -1 | +6 / -1 |
| Voleur | +5 / -3 | +8 / -1 | +5 / -1 |
| Chien-Loup | +5 / -3 | +5 / -3 | +7 / -1 (reste villageois) |
| Enfant Sauvage | +5 / -3 | +8 / -1 | +8 / -1 |
| Loup-Garou | +5 / -3 | +3 / -5 | +3 / -1 |
| Grand Méchant Loup | +5 / -3 | +6 / -1 | +3 / -1 |
| Infect Père des Loups | +5 / -3 | +6 / -1 | +3 / -1 |
| Joueur de flûte | +15 / -2 | +3 / 0 | +3 / 0 |
| Loup-Garou Blanc | +12 / -2 | +9 / 0 | +9 / 0 |
| Ange | +10 / -2 | +1 / -2 | +13 / -4 (objectif) ; +6 après transformation |
| Loup-Garou (transformé) | — (rôle final) | — (rôle final) | +6 / -1 |
| Ange (après transformation, victoire) | — | — | +6 (victoire) / -4 (défaite) |
| Amoureux (couple) | +10 / -2 | +30 / 0 | +30 / 0 |

- **Barème d'origine** : `simulation/bareme_1.0.0.6_origine.json` (+5/-3 pour presque tous les rôles, couple +10/-2).
- **Barème refusé** : `simulation/bareme_1.0.0.6_refuse.json` (premier rééquilibrage : Villageois +8/-1, Loup-Garou +3/-5, Grand Méchant Loup et Infect +6/-1, Ange +1, Loup-Garou Blanc +9/0, Flûte +3/0, couple +30/0). Il mélangeait les 27 compositions classiques avec les compositions réelles, réglait l'Ange sur ses seules victoires et ne simulait jamais le Voleur qui garde sa carte.
- **Barème proposé** : calculé uniquement sur les 12 compositions représentatives (`simulation/bareme_1.0.0.6_reequilibre.json`, appliqué dans `statistics.py`).

## 3. Calibrage par groupe (12 compositions représentatives)

| Groupe | Parties | Taux victoire | Origine | Refusé | Proposé | Moyenne attendue | Écart à +1 |
|---|---|---|---|---|---|---|---|
| Village (simple) | 831951 | 29,08 % | +5 / -3 | +8 / -1 | +6 / -1 | +1,035 | +0,035 |
| Rôles du village : Voyante, Sorcière, Chasseur, Cupidon, Salvateur | 562441 | 31,96 % | +5 / -3 | +5 / -1 | +5 / -1 | +0,917 | -0,083 |
| Rôles du village : Petite Fille, Ancien, Idiot du Village, Renard | 388277 | 29,37 % | +5 / -3 | +6 / -1 | +6 / -1 | +1,056 | +0,056 |
| Loups-Garous (Loup-Garou, Grand Méchant Loup, Infect Père des Loups) | 563449 | 48,64 % | +5 / -3 | +3 / -5 | +3 / -1 | +0,946 | -0,054 |
| Loup-Garou (transformé : changement de camp ou infection) | 79048 | 28,17 % | — | — | +6 / -1 | +0,972 | -0,028 |
| Chien-Loup resté villageois | 20212 | 25,52 % | +5 / -3 | +5 / -3 | +7 / -1 | +1,042 | +0,042 |
| Enfant Sauvage non transformé | 23249 | 21,91 % | +5 / -3 | +8 / -1 | +8 / -1 | +0,972 | -0,028 |
| Voleur qui garde sa carte | 51104 | 31,72 % | +5 / -3 | +8 / -1 | +5 / -1 | +0,903 | -0,097 |
| Joueur de flûte | 51415 | 34,96 % | +15 / -2 | +3 / 0 | +3 / 0 | +1,049 | +0,049 |
| Loup-Garou Blanc | 53656 | 11,13 % | +12 / -2 | +9 / 0 | +9 / 0 | +1,002 | +0,002 |
| Ange (toutes les parties où l'Ange est distribué) | 56364 | 37,11 % | — | +1 / -2 | +13 / -4 ; +6 si devient Villageois (victoire) | +0,907 | -0,093 |

Moyenne attendue par famille de compositions (taux de victoire → moyenne avec le barème proposé) :

| Groupe | base | pacte | solitaires |
|---|---|---|---|
| Village (simple) | 32,08 % → +1,246 | 21,12 % → +0,478 | 37,58 % → +1,630 |
| Rôles du village : Voyante, Sorcière, Chasseur, Cupidon, Salvateur | 36,83 % → +1,210 | 22,49 % → +0,350 | 37,37 % → +1,242 |
| Rôles du village : Petite Fille, Ancien, Idiot du Village, Renard | 34,48 % → +1,414 | 22,12 % → +0,549 | 38,26 % → +1,678 |
| Loups-Garous (Loup-Garou, Grand Méchant Loup, Infect Père des Loups) | 66,01 % → +1,640 | 26,39 % → +0,055 | 8,23 % → -0,671 |
| Loup-Garou (transformé : changement de camp ou infection) | — | 28,17 % → +0,972 | — |
| Chien-Loup resté villageois | — | 25,52 % → +1,042 | — |
| Enfant Sauvage non transformé | — | 21,91 % → +0,972 | — |
| Voleur qui garde sa carte | 36,45 % → +1,187 | 23,53 % → +0,412 | — |
| Joueur de flûte | — | 35,61 % → +1,068 | 32,13 % → +0,964 |
| Loup-Garou Blanc | — | 11,45 % → +1,031 | 9,64 % → +0,867 |

L'Ange n'est distribué que dans les familles `pacte` et `solitaires` ; sa moyenne par famille est donnée en section 5.

### Ange

La ligne Ange (+13 / -4) s'applique à toute la partie : +13 si l'objectif est réussi ; s'il devient Villageois : +6 en cas de victoire, -4 en cas de défaite. Réussir son objectif rapporte 13, contre 6 pour une victoire de Villageois.
Mesures du calibrage : 56364 parties où l'Ange est distribué, objectif réussi 7852 fois (13,93 %), échec (devient Villageois ou est infecté) 45541 fois avec 28,63 % de victoires et une moyenne de -1,137 ; 2971 parties d'Ange amoureux (barème du couple). Moyenne totale : +0,907.

Avec le barème refusé (+1 pour l'objectif, puis +8/-1 en devenant Villageois), l'Ange gagnait +1 en réussissant son objectif contre +8 en simple victoire de Villageois : réussir son objectif rapportait moins que devenir Villageois. C'est refusé.

### Amoureux (couple)

Atteindre +1 exigerait un bonus d'environ +55 (pénalité 0), au-delà du plafond +30 : bonus plafonné à +30, moyenne 0,550. Écart-type 4,03 ; le +30 est gagné dans 1,83 % des parties jouées par un amoureux.
Fréquence des gains de +30 : 1,83 % des parties jouées par un amoureux ; écart-type 4.03 (détail et effet sur le classement en section 11).

## 4. Résultats des 19 rôles (validation, nouveau jeu de graines)

Rôle tiré au sort : une ligne par joueur et par partie. « Barème effectif » rappelle les lignes qui s'appliquent selon l'issue. La zone visée est **+0,70 à +1,30 point par partie**.

| Rôle | Parties distribuées | Taux de victoire | Barème effectif | Points moyens | Écart à +1 | Dans la zone 0,70–1,30 ? |
|---|---|---|---|---|---|---|
| Villageois | 899298 | 26,69 % | +6 / -1 | +0,968 | -0,032 | oui |
| Voyante | 128837 | 29,15 % | +5 / -1 | +0,887 | -0,113 | oui |
| Sorcière | 128390 | 28,91 % | +5 / -1 | +0,863 | -0,137 | oui |
| Chasseur | 123702 | 29,40 % | +5 / -1 | +0,908 | -0,092 | oui |
| Cupidon | 118729 | 28,66 % | +5 / -1 | +0,867 | -0,133 | oui |
| Salvateur | 118972 | 28,67 % | +5 / -1 | +0,837 | -0,163 | oui |
| Petite Fille | 95880 | 26,59 % | +6 / -1 | +0,958 | -0,042 | oui |
| Ancien | 118732 | 27,80 % | +6 / -1 | +1,056 | +0,056 | oui |
| Idiot du Village | 106111 | 26,49 % | +6 / -1 | +0,954 | -0,046 | oui |
| Renard | 100922 | 26,42 % | +6 / -1 | +0,959 | -0,041 | oui |
| Voleur | 120000 | 30,80 % | +5 / -1 s'il garde sa carte ; barème de la carte prise (+3 / -1 pour la carte Loup-Garou ; +6 / -1 s'il est infecté après avoir gardé sa carte) | +0,946 | -0,054 | oui |
| Chien-Loup | 46238 | 24,84 % | +7 / -1 resté villageois ; +6 / -1 devenu Loup-Garou | +0,931 | -0,069 | oui |
| Enfant Sauvage | 46457 | 24,89 % | +8 / -1 non transformé ; +6 / -1 transformé | +1,032 | +0,032 | oui |
| Loup-Garou | 505909 | 48,93 % | +3 / -1 | +1,135 | +0,135 | oui |
| Grand Méchant Loup | 46223 | 23,54 % | +3 / -1 | +0,032 | -0,968 | non (trop bas) |
| Infect Père des Loups | 46319 | 23,77 % | +3 / -1 | +0,033 | -0,967 | non (trop bas) |
| Joueur de flûte | 56475 | 33,11 % | +3 / 0 | +1,016 | +0,016 | oui |
| Loup-Garou Blanc | 56448 | 10,51 % | +9 / 0 | +1,021 | +0,021 | oui |
| Ange | 56358 | 37,11 % | +13 objectif ; +6 / -4 après transformation | +0,904 | -0,096 | oui |

**Rôles hors de la zone :**

- **Grand Méchant Loup** : +0,032 par partie (moyennes par famille : pacte +0,032).
- **Infect Père des Loups** : +0,033 par partie (moyennes par famille : pacte +0,033).
- Explication : les trois loups de la meute partagent volontairement le même barème (+3 / -1, taux de victoire regroupé 48,64 %) pour qu'un loup plus puissant ne soit pas mieux payé que le Loup-Garou ordinaire dans une même partie du Pacte. Le Loup-Garou distribué apparaît aussi dans les compositions `base` (où les loups gagnent souvent) et `solitaires` (où ils gagnent rarement), alors que le Grand Méchant Loup et l'Infect Père des Loups n'existent que dans les compositions du Pacte. Avec un barème unique par rôle, impossible de mettre les trois à +1 : +3 / -1 est le couple qui rapproche le groupe de +1 tout en gardant les trois loups positifs (le Loup-Garou distribué ressort à +1,135, dans la zone). Voir la section 13 pour les écarts chiffrés et la proposition alternative.

Aucun rôle ne reste systématiquement négatif sur l'ensemble des 12 compositions représentatives. Par famille, les loups restent légèrement négatifs dans `solitaires` et dans `pacte_15` et `pacte_19` (Loup-Garou distribué) : voir le tableau de la section 6, c'est la conséquence chiffrée du barème unique (section 13).

## 5. Résultats par famille de compositions (validation)

Chaque cellule : taux de victoire → points moyens par partie.

| Rôle | base (6 compositions) | pacte (4 compositions) | solitaires (2 compositions) |
|---|---|---|---|
| Villageois | 29,26 % → +1,159 | 19,94 % → +0,475 | 35,25 % → +1,545 |
| Voyante | 33,54 % → +1,185 | 20,90 % → +0,351 | 35,44 % → +1,205 |
| Sorcière | 33,20 % → +1,152 | 20,83 % → +0,341 | 35,32 % → +1,192 |
| Chasseur | 33,12 % → +1,164 | 21,44 % → +0,392 | 35,39 % → +1,186 |
| Cupidon | 32,52 % → +1,126 | 21,15 % → +0,371 | 34,62 % → +1,202 |
| Salvateur | 32,36 % → +1,073 | 20,99 % → +0,363 | 35,47 % → +1,198 |
| Petite Fille | 30,63 % → +1,245 | 21,23 % → +0,576 | — |
| Ancien | 32,52 % → +1,407 | 20,24 % → +0,496 | 34,44 % → +1,550 |
| Idiot du Village | 30,78 % → +1,266 | 20,60 % → +0,522 | 34,26 % → +1,548 |
| Renard | 31,27 % → +1,321 | 20,69 % → +0,532 | — |
| Voleur | 35,99 % → +1,229 | 22,16 % → +0,474 | — |
| Chien-Loup | — | 24,84 % → +0,931 | — |
| Enfant Sauvage | — | 24,89 % → +1,032 | — |
| Loup-Garou | 60,59 % → +1,645 | 25,41 % → +0,094 | 7,76 % → -0,605 |
| Grand Méchant Loup | — | 23,54 % → +0,032 | — |
| Infect Père des Loups | — | 23,77 % → +0,033 | — |
| Joueur de flûte | — | 33,70 % → +1,038 | 30,39 % → +0,912 |
| Loup-Garou Blanc | — | 10,73 % → +1,041 | 9,48 % → +0,927 |
| Ange | — | 34,30 % → +0,617 | 50,16 % → +2,231 |

## 6. Résultats par nombre de joueurs (validation, moyennes par partie et taux de victoire)

Chaque cellule : moyenne (taux de victoire). Les séries d'une même composition sont regroupées (trois politiques du Voleur, ou une seule sans Voleur).

### Rôles du village

| Composition | Joueurs | Parties | Villageois | Voyante | Renard (groupe) |
|---|---|---|---|---|---|
| `base_8` | 8 | 5000 | +2,239 (39,1 %) | +2,008 (40,3 %) | — |
| `base_12` | 12 | 15000 | +2,048 (40,1 %) | +1,727 (41,0 %) | — |
| `base_16` | 16 | 15000 | +1,921 (39,5 %) | +1,563 (40,0 %) | +1,996 (40,1 %) |
| `base_20` | 20 | 15000 | +1,372 (32,2 %) | +1,085 (32,9 %) | +1,491 (33,4 %) |
| `base_26` | 26 | 15000 | +1,065 (28,3 %) | +0,805 (28,7 %) | +1,121 (28,8 %) |
| `base_30` | 30 | 15000 | +0,682 (23,0 %) | +0,502 (23,6 %) | +0,723 (23,4 %) |
| `pacte_15` | 15 | 5000 | +0,009 (14,4 %) | -0,100 (14,6 %) | +0,036 (14,8 %) |
| `pacte_19` | 19 | 15000 | +0,821 (24,3 %) | +0,646 (25,3 %) | +0,863 (24,9 %) |
| `pacte_24` | 24 | 15000 | +0,521 (20,5 %) | +0,342 (20,6 %) | +0,535 (20,6 %) |
| `pacte_30` | 30 | 15000 | +0,381 (18,8 %) | +0,239 (19,1 %) | +0,387 (18,9 %) |
| `solitaires_12` | 12 | 5000 | +1,556 (36,5 %) | +1,191 (36,5 %) | — |
| `solitaires_18` | 18 | 5000 | +1,538 (34,5 %) | +1,218 (34,4 %) | — |

### Loups-Garous, transformés et solitaires

| Composition | Joueurs | Parties | Loup-Garou | Grand Méchant Loup | Infect Père des Loups | Loup-Garou (transformé) | Joueur de flûte | Loup-Garou Blanc |
|---|---|---|---|---|---|---|---|---|
| `base_8` | 8 | 5000 | +1,870 (38,8 %) | — | — | — | — | — |
| `base_12` | 12 | 15000 | +1,384 (48,0 %) | — | — | — | — | — |
| `base_16` | 16 | 15000 | +1,289 (50,1 %) | — | — | — | — | — |
| `base_20` | 20 | 15000 | +1,544 (58,9 %) | — | — | — | — | — |
| `base_26` | 26 | 15000 | +1,713 (64,9 %) | — | — | — | — | — |
| `base_30` | 30 | 15000 | +1,930 (70,9 %) | — | — | — | — | — |
| `pacte_15` | 15 | 5000 | -0,095 (22,6 %) | -0,095 (22,6 %) | -0,095 (22,6 %) | +0,858 (26,5 %) | +1,080 (35,1 %) | +1,118 (12,4 %) |
| `pacte_19` | 19 | 15000 | -0,117 (19,1 %) | -0,094 (19,1 %) | -0,105 (19,4 %) | +0,700 (24,3 %) | +0,973 (31,8 %) | +0,999 (9,9 %) |
| `pacte_24` | 24 | 15000 | +0,054 (24,1 %) | +0,057 (24,1 %) | +0,068 (24,3 %) | +1,016 (28,8 %) | +1,055 (34,0 %) | +1,076 (11,0 %) |
| `pacte_30` | 30 | 15000 | +0,171 (27,6 %) | +0,176 (27,6 %) | +0,176 (27,7 %) | +1,233 (31,9 %) | +1,070 (34,7 %) | +1,019 (10,6 %) |
| `solitaires_12` | 12 | 5000 | -0,733 (6,7 %) | — | — | — | +0,929 (31,0 %) | +0,799 (8,9 %) |
| `solitaires_18` | 18 | 5000 | -0,520 (8,5 %) | — | — | — | +0,894 (29,8 %) | +1,054 (10,1 %) |

## 7. Cohérence dans une même partie

### Loup-Garou, Grand Méchant Loup et Infect Père des Loups

Les trois loups de la meute partagent la **même ligne** (+3 / -1), calculée sur leur taux de victoire regroupé (48,64 % sur les 12 compositions). Dans une même partie du Pacte, les trois ont le même taux de victoire et reçoivent donc exactement les mêmes points : aucun loup plus puissant n'est mieux payé que le Loup-Garou ordinaire.

| Composition du Pacte | Joueurs | Loup-Garou | Grand Méchant Loup | Infect Père des Loups |
|---|---|---|---|---|
| `pacte_15` | 15 | 22,62 % → -0,095 | 22,62 % → -0,095 | 22,62 % → -0,095 |
| `pacte_19` | 19 | 19,07 % → -0,117 | 19,10 % → -0,094 | 19,43 % → -0,105 |
| `pacte_24` | 24 | 24,10 % → +0,054 | 24,07 % → +0,057 | 24,34 % → +0,068 |
| `pacte_30` | 30 | 27,62 % → +0,171 | 27,64 % → +0,176 | 27,73 % → +0,176 |

Conséquence du barème unique : sur l'ensemble des 12 compositions, le Loup-Garou distribué sort à +1,135, dans la zone +0,70 à +1,30, tandis que le Grand Méchant Loup et l'Infect Père des Loups restent positifs mais bas (+0,032 et +0,033) : ils ne sortent que dans les compositions du Pacte, où les loups gagnent moins souvent. C'est un compromis assumé, détaillé en section 13.

### Loup-Garou (transformé)

Les joueurs devenus Loup-Garou par changement de camp ou infection (Chien-Loup ou Enfant Sauvage transformé, joueur infecté) suivent une ligne distincte **+6 / -1** ; le Voleur qui prend la carte Loup-Garou suit la ligne Loup-Garou +3 / -1, comme un Loup-Garou distribué. La ligne Loup-Garou (transformé) est plus favorable que la ligne Loup-Garou parce que le taux de victoire d'un transformé est bien plus bas (28,28 % contre 53,11 %). Conséquence dans une même partie du Pacte : un transformé et un Loup-Garou qui gagnent ensemble touchent respectivement +6 et +3. C'est le barème distinct demandé pour les changements de camp, qui permet au Chien-Loup et à l'Enfant Sauvage de finir proches de +1.

### Villageois et rôles spéciaux du Village

Aucun rôle spécial du village n'a un barème plus favorable que le Villageois : Villageois +6 / -1 ; Renard, Idiot du Village, Petite Fille et Ancien +6 / -1 ; Voyante, Sorcière, Chasseur, Cupidon et Salvateur +5 / -1. Les lignes sont calculées sur les mêmes 12 compositions, par groupe de taux de victoire proches (écart inférieur à 3 points de pourcentage à l'intérieur d'un groupe). Dans une même composition, les écarts de points entre ces rôles viennent uniquement de leur taux de victoire mesuré, pas de leur composition d'origine.

## 8. Chien-Loup et Enfant Sauvage

Un joueur devenu Loup-Garou par changement de camp ou infection (Chien-Loup ou Enfant Sauvage transformé, joueur infecté) suit un barème distinct : **+6 / -1**. Un Chien-Loup resté villageois suit sa ligne +7 / -1 ; un Enfant Sauvage non transformé suit +8 / -1. Le Voleur qui prend la carte Loup-Garou suit la ligne Loup-Garou +3 / -1.

| Source | Rôle | Issue | Parties | Taux de victoire | Barème | Points moyens |
|---|---|---|---|---|---|---|
| Calibrage | Chien-Loup | resté villageois (a choisi village) | 20212 | 25,52 % | +7 / -1 | +1,042 |
| Calibrage | Chien-Loup | devenu Loup-Garou (a choisi loup) | 22725 | 27,77 % | +6 / -1 | +0,944 |
| Calibrage | Chien-Loup | amoureux (barème du couple) | 3262 | 0,64 % | +30 / 0 | +0,193 |
| Calibrage | Chien-Loup | **total du rôle tiré au sort** | 46199 | 24,87 % | — | +0,934 |
| Validation | Chien-Loup | resté villageois (a choisi village) | 20210 | 25,34 % | +7 / -1 | +1,027 |
| Validation | Chien-Loup | devenu Loup-Garou (a choisi loup) | 22723 | 27,92 % | +6 / -1 | +0,955 |
| Validation | Chien-Loup | amoureux (barème du couple) | 3305 | 0,61 % | +30 / 0 | +0,182 |
| Validation | Chien-Loup | **total du rôle tiré au sort** | 46238 | 24,84 % | — | +0,931 |
| Calibrage | Enfant Sauvage | resté Enfant Sauvage (non transformé) | 22791 | 21,91 % | +8 / -1 | +0,972 |
| Calibrage | Enfant Sauvage | devenu Loup-Garou (modèle éliminé) | 20445 | 32,02 % | +6 / -1 | +1,242 |
| Calibrage | Enfant Sauvage | amoureux (barème du couple) | 3218 | 0,40 % | +30 / 0 | +0,121 |
| Calibrage | Enfant Sauvage | **total du rôle tiré au sort** | 46454 | 24,87 % | — | +1,032 |
| Validation | Enfant Sauvage | resté Enfant Sauvage (non transformé) | 22792 | 21,87 % | +8 / -1 | +0,968 |
| Validation | Enfant Sauvage | devenu Loup-Garou (modèle éliminé) | 20453 | 32,11 % | +6 / -1 | +1,248 |
| Validation | Enfant Sauvage | amoureux (barème du couple) | 3212 | 0,37 % | +30 / 0 | +0,112 |
| Validation | Enfant Sauvage | **total du rôle tiré au sort** | 46457 | 24,89 % | — | +1,032 |

Par famille de compositions (validation) :

| Rôle | Famille | Issue | Parties | Taux de victoire | Points moyens |
|---|---|---|---|---|---|
| Chien-Loup | pacte | resté villageois (a choisi village) | 20210 | 25,34 % | +1,027 |
| Chien-Loup | pacte | devenu Loup-Garou (a choisi loup) | 22723 | 27,92 % | +0,955 |
| Chien-Loup | pacte | amoureux (barème du couple) | 3305 | 0,61 % | +0,182 |
| Chien-Loup | pacte | **total** | 46238 | 24,84 % | +0,931 |
| Enfant Sauvage | pacte | resté Enfant Sauvage (non transformé) | 22792 | 21,87 % | +0,968 |
| Enfant Sauvage | pacte | devenu Loup-Garou (modèle éliminé) | 20453 | 32,11 % | +1,248 |
| Enfant Sauvage | pacte | amoureux (barème du couple) | 3212 | 0,37 % | +0,112 |
| Enfant Sauvage | pacte | **total** | 46457 | 24,89 % | +1,032 |

## 9. Ange

L'Ange est calibré sur **toutes** les parties où l'Ange est distribué, pas seulement ses victoires. La ligne Ange s'applique à toute la partie : +13 s'il réussit son objectif (éliminé au 1er tour), -4 s'il échoue ; s'il devient Villageois (ou est infecté), une victoire de son camp rapporte +6 (bonus du Villageois) et une défaite -4.

| Source | Parties avec Ange | Objectif réussi | % objectif | Gain objectif | Échec (devient Villageois) | Taux victoire après échec | Moyenne après échec | Ange amoureux | Moyenne amoureux | Moyenne totale |
|---|---|---|---|---|---|---|---|---|---|---|
| calibrage | 56364 | 7852 | 13,93 % | +13 | 45541 | 28,63 % | -1,137 | 2971 | +0,283 | +0,907 |
| validation | 56358 | 7828 | 13,89 % | +13 | 45566 | 28,67 % | -1,133 | 2964 | +0,273 | +0,904 |

Réussir son objectif rapporte +13, contre +6 pour une victoire de Villageois (et -4 en cas de défaite) : c'est nettement plus que devenir Villageois. La moyenne totale de l'Ange est proche de +1.

## 10. Voleur

Trois comportements du Voleur sont simulés (validation, séries séparées) :

| Politique du Voleur | Parties avec Voleur | % garde sa carte | % échange | Taux de victoire | Points moyens | Garde sa carte : parties | Garde : taux de victoire | Garde : points moyens |
|---|---|---|---|---|---|---|---|---|
| aleatoire | 40000 | 42,60 % | 57,40 % | 30,85 % | +0,952 | 17042 | 31,87 % | +0,912 |
| echange | 40000 | 0,00 % | 100,00 % | 32,41 % | +1,048 | 0 | — | — |
| garde | 40000 | 85,20 % | 14,80 % | 29,14 % | +0,839 | 34079 | 31,73 % | +0,904 |

Ensemble des trois politiques : 120000 parties avec un Voleur, taux de victoire 30,80 %, moyenne +0,946. Le barème du Voleur qui garde sa carte (+5 / -1) repose sur 51121 parties simulées où il garde sa carte (taux de victoire 31,77 %). Quand il échange, il suit le barème de la carte prise : la carte Loup-Garou donne la ligne Loup-Garou +3 / -1 (12 528 parties, taux de victoire 53,91 %). S'il garde sa carte de Voleur puis est infecté par l'Infect Père des Loups, il suit la ligne Loup-Garou (transformé).

Détail des issues du Voleur (trois politiques regroupées, validation) :

| Issue | Parties | Taux de victoire | Barème appliqué | Points moyens |
|---|---|---|---|---|
| garde sa carte | 51121 | 31,77 % | +5 / -1 | +0,906 |
| Villageois | 18089 | 29,94 % | +6 / -1 | +1,096 |
| Loup-Garou (carte Loup-Garou prise) | 12528 | 53,91 % | +3 / -1 | +1,156 |
| amoureux (barème du couple) | 10989 | 1,56 % | +30 / 0 | +0,467 |
| Ancien | 2675 | 33,57 % | +6 / -1 | +1,350 |
| Voyante | 2548 | 34,93 % | +5 / -1 | +1,096 |
| Cupidon | 2497 | 33,32 % | +5 / -1 | +0,999 |
| Chasseur | 2465 | 33,55 % | +5 / -1 | +1,013 |
| Sorcière | 2464 | 33,16 % | +5 / -1 | +0,989 |
| Salvateur | 2403 | 32,38 % | +5 / -1 | +0,943 |
| Petite Fille | 2027 | 30,19 % | +6 / -1 | +1,113 |
| Renard | 1983 | 29,65 % | +6 / -1 | +1,076 |
| Idiot du Village | 1971 | 29,02 % | +6 / -1 | +1,031 |
| Loup-Garou (transformé : Voleur resté Voleur puis infecté) | 1816 | 23,84 % | +6 / -1 | +0,669 |
| Loup-Garou Blanc | 1058 | 13,52 % | +9 / 0 | +1,216 |
| Infect Père des Loups | 1056 | 22,44 % | +3 / -1 | -0,102 |
| Grand Méchant Loup | 989 | 25,38 % | +3 / -1 | +0,015 |
| Joueur de flûte | 751 | 37,68 % | +3 / 0 | +1,130 |
| Enfant Sauvage | 446 | 20,63 % | +8 / -1 | +0,857 |
| Ange | 124 | 100,00 % | +13 / -4 | +13,000 |

## 11. Amoureux

Le barème du couple est +30 / 0 : un amoureux gagne +30 si le couple gagne, 0 sinon. Un rôle solitaire amoureux qui gagne avec son propre objectif garde son propre barème (il n'est pas compté dans les gains de +30).

| Source | Type d'amoureux | Parties jouées (2 par couple) | Taux de victoire | Gains de +30 | Fréquence des +30 | Points moyens | Victoires objectif solitaire |
|---|---|---|---|---|---|---|---|
| calibrage | camps opposés | 78106 | 4,07 % | 3178 | 4,07 % | +1,221 | 3 |
| calibrage | même camp | 143014 | 0,60 % | 842 | 0,59 % | +0,177 | 14 |
| calibrage | solitaire | 21998 | 8,32 % | 412 | 1,87 % | +1,168 | 1419 |
| validation | camps opposés | 78020 | 4,08 % | 3182 | 4,08 % | +1,224 | 3 |
| validation | même camp | 143030 | 0,58 % | 812 | 0,57 % | +0,171 | 14 |
| validation | solitaire | 22054 | 8,40 % | 426 | 1,93 % | +1,190 | 1426 |

- **Moyenne** du barème du couple : +0,549 par partie (taux de victoire 1,83 %, plafond +30 oblige).
- **Fréquence des gains de +30** : 1,83 % des parties jouées par un amoureux (soit environ 4,8 % des points distribués au total, pour 8,3 % des lignes jouées).
- **Variance** : écart-type 4.02 pour le couple (gain +30 ou 0), contre Villageois 3.18, Voyante 2.80, Renard 3.17, Loup-Garou 2.00, Joueur de flûte 1.43, Loup-Garou Blanc 2.81 pour les lignes ordinaires. Le +30 est un gain rare et élevé : c'est le prix à payer pour approcher +1 avec un taux de victoire de 1,83 % ; sans lui (barème 0/0) le couple vaudrait 0 point.
- **Effet sur le classement** (simulation simplifiée : 12000 groupes de 6 joueurs, 20 parties chacun, tirages selon les fréquences mesurées en validation) : la tête du classement a au moins un gain de +30 dans 14,32 % des groupes ; retirer les gains du couple changerait le premier dans 11,43 % des groupes ; les ramener à +10 changerait le premier dans 7,87 % des groupes. Le gain de +30 reste donc un événement rare qui pèse sur le classement. **Le +30 / 0 est conservé** : c'est le seul moyen, avec un plafond à +30, d'approcher +1 pour un amoureux (moyenne +0,549 ; sans gain, 0 point) ; son écart-type (4.02) reste du même ordre que celui de la ligne Villageois ; il ne domine pas le classement (pas de gain de +30 chez la tête dans 85,68 % des groupes) et il est symétrique pour les deux amoureux. Un montant plus faible (par exemple +10) réduirait l'effet sur le classement mais éloignerait la moyenne de +1.

## 12. Diagnostic classique séparé (non utilisé pour le barème)

135 000 parties (27 compositions classiques, 5 000 chacune). Avec le barème proposé, le Villageois distribué y marque -0,348 (taux de victoire 9,31 %) et le Loup-Garou distribué +2,643 (taux de victoire 91,07 %). Ces compositions ne contiennent aucun pouvoir : elles montrent surtout que le barème unique ne peut pas être juste à la fois dans le jeu classique et dans le jeu réel.

| Composition classique | Joueurs | Parties avec Villageois | Moyenne Villageois | Moyenne Loup-Garou |
|---|---|---|---|---|
| `classique_04` | 4 | 15000 | +1,682 | +1,467 |
| `classique_08` | 8 | 30000 | +0,898 | +1,915 |
| `classique_12` | 12 | 45000 | +0,320 | +2,246 |
| `classique_19` | 19 | 70000 | -0,139 | +2,508 |
| `classique_30` | 30 | 110000 | -0,737 | +2,850 |

## 13. Un barème unique ne peut pas équilibrer toutes les tailles de partie

Les taux de victoire dépendent fortement de la famille de compositions et du nombre de joueurs : par exemple le Loup-Garou distribué gagne 38,82 % en `base_8`, 70,89 % en `base_30`, 22,62 % en `pacte_15` et 6,68 % en `solitaires_12` ; le Villageois gagne 39,09 % en `base_8` et 14,42 % en `pacte_15`. À taille presque égale, deux familles diffèrent donc autant qu'entre deux tailles : un barème par tranche de joueurs ne réglerait pas le problème. **Un barème unique par rôle ne peut pas mettre tous les rôles dans la zone +0,70 à +1,30 dans toutes les familles.** Le barème proposé est le compromis le moins mauvais sur les 12 compositions représentatives (chaque partie pèse pareil) ; ses écarts sont chiffrés aux sections 3, 4, 5 et 6. Les sections 5 et 6 montrent les familles où un rôle sort de la zone (notamment les loups en `base`, `pacte` et le Loup-Garou en `solitaires`).

**Proposition alternative (non appliquée dans la 1.0.0.6)** : un barème par famille de compositions. Calculé séparément sur chaque famille avec la même méthode, il donnerait :

| Groupe | base | pacte | solitaires |
|---|---|---|---|
| Village (simple) | 32,08 % : +5 / -1 (compromis +6 / -1) | 21,12 % : +8 / -1 (compromis +6 / -1) | 37,58 % : +6 / -2 (compromis +6 / -1) |
| Rôles du village : Voyante, Sorcière, Chasseur, Cupidon, Salvateur | 36,83 % : +8 / -3 (compromis +5 / -1) | 22,49 % : +8 / -1 (compromis +5 / -1) | 37,37 % : +6 / -2 (compromis +5 / -1) |
| Rôles du village : Petite Fille, Ancien, Idiot du Village, Renard | 34,48 % : +5 / -1 (compromis +6 / -1) | 22,12 % : +8 / -1 (compromis +6 / -1) | 38,26 % : +6 / -2 (compromis +6 / -1) |
| Loups-Garous (Loup-Garou, Grand Méchant Loup, Infect Père des Loups) | 66,01 % : +3 / -3 (compromis +3 / -1) | 26,39 % : +7 / -1 (compromis +3 / -1) | 8,23 % : +8 / -1 (compromis +3 / -1) |
| Loup-Garou (transformé : changement de camp ou infection) | — | 28,17 % : +6 / -1 (compromis +6 / -1) | — |
| Chien-Loup resté villageois | — | 25,52 % : +7 / -1 (compromis +7 / -1) | — |
| Enfant Sauvage non transformé | — | 21,91 % : +8 / -1 (compromis +8 / -1) | — |
| Voleur qui garde sa carte | 36,45 % : +8 / -3 (compromis +5 / -1) | 23,53 % : +7 / -1 (compromis +5 / -1) | — |

Cette piste demande de connaître la famille de la partie au moment de l'archivage (information absente des sauvegardes actuelles) ; elle n'est donc pas retenue pour l'instant. Le compromis proposé reste dans les limites fixées (+3 à +8 et -1 à -5 pour le village et les loups ; Ange : +12 à +30 et pénalité jusqu'à -10 ; autres solitaires : 0 à -2 ; +30 maximum pour le couple).

## 14. Recalcul complet des points

À chaque changement de barème, `profiles._recalculate_points()` recalcule tous les points archivés (table `match_players`) avec `statistics.points_for` et le rôle d'origine lu dans `matches.details`. Comme l'historique, les fiches joueurs, les statistiques par rôle et par camp et les classements lisent tous `match_players`, aucun ancien point ne reste. Le recalcul est lancé à l'ouverture de la base et après la restauration d'une sauvegarde. Le test `tests/test_bareme.py::ArchivageTest::test_recalcul_complet_des_parties_archivees` crée des parties archivées avec d'anciens points et vérifie que l'historique, les statistiques des joueurs, les statistiques par rôle et les classements de groupe et global utilisent uniquement le nouveau barème, sans incohérence.

## 15. Limites

- Les bots ne parlent pas, ne se défendent pas, ne mentent pas et ne déduisent rien hors des accusations publiques de la Voyante et du Renard : dès qu'un informateur est démasqué, les loups le dévorent en priorité. Les taux de victoire mesurés dépendent donc fortement de ces conventions.
- La Petite Fille ne joue pas son pouvoir d'espionnage (le jeu n'a pas de mécanique d'espionnage ; elle est choisie comme les autres par les loups).
- Le Chasseur tire au hasard ; la Sorcière sauve toujours puis empoisonne au hasard ; l'Infect Père des Loups infecte dès que possible ; le Chien-Loup choisit 50/50 ; l'Enfant Sauvage choisit un modèle au hasard ; l'Ancien et l'Idiot du Village ne jouent aucune stratégie particulière.
- Les compositions classiques (27 compositions, 135 000 parties) sont un diagnostic séparé : elles ne servent pas à fixer le barème.
- La simulation de classement de la section 11 est un modèle simplifié (tirages indépendants selon les fréquences mesurées), pas une simulation complète de parties entre joueurs.
- Les bots ne produisent jamais de partie sans survivant : la règle « Aucun » n'est vérifiée que par les tests.
- Aucun test sur téléphone réel ni compilation d'APK n'a été fait dans cet environnement.
- Les simulations ne remplacent pas des parties réelles entre joueurs : le barème est un point de départ à confirmer avec de vraies parties.

