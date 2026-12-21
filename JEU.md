# Le Profil / The Stat Sheet — le jeu quotidien

Un joueur **et une saison** cachés. Six indices, révélés un par un, du plus statistique au plus évident. Huit essais par jour. Un nouveau profil chaque jour à minuit, heure de Paris.

- Anglais : `/game/` (`src/pages/game/index.astro`)
- Français : `/fr/jeu/` (`src/pages/fr/jeu/index.astro`)
- Deuxième mode, anglais : `/game/portrait/`
- Deuxième mode, français : `/fr/jeu/portrait/`
- Pistes de nouveaux modes (inspirées de LoLdle) : `JEU-PISTES.md`

## Le deuxième mode : Le Portrait / The Portrait

Un joueur caché, des propositions illimitées et une ligne de feedback par nom proposé. La grille compare dix attributs : poste, taille, pays, université, année de draft, première et dernière saisons, âge, maillot et équipe(s) de la dernière saison régulière. Les comparaisons exactes sont vertes, les correspondances partielles (poste ou équipes en commun) orange, les valeurs ordonnées indiquent une flèche, et les autres sont rouges. Un maillot absent de la base est signalé en gris, jamais comme une correspondance.

L’état de la partie est sauvegardé localement sous `extrapass:portrait:<numéro>`. Le bouton « Voir la solution » permet de terminer la partie ; la fiche de fin donne le portrait NBA.com et les attributs du joueur. Les deux langues partagent le même joueur et les mêmes données.

Les attributs sont figés à partir de la base locale : première et dernière saisons régulières jusqu’à la dernière saison complète, âge au 1er février de la dernière saison, et équipes de cette saison. Le joueur du jour suit un ordre déterministe et append-only, distinct de celui du Profil.

## Fichiers

| Rôle | Fichier |
|---|---|
| Génère les données du jeu depuis la base locale | `donnees/nba/jeu.py` (commande `uv run python -m nba jeu`) |
| Données publiées du Profil (joueurs + profils) | `src/data/jeu.json` |
| Données publiées du Portrait (attributs des joueurs) | `src/data/portrait.json` |
| Logique et textes du Profil | `src/profil.ts` |
| Logique et textes du Portrait | `src/portrait.ts` |
| Interfaces, recherche, partage et sauvegarde | `src/components/JeuProfil.astro`, `src/components/JeuPortrait.astro` |
| Pages | `src/pages/game/`, `src/pages/fr/jeu/` |
| Adresse et entrée dans le menu / l'accueil | `src/site.ts` (`ROUTES`, `PAGES`), `src/layouts/Page.astro` |

Pour régénérer les données (depuis `donnees/`) :

```
uv run python -m nba jeu
```

## Comment se joue une partie

1. Le joueur lit l'indice 1 (profil de tir), puis tape un nom dans le champ de recherche.
2. À chaque proposition, un essai est consommé. S'il est faux, il peut ouvrir l'indice suivant ou retenter.
3. Il gagne en trouvant le joueur caché. Le score est le nombre d'indices ouverts au moment de la victoire. Au 8e essai raté, la partie est perdue et les six indices sont révélés.
4. Quand les six indices sont ouverts, un bouton « Voir la solution » apparaît : il affiche la réponse, termine la partie (comptée comme abandonnée) et montre la fiche du joueur.
5. La fin de partie (victoire, défaite ou solution affichée) montre toujours la fiche du joueur : portrait, équipe et saison, stats de la saison cachée, profil de tir, puis poste, taille, pays, université, draft, première saison, matchs joués et clubs en carrière.
6. Le bouton de partage copie un texte court : `Extra Pass · Le Profil n° N`, des carrés (🟦 indices non ouverts, ⬜ indices restants, ⬛ en cas de défaite ou de solution affichée), le score (`solution affichée · N essais`) et l'adresse de la page.

Ordre des indices :

1. **Profil de tir** : répartition des tirs (3 points, mi-distance, près du panier en % des tentatives) et True Shooting.
2. **Production** : points, rebonds, passes par match et nombre de matchs.
3. **Poste et taille**.
4. **Pays, université et draft**.
5. **Équipe(s) et saison** (avec les noms complets des franchises).
6. **Carrière** : première saison et clubs traversés.

## Les données du Profil

Source de ce mode : la base NBA locale (`base/nba.duckdb`) construite depuis NBA.com. `src/data/jeu.json` est publié pour le jeu ; aucun Parquet ni CSV ne quitte le dépôt.

