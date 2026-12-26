// Proximo estado do PC: registrador de deslocamento de 6 bits (PRM 2-2, p. 14-5).
module program_counter(input [5:0] pc, output [5:0] next);
  wire fb = (pc == 6'h1f) ? 1'b1 : (pc == 6'h3f) ? 1'b0 : ~(pc[5] ^ pc[4]);
  assign next = {pc[4:0], fb};
endmodule
