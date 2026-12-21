# Le Profil / The Stat Sheet — le jeu quotidien

Un joueur **et une saison** cachés. Six indices, révélés un par un, du plus statistique au plus évident. Huit essais par jour. Un nouveau profil chaque jour à minuit, heure de Paris.

- Anglais : `/game/` (`src/pages/game/index.astro`)
- Français : `/fr/jeu/` (`src/pages/fr/jeu/index.astro`)

## Fichiers

| Rôle | Fichier |
|---|---|
| Génère les données du jeu depuis la base locale | `donnees/nba/jeu.py` (commande `uv run python -m nba jeu`) |
| Données publiées (joueurs + profils) | `src/data/jeu.json` |
| Logique pure et textes (partagée au build et dans le navigateur) | `src/profil.ts` |
| Interface, recherche, partage, sauvegarde | `src/components/JeuProfil.astro` |
| Pages | `src/pages/game/index.astro`, `src/pages/fr/jeu/index.astro` |
| Adresse et entrée dans le menu / l'accueil | `src/site.ts` (`ROUTES`, `PAGES`), `src/layouts/Page.astro` |

Pour régénérer les données (depuis `donnees/`) :

```
uv run python -m nba jeu
```

## Comment se joue une partie

1. Le joueur lit l'indice 1 (profil de tir), puis tape un nom dans le champ de recherche.
2. À chaque proposition, un essai est consommé. S'il est faux, il peut ouvrir l'indice suivant ou retenter.
3. Il gagne en trouvant le joueur caché. Le score est le nombre d'indices ouverts au moment de la victoire. Au 8e essai raté, la partie est perdue et les six indices sont révélés.
4. Le bouton de partage copie un texte court : `Extra Pass · Le Profil n° N`, des carrés (🟦 indices non ouverts, ⬜ indices restants, ⬛ en cas de défaite), le score et l'adresse de la page.

Ordre des indices :

1. **Profil de tir** : répartition des tirs (3 points, mi-distance, près du panier en % des tentatives) et True Shooting.
2. **Production** : points, rebonds, passes par match et nombre de matchs.
3. **Poste et taille**.
4. **Pays, université et draft**.
5. **Équipe(s) et saison** (avec les noms complets des franchises).
6. **Carrière** : première saison et clubs traversés.

## Les données

Source : la base NBA locale (`base/nba.duckdb`) construite depuis NBA.com. Seul `src/data/jeu.json` est publié ; aucun Parquet ni CSV ne quitte le dépôt.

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
- `DATE_DEBUT = 2026-12-21` est le jour n° 1. Ne pas la modifier après publication.
- Le pool est une photographie : un profil publié reste même si le joueur change d'équipe ensuite.

## Choix techniques et pourquoi

