"""SimDevice x RTL completo, micropasso a micropasso: a simulacao web mostra as mesmas fases que o FPGA."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vboard import VBoard
from backend.link import Link
from simulator.device import SimDevice
b = VBoard(); l = Link(b); s = SimDevice(); g = random.Random(3)
rom = bytes(x if x < 128 or g.random() < .3 else g.randrange(128) for x in (g.randrange(256) for _ in range(1024))); t = bytes(g.randrange(256) for _ in range(32))
for d in (l, s): d.write_prog(rom); d.write_opla(t); d.config(0x31, 6); d.reset(); d.trace_ctrl(0)
SKIP = {"rom_bus", "link_errors", "lagging", "bp_slot", "osc", "cycle"}
def cmp(w):
    x, y = l.snapshot(), s.snapshot()
    skip = SKIP if x["phase"] else SKIP - {"osc", "cycle"}
    for k in y:
        if k not in skip: assert x[k] == y[k], (w, k, "RTL", x[k], "sim", y[k], hex(x["ir"]))
cmp("inicio")
for i in range(1500):
    if g.random() < .85: l.microstep(); s.microstep()
    elif g.random() < .8: l.step(3); s.step(3)
    else: l.config(0x31, i & 15); s.config(0x31, i & 15)
    cmp(i)
e1, e2 = l.read_trace()[0], s.read_trace()[0]
assert e1 == e2, next((x, y) for x, y in zip(e1, e2) if x != y)
print(f"SimDevice = RTL em 1500 operacoes, com fases; {len(e1)} eventos iguais"); b.close()
