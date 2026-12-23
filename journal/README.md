# Journal des requêtes (`extrapass.app`)

Worker Cloudflare minimaliste qui laisse passer chaque requête vers GitHub Pages sans rien modifier, et écrit une ligne dans une base D1 en arrière-plan (`ctx.waitUntil`).

## Garanties

- **Ne ralentit ni ne casse le site** : l'écriture D1 est asynchrone après la réponse et avale toute erreur.
- **Aucune donnée personnelle identifiante** : aucune adresse IP, aucun cookie, aucun identifiant de visiteur, aucune query string. Seuls le nom d'hôte du `Referer`, le code pays sur 2 lettres (`request.cf.country`) et le réseau/opérateur (`request.cf.asn`, `request.cf.asOrganization`) sont conservés.
- **Dépôt public propre** : `wrangler.toml` (avec `database_id`), `.wrangler/` et `exports/` sont ignorés par Git.

## Pages vues et parties jouées

Le site envoie lui-même un message (`POST /evenement`, `src/mesure.ts`) à l'ouverture d'une page, au premier essai et à la fin d'une partie. Le Worker le range dans la table `evenements`, sans le passer à GitHub Pages. L'adresse est publique : `src/evenements.ts` refuse tout ce qui n'est pas exactement prévu, et les robots déclarés.

- Pour ne pas compter ses propres visites : bouton « Ne plus envoyer ces messages » des mentions légales, une fois par navigateur.
- Rien ne part en développement, ni d'un navigateur piloté par un programme.
- Après un changement de `schema.sql` : l'appliquer (commande de la partie 1, sans effet sur les tables existantes), puis `npx wrangler deploy`, puis mettre le site en ligne.

## 1. Créer la base D1 et la config locale

Depuis ce dossier (`journal/`) :

```bash
npx wrangler login
npx wrangler d1 create extrapass-logs
```

Copier `wrangler.toml.example` vers `wrangler.toml`, puis remplacer `A_REMPLACER_APRES_WRANGLER_D1_CREATE` par le `database_id` affiché par la commande précédente.

Appliquer le schéma :

```bash
npx wrangler d1 execute extrapass-logs --remote --file=./schema.sql
```

## 2. Tester en local

```bash
npx wrangler d1 execute extrapass-logs --local --file=./schema.sql
npx wrangler dev
```

## 3. Déployer (uniquement quand tu es prêt)

Décommenter la section `routes` dans `wrangler.toml`, vérifier que **SSL/TLS → Overview** est en **Full (strict)** sur Cloudflare, puis :

```bash
npx wrangler deploy
```

Enfin, passer les 4 enregistrements `A` de `extrapass.app` en **Proxied** (nuage orange).

Penser à vérifier dans le tableau de bord Cloudflare que le mode d'échec de la route Worker est bien sur **Fail open** (si le Worker atteint une limite ou plante, la requête part quand même vers GitHub Pages).

## 4. Exporter et interroger en local

Avec le script fourni (export atomique vers `exports/logs.sqlite`, ignoré par Git) :

```bash
./exporter.sh
sqlite3 -header -column exports/logs.sqlite < requetes.sql
```

### Tableau de bord

Depuis la racine du dépôt, les pages vues, les parties jouées, le journal, Search Console et Bing sur une seule page :

```bash
python3 outils/tableau_de_bord.py --actualiser   # sans --actualiser : données déjà sur le PC
xdg-open rapports-seo/tableau-de-bord.html
```

La page reste sur le PC (`rapports-seo/` est ignoré par Git). Sans adresse IP, le tri entre scanners, faux robots et visiteurs est une estimation (règles dans le script).

### Automatiser la récupération (local uniquement)

Ne pas passer par GitHub Actions : le dépôt est public et les logs ne doivent pas y être exposés.

**Option A — `cron` (ex. tous les lundis à 9 h)** :

```bash
crontab -e
```

Ajouter la ligne :

```cron
0 9 * * 1 /home/antoine/Documents/Projects/basket-stats/journal/exporter.sh >> /home/antoine/Documents/Projects/basket-stats/journal/exports/export.log 2>&1
```

**Option B — timer `systemd --user` (rattrape si le PC est éteint)** :

Créer `~/.config/systemd/user/extrapass-logs.service` :

```ini
[Unit]
Description=Export des logs D1 Extra Pass

[Service]
Type=oneshot
ExecStart=/home/antoine/Documents/Projects/basket-stats/journal/exporter.sh
```

Puis `~/.config/systemd/user/extrapass-logs.timer` :

```ini
[Unit]
Description=Export hebdomadaire des logs D1 Extra Pass

[Timer]
OnCalendar=Mon *-*-* 09:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

Activer le timer :

```bash
systemctl --user daemon-reload
systemctl --user enable --now extrapass-logs.timer
```

Vérifier la prochaine exécution : `systemctl --user list-timers extrapass-logs.timer`.
