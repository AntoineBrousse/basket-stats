# Base NBA : cahier des charges

Version révisée du 22 décembre 2026. Le code est dans `donnees/`, le détail des colonnes dans `donnees/DICTIONNAIRE.md`.

## Objectif

Une base locale unique, `base/nba.duckdb`, qui contient toutes les données NBA accessibles gratuitement, pour y piocher en SQL ou en Python : analyses, articles et jeu de devinettes.

- Usage personnel et non commercial.
- La base et les fichiers bruts restent sur le PC. Ils ne vont jamais dans le dépôt public du site : `base/` et `donnees-brutes/` sont ignorés par Git.
- Le site ne reçoit que de petits fichiers agrégés, avec la mention « Source : NBA.com ».

## Décisions

1. **Les box scores officiels de NBA.com font foi** (LeagueGameLog, depuis 1946-47, minutes comprises). Les box scores recalculés à partir des actions servent de contrôle.
2. **La saison en cours (2026-27) vient de NBA.com**, en entier : box scores, tirs, actions, duels. Le dépôt GitHub s'arrête à 2025-26.
3. **Stockage en trois couches** :
   - les fichiers bruts téléchargés (`donnees-brutes/`) ;
   - un Parquet par table et par saison (`base/parquet/`) ;
   - des vues DuckDB (`base/nba.duckdb`).
4. **Les cinq sur le terrain** sont reconstruits pour chaque action. La WNBA n'est pas incluse.

## Sources

### github.com/shufinskiy/nba_data

Fichiers `.tar.xz` contenant chacun un CSV. La liste est dans `list_data.txt`. Chaque famille existe en saison régulière (`nom_AAAA`) et en playoffs (`nom_po_AAAA`). `2025` désigne la saison 2025-26.

| Famille | Contenu | Saisons |
|---|---|---|
| `shotdetail` | Un tir par ligne, avec position | 1996 à 2025 |
| `nbastats` | Une action par ligne (format V2, joueurs 1, 2 et 3) | 1996 à 2024 |
| `cdnnba` | Une action par ligne (format cdn.nba.com) | 2025 utilisé (existe depuis 2020) |
| `matchups` | Qui défend sur qui, par match | 2017 à 2025 |
| `pbpstats` | Une possession par ligne | 2000 à 2024 |

Ces fichiers n'ont ni le play-in ni les finales de Coupe, et il manque 25 matchs de playoffs 2025-26 dans `cdnnba`. Ces matchs sont lus sur NBA.com.

### NBA.com (`nba_api`, depuis le PC)

| Besoin | Endpoint |
|---|---|
| Box scores joueurs et équipes, depuis 1946-47 | `LeagueGameLog` (types Regular Season, PlayIn, Playoffs, IST) |
| Équipe à domicile des matchs sur terrain neutre | `BoxScoreSummaryV3` |
| Poste, taille, pays, draft | `PlayerIndex` |
| Villes et noms des franchises | `FranchiseHistory` |
| Tirs absents des fichiers GitHub | `ShotChartDetail` |
| Actions absentes des fichiers GitHub | `PlayByPlayV3` (`PlayByPlayV2` ne répond plus pour 2026-27) |
| Duels absents des fichiers GitHub | `BoxScoreMatchupsV3` |
| Cinq sur le terrain, quand la reconstruction échoue | `GameRotation` |
| Distance, vitesse, pénétrations, touches | `LeagueDashPtStats` (depuis 2013-14) |

Chaque réponse est gardée dans `donnees-brutes/nbacom/` et jamais redemandée, sauf par la mise à jour de la saison en cours.

## Tables

Clés communes partout : `match_id`, `joueur_id`, `equipe_id` (identifiants NBA), `saison` (texte, « 2016-17 »), `phase` (`saison`, `play-in`, `playoffs`, `finale coupe`).

