* Calculadora de um digito. Teclado 4x4 em R0-R3 / K. Display em O (PLA sete segmentos).
* Teclas: 0-9, A = mais, B = menos, C = limpa, F = igual. R4 = vai-um (soma maior que 9), R5 = negativo.
* RAM, arquivo 2: 0 tecla, 1 acumulado, 2 operacao, 3 atual, 4 resultado
      PAGE 15
INI   LDX 2
      TCY 1
      TCMIY 0    acumulado = 0
      TCMIY 10   operacao = mais
      TCMIY 0    atual = 0
      TCY 4
      RSTR
      TCY 5
      RSTR
      CLA
      YNEA       SL = 1: metade "sete segmentos" da PLA
      TDO        mostra 0
LACO  CALLL ESPERA   filtra o repique da tecla
      CALLL TECLA
      ALEC 9
      BR DIG
      ALEC 11
      BR OPER
      ALEC 12
      BR INI
      ALEC 14
      BR LACO    D e E nao fazem nada
OPER  BL CALC
DIG   TCY 3
      TAM        atual = digito
      TDO
      BR LACO

      PAGE 14
CALC  TCY 4
      RSTR
      TCY 5
      RSTR
      TCY 2
      TMA
      TCY 3
      ALEC 10    operacao = mais?
      BR SOMA
      TMA
      TCY 1
      SAMAN      acumulado - atual
      BR MOSTRA
      CPAIZ      deu negativo: mostra o modulo
      TCY 5
      SETR
      BR MOSTRA
SOMA  TMA
      TCY 1
      AMAAC      acumulado + atual
      BR VAIUM   passou de 15
      ALEC 9
      BR MOSTRA
VAIUM A6AAC      correcao BCD: soma - 10
      TCY 4
      SETR
MOSTRA TDO
      TCY 4
      TAM
      TCY 0
      TMA
      ALEC 14    a tecla era uma operacao?
      BR NOVAOP
      TCY 4      igual: o resultado vira o numero atual
      TMA
      TCY 3
      TAM
      TCY 1
      TCMIY 0
      TCMIY 10
      BL LACO
NOVAOP TCY 2
      TAM        guarda a operacao
      TCY 4
      TMA
      TCY 1
      TAM        acumulado = resultado
      TCY 3
      TCMIY 0
      BL LACO

* TECLA: espera soltar, espera apertar. Devolve o codigo em A e M(2,0), com X = 2.
      PAGE 1
TECLA LDX 3
SOLTA TCY 0
S1    SETR
      COMX
      COMX
      KNEZ
      BR AINDA
      RSTR
      IYC
      YNEC 4
      BR S1
      BR VARRE
AINDA RSTR
      BR SOLTA
VARRE TCY 0
LINHA SETR
      COMX
      COMX
      TKA
      RSTR
      ALEC 0
      BR PROX
      TAM        M(3,linha) = coluna (um bit ligado)
      TYA
      TCY 5
      TAM        M(3,5) = linha
      TMY
      TMA        recupera a coluna
      TCY 6
      TAM        M(3,6) = coluna
      TCY 5
      TMA
      AMAAC      2 x linha
      TAM
      AMAAC      4 x linha
      TCY 6
      TBIT1 1
      BR C1
      TBIT1 2
      BR C2
      TBIT1 3
      BR C3
      BR C0
C3    IA
C2    IA
C1    IA
C0    LDX 2
      TCY 0
      TAM
      RETN
PROX  IYC
      YNEC 4
      BR LINHA
      BR VARRE

* ESPERA: cerca de 0,17 s a 300 kHz. Usa A, Y e M(3,15); deixa X = 3.
      PAGE 0
ESPERA LDX 3
      TCY 15
      TYA
E2    TAM
      TYA
E1    DYN
      BR E1
      DAN
      BR E1
      DMAN
      BR E2
      RETN
