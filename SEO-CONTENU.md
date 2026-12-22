# Ajouter du contenu avec un SEO fiable

Ce document est la checklist à suivre avant d'ajouter ou de modifier une page sur Extra Pass.

## 1. Avant d'écrire

1. Définir une intention de recherche unique : information, comparaison ou outil.
2. Choisir une requête principale naturelle et ses formulations proches.
3. Vérifier qu'une page similaire n'existe pas déjà.
4. Faire passer chaque chiffre par l'enquête du sujet :
   `atelier/<sujet>/enquete.md`.
5. Ne publier aucun chiffre issu de mémoire, d'un concurrent ou d'une page web.
6. Préparer les chiffres agrégés dans `src/data/*.json`, puis les afficher avec
   `src/format.ts`.

## 2. Créer les deux versions

Toute page existe en anglais à la racine et en français sous `/fr/`.

- Créer les fichiers anglais et français.
- Ajouter la page à `ROUTES` et à `DATES` dans `src/routes.ts`.
- À chaque changement de contenu, mettre à jour sa date dans `DATES`.
- Ajouter les liens éditoriaux à `PAGES` lorsque la page doit apparaître dans les listes.
- Utiliser `adresse()` pour tous les liens internes.
- Ne jamais écrire une URL interne en dur.
- Garde une logique éditoriale similaire sans traduction mot à mot : anglais pour un
  lecteur américain, français pour un lecteur français.

URL attendue :

- courte ;
- descriptive ;
- stable ;
- sans identifiant aléatoire ;
- sans article ni mot inutile lorsque cela reste naturel.

Ne pas créer une nouvelle page pour de simples variations mineures du même sujet.

## 3. Balises et métadonnées

Chaque page doit avoir :

- un `title` unique ;
- une meta description spécifique ;
- un H1 unique ;
- une structure H2/H3 hiérarchique ;
- un canonical automatique via `Page.astro` ;
- les liens hreflang anglais/français automatiques ;
- une image de partage adaptée à la page ;
- un `alt` descriptif sur chaque image informative.

Dans `Page.astro` :

- `titre` décrit précisément le sujet ;
- `description` résume la page et donne envie de la consulter ;
- `article` est utilisé pour une vraie analyse ;
- `image` pointe vers une couverture dédiée ;
- `noindex` est réservé aux pages à exclure de l'index ;
- `donnees` contient uniquement le JSON-LD utile.

Les limites ne garantissent pas une coupure parfaite dans Google, mais viser :

- title : environ 50 à 65 caractères ;
- meta description : environ 120 à 160 caractères ;
- descriptions et titles uniques sur les deux langues.

Ne pas empiler artificiellement des mots-clés dans les titres, descriptions ou textes.

## 4. Écrire pour l'utilisateur

### Structure

Pour une analyse :

1. introduction courte ;
2. question principale ;
3. trois à cinq parties qui s'enchaînent ;
4. comparaison avec un repère clair ;
5. partie « Aujourd'hui » ;
6. limites et réserves ;
7. prochaine chose à regarder ;
8. méthode et source.

Pour une fiche ou une définition :

1. réponse directe en introduction ;
2. formule ou méthode ;
3. exemple concret ;
4. comparaison avec une autre statistique ;
5. limites ;
6. lien vers le calculateur ou les contenus liés.

### Style

- phrases courtes ;
- tutoiement ;
- un chiffre marquant par paragraphe ;
- un point de comparaison pour chaque chiffre ;
- paragraphes faciles à lire ;
- aucune cause présentée comme prouvée sans démonstration ;
- écrire « au même moment » lorsqu'une coïncidence temporelle est observée ;
- distinguer fait, calcul et interprétation.

Toute source utilisée pour appuyer un chiffre doit être vérifiable. Pour les statistiques,
indiquer `NBA.com` dans la fiche ou la méthode.

## 5. Chiffres et données

