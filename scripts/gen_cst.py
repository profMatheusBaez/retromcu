#!/usr/bin/env python3
"""Gera fpga/constraints/tang-primer-20k-dock.cst a partir de board.json (fonte unica da pinagem)."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b = json.load(open(f"{R}/fpga/boards/tang-primer-20k-dock/board.json")); pins = b["signals"] + b["onboard"]
balls = [p["ball"] for p in pins]; dup = {x for x in balls if balls.count(x) > 1}; assert not dup, f"pinos repetidos: {dup}"
assert not {"C7", "T9"} & set(balls), "pino proibido (ver HARDWARE_SPEC.md)"
out = ["// GERADO por scripts/gen_cst.py a partir de board.json - nao editar"]
for p in pins:
    out += [f'IO_LOC "{p["port"]}" {p["ball"]};', f'IO_PORT "{p["port"]}" IO_TYPE={p["io"]}' + (f' PULL_MODE={p["pull"]}' if "pull" in p else "") + ";"]
open(f"{R}/fpga/constraints/tang-primer-20k-dock.cst", "w").write("\n".join(out) + "\n"); print(len(pins), "pinos")
