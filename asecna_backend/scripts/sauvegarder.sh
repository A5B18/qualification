#!/usr/bin/env bash
#
# ENF8 — Sauvegarde quotidienne de la base de données (équivalent Linux de
# scripts/sauvegarder.ps1).
#
#   ./scripts/sauvegarder.sh [jours_de_retention]
#
# Planification par crontab, une sauvegarde chaque nuit à 1 h :
#   0 1 * * * /chemin/vers/asecna_backend/scripts/sauvegarder.sh
#
# Le mot de passe est lu dans .env, jamais écrit dans ce script.

set -euo pipefail

RETENTION="${1:-30}"
RACINE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOSSIER="$RACINE/sauvegardes"

[ -f "$RACINE/.env" ] || { echo "Fichier .env introuvable." >&2; exit 1; }
mkdir -p "$DOSSIER"

# shellcheck disable=SC2046
export $(grep -E '^(DB_NAME|DB_USER|DB_PASSWORD|DB_HOST|DB_PORT)=' "$RACINE/.env" | xargs)

BASE="${DB_NAME:?DB_NAME absent de .env}"
HOTE="${DB_HOST:-localhost}"
PORT="${DB_PORT:-5432}"
DESTINATION="$DOSSIER/${BASE}_$(date +%Y%m%d_%H%M%S).sql"

PGPASSWORD="${DB_PASSWORD:-}" pg_dump \
    --host="$HOTE" --port="$PORT" --username="$DB_USER" \
    --dbname="$BASE" --format=plain --file="$DESTINATION"

echo "Sauvegarde écrite : $DESTINATION ($(du -h "$DESTINATION" | cut -f1))"

# Rétention
find "$DOSSIER" -name "${BASE}_*.sql" -type f -mtime "+$RETENTION" -print -delete
