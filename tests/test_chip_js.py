"""O chip em JavaScript do FPGA EDU = SimDevice (que por sua vez e' conferido com o RTL e a FPGA). Programas aleatorios, com fases."""
import glob, json, os, random, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
from simulator.device import SimDevice
from assembler.tms1000 import isa
NODE = shutil.which("node") or glob.glob(f"{R}/.venv/lib/python3*/site-packages/playwright/driver/node")[0]
rnd = random.Random(7); casos = []; ops = set()
for _ in range(60):
    rom = bytes(rnd.randrange(256) for _ in range(1024)); d = SimDevice(); d.write_prog(rom); acts, exp = [], []
    for _ in range(150):
        r = rnd.random()
        if r < .55: n = rnd.randint(1, 5); d.step(n); a = ["step", n]
        elif r < .9: n = rnd.randint(1, 7); d.microstep(n); a = ["microstep", n]
        elif r < .98: k = rnd.randrange(16); d.config(0x35, k); a = ["virt", k]
        else: d.reset(); a = ["reset", 0]
        s = d.snapshot(); ops.add(s["ir"]); acts.append(a); exp.append([s[k] for k in "cycle ir ir_addr pc pa pb cl s sr a y sl cin mar p n k mrd mwr we x o r phase rom_bus trace_total osc".split()] + [int(s["ir_valid"])] + s["ram"])
    casos.append(dict(rom=rom.hex(), acts=acts, exp=exp, ev=[list(e.values()) for e in d.read_trace()[0]], kev=list(d.read_trace()[0][0])))
open(f"{R}/build/casos.json", "w").write(json.dumps(casos))
dec = json.dumps([(lambda d: d[0] if d[1] is None else f"{d[0]} {d[1]}")(isa.decode(i)) for i in range(256)])
js = """import { Dispositivo } from 'file://%s/edu/chip.js'; import fs from 'fs'; const K = 'cycle ir ir_addr pc pa pb cl s sr a y sl cin mar p n k mrd mwr we x o r phase rom_bus trace_total osc'.split(' '); let n = 0, ev = 0;
for (const c of JSON.parse(fs.readFileSync('%s/build/casos.json'))) { const d = new Dispositivo(%s); d.c.rom.set(Buffer.from(c.rom, 'hex'));
 c.acts.forEach(([a, v], i) => { if (a === 'virt') d.virt = v; else d[a](v); const s = d.snapshot(), g = [...K.map(k => s[k]), +s.ir_valid, ...s.ram]; if (JSON.stringify(g) !== JSON.stringify(c.exp[i])) { console.log('DIFERENTE', a, v, i, JSON.stringify(g), JSON.stringify(c.exp[i])); process.exit(1); } n++; });
 d.trace.forEach((e, i) => { if (JSON.stringify(c.kev.map(k => e[k])) !== JSON.stringify(c.ev[i])) { console.log('EVENTO', i); process.exit(1); } ev++; }); if (d.trace.length !== c.ev.length) process.exit(1); }
console.log('chip.js = SimDevice em', n, 'operacoes e', ev, 'eventos');""" % (R, R, dec)
p = subprocess.run([NODE, "--input-type=module", "-e", js], text=True, capture_output=True); print((p.stdout or p.stderr)[-900:].strip(), "|", len(ops), "opcodes"); sys.exit(p.returncode)
