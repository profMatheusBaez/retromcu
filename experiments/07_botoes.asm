* Cada botao (K1, K2, K4, K8) controla uma saida (R0 a R3).
      PAGE 15
      LDX 0
LACO  TCY 15
      TKA
      TAM        guarda os botoes em M(0,15)
      TBIT1 0
      BR LIGA0
      TCY 0
      RSTR
      BR BOT1
LIGA0 TCY 0
      SETR
BOT1  TCY 15
      TBIT1 1
      BR LIGA1
      TCY 1
      RSTR
      BR BOT2
LIGA1 TCY 1
      SETR
BOT2  TCY 15
      TBIT1 2
      BR LIGA2
      TCY 2
      RSTR
      BR BOT3
LIGA2 TCY 2
      SETR
BOT3  TCY 15
      TBIT1 3
      BR LIGA3
      TCY 3
      RSTR
      BR LACO
LIGA3 TCY 3
      SETR
      BR LACO