| Table | Une ligne = | Depuis |
|---|---|---|
| `joueurs` | un joueur | 1946-47 |
| `equipes` | une équipe et une période (sigle et nom constants) | 1946-47 |
| `matchs` | un match | 1946-47 |
| `stats_match` | un joueur dans un match (box score officiel) | 1946-47 |
| `tirs` | un tir | 1996-97 |
| `actions` | une action, avec les 10 joueurs sur le terrain | 1996-97 |
| `cinq` | une équipe et une séquence avec le même cinq | 1996-97 |
| `duels` | un attaquant face à un défenseur dans un match | 2017-18 |
| `possessions` | une possession | 2000-01 à 2024-25 |
| `tracking_saison` | un joueur sur une saison et une phase | 2013-14 |

Vues prêtes à l'emploi : `stats_saison`, `stats_carriere`, `tirs_zones`, `parcours`.

## Pièges connus

1. **Doublons dans les actions.** `nbastats_2016` a 88 lignes en double sur `GAME_ID` + `EVENTNUM` ; elles sont retirées.
2. **Trois formats d'actions.** `nbastats`, `cdnnba` et PlayByPlayV3 sont convertis vers la même table `actions` (colonne `source`). Dans PlayByPlayV3, le passeur et le joueur qui entre ne sont donnés que par leur nom : on les retrouve parmi les joueurs du match.
3. **Joindre tirs et actions.** `match_id` + `num_action` des deux côtés. 7 tirs manqués de 2025-26 n'ont pas d'action correspondante dans `cdnnba` (renumérotés ou absents).
4. **Lancers francs fantômes.** Dans `nbastats`, un lancer franc n'est compté réussi que si la source note un score sur l'action.
5. **Positions sous le cercle dans les premières saisons.** En 1997-98, 28 % des tirs sont dans la case du cercle, contre 8 % en 2025-26.
6. **Ligne à 3 points.** Plus proche du cercle en 1996-97.
7. **Saisons raccourcies.** 1998-99, 2011-12, 2019-20 et 2020-21 : comparer des moyennes, pas des totaux.
8. **Stats non comptées à l'époque.** Elles restent vides, jamais 0 (voir le dictionnaire).
8 bis. **Box scores anciens incomplets.** Avant 1975 environ, les rebonds, les passes et les tirs tentés manquent pour une partie des matchs (la moitié des lignes dans les années 1950). Les points sont complets, mais les totaux de saison de ces années peuvent être sous-estimés. La colonne `stats_completes` de `stats_saison` et `stats_carriere` les signale. Pour corriger, il faudrait reprendre les totaux de saison officiels (`LeagueDashPlayerStats`).
9. **Finale de Coupe.** Elle ne compte pas en saison régulière (phase `finale coupe`).
10. **Terrain neutre.** Les deux équipes y sont notées « @ » : l'équipe « à domicile » est celle de NBA.com (colonne `terrain_neutre`).
11. **Équipes.** Un joueur transféré a plusieurs équipes sur une saison : l'équipe se lit match par match.

## Tests à réussir

`uv run python -m nba tests` (depuis `donnees/`) vérifie :

| Joueur | Saison | Matchs | Points | Rebonds | Passes |
|---|---|---|---|---|---|
| Michael Jordan | 1997-98 | 82 | 2 357 | 475 | 283 |
| Russell Westbrook | 2016-17 | 81 | 2 558 | 864 | 840 |
| Victor Wembanyama | 2025-26 | 64 | 1 600 | 736 | 199 |

