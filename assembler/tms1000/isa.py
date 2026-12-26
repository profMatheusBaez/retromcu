"""Conjunto de instrucoes padrao do TMS1000/1200 (PRM Tab. 3-4) e sequencia do PC."""

def pc_next(pc):
    b = 1 if pc == 0x1F else 0 if pc == 0x3F else 1 ^ (pc >> 5 & 1) ^ (pc >> 4 & 1)
    return (pc << 1 & 0x3F) | b

SEQ = [0]
while len(SEQ) < 64: SEQ.append(pc_next(SEQ[-1]))
POS = {a: i for i, a in enumerate(SEQ)}

def rev4(c): return int(f"{c:04b}"[::-1], 2)
def rev2(b): return (b & 1) << 1 | b >> 1

# mnemonico: (opcode base, tipo de operando, descricao)
OPS = {
 "COMX": (0x00, None, "Complementa X (troca o arquivo da RAM)."),
 "A8AAC": (0x01, None, "Soma 8 ao acumulador; carry vai para o status."),
 "YNEA": (0x02, None, "Compara Y com A; diferente → status e trava SL em 1."),
 "TAM": (0x03, None, "Copia o acumulador para a RAM em M(X,Y)."),
 "TAMZA": (0x04, None, "Copia A para a RAM e zera A."),
 "A10AAC": (0x05, None, "Soma 10 ao acumulador; carry vai para o status."),
 "A6AAC": (0x06, None, "Soma 6 ao acumulador (correção BCD); carry vai para o status."),
 "DAN": (0x07, None, "Decrementa A; status 1 se não houve empréstimo."),
 "TKA": (0x08, None, "Copia as entradas K para o acumulador."),
 "KNEZ": (0x09, None, "Testa as entradas K; alguma em 1 → status 1."),
 "TDO": (0x0A, None, "Copia SL e A para o registrador das saídas O."),
 "CLO": (0x0B, None, "Zera o registrador das saídas O."),
 "RSTR": (0x0C, None, "Desliga a saída R apontada por Y."),
 "SETR": (0x0D, None, "Liga a saída R apontada por Y."),
 "IA": (0x0E, None, "Incrementa A, sem afetar o status."),
 "RETN": (0x0F, None, "Retorna da sub-rotina."),
 "LDP": (0x10, "C", "Carrega o buffer de página PB, usado pelo próximo desvio."),
 "TAMIY": (0x20, None, "Copia A para a RAM e incrementa Y."),
 "TMA": (0x21, None, "Copia a RAM M(X,Y) para A."),
 "TMY": (0x22, None, "Copia a RAM M(X,Y) para Y."),
 "TYA": (0x23, None, "Copia Y para A."),
 "TAY": (0x24, None, "Copia A para Y."),
 "AMAAC": (0x25, None, "Soma a RAM ao acumulador; carry vai para o status."),
 "MNEZ": (0x26, None, "Testa a RAM; diferente de zero → status 1."),
 "SAMAN": (0x27, None, "A recebe RAM menos A; status 1 se não houve empréstimo."),
 "IMAC": (0x28, None, "A recebe RAM + 1; a RAM não muda."),
 "ALEM": (0x29, None, "Testa se A ≤ RAM."),
 "DMAN": (0x2A, None, "A recebe RAM − 1; a RAM não muda."),
 "IYC": (0x2B, None, "Incrementa Y; carry vai para o status."),
 "DYN": (0x2C, None, "Decrementa Y; status 1 se não houve empréstimo."),
 "CPAIZ": (0x2D, None, "Complemento de dois de A; status 1 se A era zero."),
 "XMA": (0x2E, None, "Troca o conteúdo de A com a RAM."),
 "CLA": (0x2F, None, "Zera o acumulador."),
 "SBIT": (0x30, "B", "Liga um bit da palavra M(X,Y)."),
 "RBIT": (0x34, "B", "Desliga um bit da palavra M(X,Y)."),
 "TBIT1": (0x38, "B", "Testa um bit da RAM; 1 → status 1."),
 "LDX": (0x3C, "B", "Carrega X (escolhe um dos 4 arquivos da RAM)."),
 "TCY": (0x40, "C", "Carrega uma constante em Y."),
 "YNEC": (0x50, "C", "Compara Y com uma constante; diferente → status 1."),
 "TCMIY": (0x60, "C", "Grava uma constante na RAM e incrementa Y."),
 "ALEC": (0x70, "C", "Testa se A ≤ constante."),
 "BR": (0x80, "W", "Desvia se status = 1."),
 "CALL": (0xC0, "W", "Chama sub-rotina se status = 1."),
}
AFFECTS_STATUS = set("A8AAC YNEA A10AAC A6AAC DAN KNEZ AMAAC MNEZ SAMAN IMAC ALEM DMAN IYC DYN CPAIZ TBIT1 YNEC ALEC".split())

def encode(mn, v=None):
    base, kind, _ = OPS[mn]
    return base | (0 if kind is None else rev4(v) if kind == "C" else rev2(v) if kind == "B" else v)

def decode(op):
    """opcode → (mnemonico, operando ou None)"""
    if op & 0x80: return ("CALL" if op & 0x40 else "BR", op & 0x3F)
    if op >> 4 == 1 or op & 0x40: return ({1: "LDP", 4: "TCY", 5: "YNEC", 6: "TCMIY", 7: "ALEC"}[op >> 4], rev4(op & 15))
    if op >> 4 == 3: return (("SBIT", "RBIT", "TBIT1", "LDX")[op >> 2 & 3], rev2(op & 3))
    return (_FIXED[op], None)
_FIXED = {b: m for m, (b, k, _) in OPS.items() if k is None}

# Microinstrucoes por instrucao (PRM Tab. 3-3). As fixas tem o proprio nome. tests/test_micro.py confere com o Verilog.
MICRO = {k: v.split() for k, v in {
 "ALEC": "CKP NATN CIN C8", "ALEM": "MTP NATN CIN C8", "AMAAC": "MTP ATN C8 AUTA", "A6AAC": "CKP ATN C8 AUTA", "A8AAC": "CKP ATN C8 AUTA", "A10AAC": "CKP ATN C8 AUTA",
 "CLA": "AUTA", "CPAIZ": "NATN CIN C8 AUTA", "DAN": "CKP ATN CIN C8 AUTA", "DMAN": "MTP 15TN C8 AUTA", "DYN": "YTP 15TN C8 AUTY", "IA": "ATN CIN AUTA", "IMAC": "MTP CIN C8 AUTA",
 "IYC": "YTP CIN C8 AUTY", "KNEZ": "CKP NE", "MNEZ": "MTP NE", "SAMAN": "MTP NATN CIN C8 AUTA", "TAM": "STO", "TAMIY": "STO YTP CIN AUTY", "TAMZA": "STO AUTA", "TAY": "ATN AUTY",
 "TBIT1": "CKP CKN MTP NE", "TCY": "CKP AUTY", "TCMIY": "CKM YTP CIN AUTY", "TKA": "CKP AUTA", "TMA": "MTP AUTA", "TMY": "MTP AUTY", "TYA": "YTP AUTA", "XMA": "MTP STO AUTA",
 "YNEA": "YTP ATN NE STSL", "YNEC": "YTP CKN NE"}.items()}
for _m in OPS: MICRO.setdefault(_m, [_m])
