// 1024 eventos de 160 bits em BSRAM. Modo 0: anel. Modo 1: captura unica, para ao encher.
module trace_buffer(input clk, clear, mode, ev, input [159:0] din, output reg [31:0] total, input [9:0] raddr, output reg [159:0] dout);
  reg [159:0] m [0:1023]; reg oneshot=0; initial total=0;
  wire we = ev & ~(oneshot & |total[31:10]);
  always @(posedge clk) begin
    if (we) m[total[9:0]] <= din;
    dout <= m[raddr];
    if (clear) begin total<=0; oneshot<=mode; end else if (we) total<=total+1'b1;
  end
endmodule
