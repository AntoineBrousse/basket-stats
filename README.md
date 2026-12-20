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
| Adresse d'une page dans chaque langue | `ROUTES` dans `src/site.ts` |
| Nom de domaine, anciennes adresses redirigées | `astro.config.mjs` (domaine : aussi Settings > Pages > Custom domain) |
| Ajouter une page | L'écrire dans les deux langues (`src/pages/…` et `src/pages/fr/…`), puis l'ajouter à `ROUTES` et `PAGES` dans `src/site.ts` |
| Couleurs et polices | `src/styles/site.css` |
| Chiffres des pages (les mêmes dans les deux langues) | `src/data/` |
| Images de partage et couvertures d'articles | `uv run outils/images_partage.py` (après `npm install`) : `public/share.png` et `public/partage.png`, puis `public/couvertures/<article>-en.png` et `-fr.png` |

Avant de mettre en ligne, après `npm run build` : `python3 outils/verifier_site.py` contrôle les liens, le sitemap, les langues, les canonical et les hreflang.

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
