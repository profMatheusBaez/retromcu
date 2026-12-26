"""Testes na FPGA fisica (SRAM ja' programada com build/retromcu.fs; porta serial livre)."""
import os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.link import Link
from backend.transport import SerialTransport
from simulator.tms1000 import TMS1000
from assembler.tms1000.asm import assemble
KEYS = "a x y s sl cl pc pa pb sr o r ram".split()
l = Link(SerialTransport()); print("placa:", l.ident()); sn0 = l.snapshot(); g = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)

def seed(rom):
    l.reset(); s = l.snapshot(); c = TMS1000(rom); c.ram = s["ram"][:]
    for k in ("a", "x", "y", "sl", "sr"): setattr(c, k, s[k])
    return c
def compare(c, w):
    s = l.snapshot()
    for k in KEYS: assert s[k] == getattr(c, k), (w, k, s[k], getattr(c, k))
used, total, evs = set(), 0, 0; t0 = time.time()
for p in range(200):
    if p % 2: rom = bytes(g.randrange(256) for _ in range(1024))
    else: rom = bytes(b if b < 128 or g.random() < .15 else g.randrange(128) for b in (g.randrange(256) for _ in range(1024)))
    k = g.randrange(16); l.write_prog(rom); l.config(0x31, k); l.trace_ctrl(0); c = seed(rom); n = g.randrange(900, 1024); l.step(n); ex = {}
    for i in range(n):
        ir, ia, v = c.ir, c.iaddr, c.valid; c.step(k)
        if v: ex[i] = (ir, ia, c.a, c.x, c.y, c.s, c.sl, c.cl, c.pa, c.pb, c.sr, c.o, c.r, c.p, c.n, c.cin, c.k, c.mrd, c.we); used.add(ir)
    compare(c, p); total += n
    if p % 4 == 0:
        ev, lost = l.read_trace(); assert not lost and len(ev) == n-1, (len(ev), n)
        for e in ev:
            got = tuple(e[q] for q in "ir ir_addr a x y s sl cl pa pb sr o r p n cin k mrd we".split()); assert got == ex[e["cycle"]], (p, e["cycle"], got, ex[e["cycle"]])
        evs += len(ev)
print(f"FPGA = modelo: {p+1} programas, {total} instrucoes, {len(used)}/256 opcodes, {evs} eventos de traco conferidos, {time.time()-t0:.1f}s, repeticoes={l.retries}")
# temporizacao: 300 kHz -> 50 mil instrucoes/s
l.write_prog(assemble("  PAGE 15\nA IYC\n  BR A\n  BR A\n")["rom"]); l.reset(); l.set_div(89); l.run(); s1 = l.snapshot(); t1 = time.perf_counter(); time.sleep(2); s2 = l.snapshot(); t2 = time.perf_counter(); l.pause()
f = (s2["osc"]-s1["osc"])/(t2-t1); print(f"oscilador medido: {f/1000:.2f} kHz; {(s2['cycle']-s1['cycle'])/(t2-t1):.0f} instrucoes/s"); assert abs(f-300000) < 1500
# execucao livre com traco lido ao vivo: nenhum buraco pode passar despercebido
l.trace_ctrl(0); l.run(); time.sleep(.1); ev, lost = l.read_trace(); l.pause(); assert all(b["cycle"]-a["cycle"] == 1 for a, b in zip(ev, ev[1:])); print(f"traco ao vivo: {len(ev)} eventos contiguos, {lost} descartados por sobrescrita")
# breakpoint em velocidade historica
l.breakpoint(0, 1, 0x3C1); l.run(); time.sleep(.05); s = l.snapshot(); assert s["reason"] == "breakpoint" and s["ir_addr"] == 0x3C1; l.breakpoint(0, 0, 0)
l.config(sn0["flags"], sn0["virt"]); l.write_opla(bytes(range(32))); assert l.read_opla() == bytes(range(32)); l.reset(); print("breakpoint e PLA na placa: ok")
