// Nucleo + memorias + depurador, sem nada especifico de placa.
module retromcu_system #(parameter UART_DIV=234, TIMEOUT=540000)(
  input clk, uart_rx, output uart_tx, input [3:0] k_phys, input init_phys, clk_ext,
  output [12:0] r_out, output [7:0] o_out, output [4:0] o_raw, output oe, led_src, running);
  wire [7:0] rxd, txd, flags, virt, I, opla_q, opla_out, opla_wd, pwd; wire [15:0] mtx; wire rxv, txs, txb, tick, osc_en, por, psel, pwe, owe, tclr, tmode; wire [23:0] div;
  wire [9:0] prog_addr, paddr, taddr, ia; wire [4:0] oaddr, o; wire [31:0] ttotal; wire [159:0] tdata; wire [255:0] ram; wire [12:0] r;
  wire [2:0] phase; wire [7:0] ir; wire iv, s, sl, cl, cin, we, rst; wire [5:0] pc, sr, mar; wire [3:0] pa, pb, a, y, p, n, kk, mrd, mwr; wire [1:0] x;
  reg [3:0] k1=0, k2=0; reg [1:0] in=0; reg [2:0] ex=0; reg [31:0] cyc=0;
  always @(posedge clk) begin k1<=k_phys; k2<=k1; in<={in[0],init_phys}; ex<={ex[1:0],clk_ext}; end
  // Teclado matricial virtual: a tecla (linha i, coluna j) liga Kj enquanto Ri estiver em 1, como um contato real.
  wire [3:0] kv = virt[3:0] | ({4{r[0]}} & mtx[3:0]) | ({4{r[1]}} & mtx[7:4]) | ({4{r[2]}} & mtx[11:8]) | ({4{r[3]}} & mtx[15:12]);
  uart_rx #(UART_DIV) u_rx(.clk(clk), .rx(uart_rx), .data(rxd), .valid(rxv));
  uart_tx #(UART_DIV) u_tx(.clk(clk), .start(txs), .data(txd), .tx(uart_tx), .busy(txb));
  clock_controller u_clk(.clk(clk), .div(div), .ext_sel(flags[1]), .ext_pin(ex[0]), .tick(tick));
  tms1099_core u_core(.clk(clk), .por(por), .osc_en(osc_en), .init(flags[0] ? virt[4] : in[1]), .k(flags[0] ? kv : k2),
    .prog_addr(prog_addr), .prog_data(I), .r(r), .o(o), .dbg_phase(phase), .dbg_ir(ir), .dbg_ir_addr(ia), .dbg_ir_valid(iv), .dbg_pc(pc), .dbg_sr(sr),
    .dbg_pa(pa), .dbg_pb(pb), .dbg_a(a), .dbg_y(y), .dbg_x(x), .dbg_s(s), .dbg_sl(sl), .dbg_cl(cl), .dbg_p(p), .dbg_n(n), .dbg_k(kk), .dbg_mrd(mrd), .dbg_mwr(mwr),
    .dbg_cin(cin), .dbg_we(we), .dbg_sum(), .dbg_carry(), .dbg_noteq(), .dbg_mar(mar), .dbg_mi(), .dbg_reset(rst), .dbg_ram(ram));
  program_memory u_prog(.clk(clk), .dbg_sel(psel), .dbg_we(pwe), .dbg_addr(paddr), .dbg_wdata(pwd), .core_addr(prog_addr), .data(I));
  output_pla u_opla(.clk(clk), .we(owe), .waddr(oaddr), .wdata(opla_wd), .raddr(oaddr), .rdata(opla_q), .o(o), .out(opla_out));
  always @(posedge clk) if (por) cyc<=0; else if (osc_en && phase==3'd5) cyc<=cyc+1'b1;
  wire [159:0] state = {cyc, ir, ia, pc, pa, pb, cl, s, sr, a, y, sl, cin, mar, p, n, kk, mrd, mwr, we, 1'b0, x, 3'd0, o, 3'd0, r, opla_out, 4'd0, k2, 8'd0};
  trace_buffer u_trace(.clk(clk), .clear(tclr), .mode(tmode), .ev(osc_en & iv & phase==3'd4), .din(state), .total(ttotal), .raddr(taddr), .dout(tdata));
  debug_controller #(.TIMEOUT(TIMEOUT)) u_dbg(.clk(clk), .rx_data(rxd), .rx_valid(rxv), .tx_data(txd), .tx_start(txs), .tx_busy(txb), .tick(tick), .osc_en(osc_en),
    .core_por(por), .div(div), .flags(flags), .virt(virt), .matrix(mtx), .phase(phase), .ir_valid(iv), .ir(ir), .ir_addr(ia), .a(a), .y(y), .s(s), .state(state), .ram(ram),
    .phys({in[1], ex[1], rst, 1'b0, k2}), .rom_bus(I), .prog_sel(psel), .prog_we(pwe), .prog_addr(paddr), .prog_wdata(pwd), .prog_rdata(I),
    .opla_we(owe), .opla_addr(oaddr), .opla_wdata(opla_wd), .opla_rdata(opla_q), .trace_clear(tclr), .trace_mode(tmode), .trace_total(ttotal), .trace_addr(taddr), .trace_data(tdata));
  assign r_out = {r[12:11] & {2{flags[5]}}, r[10:0]};
  assign o_raw = o;
  assign o_out = flags[2] ? opla_out : {3'd0, o};
  assign oe = flags[4]; assign led_src = flags[3]; assign running = osc_en;
endmodule
