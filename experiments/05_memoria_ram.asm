* Preenche o arquivo 0 com 0..15 e copia para o arquivo 1.
      PAGE 15
      LDX 0
      TCY 0
ENCHE TYA
      TAM        M(0,Y) = Y
      IYC        status = 1 so' quando Y passa de 15 para 0
      BR COPIA
      BR ENCHE
COPIA LDX 0
      TMA        le M(0,Y)
      LDX 1
      TAM        grava em M(1,Y)
      IYC
      BR FIM
      BR COPIA
FIM   BR FIM
