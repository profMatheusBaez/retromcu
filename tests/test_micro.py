"""Tabela de microinstrucoes usada pelas animacoes = PLA do Verilog."""
import os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
from assembler.tms1000.isa import MICRO
n = 0
for l in open(f"{R}/fpga/cores/tms1099/instruction_pla.v"):
    m = re.search(r"mi = ([\w|]+);\s*// ([\w, ]+)", l)
    if not m: continue
    hw = {x.replace("F15TN", "15TN") for x in m[1].split("|")}
    for mn in m[2].split("(")[0].split(","): assert set(MICRO[mn.strip()]) == hw, (mn, hw); n += 1
assert n == 31; print(n, "instrucoes programaveis: animacao = PLA do Verilog")
