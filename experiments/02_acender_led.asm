* Pisca a saida R0.
      PAGE 15
LACO  TCY 0      Y aponta para R0
      SETR       liga R0
      CALLL ESPERA
      TCY 0
      RSTR       desliga R0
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
