# Validação

Resultados de 26/12/2026. "FPGA" quer dizer executado na placa.

| Teste | Onde | Resultado |
|---|---|---|
| `test_core.py` | RTL simulado | 240 programas × 1000 instruções iguais ao modelo; 256 de 256 opcodes |
| `mutation_core.py` | RTL simulado | 6 de 6 defeitos inseridos foram detectados |
| `test_asm_ti.py` | Montador | 53 instruções iguais às listagens impressas pela TI em 1975 |
| `test_micro.py` | Animação | Microinstruções das 31 instruções programáveis iguais às do Verilog |
| `test_system.py` | RTL simulado | Protocolo, passo, pulso, traço, breakpoints, INIT, PLA, CRC |
| `test_simdevice.py` | Simulador | Igual ao RTL em 1500 operações, com fases |
| `hw_test.py` | FPGA | 200 programas, 192.001 instruções, 256 opcodes, 0 repetições na serial |
| `test_experiments.py` | Simulador e FPGA | Os 12 experimentos, com entradas virtuais |
| `test_api.py` | Simulador e FPGA | PIN, CSRF, Host, entradas inválidas, carga e leitura de volta |
| `test_chip_js.py` | Chip em JavaScript | Igual ao simulador em 9000 operações e 15.756 eventos |
| `test_licoes.py` | FPGA e FPGA EDU | As 8 lições (51 telas) jogadas por inteiro; no FPGA EDU, também em tamanho de celular |
| `test_fases.py` | FPGA e FPGA EDU | As fases das unidades jogadas por inteiro, com erros de propósito; no FPGA EDU, também em dois tamanhos de celular |
| `test_ui.py` | Simulador e FPGA | 1.950 valores da tela iguais ao modelo; PIN, breakpoint, aviso de amostragem |

Clock medido na FPGA: 300,00 kHz, 50.000 instruções por segundo. Fmax da síntese: 115,26 MHz para 27 MHz necessários.

## Critérios de aceite
| Critério | Situação |
|---|---|
| Escrever, montar, transferir e executar na FPGA sem refazer o núcleo | Verificado |
| Estados reais e fluxo animado | Verificado |
| Passo, pulso, memória e registradores | Verificado |
| Experimentos repetíveis | Verificado com entradas virtuais |
| Acesso pelo iPhone | Confirmado pelo usuário no aparelho em 26/12/2026 |
| Acender LED | Confirmado pelo usuário em 26/12/2026 nos LEDs da Dock (experimento 7); falta um LED externo nos conectores |
| Ler botão físico | Confirmado pelo usuário em 26/12/2026 com os botões da Dock (experimento 7) |

## Teste físico dos botões e LEDs da Dock (feito em 26/12/2026)
1. Abra o experimento 7 e toque em *Pinos físicos* e depois *Preparar e executar*.
2. Aperte S0, S1, S2 e S3 na Dock, um por vez. Não use o S4.
3. Deve acender um LED da placa para cada botão, junto com o mesmo na tela.
4. Se um LED externo for usado: 330 Ω em série entre o pino e o LED, e o outro lado no GND.
