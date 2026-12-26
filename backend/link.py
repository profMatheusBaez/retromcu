"""Driver do protocolo RetroMCU v1 (docs/protocol/PROTOCOL.md). O transporte so' precisa de write(bytes), read(n) e flush()."""
import threading

STATUS = {1: "erro de CRC", 2: "comando desconhecido", 3: "exige o núcleo parado", 4: "tamanho inválido"}
REASONS = {0: "pausa", 1: "breakpoint", 2: "reset", 3: "passo"}

class LinkError(Exception): pass

def crc16(d):
    c = 0xFFFF
    for b in d:
        c ^= b << 8
        for _ in range(8): c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return c

def parse_event(b):
    n = lambda v: (v >> 4, v & 15)
    pa, pb = n(b[7]); a, y = n(b[9]); p, nn = n(b[11]); k, mrd = n(b[12])
    return dict(cycle=int.from_bytes(b[0:4], "big"), ir=b[4], ir_addr=b[5] << 2 | b[6] >> 6, pc=b[6] & 63, pa=pa, pb=pb, cl=b[8] >> 7, s=b[8] >> 6 & 1, sr=b[8] & 63,
                a=a, y=y, sl=b[10] >> 7, cin=b[10] >> 6 & 1, mar=b[10] & 63, p=p, n=nn, k=k, mrd=mrd, mwr=b[13] >> 4, we=b[13] >> 3 & 1, x=b[13] & 3,
                o=b[14] & 31, r=(b[15] << 8 | b[16]) & 0x1FFF, opla=b[17], k_phys=b[18] & 15)

def parse_snapshot(b):
    s = parse_event(b); f = b[21]
    s.update(running=bool(b[20] >> 7), reason=REASONS.get(b[20] >> 4 & 7, "?"), ir_valid=bool(b[20] >> 3 & 1), phase=b[20] & 7, flags=f, virt=b[22],
             init_phys=b[23] >> 7, ext_clk=b[23] >> 6 & 1, in_reset=bool(b[23] >> 5 & 1), k_phys=b[23] & 15, rom_bus=b[24], div=int.from_bytes(b[25:28], "big"),
             trace_total=int.from_bytes(b[28:32], "big"), osc=int.from_bytes(b[32:36], "big"), link_errors=b[36], bp_slot=b[37],
             ram=[v for x in b[38:70] for v in (x & 15, x >> 4)])
    return s

class Link:
    def __init__(s, transport): s.t = transport; s.seq = 0; s.lock = threading.RLock(); s.retries = 0
    def close(s):
        with s.lock: s.t.close()                               # nunca fecha no meio de uma troca de quadros
    def _once(s, cmd, payload):
        s.seq = s.seq + 1 & 255; body = bytes([s.seq, cmd, len(payload)]) + payload
        s.t.flush(); s.t.write(b"\xA5" + body + crc16(body).to_bytes(2, "big"))
        h = s.t.read(5)
        if len(h) < 5: raise LinkError("a placa não respondeu")
        if h[0] != 0x5A or h[1] != s.seq or h[2] != cmd | 0x80: raise LinkError("resposta fora de sincronismo")
        rest = s.t.read(h[4] + 2)
        if len(rest) != h[4] + 2 or crc16(h[1:] + rest[:-2]) != int.from_bytes(rest[-2:], "big"): raise LinkError("resposta corrompida")
        return h[3], rest[:-2]
    def cmd(s, cmd, payload=b"", retry=True):
        with s.lock:
            for i in range(3 if retry else 1):
                try:
                    st, d = s._once(cmd, bytes(payload))
                    if st == 1 and i < 2 and retry: s.retries += 1; continue
                    if st: raise LinkError(STATUS.get(st, f"status {st}"))
                    return d
                except LinkError as e:
                    if i == 2 or not retry or str(e) in STATUS.values(): raise
                    s.retries += 1
    def ident(s):
        d = s.cmd(1)
        if d[:4] != b"RMCU": raise LinkError("o bitstream carregado não é o RetroMCU")
        return dict(protocol=d[4], core=d[5], version=d[6], trace_depth=1 << d[7])
    def run(s): s.cmd(2)
    def pause(s): s.cmd(3)
    def reset(s): s.cmd(4)
    def step(s, n=1): s.cmd(5, n.to_bytes(2, "big"), retry=False)       # sem repeticao: um passo repetido mudaria o estado
    def microstep(s, n=1): s.cmd(6, bytes([n]), retry=False)
    def set_div(s, d): s.cmd(7, d.to_bytes(3, "big"))
    def config(s, flags, virt, matrix=0): s.cmd(8, bytes([flags, virt]) + matrix.to_bytes(2, "big"))
    def snapshot(s): return parse_snapshot(s.cmd(0x10))
    def read_prog(s, addr=0, n=1024):
        out = b""
        while len(out) < n: k = min(128, n-len(out)); out += s.cmd(0x11, (addr+len(out)).to_bytes(2, "big") + bytes([k]))
        return out
    def write_prog(s, data, addr=0):
        for i in range(0, len(data), 64): s.cmd(0x12, (addr+i).to_bytes(2, "big") + bytes(data[i:i+64]))
    def write_opla(s, t): s.cmd(0x13, b"\0" + bytes(t))
    def read_opla(s): return s.cmd(0x14, b"\0\x20")
    def trace_ctrl(s, oneshot): s.cmd(0x17, bytes([int(oneshot)]))
    def breakpoint(s, slot, typ, val): s.cmd(0x18, bytes([slot, typ]) + val.to_bytes(2, "big"))
    def read_trace(s, last=None):
        """Eventos disponiveis, do mais antigo ao mais novo. Devolve (eventos, perdidos): se o nucleo roda, os sobrescritos durante a leitura sao descartados e contados."""
        tot = s.snapshot()["trace_total"]; n = min(tot, 1024, last or 1024); ev = []
        i = 0
        while i < n:
            a = (tot-n+i) % 1024; k = min(12, n-i, 1024-a); d = s.cmd(0x16, a.to_bytes(2, "big") + bytes([k])); i += k
            ev += [parse_event(d[q:q+20]) for q in range(0, len(d), 20)]
        good = ev[-1:]
        for e in reversed(ev[:-1]):                              # numeracao tem de ser contigua, de tras para a frente
            if e["cycle"] != (good[-1]["cycle"] - 1) & 0xFFFFFFFF: break
            good.append(e)
        good.reverse(); return good, len(ev) - len(good)
