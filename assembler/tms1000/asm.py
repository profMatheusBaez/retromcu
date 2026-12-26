"""Assembler e desassembler do TMS1000/1200.
Sintaxe da TI (PRM 4-1.5): rotulo na coluna 1, instrucao apos espaco, `*` na coluna 1 = comentario. Extensoes: `;` comenta, `ROTULO:`, 0x1F."""
import re
from .isa import OPS, SEQ, POS, AFFECTS_STATUS, encode, decode

DIRECTIVES = {"PAGE", "EQU", "TITLE", "OPTION", "END"}
LONG = {"BL": "BR", "CALLL": "CALL"}
NAMES = set(OPS) | DIRECTIVES | set(LONG)
LIMIT = {"C": 15, "B": 3, "W": 63}
MAX_SOURCE = 200_000

class AsmError(Exception): pass

def _split(raw):
    """linha → (rotulo, operacao, operando)"""
    if raw.startswith("*"): return None, None, None
    text = raw.split(";", 1)[0]
    t = text.split()
    if not t: return None, None, None
    lab = None
    if t[0].endswith(":"): lab = t.pop(0)[:-1]
    elif not text[0].isspace():
        if not (t[0].upper() in NAMES and not (len(t) > 1 and t[1].upper() in NAMES)): lab = t.pop(0)
    if lab is not None: lab = lab.upper()
    return lab, (t[0].upper() if t else None), (t[1] if len(t) > 1 else None)

def assemble(source):
    rom = bytearray(1024); used = [False]*1024; errors, warnings, syms, items = [], [], {}, []
    page, idx = 0, {p: 0 for p in range(16)}
    def err(n, m): errors.append({"line": n, "message": m})
    def warn(n, m): warnings.append({"line": n, "message": m})
    def value(tok):
        if tok is None: raise AsmError("falta o operando")
        total = 0
        parts = re.findall(r"[+-]?[^+-]+", tok)
        if "".join(parts) != tok: raise AsmError(f"expressão inválida: {tok}")
        for part in parts:
            sg = -1 if part[0] == "-" else 1; p = part.lstrip("+-").upper()
            if re.fullmatch(r"\d+", p): v = int(p)
            elif re.fullmatch(r"0X[0-9A-F]+", p): v = int(p, 16)
            elif p in syms: v = syms[p]["value"]
            else: raise AsmError(f"símbolo não definido: {p}")
            total += sg*v
        return total
    def define(n, lab, v, kind):
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", lab): return err(n, f"rótulo inválido: {lab}")
        if lab in syms: return err(n, f"rótulo repetido: {lab} (linha {syms[lab]['line']})")
        syms[lab] = {"value": v, "kind": kind, "line": n}
    def emit(n, lab, mn, opnd):
        if idx[page] == 64: return err(n, f"a página {page} já tem 64 instruções; use PAGE para continuar em outra")
        addr = page << 6 | SEQ[idx[page]]; idx[page] += 1
        if lab: define(n, lab, addr, "label")
        items.append((n, addr, mn, opnd))
    if len(source) > MAX_SOURCE: return dict(ok=False, errors=[{"line": 0, "message": "arquivo grande demais"}], warnings=[], listing=[], symbols={}, rom=bytes(1024), used=0)
    lines = source.replace("\r", "").split("\n")
    for n, raw in enumerate(lines, 1):
        lab, op, opnd = _split(raw)
        try:
            if op is None:
                if lab:                                          # rotulo sozinho: aponta para a proxima instrucao
                    if idx[page] == 64: err(n, "rótulo após o fim da página")
                    else: define(n, lab, page << 6 | SEQ[idx[page]], "label")
            elif op == "EQU":
                if not lab: raise AsmError("EQU precisa de um nome na coluna 1")
                define(n, lab, value(opnd), "const")
            elif op == "PAGE":
                p = page + 1 if opnd is None else value(opnd)      # PAGE sem operando = proxima, como nas listagens da TI
                if not 0 <= p <= 15: raise AsmError("a página vai de 0 a 15")
                page = p
                if lab: define(n, lab, page << 6 | SEQ[min(idx[page], 63)], "label")
            elif op == "END": break
            elif op in DIRECTIVES: pass
            elif op in LONG:
                emit(n, lab, "LDP", ("page", opnd)); emit(n, None, LONG[op], ("long", opnd))
            elif op in OPS: emit(n, lab, op, opnd)
            else: err(n, f"instrução desconhecida: {op}")
        except AsmError as e: err(n, str(e))
    listing = []; prev = {}
    for i, (n, addr, mn, opnd) in enumerate(items):
        kind = OPS[mn][1]; v = None
        try:
            if kind:
                if isinstance(opnd, tuple):
                    v = value(opnd[1]); v = v >> 6 if opnd[0] == "page" else v & 63
                else:
                    v = value(opnd); isl = kind == "W" and opnd.upper().split("+")[0].split("-")[0] in syms and syms[opnd.upper().split("+")[0].split("-")[0]]["kind"] == "label"
                    if isl:
                        tgt = v >> 6; v &= 63
                        ldp = next((x["value"] for x in reversed(listing[-6:]) if x["op"] == "LDP" and x["addr"] >> 6 == addr >> 6), None)
                        if tgt != addr >> 6 and ldp != tgt: warn(n, f"{opnd} está na página {tgt}, mas não há LDP {tgt} logo antes; use {'BL' if mn == 'BR' else 'CALLL'}")
                    if not 0 <= v <= LIMIT[kind]: raise AsmError(f"{mn}: operando {v} fora do intervalo 0 a {LIMIT[kind]}")
            code = encode(mn, v)
        except AsmError as e: err(n, str(e)); code = 0
        rom[addr] = code; used[addr] = True
        listing.append({"line": n, "addr": addr, "code": code, "op": mn, "value": v})
    if items and not used[0x3C0] and not errors: warn(0, "nada na página 15: após o reset o processador começa em PA=15, PC=00")
    for p, c in idx.items():
        if c == 64: warn(0, f"página {p} cheia: após a 64ª instrução o PC volta ao início da mesma página")
    errors.sort(key=lambda e: e["line"])
    return dict(ok=not errors, errors=errors, warnings=warnings, listing=listing, symbols=syms, rom=bytes(rom), used=sum(used))

