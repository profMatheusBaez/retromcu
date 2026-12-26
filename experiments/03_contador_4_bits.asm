* Conta de 0 a 15 nas saidas O1, O2, O4 e O8.
      PAGE 15
      LDX 0
      TCY 0
      TCMIY 0    contador M(0,0) = 0
      TCY 0
      CLA
      YNEA       Y = A, entao SL = 0 (OSL apagado)
LACO  LDX 0
      TCY 0
      TMA
      TDO        mostra o contador
      IMAC       A = contador + 1
      TAM        guarda o novo valor
      CALLL ESPERA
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
