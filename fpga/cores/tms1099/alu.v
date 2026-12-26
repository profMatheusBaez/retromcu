// Somador/comparador de 4 bits (PRM 2-11). O status sai em 1 quando a microinstrucao nao o afeta.
module alu(input [3:0] p, n, input cin, ne, c8, output [3:0] sum, output carry, noteq, status);
  assign {carry, sum} = {1'b0, p} + {1'b0, n} + {4'b0, cin};
  assign noteq  = p != n;
  assign status = (~ne | noteq) & (~c8 | carry);
endmodule