def listing_text(source, res):
    by = {}
    for it in res["listing"]: by.setdefault(it["line"], []).append(it)
    out = [" AD  PG PC  OBJ  BINARIO   LINHA  FONTE"]
    for n, raw in enumerate(source.replace("\r", "").split("\n"), 1):
        its = by.get(n)
        if not its: out.append(" "*28 + f"{n:4d}  {raw}"); continue
        for j, it in enumerate(its):
            a = it["addr"]; out.append(f"{a:03X} {a>>6:3d} {a&63:02X}  {it['code']:02X}   {it['code']:08b}  {n:4d}  {raw if not j else '  +' + it['op']}")
    out += ["", "SIMBOLOS"] + [f"{k:12s} {v['value']:03X}  {'rotulo' if v['kind']=='label' else 'constante'}" for k, v in sorted(res["symbols"].items())]
    return "\n".join(out) + "\n"

def disassemble(rom, pages=None):
    """Lista na ordem de execucao (sequencia do PC), pagina a pagina."""
    out = []
    for p in (range(16) if pages is None else pages):
        for pc in SEQ:
            a = p << 6 | pc; mn, v = decode(rom[a]); out.append({"addr": a, "code": rom[a], "op": mn, "value": v, "text": mn if v is None else f"{mn} {v}"})
    return out

def to_ihex(rom):
    out = []
    for a in range(0, len(rom), 16):
        d = bytes([16, a >> 8, a & 255, 0]) + bytes(rom[a:a+16]); out.append(":" + d.hex().upper() + f"{-sum(d) & 255:02X}")
    return "\n".join(out + [":00000001FF"]) + "\n"

def from_ihex(text):
    rom = bytearray(1024); end = False
    for n, l in enumerate(text.split(), 1):
        if end: raise ValueError(f"linha {n}: dados após o fim do arquivo")
        try: b = bytes.fromhex(l[1:]) if l[0] == ":" else b""
        except ValueError: b = b""
        if len(b) < 5 or len(b) != b[0] + 5: raise ValueError(f"linha {n}: registro Intel HEX inválido")
        if sum(b) & 255: raise ValueError(f"linha {n}: checksum incorreto")
        a = b[1] << 8 | b[2]
        if b[3] == 1: end = True
        elif b[3] != 0: raise ValueError(f"linha {n}: tipo {b[3]} não suportado")
        elif a + b[0] > 1024: raise ValueError(f"linha {n}: endereço além de 1024 bytes")
        else: rom[a:a+b[0]] = b[4:-1]
    if not end: raise ValueError("arquivo HEX sem registro de fim")
    return bytes(rom)