- Aucun nombre publié en dur dans les composants ou les pages.
- Un fichier partagé par les deux langues contient les données agrégées.
- Les mêmes données doivent produire les mêmes conclusions en français et en anglais.
- La saison en cours doit être présentée comme incomplète avec sa date de données.
- Les saisons incomparables ou les limites de mesure doivent être expliquées.
- Mettre les chiffres d'un graphique dans un tableau (`TableauDonnees.astro`) : un SVG ne se cite pas.
- Avant publication, comparer chaque chiffre affiché à `atelier/<sujet>/enquete.md`.
- Vérifier les conversions anglaise/française de format :
  français `36,8 %`, anglais `36.8%`.

## 6. Liens internes

Chaque nouvelle page doit avoir :

- au moins un lien depuis une page existante ;
- des liens vers les contenus proches ;
- des textes d'ancrage descriptifs ;
- un lien vers sa version dans l'autre langue ;
- au moins un chemin depuis l'accueil, une rubrique ou une liste.

Éviter :

- les liens génériques « cliquez ici » ;
- les pages isolées sans lien entrant ;
- les liens vers des pages inexistantes ;
- les liens vers plusieurs pages synonymes.

Le maillage interne doit aider l'utilisateur à comprendre la page suivante à consulter.

## 7. Images

- Réutiliser une couverture dédiée pour une analyse.
- Nommer les fichiers avec des mots descriptifs.
- Renseigner `alt` sur toutes les images informatives.
- Donner des dimensions `width` et `height`.
- Utiliser `loading="lazy"` pour les images hors écran.
- Garder les images légères sans perdre en lisibilité.
- Fournir une couverture distincte en français et en anglais si le titre change.

La même image ne doit pas être utilisée pour faire croire que les deux pages ont un contenu
différent.

## 8. Technique

Avant toute mise en ligne :

1. Vérifier que toutes les anciennes adresses éventuelles ont une redirection.
2. Vérifier que les pages n'ont pas de `noindex` involontaire.
3. Vérifier les canonicals et hreflang.
4. Vérifier les liens internes et les ancres.
5. Vérifier que le build contient les deux pages dans le sitemap.
6. Exécuter :

```bash
npm run build
python3 outils/verifier_site.py
```

Une page supplémentaire est prête seulement si le build et le vérificateur réussissent.

## 9. Publication

Ne pas publier ou pousser sur `main` sans demande explicite.

Pour un article, attendre le « ok publie » d'Antoine.

Après publication :

1. Vérifier les URL publiques HTTP 200.
2. Vérifier le sitemap dans Search Console.
3. Inspecter les URLs nouvellement publiées.
4. Demander une indexation uniquement si le besoin justifie un délai court.
5. Ajouter les données ou la mise à jour à `atelier/journal.md` si elle concerne un article.

Ne pas pousser `base/`, `donnees-brutes/`, `atelier/`, un CSV, un Parquet, DuckDB ou une
archive de données.

## 10. Suivi

À surveiller dans Google Search Console :

- impressions ;
- clics ;
- CTR ;
- position moyenne ;
- pages indexées ;
- URL explorées mais non indexées ;
- sitemap soumis et téléchargé ;
- erreurs de récupération ;
- canonicals déclarées et canoniques sélectionnées par Google.

Mesurer aussi :

- trafic organique ;
- lecture des articles ;
- clics vers les calculateurs ;
- conversions liées au contenu ;
- Core Web Vitals.

Une amélioration SEO doit être basée sur des données réelles et une comparaison fiable.

## Checklist rapide

- [ ] Sujet et intention de recherche définis.
- [ ] Chiffres présents dans l'enquête.
- [ ] Chiffres dans `src/data/*.json`.
- [ ] Pages anglaise et française créées.
- [ ] Page ajoutée à `ROUTES` et, si utile, à `PAGES`.
- [ ] Title et description uniques.
- [ ] H1 unique et H2 structurés.
- [ ] Canonical, hreflang et image de partage vérifiés.
- [ ] Liens internes descriptifs ajoutés.
- [ ] Images avec alt, dimensions et nom explicite.
- [ ] Sources et méthode indiquées.
- [ ] Versions anglaise et française cohérentes.
- [ ] Build et `verifier_site.py` réussis.
- [ ] Publication explicitement demandée.
- [ ] Sitemap et inspection Search Console effectués après mise en ligne.
