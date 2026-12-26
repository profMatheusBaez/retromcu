// Executa build/prog.hex com K por ciclo (build/k.hex) e imprime o estado ao fim de cada ciclo de instrucao.
`timescale 1ns/1ps
module tb_core;
  reg clk=0, por=1; always #5 clk=~clk;
  reg [7:0] rom[0:1023]; reg [3:0] ks[0:65535]; integer n, N, h; reg [1023:0] f; reg [7:0] d; wire [9:0] pa; reg [3:0] k=0;
  integer gap; reg [3:0] div=0; always @(posedge clk) div <= (div>=gap) ? 0 : div+1;
  wire osc_en = !por && div==0;
  always @(posedge clk) d <= rom[pa];
  wire [2:0] ph; wire [7:0] ir; wire [9:0] ia; wire iv; wire [5:0] pc,sr,mar; wire [3:0] PA,PB,a,y,p,nn,kk,mr,mw; wire [1:0] x; wire s,sl,cl,cin,we; wire [12:0] r; wire [4:0] o; wire [255:0] ram;
  tms1099_core u(.clk(clk),.por(por),.osc_en(osc_en),.init(1'b0),.k(k),.prog_addr(pa),.prog_data(d),.r(r),.o(o),.dbg_phase(ph),.dbg_ir(ir),.dbg_ir_addr(ia),.dbg_ir_valid(iv),
    .dbg_pc(pc),.dbg_sr(sr),.dbg_pa(PA),.dbg_pb(PB),.dbg_a(a),.dbg_y(y),.dbg_x(x),.dbg_s(s),.dbg_sl(sl),.dbg_cl(cl),.dbg_p(p),.dbg_n(nn),.dbg_k(kk),.dbg_mrd(mr),.dbg_mwr(mw),
    .dbg_cin(cin),.dbg_we(we),.dbg_sum(),.dbg_carry(),.dbg_noteq(),.dbg_mar(mar),.dbg_mi(),.dbg_reset(),.dbg_ram(ram));
  initial begin
    if (!$value$plusargs("n=%d",N)) N=100; if (!$value$plusargs("gap=%d",gap)) gap=0;
    void_args; $readmemh({"prog.hex"}, rom); $readmemh("k.hex", ks); k=ks[0]; #42 @(negedge clk) por=0;
    for (n=0;n<N;) begin @(negedge clk); if (last) begin
      $display("%h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h", ir,ia,pc,PA,PB,sr,a,x,y,s,sl,cl,o,r,kk,p,nn,cin,mr,we,ram); n=n+1; k=ks[n%65536]; end end
    $finish; end
  task void_args; begin end endtask
  reg last=0; always @(posedge clk) last <= osc_en && ph==5;
endmodule
