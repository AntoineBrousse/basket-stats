# Le Profil / The Stat Sheet — le jeu quotidien

Un joueur **et une saison** cachés. Six indices, du plus statistique au plus évident, et six essais : une erreur ouvre l’indice suivant. Un nouveau profil chaque jour à minuit, heure de Paris.

- Anglais : `/game/` (`src/pages/game/index.astro`)
- Français : `/fr/jeu/` (`src/pages/fr/jeu/index.astro`)
- Deuxième mode, anglais : `/game/portrait/`
- Deuxième mode, français : `/fr/jeu/portrait/`
- Pistes de nouveaux modes (inspirées de LoLdle) : `JEU-PISTES.md`

Les deux modes proposent aussi un **entraînement illimité** : les réponses sont tirées au hasard parmi les joueurs du groupe et du niveau choisis. L’entraînement ne modifie ni l’état du défi du jour, ni les statistiques locales. Recharger la page ramène au défi du jour.

## Les deux choix : les joueurs et le niveau

Deux sélecteurs communs aux deux jeux (`ChoixJoueurs.astro`) fixent les réponses possibles, dans le défi du jour comme en entraînement. Par défaut : « Tous » et « Rookie ».

**Les joueurs** (`_groupes` dans `jeu.py`) :

- **En activité** : le joueur est apparu en NBA depuis le début de la saison la plus récente de la base. **Anciens** : il n’a joué ni cette saison, ni la dernière saison complète. Les autres (blessés, sans club, tout juste retraités) ne sont la réponse que dans « Tous », car la base ne permet pas de trancher. On peut quand même les proposer partout.

**Le niveau** (`_niveaux`), du plus connu au moins connu, sans joueur en commun :

- **Rookie** : les stars. Une note de notoriété (`_notoriete` : grosses saisons, playoffs, meilleure saison) d’au moins 90, ou 40 si le joueur a joué lors de la dernière saison complète ou depuis. La liste `AUSSI_STARS`, tenue à la main, ajoute ceux que les chiffres ratent (Rodman, Yao Ming, Ginobili…).
- **Confirmé** (« Pro » en anglais) : les autres joueurs connus (voir plus bas).
- **Vétéran** : tous les autres.

| Au 22 décembre 2026 | Rookie | Confirmé | Vétéran | Total |
|---|---|---|---|---|
| Tous | 170 | 291 | 457 | 918 |
| En activité | 77 | 83 | 72 | 232 |
| Anciens | 84 | 194 | 369 | 647 |

- Chaque combinaison a son calendrier (`programmes[groupe][niveau]`), soit neuf défis par jour et par jeu. Un même joueur ne tombe pas dans deux d’entre eux à moins d’une semaine d’écart.
- Chaque combinaison a sa sauvegarde et ses statistiques : `extrapass:profil:actifs-veteran:<numéro>`, `extrapass:profil:actifs-veteran:stats`… Le choix par défaut garde les clés d’avant.
- La recherche écarte les joueurs de l’autre groupe, mais ne tient pas compte du niveau : la liste ne doit pas dire qui est une star.
- Le choix est retenu sous `extrapass:choix`. Le résultat partagé le nomme et son lien l’ouvre (`#actifs-veteran`).
- Les groupes et les niveaux sont figés à la génération. Relancer `nba jeu` après `nba maj` les rafraîchit.

## Qui on peut proposer

La recherche ne se limite pas aux 918 réponses possibles. Elle contient **2 850 joueurs** : tous ceux qui ont joué en saison régulière depuis 1997-98, débutants de la saison en cours compris (au 22 décembre 2026). Les 1 932 qui ne sont jamais la réponse sont dans `autres`, à côté de `joueurs`, dans les deux JSON (`_autres` dans `jeu.py`). Avant, Zach Edey, James Wiseman et Zaccharie Risacher étaient introuvables, faute d’une saison à 25 minutes de moyenne.

