"""RTL (Icarus) x modelo Python: programas aleatorios, todos os opcodes, toda a RAM a cada ciclo."""
import os, random, subprocess, sys, glob
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
from simulator.tms1000 import TMS1000
B = f"{R}/build/cosim"; os.makedirs(B, exist_ok=True)

def line(c):
    ram = sum(v << 4*i for i, v in enumerate(c.ram))
    return f"{c.ir:02x} {c.iaddr:03x} {c.pc:02x} {c.pa:x} {c.pb:x} {c.sr:02x} {c.a:x} {c.x:x} {c.y:x} {c.s:x} {c.sl:x} {c.cl:x} {c.o:02x} {c.r:04x} {c.k:x} {c.p:x} {c.n:x} {c.cin:x} {c.mrd:x} {c.we:x} {ram:064x}"

def run(name, rom, ks, n, gap=0):
    d = f"{B}/{name}"; os.makedirs(d, exist_ok=True)
    open(f"{d}/prog.hex", "w").write("\n".join(f"{b:02x}" for b in rom)); ks = (ks*(65536//len(ks)+1))[:65536]
    open(f"{d}/k.hex", "w").write("\n".join(f"{k:x}" for k in ks))
    out = subprocess.run(["vvp", "-n", f"{B}/tb", f"+n={n}", f"+gap={gap}"], cwd=d, capture_output=True, text=True, timeout=100).stdout.split("\n")
    out = [l for l in out if len(l) > 100]; assert len(out) == n, (name, len(out))
    c = TMS1000(rom); used = set()
    for i in range(n):
        if c.valid: used.add(c.ir)
        c.step(ks[i]); e = line(c)
        assert out[i] == e, f"{name} ciclo {i}\nRTL    {out[i]}\nmodelo {e}"
    return used

def test_cosim(progs=240, n=1000):
    subprocess.run(["iverilog", "-g2012", "-o", f"{B}/tb", f"{R}/fpga/testbenches/tb_core.v", *glob.glob(f"{R}/fpga/cores/tms1099/*.v")], check=True)
    jobs = []
    for i in range(progs):
        g = random.Random(i); rom = bytearray(g.randrange(256) for _ in range(1024))
        if i % 2:                                   # metade com menos desvios, para exercitar a ALU e a RAM
            rom = bytearray(b if b < 128 or g.random() < .15 else g.randrange(128) for b in rom)
        jobs.append((f"r{i}", rom, [g.randrange(16) for _ in range(997)], n, i % 3))
    with ThreadPoolExecutor(4) as ex: used = set().union(*ex.map(lambda j: run(*j), jobs))
    assert len(used) == 256, f"opcodes nao exercitados: {sorted(set(range(256))-used)}"
    print(f"cosim: {progs} programas x {n} instrucoes identicos; {len(used)}/256 opcodes executados")
if __name__ == "__main__": test_cosim()
