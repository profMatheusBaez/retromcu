"""Compara o assembler com o codigo objeto impresso pela TI (PRM p. 14-5, listagem de 24/11/1975).
Transcrito da imagem da pagina, nao do OCR. SCAN2, CLOK e NOK ficam em outras paginas da listagem: valores tirados do proprio codigo objeto."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from assembler.tms1000.asm import assemble, disassemble, to_ihex, from_ihex
from assembler.tms1000.isa import SEQ, decode, encode
SRC = """
ONE   EQU 0
CLK   EQU 1
NE    EQU 3
SCAN2 EQU 0x06
CLOK  EQU 0x24
NOK   EQU 0x38
      PAGE 0
LOCK  TKA        INPUT THE K INPUTS AND MASK OFF K8, THE CLOCK INPUT.
KIN   ALEC 7
      BR K1
      A8AAC
K1    RETN
      ALEC 0
      BR RESET
      BR LOCK
RESET TCY 6
RE1   RSTR
      DYN
      BR RE1
DISP  TCY 6
      BR SCAN2
SCAN1 TYA
      TCY 12
      TAMIY
*     M(0,13).
      TKA
      TBIT1 CLK
      BR CLOK
      CALL KIN
      ALEC 0
      BR NOK
"""
TI = """000 00001000|001 01111110|003 10001111|007 00000001|00F 00001111|01F 01110000|03F 10111101|03E 10000000|03D 01000110|03B 00001100|037 00101100|02F 10111011
01E 01000110|03C 10000110|039 00100011|033 01000011|027 00100000|00E 00001000|01D 00111010|03A 10100100|035 11000001|02B 01110000|016 10111000"""
def test_listing():
    r = assemble(SRC); assert r["ok"], r["errors"]
    want = [(int(a, 16), int(b, 2)) for a, b in (x.split() for x in TI.replace("\n", "|").split("|"))]
    got = [(i["addr"], i["code"]) for i in r["listing"]]
    assert got == want, [(g, w) for g, w in zip(got, want) if g != w]; return len(want)
# PRM p. 14-13, "PAGE NUMBER 7 CONTAINS 30 ROM INSTRUCTIONS". TRAC, CREG, BLANK e AABA ficam em outras paginas (valores do codigo objeto).
SRC7 = """
TRAC  EQU 0x180
CREG  EQU 0x3F7
BLANK EQU 0x3F3
AABA  EQU 0x140
      PAGE 7
MULT  CALLL TRAC
      TCMIY 6
      LDX 0
      CALLL CREG
ML2   LDX 1
      TCY 7
      TMY
      DMAN
      BR NOBR
      TCY 7
      DMAN
      BR ML1
      BL BLANK
ML1   TAM
      LDX 0
LSHFT CLA
LDATA TCY 0
L1    XMA
      IYC
      YNEC 7
      BR L1
      RETN
      BR ML2
NOBR  TAM
      CALLL AABA
      BR ML2
"""
TI7 = """000 00010110 001 11000000 003 01100110 007 00111100 00F 00011111 01F 11110111 03F 00111110 03E 01001110 03D 00100010 03B 00101010
037 10100001 02F 01001110 01E 00101010 03C 10100111 039 00011111 033 10110011 027 00000011 00E 00111100 01D 00101111 03A 01000000
035 00101110 02B 00101011 016 01011110 02C 10110101 018 00001111 030 10111111 021 00000011 002 00011010 005 11000000 00B 10111111"""
def test_listing7():
    r = assemble(SRC7); assert r["ok"], r["errors"]; w = TI7.split()
    want = [(0x1C0 | int(a, 16), int(b, 2)) for a, b in zip(w[::2], w[1::2])]; got = [(i["addr"], i["code"]) for i in r["listing"]]
    assert got == want, [(g, w) for g, w in zip(got, want) if g != w]; return len(want)
def test_roundtrip():
    assert sorted(SEQ) == list(range(64))
    for op in range(256): assert encode(*decode(op)) == op
    rom = bytes(range(256))*4; assert from_ihex(to_ihex(rom)) == rom
    src = "\n".join((f"  PAGE {i['addr']>>6}\n" if i["addr"] & 63 == 0 else "") + "  " + i["text"] for i in disassemble(rom))
    assert assemble(src)["rom"] == rom
def test_errors():
    for s, m in (("  TCY 16", "fora do intervalo"), ("  XYZ", "desconhecida"), ("  BR NADA", "não definido"), ("  LDX 4", "fora"), ("A TKA\nA TKA", "repetido"), ("  TCY", "falta"), ("  TKA\n"*65, "64 instru")):
        r = assemble(s); assert not r["ok"] and m in r["errors"][0]["message"], (s[:20], r["errors"])
    assert any("LDP" in w["message"] for w in assemble("  PAGE 15\n  BR F\n  PAGE 1\nF TKA")["warnings"])
    r = assemble("  PAGE 15\n  BL F\n  PAGE 1\nF TKA"); assert not r["warnings"] and r["rom"][0x3C0] == 0x18 and r["rom"][0x3C1] == 0x80
if __name__ == "__main__":
    print("listagem TI p.14-5:", test_listing(), "instrucoes identicas; p.14-13:", test_listing7()); test_roundtrip(); test_errors(); print("ida e volta, HEX e erros: ok")
