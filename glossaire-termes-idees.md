# Idées de termes pour le glossaire

Liste de travail : termes basketball (surtout des stats) qui pourraient être ajoutés au glossaire d'Extra Pass. Le glossaire actuel ne contient que le **True Shooting (TS%)**.

Rappel du format d'une fiche glossaire (voir `src/pages/glossary/true-shooting.astro`) : définition courte, formule, exemple réel chiffré depuis la base, pourquoi pas la stat simple, une limite / ce que ça ne dit pas, et si possible un petit calculateur. Chaque chiffre publié doit venir de la base (`donnees/`, voir `DICTIONNAIRE.md`) et figurer dans l'enquête du sujet.

Légende « Base » :
- **Oui** = calculable directement avec les tables/vues actuelles.
- **Partiel** = possible mais demande un calcul un peu plus lourd ou une hypothèse à documenter.
- **Non / à vérifier** = pas dans la base actuelle (données play-by-play avancées, tracking non chargé, ou donnée externe).

---

## 1. Efficacité au tir (priorité haute — proche du TS% déjà en place)

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **eFG% (Effective Field Goal %)** | Efficacité au tir en donnant le bon poids au 3 points (sans les lancers francs). | `(FGM + 0,5 × 3PM) / FGA` | Oui | Complément naturel du TS%. Très bon candidat suivant : simple, très utilisé, calculateur facile. Permet d'expliquer « pourquoi le 3 vaut plus ». |
| **TS% (True Shooting %)** | Efficacité au tir, lancers francs compris. | `PTS / (2 × (FGA + 0,44 × FTA))` | Oui | **Déjà publié.** |
| **FG% (Field Goal %)** | Pourcentage de tirs réussis, tous tirs confondus. | `FGM / FGA` | Oui | Intéressant surtout comme point de comparaison (« pourquoi pas le simple % au tir ? »), peut-être une courte fiche ou une section intégrée à eFG%/TS%. |
| **3P% (Three-Point %)** | Pourcentage de réussite à 3 points. | `3PM / 3PA` | Oui | Stat simple ; intérêt pédagogique limité seul, mais utile en lien avec volume (3PAr). |
| **FT% (Free Throw %)** | Pourcentage aux lancers francs. | `FTM / FTA` | Oui | Simple. À traiter plutôt comme notion de base. |
| **Points par tir (Points Per Shot / PPS)** | Points produits en moyenne par tir tenté (sans LF). | `PTS des tirs / FGA` ou `2×(FGM-3PM) + 3×3PM) / FGA` | Oui | Déjà utilisé dans l'article mi-distance. Bonne fiche courte, très intuitive. |
| **3PAr (3-Point Attempt Rate)** | Part des tirs pris à 3 points. | `3PA / FGA` | Oui | Mesure le choix de tir, pas la réussite. Bon lien avec l'article mi-distance. |
| **FTr (Free Throw Rate)** | Lancers francs provoqués par tir tenté. | `FTA / FGA` | Oui | Mesure la capacité à aller sur la ligne. Complète bien TS%. |

## 2. Les « Four Factors » (Dean Oliver) — cadre très pédagogique

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **Four Factors** | Les 4 facteurs qui expliquent le plus la victoire (tir, pertes, rebonds off., lancers francs). | eFG%, TOV%, ORB%, FT/FGA | Partiel | Super fiche « concept » qui relie plusieurs stats. Les formules équipe sont calculables ; bien expliquer les poids. |
| **eFG%** | (voir ci-dessus) | | Oui | Facteur n°1. |
| **TOV% (Turnover Percentage / taux de pertes de balle)** | Pertes de balle par possession (ou par jeu). | `TOV / possessions` (estimation possessions possible) | Partiel | La formule exacte demande les possessions ; la base a `possessions` (2000-01 à 2024-25) et on peut estimer sinon. À cadrer. |
| **ORB% (Offensive Rebound %)** | Part des rebonds offensifs disponibles captés. | `ORB équipe / (ORB équipe + DRB adverse)` | Partiel | Demande les stats adverses du match (calculable depuis `stats_match`/`matchs`). |
| **DRB% (Defensive Rebound %)** | Part des rebonds défensifs disponibles captés. | `DRB équipe / (DRB équipe + ORB adverse)` | Partiel | Même logique côté défense. |
| **FT Rate / taux de lancers francs** | Fréquence d'accès à la ligne par rapport aux tirs. | `FTM/FGA` ou `FTA/FGA` (deux conventions) | Oui | Préciser la convention choisie (FTA/FGA est courant). |

