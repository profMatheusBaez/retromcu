// Barramento CKI: constante, entradas K ou mascara de bit (PRM Tab. 2-7.1).
module cki_logic(input [7:0] ir, input [3:0] k, output reg [3:0] cki);
  wire [3:0] c = {ir[0], ir[1], ir[2], ir[3]};          // campo C gravado invertido
  wire [1:0] b = {ir[0], ir[1]};                        // campo B gravado invertido
  always @* casez (ir)
    8'b00000???: cki = c;
    8'b00001???: cki = k;
    8'b0011????: cki = ~(4'b0001 << b);
    8'b01??????: cki = c;
    default:     cki = 4'h0;
  endcase
endmodule
