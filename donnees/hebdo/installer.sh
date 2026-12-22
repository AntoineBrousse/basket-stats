#!/usr/bin/env bash
# Installe la mise à jour hebdomadaire de la base NBA. À lancer une fois, sur le PC qui a la base :
# crée et active un timer systemd qui lance maj.sh chaque lundi, puis fait un premier passage.
# À relancer si le dépôt change de dossier.
set -euo pipefail

DOSSIER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UNITES="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
export PATH="$HOME/.local/bin:$PATH"

if ! uv --version; then
    echo "uv ne répond pas. Installe-le avec « pipx install --force uv », puis relance ce script." >&2
    exit 1
fi

mkdir -p "$UNITES"
cat > "$UNITES/extrapass-base.service" <<FIN
[Unit]
Description=Mise à jour de la base NBA Extra Pass

[Service]
Type=oneshot
ExecStart="$DOSSIER/maj.sh"
FIN
cat > "$UNITES/extrapass-base.timer" <<FIN
[Unit]
Description=Mise à jour hebdomadaire de la base NBA Extra Pass

[Timer]
# Lundi midi : les matchs du week-end sont finis. Persistent rattrape un lundi où le PC était éteint.
OnCalendar=Mon *-*-* 12:00:00
Persistent=true

[Install]
WantedBy=timers.target
FIN

systemctl --user daemon-reload
systemctl --user enable --now extrapass-base.timer
echo "Timer actif. Premier passage : quelques minutes, une notification dira quand c'est fini."
systemctl --user start extrapass-base.service
systemctl --user list-timers extrapass-base.timer
