module uart_tx #(parameter DIV=234)(input clk, start, input [7:0] data, output reg tx, output busy);
  reg [15:0] cnt=0; reg [3:0] n=0; reg [8:0] sh=9'h1ff; initial tx=1;
  assign busy = n!=0;
  always @(posedge clk)
    if (!busy) begin if (start) begin tx<=0; sh<={1'b1,data}; n<=4'd10; cnt<=DIV-1; end end
    else if (cnt!=0) cnt<=cnt-1'b1;
    else begin tx<=sh[0]; sh<={1'b1,sh[8:1]}; n<=n-1'b1; cnt<=DIV-1; end
endmodule