- **Jamais la réponse**, ni du jour, ni en entraînement. Dans Le Profil, les proposer coûte un essai : l’aide « ? » dit donc qui peut être la réponse.
- **Homonymes.** Dix noms sont portés par deux joueurs. Une réponse garde son nom, les autres ont en plus une équipe et une saison : « Patrick Ewing » est le père, « Patrick Ewing (NOH 2010-11) » le fils. La génération s’arrête si deux noms se confondent encore.
- **Débutants.** Dans Le Portrait, leur dernière saison est un tiret. Avec la saison en cours, le mot « avant » ferait croire que la réponse ne joue plus.
- **La RD Congo** a un seul nom, « DRC » (`MEME_PAYS` dans `jeu.py`). NBA.com l’écrit de trois façons, et Le Portrait en faisait des pays différents : Mutombo et Biyombo ne se correspondaient pas.
- **Les universités et les clubs** aussi (`MEME_UNIVERSITE`) : 36 écritures ramenées à 33 noms. Derrick Rose était à « Memphis », Penny Hardaway à « Memphis State ». Un club qui a changé de nom reste le même : Efes Pilsen devient Anadolu Efes. Une nouvelle écriture de NBA.com est à ajouter à la main.
- **Corrections biographiques** (`CORRECTIONS_JOUEURS`) : Alex Sarr est à « Perth Wildcats », Serge Ibaka au « Congo » (République du Congo), pas à la République démocratique du Congo.

## Le deuxième mode : Le Portrait / The Portrait

Un joueur caché, des propositions illimitées et une ligne de feedback par nom proposé. La grille compare dix attributs : poste, taille, pays, université, tour de draft, première et dernière saisons, âge, maillot et équipe(s) de la dernière saison régulière. La colonne Draft donnait d’abord l’année : elle répétait la première saison pour 93 % des joueurs draftés. Le tour (« 1er tour », « 2e tour », « non drafté ») est une information nouvelle, et l’écran de fin garde l’année et le numéro de choix. Une valeur exacte est verte, une valeur en partie juste (poste ou équipe en commun) orange, une valeur fausse rouge. Pour la taille, l’âge et les dates, la case reste blanche et un mot dit où chercher : « plus grand », « avant », « plus jeune ». Le mot décrit toujours la réponse par rapport à la proposition. Une donnée absente de la base (maillot, plus rarement poste, taille ou université) s’affiche avec un tiret, sur fond blanc, jamais comme une correspondance.

Le dessin est décrit plus bas, dans « La grille du Portrait » et « L’écran de fin ».

L’état de la partie est sauvegardé localement sous `extrapass:portrait:<numéro>`. Le bouton « Voir la solution » termine la partie, après confirmation ; l’écran de fin donne le portrait NBA.com, les chiffres de carrière et les attributs du joueur. Les deux langues partagent le même joueur et les mêmes données.

Les attributs sont figés à partir de la base locale : première et dernière saisons régulières jusqu’à la dernière saison complète, âge au 1er février de la dernière saison, et équipes de cette saison. Le joueur du jour vient d’un calendrier, distinct de celui du Profil.

## Fichiers

| Rôle | Fichier |
|---|---|
| Génère les données du jeu depuis la base locale | `donnees/nba/jeu.py` (commande `uv run python -m nba jeu`) |
| Données publiées du Profil (joueurs + profils) | `src/data/jeu.json` |
| Données publiées du Portrait (attributs et chiffres de carrière) | `src/data/portrait.json` |
| Joueurs que NBA.com n’a pas en photo | `src/data/sans-photo.json`, relevé par `outils/photos_manquantes.py` |
| Logique et textes du Profil | `src/profil.ts` |
| Logique et textes du Portrait | `src/portrait.ts` |
| Interfaces, recherche, partage et sauvegarde | `src/components/JeuProfil.astro`, `src/components/JeuPortrait.astro` |
| Grille du Portrait : tableau, fiches et styles | `src/components/GrillePortrait.astro` |
| Écran de fin des deux jeux | `src/components/EcranFin.astro` (dessin), `src/ecran-fin.ts` (remplissage) |
| Drapeau de chaque pays, dans les deux jeux | `src/drapeaux.ts`, fichiers dans `public/drapeaux/` |
| Pages | `src/pages/game/`, `src/pages/fr/jeu/` |
| Adresse et entrée dans le menu / l'accueil | `src/site.ts` (`ROUTES`, `PAGES`), `src/layouts/Page.astro` |

