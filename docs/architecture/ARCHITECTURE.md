# Arquitetura

    navegador  <-- WebSocket (estado), HTTP + PIN (comandos) -->  backend/server.py
                                                                        |
                                             Link (serial, 1 Mbit/s)  ou  SimDevice (software)
                                                                        |
    FPGA:  uart -> debug_controller -> clock_controller -> tms1099_core <-> program_memory
                         |                                      |-> output_pla -> pinos
                         +-- trace_buffer (1024 x 160 bits) <---+

## Partes
| Pasta | Papel |
|---|---|
| `fpga/cores/tms1099` | Núcleo histórico, sem nada de depuração |
| `fpga/common` | UART, clock, traço, depurador: servem a outros núcleos |
| `fpga/boards` | Topo e pinagem. `board.json` é a fonte única; o `.cst` é gerado |
| `assembler/tms1000` | Tabela de instruções, montador e desmontador |
| `simulator` | Modelo de referência e o dispositivo simulado, com a mesma interface de `Link` |
| `backend`, `frontend` | Servidor e interface, sem dependência da internet |

## De onde vêm as animações
Cada evento do traço traz opcode, endereço, entradas da ALU, dado da RAM, registradores e saídas de uma instrução executada. O navegador deduz o caminho aceso pelo opcode e pelas microinstruções da PLA; os valores são os do evento. `tests/test_micro.py` confere a tabela de microinstruções com o Verilog.

Há três formas de observação, todas identificadas na tela:
1. **Passo a passo:** o núcleo para; nada se perde.
2. **Traço capturado:** 1024 instruções seguidas gravadas na velocidade real e lidas depois.
3. **Telemetria amostrada:** cerca de 20 quadros por segundo. A tela diz quantas instruções ficaram de fora.

## Lições e FPGA EDU
O conteúdo fica em `frontend/licoes-dados.js` e o motor em `frontend/licoes.js`. `scripts/exporta_fpga_edu.py <pasta>` copia as lições para o site estático, onde `edu/chip.js` faz o papel da placa e `edu/tema.css` aplica o tema claro. Edite sempre aqui e exporte de novo.

A RAM sobrevive ao reset, como no chip original; por isso cada lição começa com um programa curto que zera as 64 gavetas.

## Decisões
| Decisão | Motivo |
|---|---|
| Clock único de 27 MHz com habilitação | Evita clocks derivados; o oscilador histórico vira um pulso `osc_en` |
| Modelo de referência escrito pelas ações, não pelas microinstruções | Um erro comum aos dois ficaria escondido |
| Opcode da instrução separado do endereço do depurador | O depurador só ocupa a memória de programa durante leitura e escrita |
| PLA de saída regravável de 32 × 8 | O SE-1 usava uma PROM externa SN74188 do mesmo tamanho |
| Serial a 1 Mbit/s | Subiu de 112 para cerca de 660 leituras por segundo, sem erros |
| STEP sem repetição automática | Repetir um passo mudaria o estado |
| Entradas virtuais substituem os pinos dentro da FPGA | A web nunca aciona um pino de entrada, então não há conflito elétrico |
| Só SRAM | Exigência do projeto; desligar a placa desfaz tudo |
| Botão S4 e pino T9 sem uso | S4 reconfigura a FPGA na Dock 3714; T9 também alimenta o LED WS2812 |

## Acrescentar um núcleo
1. Crie `fpga/cores/<nome>` com as mesmas portas de depuração de `tms1099_core`.
2. Ajuste a largura do evento em `trace_buffer` e o número do núcleo na resposta IDENT.
3. Escreva `assembler/<familia>` e o modelo em `simulator`.
4. Descreva os blocos e fluxos em um arquivo como `frontend/die.js`.

O protocolo já informa o núcleo na identificação. O backend e o diagrama ainda supõem o TMS1099: essa escolha por núcleo não foi construída.
