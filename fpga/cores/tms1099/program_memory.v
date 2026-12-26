// Memoria de programa 1024x8 (BSRAM), leitura sincrona. O depurador so' tem acesso com o nucleo parado.
module program_memory(input clk, input dbg_sel, dbg_we, input [9:0] dbg_addr, input [7:0] dbg_wdata,
                      input [9:0] core_addr, output reg [7:0] data);
  reg [7:0] m [0:1023];
  wire [9:0] a = dbg_sel ? dbg_addr : core_addr;
  always @(posedge clk) if (dbg_sel & dbg_we) m[a] <= dbg_wdata; else data <= m[a];
endmodule
