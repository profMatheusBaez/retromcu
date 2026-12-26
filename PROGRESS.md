# Progresso
## 26/12/2026
- Fases 0 a 7 concluídas. Resultados em `docs/validation/VALIDATION.md`.
- Serviço `retromcu` do usuário instalado com início no boot, com autorização do dono.
- Monitor serial do FPGA Lab desligado: ele e o RetroMCU disputavam a mesma porta. Os arquivos dele não foram alterados.
- A SRAM da FPGA contém o RetroMCU. Flash e BL702 não foram tocados.

## Defeitos encontrados e corrigidos na integração
- A serial podia ser fechada no meio de uma leitura e gerar erro no servidor; agora a trava é a mesma.
- O aviso de breakpoint não aparecia quando o programa parava rápido demais para a tela ver o estado "rodando".
- Em alta velocidade, o diagrama misturava a instrução amostrada com registradores lidos um instante depois; agora vêm do mesmo evento.
- Tocar em uma entrada virtual logo após mudar o modo podia desfazer o modo.
- No celular, a página ficava mais larga que a tela.

- Durante a animação, a memória de programa mostrava o dado da busca anterior junto do endereço novo.

## Lições
- Oito lições integradoras no RetroMCU Studio e no módulo 16 do FPGA EDU.
- Unidade 1 (A receita), com cinco fases e cenas isométricas; cada troca de linha é um programa que roda no chip.
- Unidade 2 (Gavetas e conta): RAM, acumulador e ULA, com o desafio de somar três números.
- Unidade 3 (Não coube! e caminhos): carry, Status e salto. Unidade 4 (O ritmo): as seis batidas e o caminho da tecla ao visor.
- Corrigido: carregar um programa durante uma reconexão dava erro interno no servidor.
- Lições mais didáticas, a pedido do professor: ritmo calmo (com normal e rápido), uma frase por movimento, a peça só muda quando o número chega, "Ver de novo", "Adiantar", receita numerada e em português, explicação ao tocar em peças e linhas, cenas vistas de frente. Os códigos (TCMIY etc.) só aparecem para quem ligar a opção.
- Falta testar com alunos.

## Pendente
- Ligar um LED e um botão externos nos conectores J5, J6, J12 e J14.

## Teste físico
- 26/12/2026: o usuário apertou os botões da Dock e viu os LEDs acenderem (experimento 7).
- 26/12/2026: o usuário abriu o RetroMCU Studio no iPhone e funcionou.