- **Tout côté client, site statique.** Pas de serveur, pas de compte, pas de base de données : le jeu tient dans une page Astro avec un script, comme le calculateur TS. Le serveur du site est GitHub Pages.
- **La réponse est dans le bundle.** C'est inhérent à un jeu statique : `jeu.json` est embarqué dans le script (`JeuProfil.astro…js`, environ 400 Ko brut, bien moins compressé). On peut la noyer, pas la cacher. Seule alternative : un serverless (hors du cadre actuel).
- **Pas un clone de Poeltl.** Poeltl occupe déjà le créneau « devine le joueur » façon Wordle avec des grilles d'attributs. La base ne fournit ni date de naissance (âge), ni numéro de maillot, ni palmarès/récompenses : un clone exact serait incomplet. L'angle propre d'Extra Pass est le **profil de tir et le True Shooting**, ce que la base et le site savent déjà expliquer. D'où le choix d'indices révélés un par un plutôt qu'une grille.
- **Un seul JSON partagé par les deux langues.** Comme les autres pages du site, les chiffres viennent d'un fichier de `src/data/` ; les textes et libellés (postes, pays, ordinals) sont traduits dans `profil.ts` et mis en forme par `src/format.ts`. Les noms de joueurs ne sont pas traduits. Les deux versions ne peuvent pas se contredire.
- **Date en heure de Paris.** Le numéro du jour est calculé depuis l'horloge du navigateur (`Intl` en `Europe/Paris`), sans serveur : tout le monde bascule au même moment.
- **Saisie par nom complet, avec recherche tolérante.** Le champ normalise accents, casse et apostrophes. Les suggestions sont filtrées côté client (préfixe puis inclusion), navigables aux flèches et à Entrée, avec les rôles ARIA `combobox` / `listbox`. Un nom qui ne correspond à aucun joueur n'est pas compté comme essai ; un doublon non plus.
- **Sauvegarde en `localStorage`** sous la clé `extrapass:profil:<numéro>`. Pas de compte : l'état survit au rechargement sur le même navigateur, et le jeu fonctionne quand même si le stockage est indisponible (mode privé).
- **Partage par copie de texte** (presse-papiers puis repli `execCommand`), sans image à générer ni réseau.
- **Bilingue et accessible** : une page par langue avec canonical et hreflang habituels, `role="status"` pour les annonces, focus géré, contrastes de la charte ; aucun logo ni photo (la base ne fournit pas d'image autorisée dans le dépôt).
- **Réutilisation de l'identité visuelle** : couleurs et polices existantes (`--bleu`, `--jaune`, Barlow), bloc « Comment jouer » et liens vers la fiche TS% et l'article mi-distance.
- **Styles des éléments créés en JS en `:global()`.** Astro ajoute un attribut de portée aux éléments du gabarit ; ceux créés dynamiquement (indices, lignes de suggestions, essais) ne le reçoivent pas. Les sélecteurs concernés sont donc globaux dans `JeuProfil.astro`.
- **Contrôles au build** : unicité des couples joueur-saison, somme des parts de tir égale à 100, noms de joueurs uniques (la recherche par nom doit être univoque), profils rattachés à un joueur.

## Vérifié lors du prototype

- `npm run build`, puis `python3 outils/verifier_site.py` : liens, sitemap, hreflang, canonical OK.
- Test navigateur (Chromium headless, non conservé dans le dépôt) :
  - anglais desktop : victoire au 1er indice et 1er essai, score, réponse, partage, persistance ;
  - français mobile 390 px : nom inconnu refusé, mauvais joueur compté, doublon refusé, indice suivant, persistance, défaite au 8e essai avec les six indices, partage ;
  - clavier (flèches, Entrée, Échap), `aria-expanded`, aucun débordement horizontal, aucune erreur console.

## Axes d'amélioration

- **Taille du script.** `jeu.json` entier est inliné sur les deux pages de jeu. Pistes : charger le JSON à part et le mettre en cache, réduire les profils (par exemple ne garder que les champs nécessaires au jour courant n'est pas possible en statique, mais on peut raccourcir les chaînes : sigles seulement, noms d'équipes dérivés, université en code), ou découper le paquet par jour. Gains à mesurer avant de complexifier.
- **Triche.** La réponse est accessible dans le source ; rien ne peut l'empêcher en statique. Un serverless ou un hash vérifié côté serveur serait nécessaire pour un vrai classement.
- **Calibrage de la difficulté.** Le pool actuel mélange stars et role players (le jour 1 est un profil peu connu). On peut choisir un jour d'ouverture plus fédérateur, resserrer (par exemple All-Stars, ou minutes ≥ 30) ou élargir (matchs ≥ 40). Toute modification du pool après publication doit respecter la règle de stabilité de l'ordre.
- **Pas de rejouer / archives.** Les jours précédents ne sont pas accessibles (l'index est fixé par la date). Pistes : page archive par numéro de jour, ou un mode entraînement « profil aléatoire » avec un tirage séparé de l'état quotidien — sans casser la stabilité du jour.
- **Série et statistiques locales.** On stocke déjà les essais ; on pourrait afficher la série de jours joués, le meilleur score, l'historique des scores, toujours en `localStorage` et sans compte.
- **Indices plus visuels.** Mini-carte de tir dessinée (comme l'article mi-distance) à la place ou en plus des pourcentages, et lien vers la fiche du joueur/la saison une fois la réponse révélée.
- **Indices manquants.** Âge, numéro de maillot, récompenses et palmarès ne sont pas dans la base ; les ajouter demanderait une nouvelle source (hors périmètre « chiffres depuis la base »).
- **Traductions.** Les libellés de pays et de postes sont maintenus à la main dans `profil.ts` ; à compléter si de nouveaux pays apparaissent dans le pool.
- **Tests dans le dépôt.** Le test navigateur de prototype vivait dans `/tmp` ; un test automatisé (Playwright) ou au minimum des assertions de logique pure dans `profil.ts` seraient utiles avant de publier.
- **Ouverture éditoriale.** Ajouter une courte page ou un encart d'accueil qui présente le jeu et renvoie vers l'article mi-distance et la fiche TS% pour transformer l'essai en lecture.
- **Extension « Le Portrait ».** La version grille façon Poeltl reste possible en mode expert, avec les attributs disponibles (équipe, poste, taille, draft, première saison, points, TS%) et sans âge ni numéro.
- **Nom et partage.** Vérifier que le titre anglais « The Stat Sheet » ne collisionne pas avec un jeu existant ; prévoir une image de partage dédiée (via `outils/images_partage.py`) si le jeu est mis en avant.
