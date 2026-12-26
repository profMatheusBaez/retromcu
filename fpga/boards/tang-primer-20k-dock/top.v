// Tang Primer 20K Dock: liga retromcu_system aos pinos. Ver HARDWARE_SPEC.md.
module top #(parameter UART_DIV=234)(input clk, uart_rx, output uart_tx, input [3:0] k, input init, ext_clk, input [3:0] btn_n,
           output [12:0] r, output [7:0] o, output [5:0] led);
  wire [12:0] ro; wire [7:0] oo; wire [4:0] raw; wire oe, ls;
  retromcu_system #(.UART_DIV(UART_DIV)) u(.clk(clk), .uart_rx(uart_rx), .uart_tx(uart_tx), .k_phys(k | ~btn_n), .init_phys(init), .clk_ext(ext_clk),
    .r_out(ro), .o_out(oo), .o_raw(raw), .oe(oe), .led_src(ls), .running());
  assign r = oe ? ro : 13'bz;
  assign o = oe ? oo : 8'bz;
  assign led = ~(ls ? {1'b0, raw} : ro[5:0]);
endmodule
