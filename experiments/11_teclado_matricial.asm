* Varre um teclado 4x4: linhas em R0-R3, colunas em K1-K8.
* Codigo da tecla (4 x linha + coluna) vai para O.
      PAGE 15
      LDX 3
VARRE TCY 0
LINHA SETR       energiza uma linha
      COMX       duas instrucoes para o sinal estabilizar
      COMX
      TKA        le as colunas
      RSTR
      ALEC 0     nenhuma tecla nesta linha?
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
C0    TDO        mostra o codigo
      BR VARRE
PROX  IYC
      YNEC 4
      BR LINHA
      BR VARRE
