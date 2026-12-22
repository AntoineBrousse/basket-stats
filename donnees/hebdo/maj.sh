#!/usr/bin/env bash
# Mise à jour hebdomadaire de la base NBA : maj, puis tests, puis une notification avec le résultat.
# Lancée par le timer systemd extrapass-base (voir installer.sh), ou à la main.
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
export PATH="$HOME/.local/bin:$PATH"  # uv s'y trouve, et systemd ne regarde pas toujours là
export PYTHONUNBUFFERED=1

# notifier <urgence> <titre> <texte>
notifier() {
    echo "$2. $3"
    notify-send --app-name="Extra Pass" --urgency="$1" "$2" "$3" || true
}

echec() {
    notifier critical "Base NBA : $1" "Détail : journalctl --user -u extrapass-base -n 80"
    exit 1
}

SORTIE="$(mktemp)"
trap 'rm -f "$SORTIE"' EXIT

uv run python -m nba maj | tee "$SORTIE" || echec "mise à jour ratée"
uv run python -m nba tests || echec "un test échoue"
notifier normal "Base NBA à jour" "$(tail -n 1 "$SORTIE")"
