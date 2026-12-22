# Pistes de jeux inspirées de LoLdle

Notes prises le 21 décembre 2026 sur [loldle.net/classic](https://loldle.net/classic) (site observé, pas copié) et transposées à Extra Pass : ce qu'on a dans la base NBA, ce qui tient dans un site statique bilingue, et ce qui mérite d'être construit.

## 1. Ce que fait LoLdle

**Six modes**, tous quotidiens, même réponse pour tout le monde, bascule à minuit (fuseau réglable Europe / Amérique) :

| Mode | Principe |
|---|---|
| **Classic** | Un champion caché, essais illimités. Chaque proposition affiche une ligne de propriétés colorées (vert = exact, orange = partiel, rouge = non) avec flèches haut/bas quand une valeur est ordonnée. |
| **Quote** | Deviner le champion à partir d'une réplique prononcée en jeu ; l'audio se débloque une fois trouvé. |
| **Splash** | Deviner le champion à partir d'un détail recadré de son illustration ; chaque essai dézoome un peu, l'image entière apparaît à la victoire. |
| **Ability** | Deviner le champion à partir de l'icône d'un de ses sorts ; un indice « nom de la capacité » se débloque après plusieurs essais. |
| **Emoji** | Une suite d'émojis décrit le champion ; chaque essai révèle un émoji supplémentaire, tous sont visibles à la fin. |
| **Infinite** | Le Classic sans limite : nouveau champion tiré au hasard, bouton « Rejouer », séparé du défi du jour. |

Détails du Classic :

- 8 colonnes : Champion, Genre, Poste(s), Espèce(s), Ressource, Type de portée, Région(s), Année de sortie.
- Valeurs multiples possibles (« poste(s) », « espèce(s) », « région(s) ») : la tuile est orange quand il y a un recoupement partiel sans égalité complète.
- Indices déblocables après un certain nombre d'essais (6, 12 et 18 dans le bundle actuel) : citation, icône de sort, morceau d'illustration. Ce sont des boutons à ouvrir, pas un flux automatique.
- Mode daltonien, aide en modale, notes de version, statistiques.

**Autour du jeu** :

- Série en cours (jours consécutifs de victoire) et statistiques locales : parties gagnées, moyenne d'essais, « one shots » (trouvé du premier coup), meilleure série, répartition du nombre d'essais.
- Compteurs du jour : « X personnes ont déjà trouvé ! », « Tu es le N-ième à trouver aujourd'hui », « Y joueurs ont aussi tenté ce champion », « Le champion d'hier était… ».
- Partage : grille d'émojis du résultat, plus un message unique quand tous les modes du jour sont terminés.
- Accueil avec les six modes, état « terminé aujourd'hui » par mode, et une « Challenger zone » avec des options plus dures (filtre gris, rotation aléatoire…).

## 2. Notre point de départ

- **Déjà construit dans le dépôt** : « Le Profil » / « The Stat Sheet » et « Le Portrait » / « The Portrait » (voir `JEU.md`), tous deux bilingues et quotidiens, avec sauvegarde en `localStorage` et partage texte.
- **Potentiel de jeu** : `src/data/jeu.json` = 918 joueurs et 4 141 profils de saison (1997-98 à 2025-26), 88 joueurs non draftés, 49 pays, 265 universités, tailles de 160 à 229 cm.
- **La base derrière** (`base/nba.duckdb`, non publiée) :
  - `stats_match` : 1 492 090 lignes joueur × match (de 1946-47 à aujourd'hui, box scores complets à partir des années 1970) ;
  - `tirs` : 6 407 087 tirs localisés depuis 1996-97 (zones, coordonnées) ;
  - `actions` : 17 640 241 actions de jeu depuis 1996-97 (play-by-play) ;
  - `matchs` : 73 580 matchs ; `parcours`, `equipes`, `stats_saison`, `tirs_zones`, `duels`, `possessions`, `tracking_saison` (depuis 2013-14).
- **Référentiels** (`referentiels.py`, `DICTIONNAIRE.md`) : `date_naissance`, `maillot`, `experience_saison` et `poste_detail` sont maintenant construits dans la base locale. La grille du Portrait utilise la date de naissance et le maillot ; deux maillots restent inconnus.
- **Images** : portraits officiels chargés depuis le CDN de NBA.com (comme `PortraitNBA.astro` et la fiche de fin du Profil), aucune image dans le dépôt ; pas de logos d'équipe pour l'instant.
- **Contraintes** : site statique sur GitHub Pages, pas de serveur, bilingue EN/FR, chiffres uniquement depuis la base, réponse forcément dans le bundle, pas de secret ni de donnée personnelle.

## 3. Pistes adaptées à Extra Pass

### 3.1. Série et statistiques locales (modèle : Stats de LoLdle)

- **Le principe** : sous le jeu, la série de jours consécutifs trouvés, la meilleure série, le nombre de parties gagnées, la moyenne d'essais, les « trouvés du premier coup », et la répartition des victoires par nombre d'essais.
- **Ce qu'il faut** : tout est déjà dans `localStorage` (`extrapass:profil:<numéro>`). Ajouter un état cumulé `extrapass:stats` mis à jour à chaque fin de partie, et une petite modale façon LoLdle.
- **Pourquoi** : zéro dépendance, zéro réseau, donne une raison de revenir chaque jour. C'est le complément naturel du compteur « Indices / Essais » actuel.
- **Effort** : S. **Priorité 1 — fait** (`JeuProfil.astro`, `profil.ts`, doc dans `JEU.md`).

### 3.2. « Le Portrait » — grille d'attributs (modèle : Classic)

- **Le principe** : deviner le joueur caché en proposant des noms ; chaque essai ajoute une ligne de colonnes colorées (vert / orange / rouge) avec flèches pour les valeurs ordonnées. Les colonnes choisies sont poste, taille, pays, université, année de draft, première et dernière saisons, âge, maillot et équipe(s) de la dernière saison régulière. Les postes composites et plusieurs équipes donnent une correspondance orange partielle.
- **Données** : `src/data/portrait.json`, généré depuis la base locale par `uv run python -m nba jeu`. Il garde le même index quotidien EN/FR. La saison est plafonnée à la dernière saison complète ; l’âge est calculé au 1er février de cette saison. Deux joueurs n’ont pas de numéro dans les référentiels, leur case reste grise et n’est jamais donnée comme juste.
- **Pourquoi** : c'est le mode le plus addicteur de LoLdle et le format que les joueurs de Poeltl connaissent déjà, avec des colonnes propres à notre base. La conférence/division n’est pas encore présente ; la colonne « Équipe(s) » utilise donc les équipes de la dernière saison régulière du joueur.
- **Effort** : M à L (grille responsive à défilement horizontal, suggestions navigables au clavier, couleurs accompagnées de symboles et de texte accessible). **Priorité 2 — fait** (`JeuPortrait.astro`, `portrait.ts`, pages EN/FR, génération des données dans `jeu.py`).

### 3.3. Mode illimité / entraînement (modèle : Infinite)

- **Le principe** : un bouton « Entraînement illimité » qui tire un profil ou un joueur au hasard dans le pool, sans toucher au défi du jour ni à la série.
- **Ce qu'il faut** : le pool est déjà là ; le tirage est local et les parties d'entraînement ne sont pas persistées.
- **Pourquoi** : permet de s'entraîner, de découvrir les jeux sans attendre demain, et de tester la difficulté du pool, sans multiplier les défis quotidiens.
- **Effort** : S. **Priorité 3 — fait** (`JeuProfil.astro`, `JeuPortrait.astro`).

### 3.4. « La Feuille de match » (modèle : Quote)

- **Le principe** : deviner le joueur à partir d'une performance unique : une ligne de box score (points, rebonds, passes, tirs, minutes), la date et le résultat dans un premier temps, puis des indices à débloquer (équipe, adversaire, saison). Une variante « citation » n'est pas possible : nous n'avons ni répliques ni audio, et la base ne contient pas de textes.
- **Ce qu'il faut** : `stats_match` (1,49 M de lignes joueur × match), avec une règle de sélection des performances (par exemple matchs à 40+ points, triple-doubles, ou les 300 meilleures lignes depuis 1996-97 pour rester cohérent avec les données de tirs). Attention à la taille du JSON publié : on peut n'embarquer que la performance du jour par index, ou un paquet compact de 365 performances.
- **Pourquoi** : c'est le prolongement direct de l'ADN d'Extra Pass (les chiffres racontent le match), et le format « une ligne, un joueur » est très partageable.
- **Effort** : M. **Priorité 4.**

### 3.5. « Le Zoom » (modèle : Splash)

- **Le principe** : deviner le joueur à partir d'un recadrage très serré de son portrait officiel ; chaque essai dézoome un peu, le portrait complet apparaît à la victoire. Même source d'image que la fiche de fin du Profil (CDN NBA.com), rien dans le dépôt.
- **Ce qu'il faut** : un cadrage par joueur (position du visage) ou un cadrage par défaut (les portraits 1040×760 sont standardisés, visage vers le haut et le centre) ; un petit set de joueurs pour commencer (par exemple 100 à 200 visages connus). Attention : les portraits historiques sont inégaux (certains joueurs n'en ont pas ou ont une photo peu reconnaissable).
- **Pourquoi** : c'est le mode le plus visuel et le plus facile à comprendre en cinq secondes ; le zoom progressif est un mécanisme de jeu très efficace.
- **Effort** : M (cadrage à régler, sélection éditoriale des joueurs, dépendance au CDN). **Priorité 5.**

### 3.6. « Les Émojis » (modèle : Emoji)

- **Le principe** : une suite d'émojis décrit le joueur ; chaque essai en révèle un de plus. Exemple : 🇫🇷 🐎 🏆 pour un joueur français… Les premiers émojis peuvent être objectifs (drapeau du pays, poste, maillot, université), les derniers plus malins (surnom, signature).
- **Ce qu'il faut** : une liste **éditoriale** joueur → émojis, à la main. On peut limiter à 100-200 joueurs marquants et les accompagner d'un indice « titre » façon LoLdle (surnom) déblocable.
- **Pourquoi** : très léger techniquement (aucune donnée nouvelle), très partageable, et l'occasion d'écrire des clins d'œil NBA. Le risque est éditorial : les émojis subjectifs demandent du soin et une relecture des deux langues (les émojis, eux, ne se traduisent pas).
- **Effort** : S côté code, M côté contenu. **Priorité 6.**

### 3.7. « La Carte de tir » (variante : Splash / Ability)

- **Le principe** : deviner le joueur à partir de sa carte de tir d'une saison ; chaque essai dévoile une couche de plus (d'abord les points seuls, puis les zones en pourcentage, puis l'équipe ou l'année). Le site sait déjà dessiner une carte (`Carte.astro`, `cartes.json`, `tirs_zones`).
- **Ce qu'il faut** : des cartes par joueur-saison (le générateur existe), une sélection de profils où la carte est reconnaissable (grands volumes, styles marqués : Curry, DeRozan, Giannis, Harden…). C'est un mode plus difficile, à réserver aux connaisseurs ou à une variante du Profil (l'indice 1 est déjà un profil de tir textuel).
- **Pourquoi** : c'est la signature visuelle d'Extra Pass et le lien direct avec l'article mi-distance. Personne ne fait ça ailleurs.
- **Effort** : M. **Priorité 7.**

### 3.8. « Le Maillot » (modèle : Ability, avec réserves)

- **Le principe** : un grand numéro de maillot dans les couleurs de l'équipe, deviner le joueur ; des indices se débloquent (poste, année de draft, université).
- **Réserve** : un numéro seul est ambigu (beaucoup de joueurs portent le 1, le 3, le 23) et le numéro des référentiels NBA.com peut correspondre à une autre saison que celle comparée. Le Portrait l’utilise comme une colonne parmi dix, et signale les valeurs absentes en gris.
- **Effort** : S/M. **Priorité basse.**

### 3.9. Hub multi-jeux, « tout terminé aujourd'hui » (modèle : Accueil LoLdle)

- **Le principe** : une page « Jeux » / « Games » qui liste les deux modes, leur état du jour (terminé ou non), une série commune, et un partage unique quand tout est fini.
- **Pourquoi** : c'est ce qui transforme un jeu en rendez-vous quotidien, et ça donne un point d'entrée éditorial depuis l'accueil. Aujourd'hui le menu a déjà « Jeu » : on peut le garder et faire évoluer la page en hub.
- **Effort** : M. **Priorité à revoir maintenant que deux modes existent.**

### 3.10. « Hier » et archives (modèle : Yesterday's champion)

- **Le principe** : afficher « Hier, c'était X » en fin de partie, et plus tard une petite archive par date (avec `noindex` pour ne pas créer des centaines de pages indexables).
- **Pourquoi** : rattrape les nouveaux venus et donne du contenu à ceux qui ont raté un jour. Le calendrier append-only permet d’identifier la réponse passée par son numéro de jour, sans dépendre de la taille actuelle du pool.
- **Effort** : S pour « hier », M pour une vraie archive. **Priorité 8.**

### 3.11. Compteurs du jour (modèle : Found by / Rank / Today's stats)

- **Le principe** : « X joueurs ont déjà trouvé aujourd'hui », « Tu es le N-ième à trouver », « répartition par nombre d'indices », « Y joueurs ont aussi tenté ce joueur », comme évoqué pour le Profil.
- **Ce qu'il faut** : un petit stockage partagé — aujourd'hui rien côté site. Un Cloudflare Worker + KV (gratuit, ~30 lignes, pas de secret dans le client) suffit ; Firebase Firestore est l'alternative sans serveur. Aucune donnée personnelle : des compteurs par jour, par issue et par nombre d'indices.
- **Pourquoi** : c'est le ressort social de LoLdle, et ça répond à la question « combien de gens l'ont trouvé, avec combien d'indices ». À faire dès que le Profil a un peu de trafic : afficher « 1 personne » n'a d'intérêt qu'une fois quelques joueurs présents.
- **Effort** : M + un compte externe. **Priorité 9**, après le socle local.

### 3.12. « Zone Challenger » et options (modèle : Challenger zone / confort)

- **Le principe** : options expertes pour la grille et le Profil : masquer certains indices (pays, université), couper l'autocomplétion, resserrer le pool (joueurs à 30+ minutes, ou role players), minuteur, mode daltonien avec motifs en plus des couleurs.
- **Pourquoi** : aucun coût de données, et ça donne un second souffle aux joueurs qui trouvent le jeu trop facile.
- **Effort** : S, à greffer sur les modes existants. **Priorité 10.**

## 4. Ce qu'on ne copie pas

- La publicité et les bandeaux du site.
- Les citations audio / textes de jeu : ils ne viennent pas de notre base et poseraient des questions de droits ; on remplace par « La Feuille de match » ou « Le Zoom ».
- Les illustrations de skins : on n'utilise que les portraits officiels déjà autorisés par l'usage du CDN de NBA.com (jamais copiés dans le dépôt).
- Le framework lourd et les traductions automatiques : nos pages restent en Astro, en français et en anglais rédigés à la main, avec les chiffres de `src/data/`.
- Les compteurs de démo ou les « fake » joueurs : tant qu'il n'y a pas de stockage partagé, on n'affiche pas de chiffres sociaux.

## 5. Récapitulatif

| Piste | Modèle LoLdle | Données | Effort | Ordre |
|---|---|---|---|---|
| Série et stats locales | Stats / header streak | `localStorage` | S | 1 — fait |
| Le Portrait (grille) | Classic | `portrait.json`, référentiels `joueurs` | M/L | 2 — fait |
| Mode illimité | Infinite | `jeu.json`, `portrait.json` | S | 3 — fait |
| La Feuille de match | Quote | `stats_match` | M | 4 |
| Le Zoom | Splash | portraits CDN | M | 5 |
| Les Émojis | Emoji | liste éditoriale | S + contenu | 6 |
| La Carte de tir | Splash / Ability | `tirs_zones`, `cartes.json` | M | 7 |
| Hier / archives | Yesterday's champion | `jeu.json` | S/M | 8 |
| Compteurs du jour | Found by / Rank | Worker + KV ou Firestore | M | 9 |
| Options expertes | Challenger zone | — | S | 10 |
| Le Maillot | Ability | `maillot` (à récupérer) | S/M | basse |

La série locale, Le Portrait et le mode entraînement sont construits. Le hub multi-jeux devient pertinent maintenant que deux modes quotidiens existent. La Feuille de match et Le Zoom seraient les prochains modes à données dédiées.
