// Gera os pulsos do oscilador historico como clock enable. Nunca comuta o clock real.
module clock_controller(input clk, input [23:0] div, input ext_sel, ext_pin, output tick);
  reg [23:0] c=0; reg [2:0] e=0;
  wire t = c >= div;
  always @(posedge clk) begin c <= t ? 24'd0 : c+1'b1; e <= {e[1:0], ext_pin}; end
  assign tick = ext_sel ? (e[1] & ~e[2]) : t;
endmodule
