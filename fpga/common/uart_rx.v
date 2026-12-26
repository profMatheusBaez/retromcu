module uart_rx #(parameter DIV=234)(input clk, rx, output reg [7:0] data, output reg valid);
  reg [2:0] s=3'b111; reg [15:0] cnt=0; reg [3:0] n=0; reg active=0;
  initial begin valid=0; data=0; end
  always @(posedge clk) begin
    s <= {s[1:0], rx}; valid <= 0;
    if (!active) begin if (!s[2]) begin active<=1; cnt<=DIV/2-1; n<=0; end end
    else if (cnt!=0) cnt<=cnt-1'b1;
    else begin
      cnt<=DIV-1; n<=n+1'b1;
      if (n==0) begin if (s[2]) active<=0; end
      else if (n<=8) data<={s[2],data[7:1]};
      else begin active<=0; valid<=s[2]; end
    end
  end
endmodule
