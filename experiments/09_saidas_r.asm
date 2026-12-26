* Ponto de luz que corre de R0 a R10.
      PAGE 15
      LDX 0
      TCY 0
      TCMIY 0    posicao em M(0,0)
LACO  LDX 0
      TCY 0
      TMY        Y = posicao
      SETR
      CALLL ESPERA
      LDX 0
      TCY 0
      TMY
      RSTR
      TYA
      IA
      TCY 0
      TAM        posicao = posicao + 1
      ALEC 10    ainda e' uma saida valida?
      BR LACO
      TCMIY 0    volta para R0
      BR LACO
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
