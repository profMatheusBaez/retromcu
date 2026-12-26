"""Porta serial da placa. Recusa abrir se outro processo ja' a estiver usando: dois leitores roubam bytes um do outro."""
import glob, os, termios, time, serial
from .link import LinkError

ERR = (OSError, serial.SerialException, termios.error, TypeError)   # TypeError: pyserial com a porta ja' fechada
BAUD = 1_000_000                       # tem de casar com fpga/boards/.../uart_div (27 MHz / 27)
PATTERN = "/dev/serial/by-id/*SIPEED*if01*"

def find_port(): return next(iter(sorted(glob.glob(PATTERN))), None)

def port_users(path):
    real, out = os.path.realpath(path), []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        if int(pid) == os.getpid(): continue
        try:
            if any(os.path.realpath(f"/proc/{pid}/fd/{f}") == real for f in os.listdir(f"/proc/{pid}/fd")):
                out.append({"pid": int(pid), "cmd": open(f"/proc/{pid}/cmdline").read().replace("\0", " ").strip()[:120]})
        except OSError: pass
    return out

class SerialTransport:
    def __init__(s, path=None):
        path = path or find_port()
        if not path: raise LinkError("placa não encontrada no USB")
        u = port_users(path)
        if u: raise LinkError(f"a serial está em uso por outro programa: {u[0]['cmd']} (PID {u[0]['pid']})")
        try:
            serial.Serial(path, BAUD, timeout=.1).close(); time.sleep(.05)      # 1a abertura apos JTAG pode vir com baud errado
            s.s = serial.Serial(path, BAUD, timeout=.3, write_timeout=1, exclusive=True); time.sleep(.05)
        except ERR as e: raise LinkError(f"não foi possível abrir a serial: {e}")
        s.path = path
    def write(s, d):
        try: s.s.write(d)
        except ERR as e: raise LinkError(f"serial desconectada: {e}")
    def read(s, n):
        try: return s.s.read(n)
        except ERR as e: raise LinkError(f"serial desconectada: {e}")
    def flush(s):
        try: s.s.reset_input_buffer()
        except ERR as e: raise LinkError(f"serial desconectada: {e}")
    def close(s): s.s.close()
