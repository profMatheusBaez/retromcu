"""Monta e executa os 12 experimentos. Argumento `hw`: na FPGA fisica, com entradas K virtuais."""
import glob, os, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
from assembler.tms1000.asm import assemble
HW = "hw" in sys.argv
if HW:
    from backend.link import Link; from backend.transport import SerialTransport; d = Link(SerialTransport())
else:
    from simulator.device import SimDevice; d = SimDevice()
SEG = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F, 0x77, 0x7C, 0x39, 0x5E, 0x79, 0x71]
P = {os.path.basename(f)[:2]: open(f).read() for f in glob.glob(f"{R}/experiments/*.asm")}; assert len(P) == 12
def load(n):
    r = assemble(P[n]); assert r["ok"], (n, r["errors"]); assert not [w for w in r["warnings"] if w["line"]], r["warnings"]
    d.pause(); time.sleep(.01); d.config(0x31, 0); d.write_prog(r["rom"]); assert d.read_prog() == r["rom"]; d.reset()
def st(): return d.snapshot()
def adv(n):
    while n > 0: k = min(n, 20000); d.step(k); time.sleep(k*6/27e6 + .001 if HW else 0); n -= k
f = lambda s, x: s["ram"][16*x:16*x+16]
load("01")
for k in range(16): d.config(0x31, k); adv(12); s = st(); assert s["a"] == k == s["ram"][0]
def seq(n, get, per=9000, total=20):
    out = []
    for _ in range(total*per//1500): adv(1500); v = get(st()); out += [v] if not out or out[-1] != v else []
    return out
load("02"); q = seq("02", lambda s: s["r"], total=6); assert q[:4] == [1, 0, 1, 0], q
load("03"); q = seq("03", lambda s: s["o"], total=20); assert q[:18] == [*range(16), 0, 1], q
load("04"); adv(60); assert f(st(), 0)[:7] == [9, 6, 15, 3, 13, 1, 1], f(st(), 0)
load("05"); adv(400); s = st(); assert f(s, 0) == f(s, 1) == list(range(16))
load("06"); adv(40); s = st(); assert s["ram"][0] == 0b1010 and s["r"] & 15 == 0b1100, s["r"]
load("07")
for k in range(16): d.config(0x31, k); adv(120); assert st()["r"] == k
load("08")
for k in range(16): d.config(0x31, k); adv(15); assert st()["o"] == (k | (16 if k else 0))
load("09"); q = [x for x in seq("09", lambda s: s["r"], total=13) if x]; assert q[:12] == [1 << i for i in range(11)] + [1], q
d.write_opla(bytes(range(16)) + bytes(SEG)); load("10"); q = seq("10", lambda s: s["opla"], total=18); q = [x for x in q if x != 0]; assert q[:16] == SEG, q
load("11")
for k in range(16): d.config(0x31, 0, 1 << k); adv(200); assert st()["o"] & 15 == k, (k, st()["o"])
def key(k): d.config(0x31, 0, 1 << k); adv(10500); d.config(0x31, 0, 0); adv(300)
def calc(keys):
    load("12"); adv(10500)
    for c in keys: key(int(c, 16))
    s = st(); return SEG.index(s["opla"]), s["r"] >> 4 & 1, s["r"] >> 5 & 1
for keys, want in (("5A3F", (8, 0, 0)), ("9A9F", (8, 1, 0)), ("9B4F", (5, 0, 0)), ("4B9F", (5, 0, 1)), ("7A8F", (5, 1, 0)), ("2A3A4F", (9, 0, 0)), ("5A3F2A1F", (3, 0, 0)), ("8C4A1F", (5, 0, 0)), ("6A4F", (0, 1, 0))):
    assert calc(keys) == want, (keys, calc(keys), want)
d.write_opla(bytes(range(32))); d.config(0x30, 0); d.reset()
print("12 experimentos ok", "na FPGA fisica" if HW else "no simulador")
