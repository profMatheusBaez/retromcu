#!/usr/bin/env bash
# Inicia o servidor em primeiro plano (Ctrl+C encerra).
cd "$(dirname "$0")/.." && exec .venv/bin/python backend/server.py
