# AGENTS.md

Récapitulatif du projet pour les agents de code (et les humains qui reprennent le dépôt). Le projet est en français : code, noms de variables, commits et documentation.

## Le projet en bref

**Extra Pass** (https://extrapass.app) explique la NBA par les stats à des fans qui regardent les matchs. Le site est bilingue : l'anglais est à la racine, le français sous `/fr/`. C'est un site statique sans but commercial, un labo SEO.

Le dépôt contient deux choses :

1. **Le site** : Astro, déployé sur GitHub Pages à chaque push sur `main`.
2. **Le pipeline de la base NBA** (`donnees/`) : il construit sur le PC une base DuckDB locale à partir des données de NBA.com. Le site n'en publie que des chiffres agrégés.

Le travail éditorial suit quatre étapes, chacune décrite par un skill installé hors du dépôt :
1. `veille-extra-pass` : proposer des sujets.
2. `enquete-extra-pass` : chiffrer un sujet avec la base.
3. `redaction-extra-pass` : écrire l'article en français et en anglais.
4. `publication-extra-pass` : intégrer l'article et le mettre en ligne.

## Règles à ne jamais enfreindre

- **Le dépôt est public.** Ne jamais committer `base/`, `donnees-brutes/`, `atelier/`, un fichier Parquet, DuckDB, CSV ou une archive de données. Ils sont dans `.gitignore`. Les conditions de NBA.com excluent de republier la base : seulement des chiffres agrégés, avec la mention « Source : NBA.com ».
- **Pas de secret ni d'information personnelle** dans le code, les commits ou les pages.
- **Un push sur `main` met le site en ligne** aussitôt (`.github/workflows/deploy.yml`). Ne committer et ne pousser que sur demande explicite. Pour un article, attendre le « ok publie » d'Antoine.
- **Aucun chiffre écrit en dur dans les pages.** Les chiffres viennent de `src/data/*.json`, partagés par les deux langues, et sont formatés par `src/format.ts`. Les versions française et anglaise ne doivent jamais se contredire.
- **Chaque chiffre publié vient de la base**, et figure dans l'enquête du sujet (`atelier/<sujet>/enquete.md`). Ne jamais le remplacer par un chiffre de mémoire ou trouvé sur le web.
- **Ne pas contourner un refus d'accès** d'une source : cdn.nba.com renvoie 403, on utilise les endpoints de stats.nba.com via `nba_api`.
- **Toute page existe dans les deux langues.**

## Arborescence

```
astro.config.mjs        domaine, redirections des anciennes adresses françaises, sitemap
src/
  site.ts               nom du site, TEXTES communs, PAGES (cartes des listes), suite() (bloc « Continuer »)
  routes.ts             ROUTES (adresse de chaque page en en/fr) et DATES (dernier changement de contenu)
  format.ts             nombre(), pct(), saison(), date() par langue (36,8 % / 36.8%) ; n'importe rien d'autre
  true-shooting.ts      calcul et commentaire du True Shooting (build et navigateur)
  tailles.ts            conversions et réponses du simulateur de taille (build et navigateur)
  drapeaux.ts           drapeau de chaque pays de la base, fichiers dans public/drapeaux/ (navigateur)
  mesure.ts             compte les pages vues et les parties jouées, sans identifiant (navigateur) ; envoyé au Worker
                        de journal/. Ce qui part est décrit dans les mentions légales : changer les deux ensemble
  ecran-fin.ts          remplit l'écran de fin des deux jeux (navigateur) ; son dessin est dans EcranFin.astro
  layouts/Page.astro    <head> complet : lang, canonical, hreflang en/fr/x-default, Open Graph, JSON-LD ; en-tête EN / FR
  components/           Liste, Carte (carte de tirs), HeroAccueil (haut de l'accueil), BandeauAccueil,
                        DerniereAnalyse (accueil : le dernier article, mis à jour tout seul), CalculTS,
                        CourbeMiDistance, CourbeHouston, TableauZones, TableauVolumes (tous prennent une prop lang),
                        TableauDonnees (chiffres d'un graphique à déplier), SurvolCourbe (les mêmes au survol),
                        Signature (auteur et date), Equation (formule d'une fiche), LogoNBA (logo d'une équipe),
                        DuelEquipes (deux équipes face à face, dans une fiche), EtapeAttaques et SiglesAttaques
                        (compter les attaques : pace et ratings), FormuleRating (offensive, defensive et net rating),
                        CartePage (carte vers une page), Continuer (bas de page), OngletsJeux,
                        EcranFin (fin de partie des deux jeux),
                        BarresDepart et TableauRescapees (article sur les départs à 0-4),
                        ReglageMesure (bouton des mentions légales, coupe mesure.ts sur l'appareil),
                        SimulateurTaille et TableauTailles (« Quel joueur NBA fait ta taille ? »)
  data/                 saisons.json (part de mi-distance par saison, depuis 1997-98), cartes.json (cartes de tirs),
                        mi-distance.json et true-shooting.json (chiffres des articles),
                        depart-0-4.json (article sur les départs à 0-4),
                        tailles.json (simulateur de taille, écrit par nba/tailles.py)
  pages/                anglais : index, glossary/, analysis/, game/, tools/, about, legal, 404
  pages/fr/             français : index, glossaire/, analyses/, jeu/, simulateurs/, a-propos, mentions-legales
  styles/site.css       couleurs (--bleu #2340E0, --jaune #FFD60A…), polices Barlow et Barlow Condensed
  styles/polices.css    polices de secours réglées sur Barlow : la page ne saute pas quand la vraie police arrive
public/                 logo.svg (en-tête), logo.png (JSON-LD), favicon.svg et .ico (logo simplifié pour les petites
                        tailles), apple-touch-icon.png, partage.png (fr) et share.png (en), couvertures/<article>-<lang>.png,
                        drapeaux/<code>.svg (tirés de flag-icons, licence MIT)
outils/
  images_partage.py     génère les images de partage et les couvertures (uv run, polices de node_modules)
  image_tailles.py      génère l'image de partage du simulateur de taille (uv run)
  photos_manquantes.py  relève les joueurs des jeux que NBA.com n'a pas en photo (src/data/sans-photo.json)
  verifier_site.py      contrôle dist/ : liens, ancres, sitemap, lang, canonical, hreflang réciproques, redirections
  search_console.py     lit Google Search Console (indexation, recherches, réponses IA) et renvoie le sitemap
  bing_webmaster.py     lit Bing Webmaster Tools et lui soumet des URL avec --submit-bing
  seo_automatiser.py    lance les deux et écrit leurs rapports dans rapports-seo/ (accès et clés : README.md)
  tableau_de_bord.py    page locale : pages vues, parties jouées, journal, Search Console et Bing (rapports-seo/, hors Git)
donnees/                pipeline de la base NBA (projet uv, Python ≥ 3.12, duckdb, nba_api)
  nba/__main__.py       commandes : construire, maj, vues, tests, exemples
  nba/config.py         chemins (base/, donnees-brutes/), saison en cours, phases
  nba/stockage.py       connexion DuckDB, écriture atomique des Parquet
  nba/sources/          github.py (fichiers shufinskiy/nba_data), nbacom.py (client NBA.com avec cache)
  nba/tables/           boxscores, referentiels, tirs, actions, duels, possessions, tracking
  nba/cinq.py           reconstruction des cinq sur le terrain
  nba/vues.sql          vues de nba.duckdb (stats_saison, stats_carriere, tirs_zones, parcours…)
  nba/tests.py          tests de la base
  nba/jeu.py            écrit les données des jeux dans src/data/ (règles dans JEU.md)
  nba/tailles.py        écrit celles du simulateur de taille (src/data/tailles.json)
  hebdo/                maj.sh (mise à jour du lundi) et installer.sh (son timer systemd, sur le PC)
  DICTIONNAIRE.md       tables, colonnes, conventions et pièges (fait foi)
  exemples.sql          questions d'exemple en SQL
journal/                Worker Cloudflare : une ligne par requête dans une base D1, sans donnée personnelle, et une
                        par page vue ou partie jouée (POST /evenement, src/evenements.ts).
                        Se déploie à part (npx wrangler deploy), pas avec le site ; voir journal/README.md
BASE_NBA.md             cahier des charges de la base, décisions, tests attendus
JEU.md                  règles, données et choix des deux jeux ; JEU-PISTES.md pour les idées
SEO-CONTENU.md          checklist avant d'ajouter ou de modifier une page
```

Hors du dépôt, ignorés par Git : `base/` (Parquet et `nba.duckdb`, environ 400 Mo), `donnees-brutes/` (téléchargements et réponses NBA.com, environ 1,2 Go), `atelier/` (enquêtes, brouillons, journal).

## Le site

- **Prérequis et commandes** : Node ≥ 22.23.4 et Astro 7.
  - `npm install`, puis `npm run dev` pour développer ;
  - `npm run build`, puis `npm run preview` pour vérifier la version finale.
- **Pour un build identique à la CI** : `GITHUB_REPOSITORY=AntoineBrousse/basket-stats npm run build`. Avec le domaine défini, la base est `/`.
- **Langues.** Chaque page a une clé dans `ROUTES` (`src/routes.ts`), par exemple `'mi-distance': { en: 'analysis/midrange-shot/', fr: 'fr/analyses/tir-mi-distance/' }`.
  - `adresse(page, lang)` donne le lien, et `Page.astro` en déduit canonical, hreflang et lien EN / FR.
  - Ne jamais écrire une adresse interne en dur : utiliser `adresse()` ou `lien()`.
  - Pas de redirection automatique selon la langue du navigateur.
- **Props de `Page.astro`** : `lang`, `page` (absente pour la 404), `titre`, `description`, `donnees` (JSON-LD), `article`, `noindex`, `image` et `imageAlt` (image de partage propre à la page).
- **Ajouter une page** : l'écrire en anglais et en français, puis l'ajouter à `ROUTES` et à `PAGES`. Mettre ses chiffres dans un JSON de `src/data/`. Prévoir au moins un lien depuis une page existante. Dans `PAGES`, une fiche a aussi sa `moyenne` NBA (lue dans son JSON), et une analyse sa `date` et sa `couverture` : la plus récente passe en premier. Les rubriques sont `jeu`, `simulateurs`, `glossaire` et `analyses`.
- **Bloc « Continuer »** : `Page.astro` l'ajoute tout seul en bas des fiches, des articles, des jeux et du simulateur, avec un jeu, une stat et une analyse par défaut. Rien à écrire dans la page ; pour choisir les cartes, voir `SUITES` dans `src/site.ts`.
- **Mise en page d'un article** : toute la largeur du site, sans grand vide. Titre, signature et intro en haut sur toute la largeur. Puis des rangées : `.rang` met le texte à gauche et son graphique ou tableau à droite (un tableau `.etire` s'allonge jusqu'en bas du texte), `.colonnes` répartit des parties sans visuel sur deux colonnes. Les deux côtés doivent finir à peu près à la même hauteur. Sur téléphone, tout s'empile dans l'ordre du code. La couverture ne s'affiche que dans la liste des analyses et au partage.
- **« mi-distance »** ne doit pas se couper en fin de ligne dans les titres et les cartes : `sansCoupure()` (`src/site.ts`), avec `set:html`.
- **Mode nuit** : bouton dans l'en-tête, réglage de l'appareil par défaut. Un petit script de `Page.astro` pose `data-theme` sur `<html>` avant l'affichage. Les couleurs de nuit sont en haut de `site.css`.
  - Ne pas écrire de couleur en dur dans un composant : `var(--surface)` pour un fond blanc, `var(--bleu)` pour un texte ou un trait, `var(--bleu-plein)` pour un aplat qui porte du texte blanc, `var(--encre-fixe)` pour un texte sur du jaune.
  - Une couleur propre à un composant a son équivalent dans une règle `:global([data-theme='dark'])`. Regarder chaque changement dans les deux modes.
- **Dates** : quand le contenu d'une page change, mettre à jour `DATES` (`src/routes.ts`). Cette date s'affiche sur la page (`Signature.astro`) et part dans le JSON-LD et le sitemap.
- **Graphiques** : chaque courbe est suivie de ses chiffres en tableau (`TableauDonnees.astro`). Sinon, ni les moteurs ni les IA ne peuvent les lire. Pour afficher les valeurs au passage de la souris, placer le `<svg>` dans `SurvolCourbe.astro`.
- **Formules** : une formule longue s'écrit avec `Equation.astro`, dans une carte `.etape` (`site.css`). Il règle la taille du texte (17 à 22 px), les fractions et les coupures de ligne : ne pas les refaire à la main.
- **Logos d'équipes** : `LogoNBA.astro`, sans fond blanc. Il affiche la version de NBA.com prévue pour un fond clair ou pour un fond sombre. Dans les jeux, `ajouterLogos` (`src/profil.ts`) fait pareil ; son dernier argument sert aux blocs sombres même de jour.
- **Anciennes adresses françaises** (`/glossaire/`, `/analyses/`…) : elles redirigent vers `/fr/` via `redirects` dans `astro.config.mjs`. Le sitemap les exclut, comme la 404.
- **Calculateur** (`CalculTS.astro`) : la valeur initiale est calculée au build, et le même module tourne dans le navigateur. La langue est lue dans `data-lang`.
- **Simulateur de taille** (`SimulateurTaille.astro`) : il liste les joueurs de la saison en cours, arrêtés à la date écrite sur la page. Pour le rafraîchir, lancer `uv run python -m nba.tailles` depuis `donnees/`, relire les deux pages, puis mettre à jour `DATES`. Son image : `uv run outils/image_tailles.py`.
- **Images** : `uv run outils/images_partage.py`, après `npm install` pour les polices. Il produit les images de partage générales, les couvertures d'articles (les deux cartes de tirs et un titre court par langue) et celles des jeux et des fiches.
- **Contrôle avant toute mise en ligne** : `npm run build`, puis `python3 outils/verifier_site.py`, qui renvoie un code d'erreur au moindre problème.

## La base NBA

Depuis `donnees/` :

```
uv run python -m nba construire [--saisons 1997,2016] [--etapes boxscores,tirs]   # tout reconstruire, rien n'est retéléchargé
uv run python -m nba maj        # saison en cours : redemande à NBA.com ce qui change
uv run python -m nba tests      # totaux officiels, volumes de tirs, doublons, cinq sur le terrain…
uv run python -m nba vues       # recrée base/nba.duckdb
uv run python -m nba exemples   # lance exemples.sql
```

- **Mise à jour automatique** : chaque lundi à midi, le timer systemd `extrapass-base` lance `maj`, puis les tests, sur le PC. Il ne touche ni au dépôt ni au site. Détails dans `BASE_NBA.md`.
- **Trois couches** :
  - les téléchargements bruts, dans `donnees-brutes/`, jamais redemandés sauf par `maj` ;
  - un Parquet par table et par saison, dans `base/parquet/<table>/<année>.parquet` ;
  - des vues DuckDB, dans `base/nba.duckdb`.
- **Sources** :
  - les fichiers `shotdetail`, `nbastats`, `cdnnba`, `matchups` et `pbpstats` de github.com/shufinskiy/nba_data ;
  - NBA.com pour le reste : LeagueGameLog, PlayByPlayV3, ShotChartDetail, BoxScoreMatchupsV3, GameRotation, LeagueDashPtStats, PlayerIndex, FranchiseHistory, BoxScoreSummaryV3.
  - Le client `nbacom.py` fait une pause entre les appels, reprend en cas d'erreur réseau, et garde chaque réponse en cache.
- **Tables** :

  | Table | Couverture |
  |---|---|
  | `matchs`, `stats_match` (box scores officiels, qui font foi) | depuis 1946-47 |
  | `joueurs`, `equipes` | toutes saisons |
  | `tirs`, `actions` (trois formats sources unifiés), `cinq` | depuis 1996-97 |
  | `duels` | depuis 2017-18 |
  | `possessions` | 2000-01 à 2024-25 |
  | `tracking_saison` | depuis 2013-14 |

- **Vues prêtes à l'emploi** : `stats_saison` et `stats_carriere` (avec `stats_completes`), `tirs_zones`, `parcours`.
- **Conventions** :
  - `saison` est un texte (« 2016-17 ») ;
  - `phase` vaut `saison`, `play-in`, `playoffs` ou `finale coupe` (la finale de la Coupe ne compte pas en saison régulière) ;
  - une valeur vide veut dire « non comptée », jamais zéro.
- **Pièges** : lire `donnees/DICTIONNAIRE.md` avant toute requête. Notamment :
  - box scores incomplets avant 1975 environ ;
  - cercle et raquette non comparables séparément avant 2010-11 ;
  - en 1996-97, la zone mi-distance contient des tirs à 3 points : commencer les séries en 1997-98 ;
  - la saison en cours est incomplète : la présenter à part, avec la date des données.

## L'atelier (non versionné)

`atelier/<sujet>/` contient :
- `enquete.md` : verdict, chiffres clés, contrôles et requêtes ;
- `requetes.sql` et `lancer.py`, pour tout refaire ;
- `article-fr.md` et `article-en.md`.

`atelier/journal.md` note chaque publication. Un chiffre absent de l'enquête ne va pas dans un article.

## Écriture (résumé du skill de rédaction)

- **Ton** : tutoiement, phrases courtes, aucune blague.
- **Chiffres** : un chiffre marquant par paragraphe, deux pour une comparaison. Toujours un point de comparaison.
- **Causes** : jamais de cause non prouvée. Écrire « au même moment », pas « à cause de ».
- **Anglais** : réécrit pour un fan américain, pas traduit, avec le format américain (54.9%, 2,558).
- **Structure d'une analyse** (1 000 à 1 400 mots) : intro de 4 phrases maximum, 3 à 5 parties qui s'enchaînent par une question, une partie « Aujourd'hui », un « Oui, mais », ce qu'il faut regarder au prochain match, puis la méthode.

## Avant de livrer un changement

1. Pour le site : `npm run build`, `python3 outils/verifier_site.py`, puis un regard en largeur téléphone (390 px) et ordinateur.
2. Pour la base : `uv run python -m nba tests` depuis `donnees/`.
3. Pour un article : comparer chaque chiffre affiché à l'enquête, dans les deux langues.
4. `git status` : rien de `base/`, `donnees-brutes/` ou `atelier/` ne doit apparaître.

## À savoir

- **Compte GitHub** : le dépôt appartient au compte AntoineBrousse. Si `gh` a plusieurs comptes, vérifier le compte actif (`gh auth status`) avant un push. Le workflow de déploiement a besoin du scope `workflow`.
- **HTTPS** : `http://extrapass.app` redirige bien vers HTTPS (vérifié le 22 décembre 2026). Le site passe par Cloudflare, devant GitHub Pages.
