-- Vues de nba.duckdb sur les fichiers Parquet. {P} = dossier base/parquet (chemin absolu).
-- Recréées par : uv run python -m nba vues

CREATE OR REPLACE VIEW joueurs AS SELECT * FROM '{P}/joueurs.parquet';
CREATE OR REPLACE VIEW equipes AS SELECT * FROM '{P}/equipes.parquet';
CREATE OR REPLACE VIEW matchs AS SELECT * FROM '{P}/matchs/*.parquet';
CREATE OR REPLACE VIEW stats_match AS SELECT * FROM '{P}/stats_match/*.parquet';

CREATE OR REPLACE VIEW actions AS
SELECT a.*, t.terrain_dom, t.terrain_ext, list_concat(t.terrain_dom, t.terrain_ext) AS sur_terrain
FROM '{P}/actions/*.parquet' a
LEFT JOIN '{P}/terrain/*.parquet' t USING (match_id, num_action);

-- Le passeur vient de l'action correspondante (100 % des tirs la retrouvent).
CREATE OR REPLACE VIEW tirs AS
SELECT t.*, round(t.distance_pieds * 0.3048, 2) AS distance_m,
       CASE WHEN t.reussi THEN a.joueur2_id END AS passeur_id
FROM '{P}/tirs/*.parquet' t
LEFT JOIN '{P}/actions/*.parquet' a USING (match_id, num_action);

CREATE OR REPLACE VIEW cinq AS SELECT * FROM '{P}/cinq/*.parquet';
CREATE OR REPLACE VIEW duels AS SELECT * FROM '{P}/duels/*.parquet';
CREATE OR REPLACE VIEW possessions AS SELECT * FROM '{P}/possessions/*.parquet';

CREATE OR REPLACE VIEW tracking_saison AS
SELECT *, round(distance_miles * 1.609344, 1) AS distance_km,
       round(distance_miles * 1.609344 / nullif(matchs, 0), 2) AS distance_km_par_match,
       round(vitesse_mph * 1.609344, 2) AS vitesse_kmh
FROM '{P}/tracking_saison/*.parquet';

-- Totaux et moyennes par joueur, saison et phase. True Shooting = points / (2 × (tirs + 0,44 × lancers)).
CREATE OR REPLACE VIEW stats_saison AS
WITH s AS (
    SELECT s.*, e.sigle
    FROM stats_match s
    LEFT JOIN equipes e ON e.equipe_id = s.equipe_id
         AND left(s.saison, 4)::INTEGER BETWEEN e.annee_debut AND e.annee_fin
)
SELECT joueur_id, any_value(j.nom) AS nom, saison, phase,
       any_value(j.date_naissance) AS date_naissance,
       date_diff('year', any_value(j.date_naissance),
                 strptime(left(saison, 4) || '-10-01', '%Y-%m-%d')) AS age_saison,
       string_agg(DISTINCT sigle, '/' ORDER BY sigle) AS equipes,
       count(*) AS matchs, sum(minutes) AS minutes,
       sum(points) AS points, sum(rebonds) AS rebonds, sum(rebonds_off) AS rebonds_off,
       sum(rebonds_def) AS rebonds_def, sum(passes) AS passes, sum(interceptions) AS interceptions,
       sum(contres) AS contres, sum(pertes) AS pertes, sum(fautes) AS fautes,
       sum(tirs_reussis) AS tirs_reussis, sum(tirs_tentes) AS tirs_tentes,
       sum(trois_reussis) AS trois_reussis, sum(trois_tentes) AS trois_tentes,
       sum(lf_reussis) AS lf_reussis, sum(lf_tentes) AS lf_tentes,
       round(sum(points) / count(*), 1) AS points_par_match,
       round(sum(rebonds) / count(*), 1) AS rebonds_par_match,
       round(sum(passes) / count(*), 1) AS passes_par_match,
       round(sum(minutes) / count(*), 1) AS minutes_par_match,
       round(100 * sum(tirs_reussis) / nullif(sum(tirs_tentes), 0), 1) AS pct_tirs,
       round(100 * sum(trois_reussis) / nullif(sum(trois_tentes), 0), 1) AS pct_trois,
       round(100 * sum(lf_reussis) / nullif(sum(lf_tentes), 0), 1) AS pct_lf,
       round(100 * sum(points) / nullif(2 * (sum(tirs_tentes) + 0.44 * sum(lf_tentes)), 0), 1) AS true_shooting,
       -- Faux si un match au moins n'a pas ses rebonds, ses passes ou ses tirs tentés (box scores anciens).
       bool_and(rebonds IS NOT NULL AND passes IS NOT NULL AND tirs_tentes IS NOT NULL) AS stats_completes
