"""Protocolo, controle de execucao, traco e breakpoints no RTL completo, pela UART simulada."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vboard import VBoard
from backend.link import Link, LinkError, crc16
from simulator.tms1000 import TMS1000
KEYS = "a x y s sl cl pc pa pb sr o r ram".split()
def same(sn, c, w=""):
    for k in KEYS: assert sn[k] == getattr(c, k), (w, k, sn[k], getattr(c, k))
    assert sn["ir"] == c.ir and sn["ir_addr"] == c.iaddr, w
def main():
    b = VBoard(); l = Link(b); g = random.Random(7)
    assert l.ident()["trace_depth"] == 1024
    rom = bytes(x if x < 128 or g.random() < .15 else g.randrange(128) for x in (g.randrange(256) for _ in range(1024)))
    l.write_prog(rom); assert l.read_prog() == rom; print("memoria de programa: 1024 bytes gravados e relidos")
    l.config(0x31, 0x05); l.reset(); l.trace_ctrl(0); c = TMS1000(rom)
    for i in range(40): l.step(); c.step(5); same(l.snapshot(), c, i)
    for i in range(30):                                        # micropassos com leitura da ROM no meio
        for f in range(6): assert l.snapshot()["phase"] == f; l.microstep(); l.read_prog(g.randrange(900), 3)
        c.step(5); same(l.snapshot(), c, f"micro {i}")
    l.microstep(2); l.step(); c.step(5); same(l.snapshot(), c, "passo completa a instrucao parcial")
    print("passo e micropasso: iguais ao modelo")
    for mode in (0, 1):
        l.reset(); l.trace_ctrl(mode); c = TMS1000(rom); s0 = l.snapshot(); c.ram = s0["ram"][:]; c.a, c.x, c.y, c.sl, c.sr = (s0[k] for k in ("a", "x", "y", "sl", "sr"))
        l.step(3000); b.wait(20000); ev, lost = l.read_trace(); assert len(ev) == 1024 and lost == 0
        exp = {}
        for i in range(3000):
            ir, ia, v, m = c.ir, c.iaddr, c.valid, c.x << 4 | c.y; c.step(5)
            if v: exp[i] = dict(ir=ir, ir_addr=ia, mar=m, a=c.a, x=c.x, y=c.y, s=c.s, sl=c.sl, cl=c.cl, pa=c.pa, pb=c.pb, sr=c.sr, o=c.o, r=c.r, p=c.p, n=c.n, cin=c.cin, k=c.k, mrd=c.mrd, we=c.we)
        same(l.snapshot(), c, "3000 passos"); assert ev[0]["cycle"] == (1 if mode else 1976), ev[0]["cycle"]
        for e in ev:
            for k, v in exp[e["cycle"]].items(): assert e[k] == v, (mode, e["cycle"], k, e[k], v)
    print("traco: 1024 eventos conferidos campo a campo, em anel e em captura unica")
    # breakpoints, pausa, protecoes
    from assembler.tms1000.asm import assemble
    p = assemble("  PAGE 15\n  TCY 0\nL IYC\n  TCY 3\n  SETR\n  CLA\nM IA\n  BR M\n")["rom"]; l.write_prog(p); l.set_div(3); l.trace_ctrl(0)
    l.reset(); l.breakpoint(0, 1, 0x3C7); l.run(); b.wait(3000); s = l.snapshot(); assert not s["running"] and s["reason"] == "breakpoint" and s["ir_addr"] == 0x3C7 and s["r"] == 0
    l.run(); b.wait(3000); s = l.snapshot(); assert s["running"] and s["r"] == 8
    for f, a in ((l.write_prog, (p,)), (l.step, ()), (l.read_prog, ())):
        try: f(*a); assert 0
        except LinkError as e: assert "parado" in str(e)
    l.pause(); b.wait(500); s = l.snapshot(); assert not s["running"] and s["phase"] == 0
    l.breakpoint(0, 0, 0); l.breakpoint(1, 3, 9); l.run(); b.wait(3000); s = l.snapshot(); assert s["reason"] == "breakpoint" and s["a"] == 9 and s["bp_slot"] == 1; l.breakpoint(1, 0, 0)
    # pausa com clock lentissimo nao fica presa
    l.set_div(0xFFFFFF); l.run(); l.pause(); b.wait(200); assert not l.snapshot()["running"]; l.set_div(3)
    # INIT fisico: 6 ciclos, preserva RAM/A/Y
    l.config(0x30, 0); l.run(); b.keys(0, 1); b.wait(3000); s = l.snapshot(); assert s["in_reset"] and s["r"] == 0 and s["pa"] == 15; b.keys(0, 0); b.wait(3000); assert l.snapshot()["r"] == 8
    b.keys(9); b.wait(50); assert l.snapshot()["k_phys"] == 9
    # PLA de saida, erros de linha
    l.pause(); b.wait(500); t = bytes(g.randrange(256) for _ in range(32)); l.write_opla(t); assert l.read_opla() == t
    e0 = l.snapshot()["link_errors"]; body = bytes([1, 2, 0]); b.flush(); b.write(b"\xA5" + body + b"\0\0"); r = b.read(99); assert r[3] == 1 and not l.snapshot()["running"]
    b.write(b"\xA5\x01\x10"); b.wait(3000); assert l.snapshot()["link_errors"] == e0 + 2
    try: l.cmd(0x7F); assert 0
    except LinkError as e: assert "desconhecido" in str(e)
    print("breakpoints, pausa, INIT, PLA, CRC e timeout: ok"); b.close()
if __name__ == "__main__": main()
