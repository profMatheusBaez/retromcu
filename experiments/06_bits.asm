* Liga, desliga e testa bits de uma palavra da RAM.
      PAGE 15
      LDX 0
      TCY 0
      TCMIY 0    M(0,0) = 0000
      TCY 0
      SBIT 0     0001
      SBIT 3     1001
      SBIT 1     1011
      RBIT 0     1010
      TBIT1 3    o bit 3 esta' em 1?
      BR SIM
      BR FIM
SIM   TCY 3
      SETR       sim: liga R3
      TCY 0
      TBIT1 0    o bit 0 esta' em 1?
      BR FIM     nao desvia
      TCY 2
      SETR       bit 0 = 0: liga R2
FIM   BR FIM
