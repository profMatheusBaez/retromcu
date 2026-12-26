# RetroMCU: Living Silicon Lab

O TI TMS1099 SE-1 (família TMS1000, 1974) recriado em Verilog na FPGA de uma Sipeed Tang Primer 20K Dock, com um laboratório web servido pelo Raspberry Pi: o **RetroMCU Studio**.

![Bancada: a FPGA somando 9 + 6 na instrução AMAAC, com os barramentos acesos](docs/img/bancada.png)

*Bancada: a FPGA real executa `AMAAC` (9 + 6 = 15) e a tela acende o caminho dos dados.*

| Editor e montador | Analisador lógico |
|---|---|
| ![Editor Assembly com o programa de aritmética](docs/img/editor.png) | ![Formas de onda de 1024 instruções capturadas na FPGA](docs/img/analisador.png) |

<img src="docs/img/celular.png" width="300" alt="Calculadora no celular: teclado virtual e display de sete segmentos mostrando 7">

*No celular: a calculadora do experimento 12, com teclado e display na tela e o programa rodando na FPGA.*

## Lições: como o chip funciona
[![Lição no FPGA EDU: o 3 sai da gaveta, o 5 sai do acumulador, e os dois chegam à ULA](docs/img/licoes.png)](https://profmatheusbaez.github.io/fpga-edu/chip/)

Oito lições interativas usam uma calculadora de bolso para explicar programa, memória, conta, carry, decisão e clock. Quatro unidades de cinco fases vão além: o aluno conduz o chip, prevê resultados e conserta receitas com defeito. Há duas formas de fazer:
- **No navegador, sem placa:** [módulo 16 do FPGA EDU](https://profmatheusbaez.github.io/fpga-edu/chip/).
- **Na FPGA real:** área *Lições* do RetroMCU Studio.

Quer aprender eletrônica digital do zero antes? O [FPGA EDU](https://profmatheusbaez.github.io/fpga-edu/) começa pelo bit, com a mesma placa.

## Usar
1. No iPhone ou computador, na mesma rede, abra `http://<nome-do-raspberry>.local:8100`.
2. Ao primeiro comando, digite o PIN. No Raspberry: `cat ~/retromcu/data/pin`.
3. Em **Placa**, toque em *Conectar à FPGA*. Se a placa foi desligada, toque antes em *Gravar RetroMCU na SRAM*.
4. Em **Experimentos**, abra um e toque em *Preparar e ver no chip*.
5. Em **Bancada**, use *Instrução* (um ciclo) ou *Pulso* (uma fase do oscilador). Toque nos blocos para ver o que fazem.

O selo no topo diz de onde vêm os dados: *FPGA real* ou *Simulação*. Os dois modos nunca se misturam.

## Instalar e iniciar
- `scripts/install.sh`: cria o ambiente Python local, sem sudo. É a única etapa que usa a internet.
- `scripts/start.sh`: inicia em primeiro plano. Não use junto com o serviço.
- `scripts/service.sh install` ou `remove`: serviço systemd do usuário.
- Bitstream pronto, só para a Tang Primer 20K (GW2A-18C) com a Dock. Na pasta do projeto:

```
mkdir -p build && cd build
curl -LO https://github.com/profMatheusBaez/retromcu/releases/latest/download/retromcu.fs
curl -LO https://github.com/profMatheusBaez/retromcu/releases/latest/download/retromcu.fs.sha256
sha256sum -c retromcu.fs.sha256
```

- `scripts/build.sh 27`: refaz o bitstream (cerca de 1,5 min). Copie `build/fpga-27/retromcu.fs` para `build/retromcu.fs`.
- `scripts/program.sh`: grava a SRAM pela linha de comando.
- `scripts/test.sh` e `scripts/test.sh hw`: testes sem a placa e com a placa.

## Segurança
- Só endereços privados são atendidos; não abra a porta 8100 no roteador.
- Ver é livre na rede local e no Tailscale (100.64.0.0/10); controlar exige PIN. Na rede local o tráfego é HTTP sem criptografia: use em rede confiável. Não ative o Tailscale Funnel.
- O navegador só escolhe comandos de uma lista fixa. A gravação usa um único arquivo fixo e só a SRAM.
- **Nos pinos, no máximo 3,3 V**, com 330 Ω em série em cada LED. Detalhes em `HARDWARE_SPEC.md`.

## Recuperação
| Sintoma | O que fazer |
|---|---|
| "A placa não respondeu" | Em Placa, *Gravar RetroMCU na SRAM* |
| "Serial em uso" | Outro programa abriu a porta. No FPGA Lab, desligue o monitor serial na página dele |
| Quero o circuito anterior da placa | Desligue e ligue a placa: a SRAM se apaga e a Flash, que não foi alterada, volta a valer |
| A página não abre | `systemctl --user status retromcu`; depois `systemctl --user restart retromcu` |
| Esqueci ou quero trocar o PIN | Edite `data/pin`, apague `data/secret` e reinicie o serviço |
| Programa excluído por engano | Está em `data/trash/` |

## Ainda não implementado
- Memória de programa externa de verdade (no SE-1 ela ficava fora do chip; aqui é um bloco da FPGA).
- Modo de teste do chip com K diferente de 0 durante o INIT: as fontes não o descrevem.
- Editar registradores ou RAM pelo navegador.
- Aviso quando a PLA de saída passa de 20 termos, o limite do TMS1000 com máscara.
- Outros núcleos (TMS1100, 8048, 8051, 68HC11, PIC16C54, AVR). O caminho está em `docs/architecture/ARCHITECTURE.md`.

Situação e testes: `PROGRESS.md` e `docs/validation/VALIDATION.md`.

## Licença
MIT, em `LICENSE`. Incluem licença própria: CodeMirror (`frontend/vendor/codemirror/LICENSE`) e as fontes B612 (`frontend/vendor/fonts/`). TMS1000 e TMS1099 são produtos históricos da Texas Instruments; este projeto não tem ligação com a empresa.