Et aussi :
- 219 160 tirs en saison régulière 2025-26, pour 1 230 matchs ;
- 5 933 691 tirs de saison régulière de 1996-97 à 2025-26, et 394 380 en playoffs ;
- 36,8 % de tirs à mi-distance en 1997-98, et 10,0 % en 2025-26 ;
- aucun doublon sur la clé de chaque table ;
- finale de Coupe exclue de la saison régulière ;
- points recalculés à partir des actions identiques aux officiels pour au moins 99 % des lignes joueur-match (Westbrook 2016-17 = 2 558) ;
- au moins 99,99 % des tirs retrouvent leur action (7 tirs manqués de 2025-26 n'existent pas dans `cdnnba`), et tous les matchs depuis 1996-97 ont leurs actions ;
- depuis 2006-07, les actions de chaque match vont jusqu'à la fin du dernier quart-temps ;
- exactement 5 joueurs par équipe sur chaque action reconstruite ;
- minutes reconstruites à moins d'une minute des officielles pour au moins 98 % des lignes joueur-match ;
- stats non comptées vides avant 1973-74, 3 points vides avant 1979-80 ;
- `stats_completes` à faux pour Bill Russell 1961-62, à vrai pour Michael Jordan 1997-98 ;
- Jordan dans `stats_carriere` dès 1984-85.

## Commandes

Depuis `donnees/` :

```
uv run python -m nba construire        # tout construire (relancer ne retélécharge rien)
uv run python -m nba maj               # ajouter les matchs 2026-27 joués depuis le dernier passage
uv run python -m nba tests
uv run python -m nba vues              # recréer nba.duckdb
```

Options de `construire` : `--saisons 1997,2016` ou `--saisons 1996-2025`, `--etapes boxscores,referentiels,tirs,actions,cinq,duels,possessions,tracking`.

## Exemples de questions que la base doit permettre

- Les saisons à 25 points et 10 rebonds de moyenne depuis 2000
- La réussite de Curry à 3 points dans les 2 dernières minutes, match serré
- Le passeur qui a offert le plus de paniers à un joueur donné
- Le défenseur qui a le mieux contenu un joueur donné en 2024-25
- Les joueurs passés par au moins 8 équipes

## Mise à jour hebdomadaire

Chaque lundi à midi, le PC lance `maj`, puis les tests, et affiche une notification avec le résultat. À cette heure-là, les matchs du week-end sont finis. Si le PC était éteint, la mise à jour part à l'ouverture de session suivante.

Seuls `base/` et `donnees-brutes/` changent : rien n'est commité ni publié.

Installation, une seule fois, depuis la racine du dépôt :

```
donnees/hebdo/installer.sh
```

Le script crée le timer systemd `extrapass-base`, qui lance `donnees/hebdo/maj.sh`, puis fait un premier passage.

| Besoin | Commande |
|---|---|
| Voir le prochain passage | `systemctl --user list-timers extrapass-base.timer` |
| Lancer maintenant | `systemctl --user start extrapass-base` |
| Lire le détail du dernier passage | `journalctl --user -u extrapass-base -n 80` |
| Arrêter | `systemctl --user disable --now extrapass-base.timer` |

### À savoir

- **Durée** : environ 2 minutes pour 14 matchs, un peu plus pour une semaine complète. Les biographies déjà en cache ne sont pas redemandées : les relire toutes prendrait plus d'une heure.
- **Matchs en cours** : NBA.com les liste avec un score partiel. `maj` les ignore et les prend au passage suivant.
- **Duels** : NBA.com les publie avec environ un jour de retard. Ceux du dimanche arrivent donc la semaine suivante.
- **Si le test « actions qui s'arrêtent avant la fin » échoue** : il donne le `match_id`. Supprimer `donnees-brutes/nbacom/PlayByPlayV3/<match_id>.json`, puis relancer `maj`.
- **Nouvelle saison** : après les premiers matchs de 2027-28, passer `SAISON_EN_COURS` à 2027 dans `donnees/nba/config.py`. Sinon la tâche reste sur 2026-27.

### Pourquoi pas GitHub Actions

La base et le cache sont ignorés par Git, donc absents d'un runner neuf. Et NBA.com [ne répond pas à beaucoup de serveurs cloud](https://github.com/swar/nba_api).

### Et le site ?

Il ne suit pas la base : Astro lit les JSON de `src/data/` au moment du build. L'article mi-distance donne des chiffres de 2026-27 arrêtés à une date, avec des noms de joueurs écrits dans le texte. Les rafraîchir demande une relecture dans les deux langues, à ne pas automatiser. Le simulateur de taille liste aussi les joueurs de 2026-27, arrêtés à la date écrite sur la page : `uv run python -m nba.tailles`, depuis `donnees/`, refait ses chiffres. Les jeux, eux, s'arrêtent à la dernière saison complète (`DERNIERE_SAISON` dans `donnees/nba/jeu.py`).