Un profil est un couple joueur × saison, en saison régulière, entre 1997-98 (début des données de tirs) et la dernière saison complète (2025-26). Pour être devinable, le joueur doit avoir :

- joué au moins 50 matchs avec au moins 25 minutes par match ;
- des statistiques complètes (`stats_completes`) ;
- au moins 300 tirs tentés (pour que le profil de tir ait du sens) ;
- un poste, une taille, un pays et une université renseignés.

Au 21 décembre 2026 : **4 141 profils pour 918 joueurs**, soit environ 11 ans de quotidien sans répétition.

Chaque profil contient : joueur, saison, sigles et noms des équipes, matchs, points, rebonds, passes, TS%, et la part des tirs par zone (3 points / mi-distance / intérieur, arrondis à l'entier). Les pourcentages sont recalculés à partir de `tirs_zones` pour que les trois parts fassent toujours 100 %.

### Stabilité dans le temps

- L'ordre des profils est figé dès la première publication : l'index du jour est `nombre de jours depuis date_debut modulo nombre de profils`. Réordonner décalerait toutes les réponses déjà jouées.
- `jeu.py` relit `jeu.json` s'il existe et conserve la place des profils déjà présents ; les nouveaux profils (saisons ajoutées plus tard) sont ajoutés à la fin, mélangés une fois pour toutes par une empreinte SHA-256 déterministe.
- Pour Le Portrait, `jeu.py` conserve séparément l'ordre de `portrait.json` ; les joueurs ajoutés plus tard viennent à la fin, eux aussi mélangés une fois par empreinte déterministe.
- `DATE_DEBUT = 2026-12-21` est le jour n° 1. Ne pas la modifier après publication.
- Le pool est une photographie : un profil publié reste même si le joueur change d'équipe ensuite.

### Données du Portrait

`portrait.json` contient **918 joueurs** au 21 décembre 2026. Le générateur conserve les joueurs déjà publiés dans leur ordre, puis ajoute les nouveaux joueurs par empreinte déterministe. L’ordre ne doit pas être modifié après la mise en ligne. Les deux joueurs sans numéro de maillot restent dans le pool : la case Maillot est grise quand l’un des deux côtés n’a pas de valeur.

Pour ce mode, la première saison, la dernière saison et les équipes sont calculées uniquement sur les saisons régulières terminées au plus tard en 2025-26. L’âge correspond au 1er février de la dernière saison ; le maillot vient du référentiel NBA.com et peut être vide. Le jeu reste séparé du Profil : il a son JSON, son index quotidien et sa clé `localStorage`.

## Choix techniques et pourquoi

- **Tout côté client, site statique.** Pas de serveur, pas de compte, pas de base de données : le jeu tient dans une page Astro avec un script, comme le calculateur TS. Le serveur du site est GitHub Pages.
- **La réponse est dans le bundle.** C'est inhérent à un jeu statique : `jeu.json` est embarqué dans le script (`JeuProfil.astro…js`, environ 400 Ko brut, bien moins compressé). On peut la noyer, pas la cacher. Seule alternative : un serverless (hors du cadre actuel).
- **Deux formats complémentaires.** Le Profil met en avant le profil de tir et le True Shooting. Le Portrait reprend la grille de feedback familière, avec des saisons NBA, des équipes et des données de carrière propres à Extra Pass.
- **Données partagées entre les langues.** Chaque mode lit son JSON dans `src/data/` ; les textes et libellés sont traduits dans `profil.ts` ou `portrait.ts`, et les nombres passent par `src/format.ts`. Les noms de joueurs ne sont pas traduits. Les versions EN et FR ne peuvent pas avoir des réponses différentes.
- **Date en heure de Paris.** Le numéro du jour est calculé depuis l'horloge du navigateur (`Intl` en `Europe/Paris`), sans serveur : tout le monde bascule au même moment.
- **Saisie par nom complet, avec recherche tolérante.** Le champ normalise accents, casse et apostrophes. Les suggestions sont filtrées côté client (préfixe puis inclusion), navigables aux flèches et à Entrée, avec les rôles ARIA `combobox` / `listbox`. Un nom qui ne correspond à aucun joueur n'est pas compté comme essai ; un doublon non plus.
- **Sauvegarde en `localStorage`** sous la clé `extrapass:profil:<numéro>`. Pas de compte : l'état survit au rechargement sur le même navigateur, et le jeu fonctionne quand même si le stockage est indisponible (mode privé).
- **Statistiques locales** sous la clé `extrapass:profil:stats`, ouvertes par le bouton « Statistiques » de l'en-tête (modale native `<dialog>`) : victoires sur parties jouées, série en cours, meilleure série, indices moyens quand on trouve, victoires au premier essai, répartition des victoires par nombre d'indices et parties non trouvées. Une partie terminée n'est comptée qu'une fois par jour (`dernierJour` dans l'état) : un rechargement ne recompte pas, et une partie finie avant l'ajout des stats est comptabilisée à la première ouverture. La série ne continue que si la veille a été gagnée ; si un jour a été manqué ou si la partie précédente est perdue, elle retombe à zéro (affichage) ou repart à 1 à la prochaine victoire. Rien ne sort du navigateur.
- **Partage par copie de texte** (presse-papiers puis repli `execCommand`), sans image à générer ni réseau.
- **La solution après les six indices.** Sans ce bouton, un joueur qui a tout ouvert mais ne trouve pas devait brûler ses 8 essais pour voir la réponse. Le bouton n'apparaît qu'à 6/6, termine la partie (`fin: 'revele'`, sauvegardé comme les autres fins) et le partage l'indique (`solution affichée`). Il reste possible de continuer à proposer un nom tant qu'on n'a pas cliqué.
- **La fiche du joueur en fin de partie.** Pour toutes les fins, on affiche le portrait, l'équipe et la saison, les stats (points, rebonds, passes, TS), la répartition des tirs et huit faits : poste, taille, pays, université, draft, première saison, matchs joués, clubs en carrière. Les textes sont dans `fiche()` (`profil.ts`) et réutilisent les mêmes formats et traductions que les indices, donc les deux langues ne peuvent pas se contredire. C'est la récompense du jeu et le lien naturel avec le glossaire (TS%, mi-distance).
- **Portraits hébergés par NBA.com.** L'image est chargée depuis le CDN de NBA.com, variante 260×190 (environ 16 Ko), comme le fait déjà `PortraitNBA.astro` pour l'article mi-distance : aucune image n'est copiée dans le dépôt public. Le numéro dans l'URL est le `joueur_id` NBA, déjà présent dans `jeu.json`. Si l'image manque (joueur ancien ou CDN indisponible), le cadre est masqué et la fiche prend toute la largeur, sans trou ni icône cassée.
- **Bilingue et accessible** : une page par langue avec canonical et hreflang habituels, `role="status"` pour les annonces, focus géré, contrastes de la charte ; pas de logo NBA. Les portraits viennent du CDN de NBA.com (voir le choix ci-dessus).
- **Réutilisation de l'identité visuelle** : couleurs et polices existantes (`--bleu`, `--jaune`, Barlow), bloc « Comment jouer » et liens vers la fiche TS% et l'article mi-distance.
- **Styles des éléments créés en JS en `:global()`.** Astro ajoute un attribut de portée aux éléments du gabarit ; ceux créés dynamiquement (indices, lignes de suggestions, essais) ne le reçoivent pas. Les sélecteurs concernés sont donc globaux dans `JeuProfil.astro`.
- **Contrôles au build** : unicité des couples joueur-saison, somme des parts de tir égale à 100, noms de joueurs uniques (la recherche par nom doit être univoque), profils rattachés à un joueur.
- **Le Portrait comme second mode** : grille scrollable sur petit écran, navigation clavier des suggestions, feedback par couleur et par symbole, une case grise pour les maillots absents, portrait CDN masqué si l’image ne charge pas. L’ordre quotidien et l’état local sont indépendants du Profil.

## Vérifié lors du prototype

- `npm run build`, puis `python3 outils/verifier_site.py` : liens, sitemap, hreflang, canonical OK.
- Test navigateur (Chromium headless, non conservé dans le dépôt) :
  - anglais desktop : victoire au 1er indice et 1er essai, score, réponse, partage, persistance ;
  - français mobile 390 px : nom inconnu refusé, mauvais joueur compté, doublon refusé, indice suivant, persistance, défaite au 8e essai avec les six indices, partage ;
  - clavier (flèches, Entrée, Échap), `aria-expanded`, aucun débordement horizontal, aucune erreur console.
- Test navigateur après ajout de la solution et de la fiche (49 assertions) :
  - le bouton « Voir la solution » est caché avant 6/6, apparaît à 6/6, termine la partie, persiste au rechargement et produit un partage `⬛⬛⬛⬛⬛⬛` / `answer revealed · 0 guesses` ;
  - EN et FR : titre, score, équipe et saison, stats, tirs, 8 faits, portrait (URL, `alt`, image chargée), sur victoire, défaite et solution affichée ;
  - photo indisponible (requête coupée) : cadre masqué, classe `sans-photo`, fiche intacte ;
  - pas de débordement mobile à 390 px, aucune erreur console.
  - Le CDN NBA.com renvoyait une erreur HTTP/2 dans le Chromium headless du bac à sable : l'affichage a été testé avec un vrai portrait téléchargé servi par interception, et l'URL réelle vérifiée séparément (HTTP 200, image/png).
- Test navigateur des statistiques locales (47 assertions) :
  - modale vide au départ, fermeture par le bouton et par Échap, pas de débordement à 390 px ;
  - victoire au 1er essai : 1 victoire, série 1, moyenne 1,0, premier coup 1, barre « 1 indice » à 1, pas de double comptage au rechargement ;
  - solution affichée : 0 victoire, série 0, « Parties non trouvées : 1 » ;
  - série : 2 jours avant, victoire le jour 5 → série 3 et record 3 ; jour manqué → série affichée 0 puis repart à 1 ; défaite → série 0, record conservé ;
  - partie terminée avant l'ajout des stats : comptée une seule fois à la première ouverture.

## Axes d'amélioration

- **Taille du script.** `jeu.json` entier est inliné sur les deux pages de jeu. Pistes : charger le JSON à part et le mettre en cache, réduire les profils (par exemple ne garder que les champs nécessaires au jour courant n'est pas possible en statique, mais on peut raccourcir les chaînes : sigles seulement, noms d'équipes dérivés, université en code), ou découper le paquet par jour. Gains à mesurer avant de complexifier.
- **Triche.** La réponse est accessible dans le source ; rien ne peut l'empêcher en statique. Un serverless ou un hash vérifié côté serveur serait nécessaire pour un vrai classement.
- **Calibrage de la difficulté.** Le pool actuel mélange stars et role players (le jour 1 est un profil peu connu). On peut choisir un jour d'ouverture plus fédérateur, resserrer (par exemple All-Stars, ou minutes ≥ 30) ou élargir (matchs ≥ 40). Toute modification du pool après publication doit respecter la règle de stabilité de l'ordre.
- **Pas de rejouer / archives.** Les jours précédents ne sont pas accessibles (l'index est fixé par la date). Pistes : page archive par numéro de jour, ou un mode entraînement « profil aléatoire » avec un tirage séparé de l'état quotidien — sans casser la stabilité du jour.
- **Aller plus loin dans les statistiques.** La série, la moyenne d'indices et la répartition par nombre d'indices sont là ; on pourrait ajouter le partage de la carte de stats (texte), le taux de réussite par jour de la semaine ou un historique des scores jour par jour.
- **Indices plus visuels.** Mini-carte de tir dessinée (comme l'article mi-distance) à la place ou en plus des pourcentages. La fiche de fin existe maintenant ; on pourrait y ajouter un lien vers la page NBA.com du joueur ou renvoyer vers une future page saison du site.
- **Portraits : dépendance au CDN.** Les photos ne sont pas dans le dépôt et dépendent de `cdn.nba.com` (même choix que `PortraitNBA.astro`). Si le CDN change d'URL ou bloque les requêtes, la fiche reste lisible sans photo. Pour aller plus loin : image de repli neutre par poste, ou cache local si les conditions d'utilisation le permettent — à vérifier avant de télécharger quoi que ce soit.
- **Données manquantes.** Les récompenses et le palmarès ne sont pas dans la base. La date de naissance et le maillot sont maintenant disponibles dans les référentiels NBA.com et servent au Portrait ; deux joueurs n’ont pas de numéro renseigné.
- **Traductions.** Les libellés de pays et de postes sont maintenus à la main dans `profil.ts` ; à compléter si de nouveaux pays apparaissent dans le pool.
- **Tests dans le dépôt.** Le test navigateur de prototype vivait dans `/tmp` ; un test automatisé (Playwright) ou au minimum des assertions de logique pure dans `profil.ts` seraient utiles avant de publier.
- **Ouverture éditoriale.** Ajouter une courte page ou un encart d'accueil qui présente le jeu et renvoie vers l'article mi-distance et la fiche TS% pour transformer l'essai en lecture.
- **Extension du Portrait.** Le mode grille est en place. On peut encore calibrer la difficulté, ajouter un système d’indices déblocables ou améliorer les explications des correspondances partielles, sans changer l’ordre du pool.
- **Nom et partage.** Vérifier que le titre anglais « The Stat Sheet » ne collisionne pas avec un jeu existant ; prévoir une image de partage dédiée (via `outils/images_partage.py`) si le jeu est mis en avant.