FROM s LEFT JOIN joueurs j USING (joueur_id)
GROUP BY joueur_id, saison, phase;

CREATE OR REPLACE VIEW stats_carriere AS
SELECT joueur_id, any_value(j.nom) AS nom, phase,
       min(saison) AS premiere_saison, max(saison) AS derniere_saison,
       count(DISTINCT saison) AS saisons, count(*) AS matchs, sum(minutes) AS minutes,
       sum(points) AS points, sum(rebonds) AS rebonds, sum(passes) AS passes,
       sum(interceptions) AS interceptions, sum(contres) AS contres, sum(pertes) AS pertes,
       sum(tirs_reussis) AS tirs_reussis, sum(tirs_tentes) AS tirs_tentes,
       sum(trois_reussis) AS trois_reussis, sum(trois_tentes) AS trois_tentes,
       sum(lf_reussis) AS lf_reussis, sum(lf_tentes) AS lf_tentes,
       round(sum(points) / count(*), 1) AS points_par_match,
       round(sum(rebonds) / count(*), 1) AS rebonds_par_match,
       round(sum(passes) / count(*), 1) AS passes_par_match,
       round(100 * sum(points) / nullif(2 * (sum(tirs_tentes) + 0.44 * sum(lf_tentes)), 0), 1) AS true_shooting,
       bool_and(rebonds IS NOT NULL AND passes IS NOT NULL AND tirs_tentes IS NOT NULL) AS stats_completes
FROM stats_match LEFT JOIN joueurs j USING (joueur_id)
GROUP BY joueur_id, phase;

-- Réussite et points par tir, par joueur, saison, phase et zone, avec la moyenne de la ligue.
CREATE OR REPLACE VIEW tirs_zones AS
WITH j AS (
    SELECT joueur_id, saison, phase, zone, count(*) AS tirs, count(*) FILTER (reussi) AS reussis,
           sum(CASE WHEN reussi THEN valeur ELSE 0 END) AS points
    FROM '{P}/tirs/*.parquet' GROUP BY ALL
),
l AS (
    SELECT saison, phase, zone, sum(reussis) / sum(tirs) AS pct_ligue, sum(points) / sum(tirs) AS ppt_ligue
    FROM j GROUP BY ALL
)
SELECT j.joueur_id, p.nom, j.saison, j.phase, j.zone, j.tirs, j.reussis,
       round(100 * j.reussis / j.tirs, 1) AS pct, round(100 * l.pct_ligue, 1) AS pct_ligue,
       round(j.points / j.tirs, 3) AS points_par_tir, round(l.ppt_ligue, 3) AS points_par_tir_ligue
FROM j JOIN l USING (saison, phase, zone) LEFT JOIN joueurs p USING (joueur_id);

-- Les équipes d'un joueur dans l'ordre (un passage = une suite de matchs dans la même équipe).
CREATE OR REPLACE VIEW parcours AS
WITH s AS (
    SELECT joueur_id, equipe_id, date, saison,
           row_number() OVER (PARTITION BY joueur_id ORDER BY date, match_id)
         - row_number() OVER (PARTITION BY joueur_id, equipe_id ORDER BY date, match_id) AS bloc
    FROM stats_match
),
p AS (
    SELECT joueur_id, equipe_id, bloc, min(date) AS premier_match, max(date) AS dernier_match,
           min(saison) AS premiere_saison, max(saison) AS derniere_saison, count(*) AS matchs
    FROM s GROUP BY ALL
)
SELECT p.joueur_id, j.nom,
       row_number() OVER (PARTITION BY p.joueur_id ORDER BY p.premier_match) AS etape,
       p.equipe_id, e.sigle, e.nom_complet AS equipe,
       p.premiere_saison, p.derniere_saison, p.premier_match, p.dernier_match, p.matchs
FROM p
LEFT JOIN joueurs j USING (joueur_id)
LEFT JOIN equipes e ON e.equipe_id = p.equipe_id
     AND left(p.premiere_saison, 4)::INTEGER BETWEEN e.annee_debut AND e.annee_fin
ORDER BY p.joueur_id, etape;
