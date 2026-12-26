// RAM 64x4, leitura assincrona. ram_all expoe tudo ao depurador sem interferir no nucleo.
module data_ram(input clk, we, input [5:0] addr, input [3:0] din, output [3:0] dout, output [255:0] ram_all);
  reg [255:0] m;
  initial m = 256'd0;                                   // estado inicial do FPGA; no original e' indefinido
  assign dout = m[{addr, 2'b00} +: 4];
  assign ram_all = m;
  always @(posedge clk) if (we) m[{addr, 2'b00} +: 4] <= din;
endmodule
