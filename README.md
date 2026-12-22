# Le basket par les stats

Site Astro : glossaire de stats NBA, calculateurs et analyses. Aucun serveur, aucune base de données.

## Mettre en ligne (une seule fois)

1. Crée un dépôt **public et vide** sur GitHub (sans README), par exemple `basket-stats`.
2. Dans le dépôt : **Settings > Pages**, puis sous « Build and deployment », choisis **GitHub Actions** dans le menu **Source**.
3. Dans ce dossier, lance (remplace `TON-COMPTE`) :

```
git init -b main
git add .
git commit -m "Première version du site"
git remote add origin https://github.com/TON-COMPTE/basket-stats.git
git push -u origin main
```

4. Suis la progression dans l'onglet **Actions**. Quand la coche est verte, le site est sur `https://ton-compte.github.io/basket-stats/`.

Ensuite, chaque `git push` met le site à jour.

## Travailler en local

Il faut Node 22.23.4 ou plus récent.

```
npm install
npm run dev
```

## Déclarer le site à Google

1. Sur https://search.google.com/search-console, ajoute une propriété de type **Préfixe de l'URL** avec l'adresse complète du site.
2. Choisis la validation par **balise HTML** et copie la valeur de `content`.
3. Colle-la dans `GOOGLE`, dans `src/site.ts`, puis `git push`. Une fois le site mis à jour, clique sur **Valider**.
4. Dans **Sitemaps**, envoie `sitemap-index.xml`.

## Où changer quoi

Le site est bilingue : l'anglais à la racine (`src/pages/`), le français sous `/fr/` (`src/pages/fr/`).

| Besoin | Fichier |
|---|---|
| Nom du site, textes communs (en-tête, pied de page) | `src/site.ts` |
| Adresse d'une page dans chaque langue | `ROUTES` dans `src/routes.ts` |
| Date de mise à jour d'une page (affichée, sitemap) | `DATES` dans `src/routes.ts` |
| Nom de domaine, anciennes adresses redirigées | `astro.config.mjs` (domaine : aussi Settings > Pages > Custom domain) |
| Cartes du bloc « Continuer », en bas des pages | `suite()` dans `src/site.ts` |
| Ajouter une page | L'écrire dans les deux langues (`src/pages/…` et `src/pages/fr/…`), puis l'ajouter à `ROUTES` et `DATES` (`src/routes.ts`) et à `PAGES` (`src/site.ts`) |
| Couleurs et polices | `src/styles/site.css` |
| Chiffres des pages (les mêmes dans les deux langues) | `src/data/` |
| Simulateur de taille : chiffres et image | `uv run python -m nba.tailles` depuis `donnees/` (écrit `src/data/tailles.json`), puis `uv run outils/image_tailles.py` depuis la racine |
| Images de partage et couvertures (articles, jeux, fiches) | `uv run outils/images_partage.py` (après `npm install`) : `public/share.png` et `public/partage.png`, puis `public/couvertures/<page>-en.png` et `-fr.png` |

Avant de mettre en ligne, après `npm run build` : `python3 outils/verifier_site.py` contrôle les liens, le sitemap, les langues, les canonical et les hreflang.

Pour toute nouvelle page ou modification éditoriale, suivre [SEO-CONTENU.md](SEO-CONTENU.md).

### Bing Webmaster Tools

L'outil local `outils/bing_webmaster.py` lit les statistiques Bing, les sitemaps, les
statistiques d'exploration et les informations de crawl d'URL. Il n'effectue que des
requêtes de lecture ; les identifiants et jetons restent dans `.bing-webmaster/`, ignoré
par Git.

Dans Bing Webmaster Tools, ouvre **Paramètres > API Access** et crée une **API Key**.
Bing lie cette clé à ton compte et à tous les sites vérifiés dans ce compte : ne la
partage pas et ne la commite pas. Enregistre-la dans `.bing-webmaster/api_key.txt`
(crée le dossier au besoin, puis restreins l'accès au fichier) :

```bash
mkdir -p .bing-webmaster
chmod 700 .bing-webmaster
chmod 600 .bing-webmaster/api_key.txt
```

Puis lance `python3 outils/bing_webmaster.py`. Pour ajouter des URL au rapport de crawl,
utilise `--url` une fois par URL **déjà publiée**. L'API Bing fournit des informations de
découverte et de crawl par URL, pas le verdict d'inspection détaillé de Google.

### Automatisation des rapports

Pour lire automatiquement toutes les URL du sitemap dans les deux consoles et exporter les
résultats en JSON et CSV :

```bash
python3 outils/seo_automatiser.py
```

Les rapports sont écrits dans `rapports-seo/`, ignoré par Git.

Le rapport `google-performances.json` donne aussi les recherches et les affichages dans les
réponses IA de Google sur 28 jours.

Google est inspecté avec l'API Search Console existante. Google ne permet pas à ce script
de forcer l'indexation générale d'une URL ; il fournit l'état réel de l'inspection.

Pour renvoyer le sitemap à Google après une mise en ligne (autorisation dans le navigateur la
première fois) :

```bash
.venv/bin/python outils/search_console.py --envoyer-sitemap
```

Pour soumettre aussi toutes les URL publiques du sitemap à Bing :

```bash
python3 outils/seo_automatiser.py --submit-bing
```

Cette soumission est volontaire. Elle n'assure pas l'indexation, mais demande à Bing de
redécouvrir les URL ajoutées ou mises à jour.

## Données

Seuls des chiffres agrégés sont publiés (`src/data/`). Les données brutes restent hors du dépôt : `donnees-brutes/` et `base/` sont ignorés par Git.

La base NBA locale (`base/nba.duckdb`) se construit avec le code de `donnees/` (il faut [uv](https://docs.astral.sh/uv/)) :

```
cd donnees
uv run python -m nba construire   # la première fois : tout télécharger et construire
uv run python -m nba maj          # ensuite : ajouter les matchs de la saison en cours
uv run python -m nba tests
```

Le cahier des charges est dans `BASE_NBA.md`, et la description des tables et des colonnes dans `donnees/DICTIONNAIRE.md`.
Sources : NBA.com, directement et via https://github.com/shufinskiy/nba_data.