## 3. Rating d'équipe / rythme (contexte indispensable)

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **Pace (rythme)** | Nombre de possessions par match. | Estimation à partir des tirs, LF, rebonds off., pertes. | Partiel | La base a une table `possessions` (2000-01 à 2024-25) et tout pour estimer. Très utile pour remettre les totaux en contexte. |
| **Possession** | Une « occasion » d'attaque qui se termine par un tir, un LF, une perte, etc. | Concept + formule d'estimation. | Partiel | Fiche concept. La base a `possessions` (matchs 2000-2025) ; bon pour un exemple réel. |
| **ORtg (Offensive Rating)** | Points marqués pour 100 possessions. | `100 × PTS / possessions` | Partiel | Demande possessions. Très parlant pour comparer des époques au rythme différent. |
| **DRtg (Defensive Rating)** | Points encaissés pour 100 possessions. | `100 × PTS encaissés / possessions` | Partiel | Même contrainte. |
| **Net Rating** | Différence entre ORtg et DRtg. | `ORtg - DRtg` | Partiel | Mesure la domination réelle, indépendante du rythme. |
| **Pts/100 possessions (par joueur)** | Production ramenée au rythme. | Dérivé. | Partiel | Bon pour comparer des rôles/époques. |

## 4. Stats d'usage et de création (box score avancé)

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **USG% (Usage Rate)** | Part des possessions d'équipe « utilisées » par un joueur quand il est sur le terrain. | Formule Basketball-Reference (FGA, FTA, TOV, minutes, stats équipe). | Partiel | Calculable depuis `stats_match` + totaux équipe/match, mais formule un peu dense. Fiche très demandée. |
| **AST% (Assist Percentage)** | Part des paniers de coéquipiers assistés par le joueur quand il est sur le terrain. | Formule basée sur passes, FGM équipe/joueur, minutes. | Partiel | Calculable. |
| **AST/TO (ratio passes/pertes)** | Passes décisives par perte de balle. | `AST / TOV` | Oui | Simple, mais parfois trompeur (à expliquer). |
| **TOV% (individuel)** | Perte de balle par possession utilisée. | `TOV / (FGA + 0,44×FTA + TOV)` | Oui | Version individuelle plus simple que la version équipe. |
| **REB% (Rebound %)** | Part des rebonds disponibles captés (off/def/total). | Formules ORB%/DRB%/TRB%. | Partiel | Demande rebonds équipe/adverse pendant minutes. |
| **AST ratio / passes par 100 possessions** | Création ramenée au rythme. | | Partiel | Utile avec la table possessions/estimation. |

## 5. Stats « tout-en-un » (impact global) — à traiter avec prudence

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **PER (Player Efficiency Rating)** | Indice d'efficacité par minute, normalisé à 15. | Formule complexe (John Hollinger). | Partiel | Calculable en théorie depuis box scores, mais formule longue et opaque. Fiche utile justement pour démystifier et montrer les limites. |
| **BPM (Box Plus/Minus)** | Contribution estimée en points pour 100 possessions vs moyenne. | Modèle de régression (Basketball-Reference). | Non | Coefficients/modèle externe. On peut expliquer la stat, pas la recalculer à l'identique sans reprendre le modèle. |
| **VORP (Value Over Replacement Player)** | Valeur au-dessus d'un remplaçant, dérivée de BPM. | Dérivé de BPM + minutes. | Non | Dépend de BPM. |
| **WS (Win Shares)** | Victoires attribuées à un joueur (attaque + défense). | Formule complexe (Dean Oliver). | Partiel | Calculable en théorie (box score + équipe), mais lourd et plein d'hypothèses. À faire seulement si on documente bien. |
| **WS/48** | Win Shares ramenées à 48 minutes. | `WS / minutes × 48` | Partiel | Dépend de WS. |
| **+/- (Plus/Minus)** | Écart de score quand le joueur est sur le terrain. | Différence score équipe - score adverse pendant ses minutes. | Oui | `plus_moins` existe dans `stats_match` (depuis 1996-97). Très bon candidat : intuitif, mais gros pièges (contexte, coéquipiers). |
| **On/Off** | Différence de performance de l'équipe avec vs sans le joueur. | Écart net rating avec/sans. | Partiel | Demande reconstituer les stints (`cinq` existe depuis 1996-97). Faisable mais travail d'enquête. |
| **Game Score (GmSc)** | Note de match en un chiffre (Hollinger). | Formule linéaire sur box score. | Oui | Calculable facilement. Intéressant comme stat « fun » / lisible. |

> Note éditoriale : les stats « tout-en-un » (PER/BPM/WS) sont populaires mais opaques. Elles collent bien au ton Extra Pass (« une stat, une limite ») à condition d'être très honnête sur ce qu'elles cachent.

