#!/usr/bin/env bash
# Servico systemd do usuario (sem sudo). Uso: service.sh install | remove
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; U="$HOME/.config/systemd/user"
[ "$R" = "$HOME/retromcu" ] || { echo "A unidade espera o projeto em ~/retromcu."; exit 1; }
case "${1:-}" in
  install) mkdir -p "$U"; cp "$R/scripts/retromcu.service" "$U/"; systemctl --user daemon-reload; systemctl --user enable --now retromcu; systemctl --user --no-pager status retromcu | head -4;;
  remove) systemctl --user disable --now retromcu || true; rm -f "$U/retromcu.service"; systemctl --user daemon-reload; echo "Servico removido.";;
  *) echo "Uso: $0 install | remove"; exit 2;;
esac
