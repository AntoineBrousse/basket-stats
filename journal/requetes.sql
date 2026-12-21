-- Requêtes SQL prêtes à l'emploi sur la base locale (exports/logs.sqlite).
-- Les 5 requêtes correspondent aux 5 questions du cadrage.

-- 1. Quels robots d'IA viennent, sur quelles pages, à quelle fréquence ?
SELECT
  COALESCE(robot, user_agent, '(inconnu)') AS robot,
  chemin,
  COUNT(*) AS visites,
  MIN(horodatage) AS premiere_vue,
  MAX(horodatage) AS derniere_vue
FROM visites
WHERE categorie = 'ia'
GROUP BY robot, chemin
ORDER BY visites DESC, derniere_vue DESC;

-- 2. Combien de temps après sa publication une page est-elle lue ?
-- Renseigner les dates de publication réelles (UTC ISO) ci-dessous.
WITH pages_publiees(chemin, publie_le) AS (
  VALUES
    ('/analysis/midrange-shot/', '2026-12-18T00:00:00Z'),
    ('/fr/analyses/tir-mi-distance/', '2026-12-18T00:00:00Z')
)
SELECT
  v.chemin,
  v.categorie,
  COALESCE(v.robot, v.categorie) AS acteur,
  MIN(v.horodatage) AS premiere_lecture,
  ROUND((julianday(MIN(v.horodatage)) - julianday(p.publie_le)) * 24, 1) AS heures_apres_publication
FROM visites v
JOIN pages_publiees p ON p.chemin = v.chemin
WHERE v.statut = 200
GROUP BY v.chemin, v.categorie, acteur, p.publie_le
ORDER BY v.chemin, heures_apres_publication ASC;

-- 3. Les robots lisent-ils plutôt l'anglais ou le français ?
SELECT
  categorie,
  langue,
  COUNT(*) AS visites
FROM visites
WHERE categorie IN ('ia', 'moteur', 'social', 'autre_robot')
  AND langue IN ('en', 'fr')
GROUP BY categorie, langue
ORDER BY categorie, visites DESC;

-- 4. D'où viennent les humains présumés (Google, Bing, ChatGPT, Reddit…) ?
SELECT
  COALESCE(referent_hote, '(direct / sans referer)') AS source,
  langue,
  COUNT(*) AS visites
FROM visites
WHERE categorie = 'navigateur'
  AND statut = 200
GROUP BY source, langue
ORDER BY visites DESC;

-- 5. Un agent demande-t-il du Markdown (Accept: text/markdown) ?
SELECT
  horodatage,
  chemin,
  statut,
  categorie,
  robot,
  accept,
  user_agent
FROM visites
WHERE accept_markdown = 1
ORDER BY horodatage DESC;

-- Bonus 2 : vérifier l'opérateur/ASN des robots déclarés (repérer les faux robots).
SELECT
  COALESCE(robot, '(inconnu)') AS robot,
  COALESCE(operateur, '(inconnu)') AS operateur,
  asn,
  COUNT(*) AS visites
FROM visites
WHERE categorie IN ('ia', 'moteur')
GROUP BY robot, operateur, asn
ORDER BY robot, visites DESC;

-- Bonus : erreurs 404 et redirections vues par les robots.
SELECT
  statut,
  chemin,
  categorie,
  COALESCE(robot, '(n/a)') AS robot,
  COUNT(*) AS visites
FROM visites
WHERE statut >= 300
GROUP BY statut, chemin, categorie, robot
ORDER BY visites DESC;
