* Soma, subtracao, carry e complemento. Resultados no arquivo 0 da RAM.
      PAGE 15
      LDX 0
      TCY 0
      TCMIY 9    M(0,0) = 9
      TCMIY 6    M(0,1) = 6
      TCY 0
      TMA
      TCY 1
      AMAAC      A = 9 + 6 = 15, sem carry
      TCY 2
      TAM        M(0,2) = 15
      TCY 1
      TMA
      TCY 0
      SAMAN      A = 9 - 6 = 3
      TCY 3
      TAM        M(0,3) = 3
      CPAIZ      A = -3 = 13
      TCY 4
      TAM        M(0,4) = 13
      TCY 0
      TMA
      A8AAC      9 + 8 = 17: A = 1 e carry
      BR CARRY
      BR FIM
CARRY TCY 5
      TAM        M(0,5) = 1
      IYC        Y = 6
      TCMIY 1    M(0,6) = 1 marca que houve carry
FIM   BR FIM
