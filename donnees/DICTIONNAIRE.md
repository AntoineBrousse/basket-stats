# Dictionnaire de la base NBA

La base est `base/nba.duckdb`. Elle ne contient que des **vues** sur des fichiers Parquet (`base/parquet/<table>/<année>.parquet`). Les vues se recréent avec `uv run python -m nba vues`.

Source : NBA.com, directement ou via github.com/shufinskiy/nba_data. Usage personnel : la base et les fichiers bruts ne vont jamais dans le dépôt public. Le site ne reçoit que des chiffres agrégés, avec la mention « Source : NBA.com ».

## Conventions

| Clé ou règle | Signification |
|---|---|
| `match_id` | Identifiant NBA du match, 10 caractères (`0021600001`). Les 3 premiers donnent la phase. |
| `joueur_id`, `equipe_id` | Identifiants NBA. Une franchise garde son identifiant quand elle déménage (Seattle puis Oklahoma City). |
| `saison` | Texte « 2016-17 ». Les fichiers Parquet sont rangés par année de début (`2016.parquet`). |
| `phase` | `saison`, `play-in`, `playoffs`, `finale coupe` (préfixes `002`, `005`, `004`, `006`). La finale de la Coupe NBA ne compte pas dans les stats de saison régulière, comme le fait la NBA. Les autres matchs de la Coupe sont des matchs de saison. |
| Valeur vide (NULL) | Stat qui n'était pas comptée à l'époque, ou absente du box score de NBA.com. Jamais remplacée par 0 : minutes avant 1951-52, rebonds offensifs et défensifs, interceptions et contres avant 1973-74, pertes avant 1977-78, 3 points avant 1979-80, +/- avant 1996-97. |
| `secondes_restantes` | Temps restant dans le quart-temps (720 au début d'un quart-temps, 300 au début d'une prolongation). |
| Distances | En pieds, comme à la source (1 pied = 0,3048 m). Les vues ajoutent les mètres. |

## Tables

### `joueurs`

Une ligne par joueur ayant joué au moins un match depuis 1946-47.

| Colonne | Signification |
|---|---|
| `joueur_id` | Identifiant NBA |
| `nom` | Prénom et nom |
| `prenom`, `nom_famille` | Séparés (vides si NBA.com ne les a pas) |
| `poste` | G, F, C ou combinaison (G-F…), tel que NBA.com le donne aujourd'hui |
| `taille_pieds` | Taille au format NBA, « 6-10 » = 6 pieds 10 pouces |
| `taille_cm`, `poids_kg` | Convertis |
| `pays`, `universite` | tels que NBA.com les écrit, parfois de plusieurs façons : « DRC », « Congo » et « Democratic Republic of the Congo », ou « USC » et « Southern California » |
| `draft_annee`, `draft_tour`, `draft_rang` | Vides si non drafté |
| `premiere_saison`, `derniere_saison` | Calculées sur les box scores, toutes phases |
| `matchs_saison` | Nombre de matchs de saison régulière en carrière |
| `portrait_url` | URL du portrait NBA.com CDN liée à `joueur_id` ; un joueur historique peut ne pas avoir d'image |
| `date_naissance` | Date ISO extraite de `CommonPlayerInfo` ; peut être vide pour les joueurs les moins documentés |
| `maillot`, `experience_saison` | Numéro de maillot (`CommonPlayerInfo`, sinon `PlayerIndex`) et nombre de saisons d'expérience NBA. Relevés quand le joueur entre dans la base, puis figés : un changement de numéro n'y apparaît pas |
| `poste_detail` | Poste détaillé NBA.com (`Guard`, `Forward`, `Center`…) |

### `equipes`

Une ligne par équipe et par période où son sigle et son nom ne changent pas.

| Colonne | Signification |
|---|---|
| `equipe_id` | Identifiant NBA (stable pour une franchise) |
| `annee_debut`, `annee_fin` | Première et dernière année de début de saison de la période (2016 = 2016-17) |
| `sigle` | NBA.com : SEA, OKC… |
| `nom_complet` | « Seattle SuperSonics » |
| `ville`, `nom` | « Seattle », « SuperSonics » |
| `logo_url` | URL du logo NBA.com CDN liée à `equipe_id` |

