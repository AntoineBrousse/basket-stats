#!/usr/bin/env bash
# Exporte la base D1 distante extrapass-logs vers exports/logs.sqlite (hors Git).
set -euo pipefail

DOSSIER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DOSSIER"

mkdir -p exports
TMP_SQL="exports/logs.sql.tmp"
TMP_DB="exports/logs.sqlite.tmp"

WRANGLER_HIDE_BANNER=true npx --yes wrangler d1 export extrapass-logs --remote --skip-confirmation --output="$TMP_SQL"

rm -f "$TMP_DB"
sqlite3 "$TMP_DB" < "$TMP_SQL"
mv -f "$TMP_SQL" exports/logs.sql
mv -f "$TMP_DB" exports/logs.sqlite

NB="$(sqlite3 exports/logs.sqlite 'SELECT COUNT(*) FROM visites;')"
echo "OK : ${NB} lignes exportées dans ${DOSSIER}/exports/logs.sqlite"
