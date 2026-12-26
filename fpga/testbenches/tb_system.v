// Placa virtual: le quadros em hexadecimal no stdin, envia pela UART simulada e imprime os bytes recebidos.
`timescale 1ns/1ps
module tb_system;
  localparam D=4; reg clk=0; always #5 clk=~clk;
  reg rx=1; wire tx; reg [3:0] k=0; reg init=0; wire [12:0] r; wire [7:0] o; wire [4:0] raw; wire oe, ls, rn;
  retromcu_system #(.UART_DIV(D), .TIMEOUT(2000)) u(.clk(clk),.uart_rx(rx),.uart_tx(tx),.k_phys(k),.init_phys(init),.clk_ext(1'b0),.r_out(r),.o_out(o),.o_raw(raw),.oe(oe),.led_src(ls),.running(rn));
  wire [7:0] q; wire qv; uart_rx #(D) mon(.clk(clk),.rx(tx),.data(q),.valid(qv));
  integer c, i, idle; reg [7:0] b;
  always @(posedge clk) if (qv) begin $write("%02x", q); idle=0; end else idle=idle+1;
  task send(input [7:0] d); begin @(negedge clk) rx=0; repeat(D) @(negedge clk); for (i=0;i<8;i=i+1) begin rx=d[i]; repeat(D) @(negedge clk); end rx=1; repeat(D) @(negedge clk); end endtask
  initial begin repeat(10) @(negedge clk);
    forever begin c=$fgetc(32'h8000_0000);
      if (c==-1) $finish;
      else if (c=="K") begin c=$fscanf(32'h8000_0000,"%h",b); k=b[3:0]; init=b[4]; end
      else if (c=="W") begin c=$fscanf(32'h8000_0000,"%d",i); repeat(i) @(negedge clk); $write("\n"); $fflush; end
      else if (c=="S") begin c=$fscanf(32'h8000_0000,"%h",b); send(b); end
      else if (c=="G") begin idle=0; while (idle<200) @(negedge clk); $write("\n"); $fflush; end
    end end
endmodule
