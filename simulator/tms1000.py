"""Modelo de referencia do TMS1099, escrito a partir das ACOES da Tab. 3-4 do manual.
De proposito nao usa as microinstrucoes da PLA: assim serve de verificacao independente do RTL."""
from assembler.tms1000.isa import pc_next, decode

class TMS1000:
    def __init__(s, rom=None):
        s.rom = bytearray(1024); s.ram = [0]*64
        if rom: s.rom[:len(rom)] = rom
        s.a = s.x = s.y = s.sr = s.sl = 0; s.count = 0
        s.reset()

    def reset(s):
        """INIT: A, X, Y, SL, SR e RAM sao preservados (HISTORICAL_SPEC §7)."""
        s.pc = 0; s.pa = s.pb = 15; s.cl = 0; s.s = 1; s.o = 0; s.r = 0
        s.valid = False; s.ir = 0; s.iaddr = 0x3C0
        s.k = s.p = s.n = s.cin = s.mrd = s.mwr = s.we = 0

    def step(s, k=0):
        """Um ciclo de instrucao: executa IR e busca o proximo opcode (sobreposicao historica)."""
        s.we = 0
        if s.valid: s._exec(s.ir, k & 15)
        else: s.s = 1; s.k = k & 15; s.p = s.n = s.cin = 0; s.mrd = s.ram[s.x << 4 | s.y]
        s.iaddr = s.pa << 6 | s.pc; s.ir = s.rom[s.iaddr]; s.pc = pc_next(s.pc); s.valid = True
        s.count = s.count + 1 & 0xFFFFFFFF

    def _exec(s, op, k):
        mn, v = decode(op); m = s.x << 4 | s.y; M = s.ram[m]; A, Y = s.a, s.y
        s.k = k; s.mrd = M; s.p = s.n = s.cin = 0; st = 1
        def add(p, n, c=0):
            s.p, s.n, s.cin = p, n, c; t = p+n+c; return t & 15, t >> 4
        def wr(d): s.ram[m] = d; s.mwr = d; s.we = 1
        if mn == "BR":
            if s.s:
                s.pc = v
                if not s.cl: s.pa = s.pb
        elif mn == "CALL":
            if s.s:
                if s.cl: s.pb = s.pa
                else: s.sr = s.pc; s.pa, s.pb = s.pb, s.pa; s.cl = 1
                s.pc = v
        elif mn == "RETN":
            s.pa = s.pb
            if s.cl: s.pc = s.sr; s.cl = 0
        elif mn == "LDP": s.pb = v
        elif mn == "LDX": s.x = v
        elif mn == "COMX": s.x ^= 3
        elif mn == "TDO": s.o = s.sl << 4 | A
        elif mn == "CLO": s.o = 0
        elif mn == "SETR":
            if Y <= 12: s.r |= 1 << Y
        elif mn == "RSTR":
            if Y <= 12: s.r &= ~(1 << Y)
        elif mn == "SBIT": wr(M | 1 << v)
        elif mn == "RBIT": wr(M & ~(1 << v) & 15)
        elif mn == "TBIT1": mask = 15 ^ 1 << v; add(mask | M, mask); st = M >> v & 1
        elif mn == "TCY": s.y = add(v, 0)[0]
        elif mn == "YNEC": add(Y, v); st = int(Y != v)
        elif mn == "TCMIY": wr(v); s.y = add(Y, 0, 1)[0]
        elif mn == "ALEC": st = add(v, 15-A, 1)[1]
        elif mn == "ALEM": st = add(M, 15-A, 1)[1]
        elif mn in ("A8AAC", "A10AAC", "A6AAC"): s.a, st = add({"A8AAC": 8, "A10AAC": 10, "A6AAC": 6}[mn], A)
        elif mn == "DAN": s.a, st = add(14, A, 1)
        elif mn == "IA": s.a = add(0, A, 1)[0]
        elif mn == "YNEA": add(Y, A); st = int(Y != A); s.sl = st
        elif mn == "TAM": wr(A)
        elif mn == "TAMZA": wr(A); s.a = 0
        elif mn == "TAMIY": wr(A); s.y = add(Y, 0, 1)[0]
        elif mn == "TKA": s.a = add(k, 0)[0]
        elif mn == "KNEZ": add(k, 0); st = int(k != 0)
        elif mn == "TMA": s.a = add(M, 0)[0]
        elif mn == "TMY": s.y = add(M, 0)[0]
        elif mn == "TYA": s.a = add(Y, 0)[0]
        elif mn == "TAY": s.y = add(0, A)[0]
        elif mn == "AMAAC": s.a, st = add(M, A)
        elif mn == "SAMAN": s.a, st = add(M, 15-A, 1)
        elif mn == "MNEZ": add(M, 0); st = int(M != 0)
        elif mn == "IMAC": s.a, st = add(M, 0, 1)
        elif mn == "DMAN": s.a, st = add(M, 15)
        elif mn == "IYC": s.y, st = add(Y, 0, 1)
        elif mn == "DYN": s.y, st = add(Y, 15)
        elif mn == "CPAIZ": s.a, st = add(0, 15-A, 1)
        elif mn == "XMA": s.a = add(M, 0)[0]; wr(A)
        elif mn == "CLA": s.a = 0
        s.s = st
