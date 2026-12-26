"""Transporte que conversa com o RTL completo simulado no Icarus."""
import glob, os, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X = f"{R}/build/cosim/sys-{os.getpid()}"      # um executavel por processo: os testes rodam em paralelo
def build():
    os.makedirs(f"{R}/build/cosim", exist_ok=True)
    subprocess.run(["iverilog", "-g2012", "-o", f"{R}/build/cosim/sys-{os.getpid()}", f"{R}/fpga/testbenches/tb_system.v", *glob.glob(f"{R}/fpga/cores/tms1099/*.v"), *glob.glob(f"{R}/fpga/common/*.v")], check=True)
class VBoard:
    def __init__(s): build(); s.p = subprocess.Popen(["vvp", "-n", f"{R}/build/cosim/sys-{os.getpid()}"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); s.buf = b""
    def _tx(s, t): s.p.stdin.write(t); s.p.stdin.flush()
    def _line(s): return bytes.fromhex(s.p.stdout.readline().strip())
    def flush(s): s.buf = b""
    def write(s, d): s._tx("".join(f"S {b:02x}\n" for b in d) + "G\n"); s.buf += s._line()
    def read(s, n): d, s.buf = s.buf[:n], s.buf[n:]; return d
    def keys(s, k, init=0): s._tx(f"K {k | init << 4:02x}\n")
    def wait(s, n): s._tx(f"W {n}\n"); s.buf += s._line()
    def close(s): s.p.stdin.close(); s.p.wait(5); os.path.exists(X) and os.remove(X)
