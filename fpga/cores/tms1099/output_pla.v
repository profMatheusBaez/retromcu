// Decodificador das saidas O, regravavel: tabela 32x8, como a PROM SN74188 da Fig. 10 do DM.
module output_pla(input clk, we, input [4:0] waddr, input [7:0] wdata, input [4:0] raddr, output [7:0] rdata,
                  input [4:0] o, output [7:0] out);
  reg [7:0] t [0:31];
  integer i; initial for (i=0; i<32; i=i+1) t[i] = i[7:0];
  always @(posedge clk) if (we) t[waddr] <= wdata;
  assign rdata = t[raddr];
  assign out = t[o];
endmodule
