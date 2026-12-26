#!/usr/bin/env bash
# Programa SOMENTE a SRAM (volatil). Este projeto nunca grava a Flash.
set -euo pipefail
cd "$(dirname "$0")/.."; F=${1:-build/retromcu.fs}
openFPGALoader -b tangprimer20k -m "$F"
