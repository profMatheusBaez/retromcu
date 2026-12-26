# Protocolo de depuração RetroMCU v1

Pergunta e resposta, iniciado sempre pelo Raspberry. UART 8N1. O núcleo nunca espera a serial.

    pedido:   A5  seq  cmd       len  payload[len]  crcH crcL
    resposta: 5A  seq  cmd|80  status  len  payload[len]  crcH crcL

CRC-16/CCITT (polinômio 1021, início FFFF) sobre tudo após o byte de início. O FPGA descarta um quadro incompleto após 20 ms sem bytes.
Status: 0 ok · 1 CRC · 2 comando desconhecido · 3 exige núcleo parado · 4 tamanho inválido. Inteiros em big-endian.

| Cmd | Nome | Payload | Resposta |
|---|---|---|---|
| 01 | ID | – | `"RMCU"`, versão do protocolo, id do núcleo (10 = família TMS1000), versão do núcleo, log2 da profundidade do traço |
| 02 | RUN | – | – |
| 03 | PAUSE | – | para no fim da instrução corrente |
| 04 | RESET | – | equivale à energização: PC=0, PA=PB=15, O=R=0; fica parado. A, X, Y e RAM preservados |
| 05 | STEP | n(2) | n instruções (exige parado) |
| 06 | MICROSTEP | n(1) | n pulsos do oscilador (exige parado) |
| 07 | SETDIV | div(3) | f_osc = 27 MHz / (div+1) |
| 08 | CONFIG | flags(1) virt(1) [matriz(2)] | flags: b0 K virtual, b1 clock externo, b2 PLA nas saídas O, b3 LEDs mostram O, b4 saídas habilitadas, b5 R11/R12; virt: b3–0 K, b4 INIT; matriz: teclado virtual 4×4, bit 4·linha+coluna liga K(coluna) enquanto R(linha)=1 |
| 10 | SNAPSHOT | – | 70 bytes, congelados no mesmo ciclo de clock |
| 11 | READ_PROG | end(2) n(1) | n bytes (exige parado) |
| 12 | WRITE_PROG | end(2) dados(1–64) | exige parado |
| 13 | WRITE_OPLA | end(1) dados(1–32) | exige parado |
| 14 | READ_OPLA | end(1) n(1) | n bytes |
| 16 | READ_TRACE | índice(2) n(1..12) | n eventos de 20 bytes |
| 17 | TRACE_CTRL | modo(1) | 0 = anel (últimos 1024); 1 = captura única (1024 e para). Zera o contador |
| 18 | BREAKPOINT | slot(1) tipo(1) valor(2) | tipo: 0 desliga, 1 endereço, 2 opcode, 3 A, 4 Y, 5 status |

## Evento de traço (20 bytes) = bytes 0–19 do SNAPSHOT
| Byte | Conteúdo |
|---|---|
| 0–3 | número do ciclo de instrução |
| 4 | IR · 5–6: endereço do IR (10 bits), PC (6) |
| 7 | PA, PB · 8: CL, S, SR(6) · 9: A, Y · 10: SL, CIN, endereço da RAM(6) |
| 11 | P, N (entradas da ALU) · 12: K amostrado, dado lido da RAM · 13: dado escrito(4), WE, 0, X(2) |
| 14 | registrador O (5) · 15–16: R (13) · 17: saída da PLA (8) · 18: K físico · 19: reservado |

O evento é gravado no pulso T4: IR ainda é a instrução que acabou de executar e PC já é o endereço da próxima busca.

## SNAPSHOT, bytes 20–69
20: rodando, motivo da parada(3: 0 comando, 1 breakpoint, 2 reset, 3 passo), IR válido, fase(3) · 21: flags · 22: virt · 23: INIT físico, clock externo, núcleo em reset, 0, K físico ·
24: barramento I · 25–27: div · 28–31: total de eventos do traço · 32–35: pulsos do oscilador · 36: quadros com erro · 37: slot do breakpoint · 38–69: RAM, 2 palavras por byte (palavra par no nibble baixo).

## Três formas de observar
- **Telemetria amostrada:** SNAPSHOT periódico; entre duas amostras houve instruções não vistas. O contador de ciclos diz quantas.
- **Traço capturado:** até 1024 instruções consecutivas em velocidade plena. Cada evento leva seu número; lacunas são detectáveis.
- **Passo a passo:** STEP/MICROSTEP, sem perda.
