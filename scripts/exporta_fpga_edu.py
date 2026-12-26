#!/usr/bin/env python3
"""Exporta as licoes para o FPGA EDU: scripts/exporta_fpga_edu.py <pasta fpga-edu>. Copia os modulos da interface e gera ISA e programas montados."""
import glob, json, os, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
from assembler.tms1000 import isa, asm
NODE = shutil.which("node") or glob.glob(f"{R}/.venv/lib/python3*/site-packages/playwright/driver/node")[0]     # o Playwright traz um Node
D = os.path.join(sys.argv[1], "dist", "chip"); os.makedirs(D + "/vendor/fonts", exist_ok=True)
for f in ("core.js", "die.js", "licoes.js", "licoes-dados.js", "unidades-dados.js", "iso.js", "narra.js", "style.css"): shutil.copy(f"{R}/frontend/{f}", D)
for f in ("chip.js", "app.js", "index.html", "tema.css"): shutil.copy(f"{R}/edu/{f}", D)
for f in os.listdir(f"{R}/frontend/vendor/fonts"): shutil.copy(f"{R}/frontend/vendor/fonts/{f}", D + "/vendor/fonts")
js = """const m = await import('file://%s/licoes-dados.js'), u = await import('file://%s/unidades-dados.js'), P = new Map(), poe = p => p && P.set(p.nome, m.fonte(p));
m.LICOES.forEach(l => poe(l.prog)); u.UNIDADES.forEach(x => x.fases.forEach(f => { poe(f.prog); f.telas.forEach(t => { poe(t.prog); if (t.t === 'troca') t.op.forEach(o => poe(o.prog)); if (t.t === 'numeros') t.a.forEach(a => t.b.forEach(b => poe(u.conta(a, b)))); }); }));
console.log(JSON.stringify([...P, [m.LIMPA.nome, m.LIMPA.asm]]))""" % (D, D)
roms = {}
for nome, src in json.loads(subprocess.check_output([NODE, "--input-type=module", "-e", js], text=True)):
    r = asm.assemble(src); assert r["ok"], (nome, r["errors"]); assert not any(r["rom"][:0x3C0]); roms[nome] = r["rom"][0x3C0:].hex()
I = dict(ops={m: dict(code=b, kind=k, text=t, status=m in isa.AFFECTS_STATUS, micro=isa.MICRO[m]) for m, (b, k, t) in isa.OPS.items()}, seq=isa.SEQ, decode=[(lambda d: d[0] if d[1] is None else f"{d[0]} {d[1]}")(isa.decode(i)) for i in range(256)])
open(D + "/gerado.js", "w").write("// Gerado por scripts/exporta_fpga_edu.py do RetroMCU. Nao edite.\nexport const ISA = " + json.dumps(I, ensure_ascii=False) + ";\nexport const ROMS = " + json.dumps(roms) + ";\n")
print("exportado:", D, list(roms))
