* Conta de 0 a F em um display de sete segmentos, pela PLA de saida.
* Requer a PLA "sete segmentos" e as saidas O em modo PLA.
      PAGE 15
      LDX 0
      TCY 0
      SETR       R0 habilita o digito
      TCMIY 0    contador
      CLA
      YNEA       Y = 1 e A = 0 sao diferentes: SL = 1 escolhe os segmentos
LACO  LDX 0
      TCY 0
      TMA
      TDO
      IMAC
      TAM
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