Pour le nom d'une équipe une saison donnée : `left(saison, 4)::INTEGER BETWEEN annee_debut AND annee_fin`.

### `matchs`

Une ligne par match, depuis 1946-47. Source : LeagueGameLog (NBA.com).

| Colonne | Signification |
|---|---|
| `match_id`, `date`, `saison`, `phase` | |
| `equipe_dom_id`, `equipe_ext_id` | Équipe à domicile et à l'extérieur |
| `score_dom`, `score_ext` | Score final |
| `prolongations` | Nombre de prolongations (calculé sur les minutes jouées par l'équipe) |
| `terrain_neutre` | Vrai pour la finale de Coupe et les matchs joués à l'étranger. L'équipe « à domicile » est celle que désigne NBA.com. |

### `stats_match`

Box score officiel : une ligne par joueur et par match joué, depuis 1946-47. Source : LeagueGameLog (NBA.com). C'est la table qui fait foi pour les totaux.

| Colonne | Signification |
|---|---|
| `match_id`, `joueur_id`, `equipe_id`, `saison`, `phase`, `date` | L'équipe se lit match par match (un joueur transféré en a plusieurs) |
| `minutes` | Minutes jouées, arrondies par NBA.com |
| `points` | |
| `tirs_reussis`, `tirs_tentes` | Tirs du terrain, 3 points compris |
| `trois_reussis`, `trois_tentes` | |
| `lf_reussis`, `lf_tentes` | Lancers francs |
| `rebonds_off`, `rebonds_def`, `rebonds` | |
| `passes` | Passes décisives |
| `interceptions`, `contres`, `pertes`, `fautes` | `fautes` = fautes personnelles (sans les techniques) |
| `plus_moins` | Écart au score pendant que le joueur était sur le terrain |
| `victoire` | Vrai si son équipe a gagné |

### `tirs`

Un tir du terrain par ligne, avec sa position, depuis 1996-97. Sources : `shotdetail` (GitHub) pour la saison régulière et les playoffs jusqu'en 2025-26, ShotChartDetail (NBA.com) pour le play-in, les finales de Coupe et 2026-27.

| Colonne | Signification |
|---|---|
| `match_id`, `num_action` | Clé. `num_action` = le numéro de l'action correspondante dans `actions` |
| `joueur_id`, `equipe_id`, `saison`, `phase`, `date` | |
| `quart_temps`, `secondes_restantes` | |
| `x`, `y` | Position en dixièmes de pied, origine au centre du cercle. `x` > 0 : côté droit (au sens de NBA.com) ; `y` : vers le milieu de terrain |
| `distance_pieds` | Distance au cercle, arrondie au pied |
| `zone` | `cercle` (zone restrictive), `raquette` (hors zone restrictive), `mi-distance`, `corner 3 gauche`, `corner 3 droit`, `3 points axe`, `terrain adverse` |
| `cote` | `gauche`, `gauche centre`, `centre`, `droite centre`, `droite`, `terrain adverse` |
| `tranche_pieds` | `0-8`, `8-16`, `16-24`, `24+`, `terrain adverse` |
| `type_tir` | Libellé NBA.com, en anglais (« Driving Layup Shot »…) |
| `valeur` | 2 ou 3 |
| `reussi` | |
| `distance_m` | (vue) distance en mètres |
| `passeur_id` | (vue) passeur du tir réussi, lu dans `actions` |

**À savoir.**
- Dans les premières saisons, beaucoup de tirs proches sont enregistrés au même point. En 1997-98, 28 % des tirs sont dans la case du cercle, contre 8 % en 2025-26 : ne pas comparer ces zones au mètre près.
- **Cercle et raquette ne sont pas comparables séparément avant 2010-11.** Jusqu'en 2009-10, environ un tir sur quatre est noté pile sous le panier (`x = 0`, `y = 0`), et ce sont à 98-99 % des layups, des dunks et des claquettes. Un tir pris à 2 m peut donc être compté dans `cercle` au lieu de `raquette`. La part tombe à 0 % en 2010-11. Avant cette saison, ne comparer que le total `cercle` + `raquette`. La mi-distance n'est pas touchée.
- **La zone `mi-distance` contient des tirs à 3 points, surtout en 1996-97.** Les zones de NBA.com suivent la ligne à 3 points actuelle. En 1996-97, la ligne était plus proche du cercle, et 19 165 tirs à 3 points sont rangés en `mi-distance` : 39,9 % des tirs en zone, mais 29,8 % si on ne garde que les tirs à 2 points. Ensuite, c'est marginal : 295 tirs en 1997-98 (36,85 % contre 36,69 %), puis de 0 à 195 par saison. Pour compter les tirs à 3 points, se fier à `valeur = 3`, pas à la zone. Le site commence ses séries de mi-distance en 1997-98.

### `actions`

Une action de jeu par ligne, depuis 1996-97. Trois formats sources ramenés à un seul (colonne `source`) :

- `nbastats` (GitHub, 1996-97 à 2024-25)
- `cdnnba` (GitHub, 2025-26)
- `v3` (PlayByPlayV3 sur NBA.com : 2026-27, plus les matchs absents des fichiers GitHub : play-in, finales de Coupe, une partie des playoffs 2025-26)

| Colonne | Signification |
|---|---|
| `match_id`, `num_action` | Clé (dédoublonnée : `nbastats_2016` contenait des lignes en double) |
| `ordre` | Ordre chronologique dans le match, à partir de 1 |
| `saison`, `phase`, `quart_temps`, `secondes_restantes` | |
| `type` | `tir`, `lancer franc`, `rebond`, `perte`, `faute`, `violation`, `remplacement`, `temps mort`, `entre-deux`, `exclusion`, `debut periode`, `fin periode`, `autre` |
| `sous_type` | Rebond : `offensif` ou `defensif`. Faute : `personnelle`, `tir`, `offensive`, `technique`, `flagrante`. Remplacement (`cdnnba`) : `entree` ou `sortie`. Sinon, le libellé ou le code de la source. |
| `equipe_id` | Équipe qui fait l'action (celle du joueur 1, ou l'équipe pour une action d'équipe) |
| `joueur1_id`, `joueur2_id`, `joueur3_id` | Voir le tableau des rôles ci-dessous |
| `reussi` | Tirs et lancers francs |
| `points` | Points marqués sur l'action (0 à 3) |
| `score_dom`, `score_ext` | Score après l'action |
| `description` | Texte de la source, en anglais |
| `source` | `nbastats`, `cdnnba` ou `v3` |
| `terrain_dom`, `terrain_ext` | (vue) les 5 joueurs de chaque équipe sur le terrain, triés par identifiant |
| `sur_terrain` | (vue) les 10 joueurs |

Rôle des joueurs selon le type d'action :

| Type | `joueur1_id` | `joueur2_id` | `joueur3_id` |
|---|---|---|---|
| `tir` | tireur | passeur (tir réussi) | contreur (tir manqué) |
| `lancer franc` | tireur | | |
| `rebond` | rebondeur (vide : rebond d'équipe) | | |
| `perte` | joueur qui perd le ballon (vide : perte d'équipe) | intercepteur | |
| `faute` | fautif | joueur qui subit la faute | |
| `remplacement` | joueur qui sort | joueur qui entre | |
| `entre-deux` | sauteur | sauteur | joueur qui récupère |

Dans le format `cdnnba`, un remplacement fait deux lignes, une pour la sortie et une pour l'entrée. Pour compter les interceptions, utiliser `joueur2_id` des pertes ; pour les contres, `joueur3_id` des tirs manqués.

**Contrôle.** Les points recalculés à partir des actions sont identiques aux box scores officiels pour plus de 99,9 % des lignes joueur-match.

### `cinq`

Une ligne par équipe et par séquence ininterrompue avec le même cinq sur le terrain, depuis 1996-97.

| Colonne | Signification |
|---|---|
| `match_id`, `saison`, `phase`, `equipe_id`, `adversaire_id`, `quart_temps` | |
| `sequence` | Numéro de la séquence dans le match pour cette équipe (clé avec `match_id` et `equipe_id`) |
| `joueurs` | Les 5 joueurs, triés par identifiant |
| `debut`, `fin` | Secondes restantes dans le quart-temps au début et à la fin de la séquence |
| `duree_secondes` | |
| `points_pour`, `points_contre` | Points marqués et encaissés pendant la séquence |

**Méthode.** Pour chaque quart-temps :
1. Les titulaires sont les joueurs qui agissent, ou qui sortent, avant d'être entrés.
2. On rejoue ensuite les remplacements, en traitant ensemble ceux d'un même arrêt de jeu.
3. Si le compte n'est pas exactement de 5 joueurs par équipe, tout le match est repris avec GameRotation (NBA.com).

Les points de lancers francs tirés après un remplacement, pendant le même arrêt de jeu, vont au nouveau cinq.

**Contrôle.** Les minutes reconstruites sont à moins d'une minute des officielles pour 99,6 % des lignes joueur-match, et 99,9 % des actions ont leurs cinq.

### `duels`

Une ligne par attaquant, défenseur et match, depuis 2017-18. Source : BoxScoreMatchupsV3 (fichiers `matchups` de GitHub, NBA.com pour le reste).

| Colonne | Signification |
|---|---|
| `match_id`, `saison`, `phase` | |
| `attaquant_id`, `equipe_attaque_id` | |
| `defenseur_id`, `equipe_defense_id` | |
| `secondes` | Temps passé face à face |
| `possessions` | Possessions partielles (estimation NBA.com) |
| `points` | Points de l'attaquant face à ce défenseur |
| `points_equipe` | Points de l'équipe de l'attaquant pendant le duel |
| `tirs_reussis`, `tirs_tentes`, `trois_reussis`, `trois_tentes`, `lf_reussis`, `lf_tentes` | De l'attaquant face à ce défenseur |
| `passes`, `pertes` | De l'attaquant |
| `contres` | Du défenseur sur l'attaquant |
| `fautes_tir` | Fautes sur tir du défenseur |
| `changements_defensifs` | Nombre de fois où le défenseur a pris l'attaquant sur un changement |
| `contres_aide`, `tirs_reussis_aide`, `tirs_tentes_aide` | Défense d'aide |

### `possessions`

Une possession par ligne, de 2000-01 à 2024-25 (fichiers `pbpstats` de GitHub). Rien après : aucune des deux sources ne fournit ce découpage.

| Colonne | Signification |
|---|---|
| `match_id`, `num_possession` | Clé. `num_possession` suit l'ordre du match |
| `saison`, `phase`, `quart_temps` | |
| `debut`, `fin` | Secondes restantes dans le quart-temps |
| `equipe_attaque_id`, `equipe_defense_id` | |
| `type_debut` | Comment la possession commence (libellé pbpstats en anglais : « Off Steal », « Off Arc 3 Miss »…) |
| `ecart_debut` | Écart au score au début de la possession |
| `tirs2_tentes`, `tirs2_reussis`, `trois_tentes`, `trois_reussis` | |
| `fautes_tir_obtenues`, `fautes_lancers_obtenues` | Fautes sur tir, et fautes hors tir qui donnent des lancers |
| `rebonds_off`, `pertes` | |

Le découpage est celui de pbpstats : sur un match, le nombre de tirs peut différer d'un ou deux du box score.

### `tracking_saison`

Données de suivi par joueur, saison et phase (saison régulière et playoffs), depuis 2013-14. Source : LeagueDashPtStats (NBA.com).

| Colonne | Signification |
|---|---|
| `joueur_id`, `saison`, `phase` | Clé |
| `derniere_equipe_id` | Dernière équipe de la saison (une seule ligne par joueur, même transféré) |
| `matchs`, `minutes` | |
| `distance_miles`, `distance_miles_attaque`, `distance_miles_defense` | Distance totale parcourue |
| `vitesse_mph`, `vitesse_mph_attaque`, `vitesse_mph_defense` | Vitesse moyenne |
| `penetrations`, `penetrations_tirs_reussis`, `penetrations_tirs_tentes`, `penetrations_points`, `penetrations_passes`, `penetrations_passes_decisives`, `penetrations_pertes` | |
| `touches`, `touches_demi_terrain`, `touches_coude`, `touches_poste`, `touches_raquette` | Ballons touchés |
| `minutes_possession`, `secondes_par_touche`, `dribbles_par_touche` | |
| `distance_km`, `distance_km_par_match`, `vitesse_kmh` | (vue) convertis |

## Vues prêtes à l'emploi

| Vue | Une ligne = | Contenu |
|---|---|---|
| `stats_saison` | un joueur, une saison, une phase | Totaux, moyennes par match, pourcentages, True Shooting (`points / (2 × (tirs + 0,44 × lancers))`), `equipes` (sigles séparés par /), `stats_completes` |
| `stats_carriere` | un joueur, une phase | La même chose sur toute la carrière, depuis 1946-47, avec `stats_completes` |

`stats_completes` vaut faux quand au moins un match n'a pas ses rebonds, ses passes ou ses tirs tentés : les totaux de ces lignes sont alors sous-estimés (voir le piège 1). Part des saisons complètes : 0 % dans les années 1940, 54 % dans les années 1960, 99,5 % dans les années 1980, 100 % depuis 1990.
| `tirs_zones` | un joueur, une saison, une phase, une zone | Tirs, réussite, points par tir, avec la moyenne de la ligue à côté |
| `parcours` | un passage d'un joueur dans une équipe | `etape` (1, 2, 3…), équipe, premières et dernières saisons et dates, matchs. Un joueur qui revient dans une équipe a une nouvelle étape. |

## Pièges

1. **Box scores incomplets avant 1975 environ.** Les points sont complets depuis 1946-47. Mais pour une partie des matchs anciens, NBA.com n'a ni les rebonds, ni les passes, ni les tirs tentés : environ la moitié des lignes joueur-match dans les années 1950, 80 % au début des années 1960, plus de 95 % à partir de 1967-68. Les totaux de saison de ces années peuvent donc être sous-estimés : Bill Russell a 233 passes en 1961-62 dans la base, contre 341 officiellement. Les grandes stars sont souvent complètes (Chamberlain 1961-62 : 4 029 points, 2 052 rebonds). Filtrer sur `stats_completes` dans `stats_saison` et `stats_carriere`.
2. **Saisons raccourcies.** 1998-99, 2011-12, 2019-20 et 2020-21 ont moins de matchs : comparer des moyennes, pas des totaux.
3. **Positions sous le cercle.** Les tirs proches des premières saisons sont souvent enregistrés au même point : `cercle` et `raquette` ne sont pas comparables séparément avant 2010-11, seulement leur total (voir `tirs`).
4. **Ligne à 3 points.** Plus proche du cercle de 1994-95 à 1996-97. En 1996-97, la zone `mi-distance` contient 19 165 tirs à 3 points : commencer les séries de mi-distance en 1997-98, et compter les 3 points avec `valeur = 3` (voir `tirs`).
5. **Équipes.** L'équipe d'un joueur se lit match par match dans `stats_match`.
6. **Minutes.** Arrondies à la minute par NBA.com.
7. **Données manquantes connues.** Une vingtaine de matchs depuis 2017-18 n'ont pas de duels, ni dans les fichiers GitHub ni sur NBA.com. Sur environ 37 000 matchs depuis 1996-97, 19 n'ont pas les cinq sur le terrain. Dans un match de play-in 2020-21, les deux Holiday des Pacers (Aaron et Justin) ne peuvent pas être départagés quand la source ne donne que leur nom : passeur ou joueur entrant restent vides.
8. **Match annulé.** Boston-Indiana du 16 avril 2013 (annulé après l'attentat de Boston) est retiré de `matchs`.
