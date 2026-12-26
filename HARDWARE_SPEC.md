# Especificação de hardware

## Medido nesta máquina (26/12/2026)
| Item | Valor |
|---|---|
| Computador | Raspberry Pi 5 Rev 1.1, 16 GB, Debian 13, kernel 6.18, aarch64 |
| Depurador | `0403:6010` SIPEED JTAG Debugger (BL702); if00 = JTAG, if01 = UART |
| FPGA por JTAG | idcode `0x81b`, GW2A-18(C) |
| Ferramentas | Yosys 0.52, nextpnr-himbaechel 0.11.1, Apicula (`~/fpga-tools/venv`), openFPGALoader 0.13.1, Icarus 12.0, Verilator 5.032 |

O fluxo aberto já havia sido validado nesta placa em `~/fpga-primer20k`, que **não é alterado** por este projeto.

## Pinagem (fonte: esquemáticos Sipeed Dock 3713 e 3714, SOM 3961)
PMOD da Dock: pinos 1–2 = 3V3, 3–4 = GND, 5–12 = sinais. Os números são os do esquemático, **não** os do padrão PMOD da Digilent.

| Sinal | Dir. | Conector.pino | FPGA | Banco |
|---|---|---|---|---|
| K1, K2, K4, K8 | entrada | J12.5, .6, .7, .8 | J14, J16, M14, M15 | 0,0,1,1 |
| INIT | entrada | J12.9 | T12 | 2 |
| Clock externo | entrada | J12.10 | R11 | 2 |
| R11, R12 | saída | J12.11, .12 | T11, P11 | 2 |
| R0–R7 | saída | J5.5–.12 | L9 N8 N9 N7 N6 D11 A11 B11 | 3,3,3,3,3,7,7,7 |
| O1 O2 O4 O8 OSL (SE-1) ou O0–O4 (PLA) | saída | J6.5–.9 | B12 C12 B13 A14 B14 | 7 |
| O5–O7 (só PLA) | saída | J6.10–.12 | A15 D14 E15 | 7,1,1 |
| R8, R9, R10 | saída | J14.5, .7, .8 | P9 T8 P8 | 3 |

Todos em LVCMOS33. K, INIT e clock externo têm *pull-down* interno, como no SE-1 (50 kΩ para VDD).

## Recursos da própria Dock (sem fiação)
- LEDs 0–5 (C13 A13 N16 N14 L14 L16, ativos em 0): espelham R0–R5 ou O, configurável.
- Botões S0–S3 (T10 3,3 V; T3, T2, D7 1,5 V; ativos em 0) = K1, K2, K4, K8, unidos por OU ao PMOD.

## Restrições elétricas
- **Máximo de 3,3 V.** Nunca ligar 5 V nem os −15 V do circuito original.
- LED externo: resistor em série de 330 Ω ou mais. Cargas maiores: transistor ou driver.
- Nunca ligar duas saídas entre si nem uma saída a 3V3/GND.
- J5 e J6 são compartilhados com o LCD, J12 com a câmera e J14 com a matriz de microfones: esses módulos devem estar **desconectados**.
- Bancos 0, 1 e 7: 3,3 V por resistores de 0 Ω na placa core (R5, R9 no esquemático). Se foram trocados, a tensão muda.

## Pinos evitados de propósito
- **C7:** botão S4 até a Dock 3713, chave DIP na 3714. Na 3714 o S4 reconfigura a FPGA (e apaga a SRAM). A revisão desta placa não é detectável por USB.
- **T9 (J14.6):** também alimenta o WS2812.
- DDR3, HDMI, Ethernet, USB PHY, JTAG e Flash.
