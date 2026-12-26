# Especificação histórica — TMS1099 JL / SE-1

Escrita **antes** do RTL. Cada afirmação cita a fonte: **PRM** = *TMS1000 Series Programmer's Reference Manual* (CM122-1, 1975);
**DM** = *TMS 1000 Series Data Manual*, dez/1976. `[DECISÃO]` marca o que as fontes não definem e foi escolhido por nós.

## 1. O que é o SE-1
O TMS1099 JL (SE-1, *System Evaluator*) é um TMS1000/1200 sem ROM interna: envia o endereço (PC0–PC5, PA0–PA3), lê 8 bits de
instrução (I0–I7) de memória externa e é "functionally identical to the TMS 1000/1200" (DM §6.1, Tab. 4).

| | TMS1000 | TMS1200 | SE-1 (TMS1099) |
|---|---|---|---|
| Programa | 1024×8 ROM de máscara | igual | 1024×8 **externa** |
| RAM | 64×4 | igual | igual |
| Saídas R | 11 (R0–R10) | 13 (R0–R12) | 13 |
| Saídas O | 8, via PLA de máscara (20 termos) | igual | 5 diretas: O1, O2, O4, O8, OSL; decodificação em PROM externa SN74188 32×8 (DM §6.2, Fig. 10) |
| Encapsulamento | 28 pinos | 40 pinos | 64 pinos |

## 2. Registradores (PRM Tab. 2-1.1)
A(4), X(2), Y(4), PC(6), PA(4), PB(4), SR(6), CL(1, trava de chamada), S(1, status), SL(1, trava de status), O(5 = SL,A), R(13×1).

**Numeração de bits:** a TI chama o MSB da instrução de I(0) e o LSB de I(7). O campo C (4 bits) é gravado **invertido**: I(7) é o MSB da
constante. O campo B (2 bits) também: I(7) é o MSB (PRM §4-1.3). Ex.: `TCY 8` = `0100 0001`.

## 3. Endereçamento de programa
- 16 páginas × 64 palavras. O PC é um **registrador de deslocamento**, não um somador. Regra:
  `PC' = {PC[4:0], b}`, com `b = ~(PC[5]^PC[4])`, exceto `b=1` em PC=1F e `b=0` em PC=3F, para incluir os 64 estados.
- Sequência: `00 01 03 07 0F 1F 3F 3E 3D 3B 37 2F 1E 3C 39 33 27 0E 1D 3A 35 2B 16 …` — confirmada pela coluna AD da listagem original
  do assembler da TI (PRM p. 14-5). Após a 64ª palavra volta a 00 **na mesma página**.
- BR com S=1: PC←W; se CL=0, PA←PB. S=0: segue adiante. Em ambos S←1 (PRM §4-12.1).
- CALL com S=1, CL=0: SR←PC+1, PA↔PB, PC←W, CL←1. Com CL=1: PC←W e PB←PA (a página de retorno é perdida; PRM §2-4).
- RETN: PA←PB sempre; se CL=1, PC←SR e CL←0 (PRM §4-12.3).
- LDP C: PB←C.

## 4. Conjunto de instruções (43; PRM Tab. 3-4)
| Hex | Mnemônico | Ação | Status |
|---|---|---|---|
| 00 | COMX | X←~X | 1 |
| 01 / 05 / 06 | A8AAC / A10AAC / A6AAC | A←A+8 / 10 / 6 | carry |
| 02 | YNEA | testa Y≠A; SL←S | ≠ |
| 03 / 04 | TAM / TAMZA | M←A / M←A, A←0 | 1 |
| 07 | DAN | A←A−1 | carry (não emprestou) |
| 08 / 09 | TKA / KNEZ | A←K / testa K≠0 | 1 / ≠ |
| 0A / 0B | TDO / CLO | O←{SL,A} / O←0 | 1 |
| 0C / 0D | RSTR / SETR | R(Y)←0 / 1, para Y≤12 | 1 |
| 0E | IA | A←A+1 (**não** afeta status) | 1 |
| 0F | RETN | ver §3 | 1 |
| 1C | LDP C | PB←C | 1 |
| 20 | TAMIY | M←A, Y←Y+1 | 1 |
| 21 / 22 | TMA / TMY | A←M / Y←M | 1 |
| 23 / 24 | TYA / TAY | A←Y / Y←A | 1 |
| 25 / 27 | AMAAC / SAMAN | A←M+A / A←M−A | carry |
| 26 | MNEZ | testa M≠0 | ≠ |
| 28 / 2A | IMAC / DMAN | A←M+1 / A←M−1 (M **não** muda) | carry |
| 29 | ALEM | testa A≤M | carry |
| 2B / 2C | IYC / DYN | Y←Y+1 / Y−1 | carry |
| 2D | CPAIZ | A←−A | carry (A era 0) |
| 2E / 2F | XMA / CLA | A↔M / A←0 | 1 |
| 30–33 / 34–37 | SBIT / RBIT B | bit B de M ←1 / 0 | 1 |
| 38–3B | TBIT1 B | testa bit = 1 | ≠ |
| 3C–3F | LDX B | X←B | 1 |
| 4C | TCY C | Y←C | 1 |
| 5C | YNEC C | testa Y≠C | ≠ |
| 6C | TCMIY C | M←C, Y←Y+1 | 1 |
| 7C | ALEC C | testa A≤C | carry |
| 80–BF / C0–FF | BR / CALL W | ver §3 | 1 |

