"""Dispositivo simulado: mesma interface do driver da placa (backend/link.py), usando o modelo Python."""
import copy, threading, time
from collections import deque
from .tms1000 import TMS1000
from backend.link import LinkError

CLOCK = 27_000_000
MAX_RATE = 60_000                                  # instrucoes/s que o Raspberry sustenta com folga

class SimDevice:
    def __init__(s):
        s.c = TMS1000(); s.prev = None; s.nxt = None; s.phase = 0; s.running = False; s.reason = "reset"; s.lock = threading.RLock()
        s.div = 89; s.flags = 0x31; s.virt = 0; s.matrix = 0; s.opla = list(range(32)); s.bp = [(0, 0)]*4; s.bp_slot = 0; s.skip = False
        s.trace = deque(maxlen=1024); s.total = 0; s.oneshot = False; s.osc = 0; s.debt = 0.0; s.t = 0.0; s.lagging = False; s.init_n = 0; s.retries = 0
    def ident(s): return dict(protocol=1, core=0x10, version=1, trace_depth=1024)
    def _k(s):
        k = s.virt & 15
        for i in range(4):
            if s.c.r >> i & 1: k |= s.matrix >> 4*i & 15
        return k
    def _need_stop(s):
        s._advance()
        if s.running: raise LinkError("exige o núcleo parado")
    # ---- execucao ----
    def _begin(s): s.prev = copy.copy(s.c); s.prev.ram = s.c.ram[:]; s.nxt = copy.copy(s.c); s.nxt.ram = s.c.ram[:]; s.nxt.step(s._k())
    def _event(s, p, n):
        if not p.valid or (s.oneshot and s.total >= 1024): return
        s.trace.append(dict(cycle=p.count, ir=p.ir, ir_addr=p.iaddr, pc=n.iaddr & 63, pa=n.pa, pb=n.pb, cl=n.cl, s=n.s, sr=n.sr, a=n.a, y=n.y, sl=n.sl, cin=n.cin, mar=p.x << 4 | p.y,
            p=n.p, n=n.n, k=n.k, mrd=n.mrd, mwr=n.mwr, we=n.we, x=n.x, o=n.o, r=n.r, opla=s.opla[n.o], k_phys=0)); s.total += 1
    def _instr(s):
        if s.flags & 1 and s.virt & 16:
            s.init_n += 1
            if s.init_n > 6: s.osc += 6; return
        else: s.init_n = 0
        p = copy.copy(s.c); s.c.step(s._k()); s._event(p, s.c); s.osc += 6
        if s.init_n == 6: s.c.reset()
    def _finish(s):
        if s.phase:
            if s.phase < 5: s._event(s.prev, s.nxt)            # o evento sai no pulso T4
            s.osc += 6 - s.phase; s.c = s.nxt; s.phase = 0
    def _hit(s):
        c = s.c
        for i, (t, v) in enumerate(s.bp):
            if t and c.valid and {1: c.iaddr, 2: c.ir, 3: c.a, 4: c.y, 5: c.s}.get(t) == v: s.bp_slot = i; return True
        return False
    def _advance(s):
        if not s.running: return
        now = time.monotonic(); rate = CLOCK/(s.div+1)/6; s.debt += (now-s.t)*rate; s.t = now
        n = int(s.debt); cap = int(MAX_RATE*0.1) + 1; s.lagging = n > cap
        if s.lagging: n = cap; s.debt = 0
        else: s.debt -= n
        for _ in range(n):
            if s._hit() and not s.skip: s.running = False; s.reason = "breakpoint"; return
            s.skip = False; s._instr()
    def run(s):
        with s.lock: s._finish(); s.running = True; s.skip = True; s.t = time.monotonic(); s.debt = 0
    def pause(s):
        with s.lock:
            s._advance()
            if s.running: s.running = False; s.reason = "pausa"
    def reset(s):
        with s.lock:
            if s.phase: s.c = s._partial(); s.phase = 0
            s.c.reset(); s.c.count = 0; s.running = False; s.reason = "reset"; s.osc = 0; s.init_n = 0
    def step(s, n=1):
        with s.lock:
            s._need_stop(); s.reason = "passo"
            if s.phase: s._finish(); n -= 1
            for _ in range(n): s._instr()
    def microstep(s, n=1):
        with s.lock:
            s._need_stop(); s.reason = "passo"
            for _ in range(n):
                if s.phase == 0: s._begin()
                s.phase += 1; s.osc += 1
                if s.phase == 5: s._event(s.prev, s.nxt)
                if s.phase == 6: s.c = s.nxt; s.phase = 0
    def _partial(s):
        """Estado visivel no meio da instrucao: cada grupo de registradores muda no pulso documentado em HISTORICAL_SPEC §6."""
        p, n, f = s.prev, s.nxt, s.phase; v = copy.copy(p); v.ram = p.ram[:]; op = p.ir if p.valid else 0x100
        flow = op >= 0x80 and op < 0x100 or op == 0x0F
        if f >= 1:
            v.k, v.p, v.n, v.cin, v.mrd, v.we = n.k, n.p, n.n, n.cin, n.mrd, 0; v.pc = n.iaddr & 63; v.pa, v.sr, v.cl = n.pa, n.sr, n.cl
            if flow: v.pb = n.pb
            if op == 0x0C: v.r = n.r
        if f >= 3: v.ram = n.ram[:]; v.we, v.mwr = n.we, n.mwr
        if f >= 4: v.a, v.x, v.y, v.s, v.sl, v.pb, v.o, v.r = n.a, n.x, n.y, n.s, n.sl, n.pb, n.o, n.r
        if f >= 5: v.ir, v.iaddr, v.valid, v.pc = n.ir, n.iaddr, n.valid, n.pc
        return v
    # ---- configuracao ----
    def set_div(s, d):
        with s.lock: s._advance(); s.div = d
    def config(s, flags, virt, matrix=0):
        with s.lock: s._advance(); s.matrix = matrix; s.flags, s.virt = flags | 1, virt   # nao ha pinos fisicos na simulacao
    def breakpoint(s, slot, typ, val): s.bp[slot] = (typ, val)
    def write_opla(s, t): s._need_stop(); s.opla[:len(t)] = list(t)
    def read_opla(s): return bytes(s.opla)
    def read_prog(s, addr=0, n=1024): s._need_stop(); return bytes(s.c.rom[addr:addr+n])
    def write_prog(s, data, addr=0): s._need_stop(); s.c.rom[addr:addr+len(data)] = data
    def trace_ctrl(s, oneshot):
        with s.lock: s._advance(); s.trace.clear(); s.total = 0; s.oneshot = bool(oneshot)
    def read_trace(s, last=None):
        with s.lock: s._advance(); ev = list(s.trace); return (ev[-last:] if last else ev), 0
    def snapshot(s):
        with s.lock:
            s._advance(); c = s._partial() if s.phase else s.c; mar = (s.prev.x << 4 | s.prev.y) if 0 < s.phase < 5 else c.x << 4 | c.y
            return dict(cycle=c.count, ir=c.ir, ir_addr=c.iaddr, pc=c.pc, pa=c.pa, pb=c.pb, cl=c.cl, s=c.s, sr=c.sr, a=c.a, y=c.y, sl=c.sl, cin=c.cin, mar=mar, p=c.p, n=c.n, k=c.k, mrd=c.mrd,
                mwr=c.mwr, we=c.we, x=c.x, o=c.o, r=c.r, opla=s.opla[c.o], k_phys=0, running=s.running, reason=s.reason, ir_valid=c.valid, phase=s.phase, flags=s.flags, virt=s.virt, init_phys=0, ext_clk=0,
                in_reset=s.init_n >= 6, rom_bus=c.rom[c.pa << 6 | c.pc], div=s.div, trace_total=s.total, osc=s.osc, link_errors=0, bp_slot=s.bp_slot, ram=c.ram[:], lagging=s.lagging)
    def close(s): s.running = False