Pour régénérer les données (depuis `donnees/`) :

```
uv run python -m nba jeu                  # met à jour les données, garde le calendrier
uv run python -m nba jeu --replanifier    # refait aussi le calendrier, à partir de demain
```

La mise à jour des jeux n’est pas quotidienne : régénérer les JSON après avoir reconstruit la base pour une nouvelle saison complète (changer alors `DERNIERE_SAISON`), puis vérifier le build et les liens avant publication. Ne pas intégrer une saison en cours au Portrait. Le calendrier a un an d’avance : sans régénération d’ici là, il repart du premier jour.

## Comment se joue une partie

1. Le joueur lit l'indice 1 (profil de tir), puis propose un nom.
2. Si c'est faux, l'indice suivant s'ouvre. Le bouton « Passer » l'ouvre aussi, sans proposer de nom. Chaque carte d'indice garde la trace de ce qu'a donné son tour.
3. Il gagne en trouvant le joueur caché. Le score est le nombre d'indices ouverts à ce moment-là, de 1 à 6.
4. Au sixième indice, c'est le dernier essai. « Passer » devient « Voir la solution », avec confirmation. Une erreur ou un abandon termine la partie.
5. La fin de partie montre toujours l’écran de fin (voir plus bas), puis les six indices.
6. Le bouton de partage copie trois lignes : `Extra Pass · Le Profil n° N · 3/6` (ou `X/6`), un carré par indice (🟥 erreur, ⬛ passé, 🟩 trouvé, ⬜ resté fermé) et l'adresse de la page.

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

Au 22 décembre 2026 : **4 141 profils pour 918 joueurs**. L’entraînement pioche dedans.