S=0 dura só o ciclo seguinte. Os 256 opcodes são definidos; não há opcode ilegal.

## 5. PLA de instruções e ALU
12 microinstruções fixas (BR CALL RETN LDP LDX COMX TDO CLO SETR RSTR SBIT RBIT) e 16 programáveis (CKP YTP MTP / ATN NATN MTN 15TN CKN /
CIN NE C8 / STO CKM / AUTA AUTY STSL), em 30 termos (PRM Fig. 2-17.2, Tab. 3-3). Entradas múltiplas de um mux são unidas por **OU**; mux sem
seleção vale 0. Soma = P+N+CIN. O barramento CKI (Tab. 2-7.1) entrega: constante em 00–07 e 40–7F, K em 08–0F, zero em 20–2F, máscara de bit em 30–3F.

## 6. Temporização (DM §2.8, §4.7)
6 pulsos do oscilador por ciclo de instrução; toda instrução executa em 1 ciclo. Oscilador de 100–400 kHz (300 kHz típico → 20 µs por instrução).
**Sobreposição:** a execução da instrução N ocupa o mesmo ciclo que a busca da N+1.

| Pulso | Execução (N) | Busca (N+1) |
|---|---|---|
| T0 | BR/CALL/RETN; lê RAM; entradas da ALU; K válido; RSTR | endereço da ROM |
| T1 | ALU propaga | endereço da ROM |
| T2 (φ5) | escreve RAM | acesso |
| T3 (φ2) | armazena A/Y/S/SL, X, PB; SETR; TDO/CLO | captura do opcode |
| T4 (φ2) | — | PC avança; endereço da RAM; IR carregado |
| T5 | — | decodificação |

O diagrama do DM define janelas, não bordas exatas. `[DECISÃO]` Cada pulso é um passo síncrono, com BR/CALL em T0 (a janela da TI vai de T5 a T0).

## 7. Reset (PRM §2-19, §2-20)
INIT em nível alto por ≥6 ciclos de instrução: PC=0, **PA=PB=15**, CL=0, O=0, R=0. A, X, Y, S, SL e RAM **não** são iniciados: o programa deve fazê-lo.
O manual exige K=0 e R10 baixo durante o INIT; as fontes não descrevem o comportamento fora disso, e ele não é emulado.
`[DECISÃO]` No FPGA os registradores não iniciados e a RAM valem 0 ao configurar o bitstream; um INIT posterior os preserva, como no original.
`[DECISÃO]` S=1 no primeiro ciclo após o reset.

## 8. Diferenças assumidas
- Níveis elétricos: PMOS de −15 V no original; LVCMOS 3,3 V aqui. A equivalência é lógica.
- O oscilador é um *clock enable* derivado de 27 MHz; pode ir além dos 400 kHz históricos (a interface avisa).
- Memória de programa em BSRAM do FPGA, ligada ao núcleo pela mesma interface PC/PA → I do SE-1.
- Modo TMS1000/1200: a PLA de saída usa uma tabela 32×8, como a SN74188 da Fig. 10. O limite de 20 termos do chip de máscara não é imposto.

## 9. Critérios de compatibilidade
1. Decodificação do RTL (microinstruções) idêntica ao modelo Python (ações da Tab. 3-4), nos 256 opcodes e em programas aleatórios.
2. Assembler reproduz o código objeto da listagem da TI (PRM cap. 14).
3. Sequência do PC cobre 64 estados distintos e bate com a listagem.
4. O mesmo programa dá o mesmo traço no FPGA real e no modelo.
