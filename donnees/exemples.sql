-- Les questions d'exemple de BASE_NBA.md, en SQL sur base/nba.duckdb.
-- Lancer toutes les requêtes : uv run python -m nba exemples (depuis donnees/).
-- Ou les copier dans n'importe quel outil SQL qui ouvre un fichier DuckDB.

-- 1. Les saisons à 25 points et 10 rebonds de moyenne depuis 2000 (au moins 40 matchs).
SELECT nom, saison, equipes, matchs, points_par_match, rebonds_par_match
FROM stats_saison
WHERE phase = 'saison' AND saison >= '2000-01' AND matchs >= 40
  AND points / matchs >= 25 AND rebonds / matchs >= 10
ORDER BY saison, points_par_match DESC;

-- 2. La réussite de Curry à 3 points dans les 2 dernières minutes, match serré
--    (4e quart-temps ou prolongation, 5 points d'écart ou moins avant le tir).
SELECT count(*) AS tentes, count(*) FILTER (t.reussi) AS reussis,
       round(100 * avg(t.reussi::INTEGER), 1) AS pct
FROM tirs t
JOIN actions a USING (match_id, num_action)
JOIN matchs m USING (match_id)
JOIN joueurs j ON j.joueur_id = t.joueur_id
WHERE j.nom = 'Stephen Curry' AND t.valeur = 3 AND t.quart_temps >= 4 AND t.secondes_restantes <= 120
  AND abs(a.score_dom - a.score_ext
          - CASE WHEN a.equipe_id = m.equipe_dom_id THEN a.points ELSE -a.points END) <= 5;

-- 3. Le passeur qui a offert le plus de paniers à un joueur donné (ici LeBron James, depuis 1996-97).
SELECT p.nom AS passeur, count(*) AS paniers
FROM tirs t
JOIN joueurs j ON j.joueur_id = t.joueur_id
JOIN joueurs p ON p.joueur_id = t.passeur_id
WHERE j.nom = 'LeBron James'
GROUP BY p.nom ORDER BY paniers DESC LIMIT 5;

-- 4. Le défenseur qui a le mieux contenu un joueur donné en 2024-25
--    (ici Nikola Jokić, au moins 50 possessions face à face).
SELECT d.nom AS defenseur, round(sum(u.secondes) / 60, 1) AS minutes, round(sum(u.possessions)) AS possessions,
       sum(u.points) AS points, round(100 * sum(u.points) / sum(u.possessions), 1) AS points_par_100_possessions,
       sum(u.tirs_reussis) || '/' || sum(u.tirs_tentes) AS tirs
FROM duels u
JOIN joueurs a ON a.joueur_id = u.attaquant_id
JOIN joueurs d ON d.joueur_id = u.defenseur_id
WHERE a.nom LIKE 'Nikola Joki%' AND u.saison = '2024-25'
GROUP BY d.nom HAVING sum(u.possessions) >= 50
ORDER BY points_par_100_possessions LIMIT 5;

-- 5. Les joueurs passés par au moins 8 équipes (une franchise qui déménage compte pour une).
SELECT nom, count(DISTINCT equipe_id) AS equipes, string_agg(sigle, ' > ' ORDER BY etape) AS parcours
FROM parcours
GROUP BY joueur_id, nom HAVING count(DISTINCT equipe_id) >= 8
ORDER BY equipes DESC, nom;