Chaque profil contient : joueur, saison, sigles et noms des équipes, matchs, points, rebonds, passes, TS%, et la part des tirs par zone (3 points / mi-distance / intérieur, arrondis à l'entier). Les pourcentages sont recalculés à partir de `tirs_zones` pour que les trois parts fassent toujours 100 %.

### Les joueurs connus

Plus de la moitié des 918 joueurs n’ont jamais atteint 15 points de moyenne sur une saison. Les niveaux rookie et confirmé se partagent **461 joueurs connus** (`_connus` dans `jeu.py`) :

- trois saisons à 15 points de moyenne ou plus, ou une seule si le joueur était encore actif lors de la dernière saison complète ;
- ou huit saisons de titulaire (50 matchs et 25 minutes par match), comme Draymond Green ou Ben Wallace ;
- ou un nom de la liste `AUSSI_CONNUS`, tenue à la main, pour ceux qui sont connus pour autre chose (Rodman, Horry, Caruso…).

Dans le défi du jour du Profil, la saison cachée est une saison à 15 points ou plus. Si le joueur n’en a pas dans la base du jeu, toutes ses saisons comptent.

### Le calendrier

- `programmes`, dans chaque JSON, donne la réponse de chaque jour depuis `date_debut` : un index de profil pour Le Profil, un identifiant de joueur pour Le Portrait. C’est lui qui fait foi, pas l’ordre des joueurs dans le fichier.
- `jeu.py` garde les jours déjà planifiés et complète jusqu’à un an d’avance. Une réponse ne revient qu’une fois toutes les autres passées. Un même joueur attend au moins 60 jours dans Le Profil, et ne tombe pas dans les deux jeux la même semaine.
- `--replanifier` garde les jours déjà joués, aujourd’hui compris, et refait la suite. À utiliser après avoir changé les critères ou les listes `AUSSI_CONNUS` et `AUSSI_STARS`.
- Si une réponse planifiée n’existe plus dans la base, la régénération s’arrête avec une erreur au lieu de changer le calendrier en silence.
- Les joueurs sont rangés par ordre alphabétique dans les deux fichiers, et les suggestions sont triées par `suggerer`. L’ordre affiché ne doit jamais suivre le calendrier : c’était le cas dans Le Portrait, et il suffisait de taper la première lettre du prénom pour voir la réponse en tête de liste.
- `DATE_DEBUT = 2026-12-21` est le jour n° 1. Ne pas la modifier après publication.

### Données du Portrait

`portrait.json` contient les mêmes **918 joueurs**, et les attributs de tous ceux qu’on peut proposer. Les deux joueurs sans numéro de maillot restent dans le pool : la case Maillot montre un tiret quand l’un des deux côtés n’a pas de valeur.

Pour ce mode, la première saison, la dernière saison et les équipes sont calculées uniquement sur les saisons régulières terminées au plus tard en 2025-26. L’âge correspond au 1er février de la dernière saison ; le maillot vient du référentiel NBA.com et peut être vide. Les chiffres de carrière (matchs, points, rebonds et passes par match) comptent les mêmes saisons régulières : ceux d’un joueur en activité s’arrêtent donc à la dernière saison complète, comme le reste de sa fiche. Le jeu reste séparé du Profil : il a son JSON, son calendrier quotidien et sa clé `localStorage`.

## Choix techniques et pourquoi

- **Tout côté client, site statique.** Pas de serveur, pas de compte, pas de base de données : le jeu tient dans une page Astro avec un script, comme le calculateur TS. Seule chose envoyée : un message sans identifiant au premier essai et à la fin d'une partie, pour les compter (`src/mesure.ts`). Le serveur du site est GitHub Pages.
- **La réponse est dans le bundle.** C'est inhérent à un jeu statique : `jeu.json` est embarqué dans le script (`JeuProfil.astro…js`, environ 520 Ko brut, 140 Ko compressé). On peut la noyer, pas la cacher. Seule alternative : un serverless (hors du cadre actuel).
- **Deux formats complémentaires.** Le Profil met en avant le profil de tir et le True Shooting. Le Portrait reprend la grille de feedback familière, avec des saisons NBA, des équipes et des données de carrière propres à Extra Pass.
- **Données partagées entre les langues.** Chaque mode lit son JSON dans `src/data/` ; les textes et libellés sont traduits dans `profil.ts` ou `portrait.ts`, et les nombres passent par `src/format.ts`. Les noms de joueurs ne sont pas traduits. Les versions EN et FR ne peuvent pas avoir des réponses différentes.
- **Date en heure de Paris.** Le numéro du jour est calculé depuis l'horloge du navigateur (`Intl` en `Europe/Paris`), sans serveur : tout le monde bascule au même moment.
- **Une seule règle : une erreur ouvre l’indice suivant.** La première version comptait à part six indices et huit essais. Il fallait deux compteurs, une barre de progression et un texte d’aide pour l’expliquer, et une erreur ne coûtait rien au score. Un tour vaut maintenant un indice, et la barre à six cases suffit.
- **Saisie par nom, avec recherche tolérante.** Le champ normalise accents, casse et apostrophes. Les suggestions (`suggerer` dans `profil.ts`, commune aux deux jeux) montrent d’abord les joueurs dont c’est le nom de famille, puis les débuts de mot, puis le reste, jusqu’à quatre-vingts noms : « williams » en donne 61. Elles sont navigables aux flèches et à Entrée, avec les rôles ARIA `combobox` / `listbox`. Un nom qui ne correspond à aucun joueur n'est pas compté comme essai ; un doublon non plus.
- **Sauvegarde en `localStorage`** sous la clé `extrapass:profil:<numéro>` : `tours` (l’identifiant de chaque joueur proposé à tort, ou 0 pour un indice passé) et `fin`. Une partie enregistrée sous l’ancienne règle est ignorée et repart de zéro. Pas de compte : l'état survit au rechargement sur le même navigateur, et le jeu fonctionne quand même si le stockage est indisponible (mode privé).
- **Entraînement illimité** : chaque mode permet de quitter le défi du jour pour enchaîner des réponses aléatoires du pool. Le défi quotidien reste en mémoire et peut être repris à tout moment. Les résultats d’entraînement ne sont ni sauvegardés, ni comptés dans la série et les statistiques ; recharger la page ramène au défi du jour.
- **Statistiques locales** sous la clé `extrapass:profil:stats`, ouvertes par le bouton « Statistiques » de l'en-tête (modale native `<dialog>`) : victoires sur parties jouées, série en cours, meilleure série, indices moyens quand on trouve, répartition des victoires par nombre d'indices et parties non trouvées. Une partie terminée n'est comptée qu'une fois par jour (`dernierJour` dans l'état) : un rechargement ne recompte pas, et une partie finie avant l'ajout des stats est comptabilisée à la première ouverture. La série ne continue que si la veille a été gagnée ; si un jour a été manqué ou si la partie précédente est perdue, elle retombe à zéro (affichage) ou repart à 1 à la prochaine victoire. Rien ne sort du navigateur.
- **Partage par copie de texte** (presse-papiers puis repli `execCommand`), sans image à générer ni réseau.
- **Un abandon se confirme.** Dans les deux jeux, « Voir la solution » demande un second appui (`confirme` dans `profil.ts`) : un appui involontaire perdait la partie du jour et la série.
- **La fin de partie en haut de la carte.** Le résultat, le partage, l’autre jeu du jour, l’entraînement et le temps restant avant minuit à Paris (`src/minuit.ts`) passent avant les indices ou la grille. Passé minuit, un lien ouvre le nouveau défi sans recharger la partie en cours.
- **La fiche du joueur en fin de partie.** Pour toutes les fins, on affiche le portrait, l'équipe et la saison, les stats (points, rebonds, passes, TS), la répartition des tirs et huit faits : poste, taille, pays, université, matchs joués, première saison, draft, clubs en carrière. Le dessin est commun aux deux jeux (voir « L’écran de fin »). Les textes sont dans `fiche()` (`profil.ts`) et réutilisent les mêmes formats et traductions que les indices, donc les deux langues ne peuvent pas se contredire. C'est la récompense du jeu et le lien naturel avec le glossaire (TS%, mi-distance).
- **Portraits hébergés par NBA.com.** L'image est chargée depuis le CDN de NBA.com, variante 260×190 (environ 16 Ko) dans les listes et 520×380 sur l’écran de fin, comme le fait déjà `PortraitNBA.astro` pour l'article mi-distance : aucune image n'est copiée dans le dépôt public. Le numéro dans l'URL est le `joueur_id` NBA, déjà présent dans `jeu.json`. Si l'image manque (joueur ancien ou CDN indisponible), l’écran de fin montre le dos du maillot, sans trou ni icône cassée.
- **Logos d’équipe.** Les sigles du Profil et du Portrait sont reliés à l’identifiant NBA de leur franchise. Les logos officiels sont chargés depuis le CDN NBA.com dans les indices, les fiches de fin et les lignes de propositions ; ils restent masqués si leur fichier manque. Le CDN ne donne que le logo d’aujourd’hui : les équipes qui ont changé de nom depuis (Seattle, Vancouver, New Jersey, New Orleans Hornets, Charlotte Bobcats) n’en affichent donc pas.
- **Bilingue et accessible** : une page par langue avec canonical et hreflang habituels, `role="status"` pour les annonces, focus géré, contrastes de la charte ; pas de logo NBA. Les portraits viennent du CDN de NBA.com (voir le choix ci-dessus).
- **Réutilisation de l'identité visuelle** : couleurs et polices existantes (`--bleu`, `--jaune`, Barlow), bloc « Comment jouer » et liens vers la fiche TS% et l'article mi-distance.
- **Styles des éléments créés en JS en `:global()`.** Astro ajoute un attribut de portée aux éléments du gabarit ; ceux créés dynamiquement (indices, lignes de suggestions, essais) ne le reçoivent pas. Les sélecteurs concernés sont donc globaux dans `JeuProfil.astro`.
- **Contrôles au build** : unicité des couples joueur-saison, somme des parts de tir égale à 100, noms de joueurs uniques (la recherche par nom doit être univoque), profils rattachés à un joueur.
- **Le Portrait comme second mode** : navigation clavier des suggestions, feedback par couleur et par symbole, tiret pour les maillots absents, dos du maillot si la photo manque (voir « L’écran de fin »). L’ordre quotidien et l’état local sont indépendants du Profil.
- **Un mode d’entraînement plutôt que plusieurs défis quotidiens** : les défis du jour restent communs à tous et servent au partage, avec un défi par groupe de joueurs et par niveau ; l’entraînement répond au besoin de rejouer sans multiplier les rendez-vous quotidiens ni consommer le pool officiel plus vite.

## La grille du Portrait

Refaite le 22 décembre 2026 (`GrillePortrait.astro`). Les principes, à garder si on y touche :

- **Un seul tableau, pas une mosaïque.** Pas d’espace entre les cases, de simples filets, et la grille va jusqu’aux bords de la carte blanche.
- **La couleur dit le résultat, rien d’autre.** Bleu nuit pour le joueur, trois pastels pour exact, partiel et faux, blanc pour le reste. Les couleurs sont en tête de la feuille de style, une ligne par résultat.
- **Un signe double toujours la couleur** (✓ ~ × + −). En pastel, une personne daltonienne ne distingue presque plus le vert du rouge. Les signes sont des tracés (`TRACES` dans `portrait.ts`), partagés avec la légende des règles.
- **La valeur d’abord.** Le signe et le mot passent en dessous, en petit. Une valeur fausse est atténuée. Titres, valeurs et signes sont alignés sur le même bord gauche.
- **Portraits détourés.** Les photos du CDN ont un fond transparent, silhouettes de remplacement comprises : elles se posent sur le bleu nuit, sans cadre. Si une photo manque, sa place reste vide et les noms restent alignés.
- **Drapeaux.** Dans le tableau, au-dessus du nom : à côté, « États-Unis » serait coupé. Dans les fiches, en face du libellé, pour ne pas les allonger. Comme les logos, ils gardent leurs couleurs même quand la réponse est fausse.
- **Trois formats, aucun défilement horizontal.** Tableau à partir de 1 140 px, avec des titres qui restent visibles quand on descend. En dessous, une fiche par proposition, la plus récente en haut : joueur à gauche et deux rangées de cinq cases, puis trois colonnes sous 760 px.
- **Largeurs de colonnes mesurées** sur les textes des 2 850 joueurs qu’on peut proposer, dans les deux langues. « Commonwealth », « Undrafted » et « Antetokounmpo » tiennent sur une ligne ; seul « démocratique » (RDC) prend parfois un trait d’union.

## L’écran de fin

Le même pour les deux jeux et pour toutes les fins : trouvé, pas trouvé, entraînement. Fait le 22 décembre 2026 pour Le Portrait, puis étendu au Profil. `EcranFin.astro` le dessine, `ecran-fin.ts` le remplit, et `fiche()` (`profil.ts` et `portrait.ts`) donne son contenu : un changement de dessin vaut donc pour les deux. Les principes, à garder si on y touche :

- **Un seul bloc, de haut en bas : qui, ses stats, sa fiche, la suite.** Le nom et l’équipe, quatre stats en grand, huit infos, puis les boutons. L’équipe et la saison sont à côté du logo : la fiche ne les répète pas.
- **Les stats suivent le jeu.** Le Portrait cache un joueur : ses chiffres de carrière. Le Profil cache une saison : points, rebonds, passes et True Shooting de cette saison, avec la répartition de ses tirs.
- **Deux bleus.** Le portrait sur le bleu électrique, le reste sur le bleu nuit, une nuance plus claire derrière la fiche. Le jaune est réservé au nom et au bouton de partage. Le bloc garde ces couleurs en mode nuit.
- **La barre des tirs** a une seule teinte, de plus en plus claire en s’éloignant du panier. Ses pourcentages sont toujours écrits dessous.
- **Un décor en grand, derrière le joueur** : son numéro de maillot dans Le Portrait, le sigle de son équipe dans Le Profil. La base n’a qu’un numéro par joueur, pas un par saison : Kobe Bryant y a le 24, mais il portait le 8 en 2005-06.
- **Sans photo, le dos du maillot.** Pour 213 des 918 joueurs, dont Jason Kidd et Patrick Ewing, NBA.com n’a qu’une silhouette grise. On montre à la place leur nom et ce décor (le décor seul sur téléphone). La silhouette répond comme une vraie photo : le navigateur ne peut pas la reconnaître, d’où la liste `sans-photo.json`. La même chose s’affiche si une photo ne charge pas.
- **Quatre formats** : à partir de 1 400 px, à partir de 1 140 px (les 918 noms tiennent sur une ligne), tablette (la fiche passe sous le portrait) et téléphone, sous 700 px (nom et portrait sur le bleu électrique, fiche sur deux colonnes).

## Vérifié le 22 décembre 2026

Après le passage à la règle unique et au nouveau calendrier, dans Chromium sans interface (test non conservé dans le dépôt) :

- **Le Profil**, en français et en anglais : erreur, nom inconnu, doublon, indice passé, rechargement, victoire, défaite, abandon confirmé, partage, statistiques, série, entraînement, clavier seul, ancienne sauvegarde.
- **Le Portrait** : suggestions sur 30 jours, confirmation de la solution, solution gardée au rechargement, victoire.
- **Recherche** dans les deux jeux : « anthony » donne Carmelo Anthony en premier, « johnson » contient Joe Johnson.
- **Largeurs** de 375, 390, 768 et 1 440 px : aucun débordement, et le nom du joueur est visible au moment de la victoire.
- **Calendrier** : les jours 1 et 2 n’ont pas changé, aucune répétition en un an, et relancer `jeu` le même jour ne modifie rien.

Après la refonte de la grille :

- **Contenu** : les 91 700 cases comparées à l’ancienne version (917 propositions, cinq jours, deux langues) donnent les mêmes valeurs et les mêmes résultats. Le partage est identique.
- **Affichage** : les 918 joueurs, de 320 à 1 440 px, sans texte hors de sa case ni page qui déborde.
- **Contraste** : au moins 5,3 pour les textes et 4,6 pour les signes.

Après la refonte de l’écran de fin :

- **Contenu** : tout ce que l’écran affiche pour 915 joueurs, dans les deux langues, comparé à un calcul fait à part. Les chiffres de carrière des 918 joueurs sont aussi recalculés match par match.
- **Affichage** : 914 joueurs, dans les deux langues, à vingt largeurs de 320 à 2 100 px, sans texte coupé ni chevauchement. Rendu relu dans Chromium, WebKit et Firefox, de jour comme de nuit.
- **Enchaînement** : en entraînement, avec des photos lentes, la photo d’un joueur ne s’affiche jamais chez le suivant.
- Pas encore vu sur un vrai téléphone.

Après son passage au Profil, avec un composant commun :

- **Le Portrait** : identique au pixel près sur 60 captures (cinq fins de partie, douze largeurs), logos d’équipe mis à part.
- **Le Profil** : 4 136 des 4 141 profils affichés dans les deux langues, à 390 et 1 400 px, et un sur quatre à seize autres largeurs. Aucun texte coupé, et tout ce qui s’affiche est égal à un calcul fait à part.
- **Parties complètes** dans les deux jeux : erreur, victoire, abandon, partage, statistiques, rechargement, entraînement, clavier, photos lentes. Rendu relu dans Chromium et Firefox, de jour comme de nuit. Pas encore vu dans Safari ni sur un vrai téléphone.

Après l’élargissement de la recherche :

- **Données** : les 2 850 joueurs recalculés à part depuis les matchs, sans écart. Réponses, niveaux et calendriers identiques à avant.
- **Résultats** : les 8,4 millions de cases possibles entre deux réponses sont les mêmes qu’avant, sauf celles de la RD Congo (12) et des universités regroupées (154), passées du rouge au vert.
- **Affichage** : les 2 850 joueurs dans la grille, dans les deux langues, à 26 largeurs de 320 à 1 920 px, sans texte coupé ni chevauchement.
- **Parties** complètes des deux jeux, dans les deux langues, avec des joueurs ajoutés : proposition, rechargement, doublon, groupes, partage, entraînement.

Le CDN de NBA.com renvoie une erreur HTTP/2 dans ce navigateur : les images sont servies par interception pour le test.

## Axes d'amélioration

- **Taille du script.** `jeu.json` entier est inliné dans le script du Profil (140 Ko compressé), et `portrait.json` dans celui du Portrait (environ 115 Ko). Pistes : charger le JSON à part et le mettre en cache, réduire les profils (par exemple ne garder que les champs nécessaires au jour courant n'est pas possible en statique, mais on peut raccourcir les chaînes : sigles seulement, noms d'équipes dérivés, université en code), ou découper le paquet par jour. Gains à mesurer avant de complexifier.
- **Triche.** La réponse est accessible dans le source ; rien ne peut l'empêcher en statique. Un serverless ou un hash vérifié côté serveur serait nécessaire pour un vrai classement.
- **Calibrage de la difficulté.** Les trois niveaux reposent sur les statistiques et deux listes à la main. Des taux de réussite réels permettraient de les régler.
- **Ordre des indices.** L’indice 4 (pays, formation, draft) suffit à identifier 97 % des joueurs. Le placer en dernier rendrait les indices 5 et 6 utiles.
- **Archives.** Les jours précédents ne sont pas accessibles (l'index est fixé par la date). Une page archive par numéro de jour permettrait de rejouer sans modifier le défi quotidien.
- **Aller plus loin dans les statistiques.** La série, la moyenne d'indices et la répartition par nombre d'indices sont là ; on pourrait ajouter le partage de la carte de stats (texte), le taux de réussite par jour de la semaine ou un historique des scores jour par jour.
- **Indices plus visuels.** Mini-carte de tir dessinée (comme l'article mi-distance) à la place ou en plus des pourcentages. La fiche de fin existe maintenant ; on pourrait y ajouter un lien vers la page NBA.com du joueur ou renvoyer vers une future page saison du site.
- **Portraits : dépendance au CDN.** Les photos ne sont pas dans le dépôt et dépendent de `cdn.nba.com` (même choix que `PortraitNBA.astro`). Si le CDN change d'URL ou bloque les requêtes, la fiche reste lisible sans photo. Pour aller plus loin : image de repli neutre par poste, ou cache local si les conditions d'utilisation le permettent — à vérifier avant de télécharger quoi que ce soit.
- **Données manquantes.** Les récompenses et le palmarès ne sont pas dans la base. La date de naissance et le maillot sont maintenant disponibles dans les référentiels NBA.com et servent au Portrait ; deux joueurs n’ont pas de numéro renseigné.
- **Traductions.** Les libellés de pays et de postes sont maintenus à la main dans `profil.ts` ; à compléter si de nouveaux pays apparaissent dans le pool. Les drapeaux, eux, couvrent déjà tous les pays de la base.
- **Tests dans le dépôt.** Le test navigateur de prototype vivait dans `/tmp` ; un test automatisé (Playwright) ou au minimum des assertions de logique pure dans `profil.ts` seraient utiles avant de publier.
- **Ouverture éditoriale.** Ajouter une courte page ou un encart d'accueil qui présente le jeu et renvoie vers l'article mi-distance et la fiche TS% pour transformer l'essai en lecture.
- **Extension du Portrait.** Le mode grille est en place. On peut encore calibrer la difficulté, ajouter un système d’indices déblocables ou améliorer les explications des correspondances partielles, sans changer l’ordre du pool.
- **Nom et partage.** Vérifier que le titre anglais « The Stat Sheet » ne collisionne pas avec un jeu existant ; prévoir une image de partage dédiée (via `outils/images_partage.py`) si le jeu est mis en avant.
