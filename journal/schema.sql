-- Schéma D1 pour le journal des requêtes Extra Pass.
-- Aucune adresse IP, aucun cookie, aucun identifiant de visiteur.

CREATE TABLE IF NOT EXISTS visites (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  horodatage TEXT NOT NULL,           -- ISO 8601 UTC (ex. 2026-12-21T00:08:54.123Z)
  chemin TEXT NOT NULL,               -- pathname seul, sans query string (ex. /fr/analyses/tir-mi-distance/)
  langue TEXT NOT NULL,               -- 'fr', 'en' ou 'autre'
  statut INTEGER NOT NULL,            -- code HTTP renvoyé par l'origine (200, 301, 404…)
  methode TEXT NOT NULL,              -- GET, HEAD, etc.
  accept_markdown INTEGER NOT NULL,   -- 1 si Accept contient text/markdown, sinon 0
  accept TEXT,                        -- en-tête Accept tronqué à 120 car.
  referent_hote TEXT,                 -- nom d'hôte du Referer seul (ex. www.google.com), sans chemin ni paramètres
  user_agent TEXT,                    -- User-Agent tronqué à 256 car.
  categorie TEXT NOT NULL,            -- ia | moteur | social | autre_robot | navigateur | inconnu
  robot TEXT,                         -- nom du robot détecté (GPTBot, ClaudeBot…) ou NULL
  pays TEXT,                          -- code pays ISO sur 2 lettres (request.cf.country) ou NULL
  asn INTEGER,                        -- numéro de réseau/ASN (request.cf.asn) ou NULL
  operateur TEXT                      -- nom de l'opérateur/réseau (request.cf.asOrganization) ou NULL
);

CREATE INDEX IF NOT EXISTS idx_visites_horodatage ON visites (horodatage);
CREATE INDEX IF NOT EXISTS idx_visites_robot_chemin ON visites (robot, chemin);
CREATE INDEX IF NOT EXISTS idx_visites_categorie_langue ON visites (categorie, langue);

-- Pages vues et parties jouées, envoyées par le navigateur (src/mesure.ts du site, src/evenements.ts ici).
-- Mêmes garanties : aucune adresse IP, aucun cookie, aucun identifiant de visiteur.
CREATE TABLE IF NOT EXISTS evenements (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  horodatage TEXT NOT NULL,           -- ISO 8601 UTC, à la réception
  type TEXT NOT NULL,                 -- page | debut (premier essai d'une partie) | fin | outil (usage d'un simulateur)
  langue TEXT NOT NULL,               -- 'fr' ou 'en'
  chemin TEXT,                        -- page : pathname seul
  referent_hote TEXT,                 -- page d'arrivée : site d'où vient la visite, sans www., ou '(direct)' ; NULL si on était déjà sur le site
  jeu TEXT,                           -- partie : profil | portrait ; outil : anniversaire | taille
  mode TEXT,                          -- partie : quotidien | entrainement ; outil : date | joueur | annee | partage | lien | taille
  groupe TEXT,                        -- partie : tous | actifs | anciens
  niveau TEXT,                        -- partie : rookie | confirme | veteran
  resultat TEXT,                      -- fin : gagne | perdu (Profil) | revele (Portrait)
  essais INTEGER,                     -- fin : indice atteint (Profil, 1 à 6) ou joueurs proposés (Portrait)
  pays TEXT,
  asn INTEGER,
  operateur TEXT
);

CREATE INDEX IF NOT EXISTS idx_evenements_horodatage ON evenements (horodatage);