## 6. Tir : localisation et type (très adapté à la base)

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **Shot chart / carte de tirs** | Répartition des tirs sur le terrain. | Visualisation des positions `x,y`. | Oui | Plus un format qu'une stat, mais excellente page « concept » liée au glossaire/analyses. |
| **Zone de tir (au cercle, dans la raquette, mi-distance, corner 3…)** | Où le tir est pris, selon les zones NBA. | Catégories `zone` dans `tirs`. | Oui | Déjà au cœur de l'article mi-distance. Fiche concept utile ; attention au piège cercle/raquette avant 2010-11. |
| **Corner 3 (tir à 3 points du corner)** | 3 points tiré depuis le coin, plus court (~22 ft). | Distance/zone `corner 3 gauche/droit`. | Oui | Très bon sujet : pourquoi il vaut encore plus que les autres 3 points. |
| **Midrange (tir à mi-distance)** | Tir à 2 points entre la raquette et la ligne à 3 points. | Zone `mi-distance`. | Oui | Déjà traité en analyse ; une fiche glossaire courte pourrait compléter (définition + lien vers l'analyse). |
| **Au cercle / restricted area (zone restrictive)** | Zone demi-cercle sous le panier. | Zone `cercle`. | Oui | Piège historique à documenter (avant 2010-11). |
| **Dans la raquette / in the paint (hors cercle)** | Tirs dans la raquette mais hors zone restrictive. | Zone `raquette`. | Oui | Souvent confondu avec « au cercle ». |
| **Fréquence de tir par zone (shot distribution)** | Part des tirs venant d'une zone. | `tirs zone / tirs totaux`. | Oui | |
| **Efficacité par zone (FG% / PPS par zone)** | Réussite ou points par tir selon la zone. | | Oui | Idéal avec un petit visuel/tableau. |
| **Tir assisté / non assisté** | Tir réussi après une passe décisive ou créé tout seul. | `passeur_id` non nul (vue `tirs`). | Oui | Disponible via `tirs`/`actions`. Très bon pour parler de création. |
| **Pull-up / catch-and-shoot** | Tir après dribble vs tir en réception. | | Non / à vérifier | Pas dans les tables actuelles ; demanderait du tracking/play-by-play détaillé. |
| **Points dans la raquette** | Points marqués près du panier. | | Partiel | Possible via `tirs` (valeur des tirs réussis au cercle/raquette) + LF ? LF pas localisables. Approximation à expliciter. |
| **Second-chance points** | Points après rebond offensif. | | Partiel | Demande d'enchaîner rebond offensif -> tir dans `actions`. Faisable mais délicat. |
| **Fast break points** | Points en contre-attaque. | | Partiel | `actions` a des infos de transition selon source, à vérifier soigneusement. |

## 7. Suivi / tracking (données NBA.com « hustle/tracking »)

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **Touches** | Nombre de fois où le joueur touche le ballon. | Table `tracking_saison`. | Oui | `tracking_saison` existe depuis 2013-14. |
| **Dribbles par touché** | Style de jeu : créateur vs finisseur. | `dribbles / touches`. | Oui | |
| **Temps de possession** | Temps total balle en main. | `temps_possession_min`. | Oui | |
| **Drive** | Percée vers le panier. | `drives`. | Oui | |
| **Tirs sur drive / % sur drive** | Volume et efficacité en pénétration. | | Oui | |
| **Passes sur drive / passes décisives sur drive** | Création issue des drives. | | Oui | |
| **Pull-up shots** | Tirs après dribble (tracking). | `pullup_tentes/reussis`, `%`. | Oui | Très bon candidat : stat moderne, claire. |
| **Catch-and-shoot** | Tirs en réception. | `catch_tentes/reussis`, `%`. | Oui | Complément naturel du pull-up. |
| **Contested / uncontested shots** | Tirs contestés ou ouverts. | | Non / à vérifier | Champs pas listés dans le dictionnaire actuel ; à vérifier dans `tracking_saison`. |
| **Distance parcourue** | Distance courue en match. | | Non / à vérifier | Existe côté NBA.com tracking, mais pas présent dans le dictionnaire actuel. |
| **Vitesse moyenne** | Vitesse de déplacement. | | Non / à vérifier | Idem. |

## 8. Défense / matchups

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **Matchup / duel défensif** | Qui défend sur qui, et avec quel résultat. | Table `duels` (depuis 2017-18). | Oui | Sujet riche mais à vulgariser avec soin (biais d'assignation). |
| **Tirs concédés en duel** | Tirs tentés par l'attaquant quand ce défenseur est sur lui. | `tirs_tentes` dans `duels`. | Oui | |
| **% concédé en duel** | Réussite adverse sur ce matchup. | `tirs_reussis / tirs_tentes`. | Oui | |
| **Stocks (interceptions + contres)** | Actions défensives qui créent un turnover/arrêt. | `interceptions + contres`. | Oui | Stat familière, facile. |
| **Deflections / écrans / charges provoquées** | Hustle stats. | | Non / à vérifier | Pas dans la base actuelle. |

## 9. Contexte de jeu / notions de glossaire (concepts)

| Terme | Ce que ça mesure | Formule / idée | Base | Notes |
|---|---|---|---|---|
| **Clutch** | Performance en fin de match serré (5 dernières minutes, écart ≤ 5 pts). | Définition NBA + stats filtrées. | Oui | Déjà défini dans la méthode de l'article mi-distance. Bonne fiche concept. |
| **Garbage time** | Minutes sans enjeu en fin de match. | Pas de définition unique. | Partiel | Concept utile, mais définition à choisir/préciser. |
| **Playoff / saison régulière / play-in** | Phases de la saison NBA. | `phase` dans la base. | Oui | Fiche contexte (utile pour lecteurs français). |
| **Possession (concept)** | Voir section 3. | | Partiel | |
| **Usage / rôle offensif** | Qui porte l'attaque. | | Partiel | Pont vers USG%. |
| **Spacing (espacement)** | Occupation de l'espace sur le terrain. | Concept. | Non | Conceptuel, pas une stat de la base ; possible en fiche éditoriale. |
| **Shot profile (profil de tir)** | Répartition des tirs d'un joueur/équipe. | Zones + fréquences. | Oui | Très lié à l'ADN du projet. |
| **Small sample / taille d'échantillon** | Pourquoi un % sur peu de tirs ne veut rien dire. | Concept + seuils. | Oui | Fiche « méthode » très utile pour la crédibilité. |
| **Home court advantage** | Avantage du terrain. | Comparaison domicile/extérieur. | Oui | Calculable via `matchs`/`stats_match`. |
| **Back-to-back** | Deux matchs deux jours de suite. | Dates des matchs. | Oui | Calculable. |

## 10. Termes de box score à expliquer simplement (niveau débutant)

| Terme | Ce que ça mesure | Base | Notes |
|---|---|---|---|
| **Double-double / triple-double / quadruple-double** | 10+ dans 2/3/4 catégories statistiques. | Oui | Connu, mais une fiche courte peut expliquer les limites (comptage arbitraire, dépend du rythme). |
| **Rebond offensif / défensif** | Récupérer le ballon après un tir raté (son équipe / l'adversaire). | Oui | Basique ; utile si le glossaire vise des fans moins stats. |
| **Passe décisive (assist)** | Passe menant directement à un panier. | Oui | La définition a une part de jugement. |
| **Perte de balle (turnover)** | Ballon rendu à l'adversaire sans tir. | Oui | |
| **Contre (block)** | Tir adverse dévié/arrêté. | Oui | |
| **Interception (steal)** | Ballon pris à l'adversaire. | Oui | |
| **Faute personnelle** | Infraction de contact. | Oui | |
| **+/- (plus-moins)** | Voir plus haut. | Oui | |

---

## Priorités suggérées (par valeur pour Extra Pass)

1. **eFG%** — suite naturelle du TS%, même format, calculateur simple, répond à une vraie question.
2. **Points par tir (PPS)** — déjà utilisé dans l'article mi-distance, très intuitif.
3. **3PAr / répartition des tirs** — fait le pont avec l'analyse mi-distance.
4. **FTr (Free Throw Rate)** — complète TS%/eFG%.
5. **Plus/Minus (+/-)** — dans la base, très connu, plein de pièges intéressants à expliquer.
6. **Taux de pertes (TOV%) individuel** — simple et utile.
7. **Pace / possession / ORtg-DRtg-NetRtg** — bloc « contexte » important, mais demande de bien poser la formule des possessions.
8. **Catch-and-shoot / pull-up** — moderne, données tracking dispo depuis 2013-14.
9. **Corner 3** — bon sujet stat + terrain, très relié à l'ADN du site.
10. **Tir assisté / non assisté** — angle création, dispo dans la base.
11. **Clutch (définition)** — fiche concept courte.
12. **Four Factors** — fiche concept qui structure tout le glossaire.

## À vérifier avant de publier une fiche

- Le chiffre d'exemple sort de la base et est reproductible (requête dans l'enquête).
- La formule est sourcée / convention nommée (surtout si plusieurs conventions existent : FTr, possessions, etc.).
- Les limites et biais sont dits clairement.
- La stat est calculable sur la période couverte (attention aux colonnes NULL avant certaines saisons, voir dictionnaire).
- Le nom anglais est naturel pour un fan US ; la version FR garde le sigle usuel quand il l'est (TS%, eFG%, USG%…).
- Ajouter la page dans `ROUTES` et `PAGES` (`src/site.ts`), créer la page EN + FR, et mettre les chiffres dans `src/data/*.json`.
