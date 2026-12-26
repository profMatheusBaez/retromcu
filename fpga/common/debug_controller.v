// Depurador: protocolo serial, controle de execucao, breakpoints e snapshot. Ver docs/protocol/PROTOCOL.md.
// Observa o nucleo e decide QUANDO ele recebe pulsos; nunca altera seus registradores.
module debug_controller #(parameter TIMEOUT=540000, CORE_ID=8'h10, CORE_VER=8'h01)(
  input clk, input [7:0] rx_data, input rx_valid, output reg [7:0] tx_data, output reg tx_start, input tx_busy,
  input tick, output osc_en, output reg core_por, output reg [23:0] div, output reg [7:0] flags, virt, output reg [15:0] matrix,
  input [2:0] phase, input ir_valid, input [7:0] ir, input [9:0] ir_addr, input [3:0] a, y, input s,
  input [159:0] state, input [255:0] ram, input [7:0] phys, rom_bus,
  output prog_sel, output reg prog_we, output reg [9:0] prog_addr, output reg [7:0] prog_wdata, input [7:0] prog_rdata,
  output reg opla_we, output reg [4:0] opla_addr, output reg [7:0] opla_wdata, input [7:0] opla_rdata,
  output reg trace_clear, trace_mode, input [31:0] trace_total, output reg [9:0] trace_addr, input [159:0] trace_data);

  function [15:0] crc8(input [15:0] c, input [7:0] d); integer i; begin
    crc8 = c ^ {d, 8'd0}; for (i=0;i<8;i=i+1) crc8 = crc8[15] ? {crc8[14:0],1'b0} ^ 16'h1021 : {crc8[14:0],1'b0}; end endfunction

  localparam I=0, ARG=1, EX=2, WR=3, HDR=4, PREP=5, W1=6, W2=7, SEND=8, CRC=9;
  localparam S_ID=0, S_SNAP=1, S_PROG=2, S_OPLA=3, S_TRACE=4;
  reg [3:0] st=I; reg [2:0] src=0;
  // ---------------- controle de execucao ----------------
  reg run=0, pausing=0, skip=0; reg [15:0] stepn=0; reg [7:0] ustep=0; reg [2:0] reason=3'd2; reg [1:0] bp_hit=0;
  reg [2:0] bt [0:3]; reg [9:0] bv [0:3]; integer j; initial for (j=0;j<4;j=j+1) begin bt[j]=0; bv[j]=0; end
  reg [3:0] hit; always @* for (j=0;j<4;j=j+1) case (bt[j])
      3'd1: hit[j] = ir_addr == bv[j];
      3'd2: hit[j] = ir == bv[j][7:0];
      3'd3: hit[j] = a == bv[j][3:0];
      3'd4: hit[j] = y == bv[j][3:0];
      3'd5: hit[j] = s == bv[j][0];
      default: hit[j] = 1'b0; endcase
  wire bnd = phase == 3'd0;
  wire bp_stop = run & bnd & ir_valid & ~skip & |hit;
  wire stopped = ~run & stepn==0 & ustep==0;
  wire finish = pausing & bnd;                               // pausa so' entre instrucoes
  assign osc_en = ~core_por & (run ? (tick | pausing) & ~bp_stop & ~finish : (stepn!=0 | ustep!=0));
  reg [31:0] osc_cnt=0;
  // O depurador so' toma a memoria durante READ/WRITE_PROG (nucleo parado); fora disso ela segue o PC, inclusive entre micropassos.
  assign prog_sel = prog_we | st==WR | (src==S_PROG && (st==PREP || st==W1 || st==W2 || st==SEND));
  reg c_run, c_pause, c_reset, c_step, c_ustep; reg [15:0] arg;
  always @(posedge clk) begin
    if (osc_en) begin
      osc_cnt <= osc_cnt+1'b1; skip <= 0;
      if (stepn!=0 && phase==3'd5) begin stepn<=stepn-1'b1; if (stepn==1) reason<=3'd3; end
      if (ustep!=0) begin ustep<=ustep-1'b1; if (ustep==1) reason<=3'd3; end
    end
    if (bp_stop) begin run<=0; pausing<=0; reason<=3'd1; bp_hit <= hit[0]?2'd0:hit[1]?2'd1:hit[2]?2'd2:2'd3; end
    else if (run & finish) begin run<=0; pausing<=0; reason<=3'd0; end
    if (c_run)   begin run<=1; skip<=1; pausing<=0; end
    if (c_pause) pausing<=run;
    if (c_step)  stepn<=arg;
    if (c_ustep) ustep<=arg[7:0];
    if (c_reset) begin run<=0; pausing<=0; stepn<=0; ustep<=0; reason<=3'd2; osc_cnt<=0; end
  end

  // ---------------- recepcao ----------------
  reg [7:0] buffer [0:127]; reg [2:0] rs=0; reg [7:0] seq=0, cmd=0, len=0, idx=0, crch=0, errs=0; reg [15:0] rcrc=0; reg [19:0] to=0;
  reg go=0, bad=0;
  always @(posedge clk) begin
    go<=0; to <= (rx_valid | rs==0) ? 20'd0 : to+1'b1;
    if (rs!=0 && to==TIMEOUT) begin rs<=0; errs<=errs+1'b1; end
    else if (rx_valid) case (rs)
      0: if (rx_data==8'hA5 && !busy) begin rs<=1; rcrc<=16'hFFFF; idx<=0; end
      1: begin seq<=rx_data; rcrc<=crc8(rcrc,rx_data); rs<=2; end
      2: begin cmd<=rx_data; rcrc<=crc8(rcrc,rx_data); rs<=3; end
      3: begin len<=rx_data; rcrc<=crc8(rcrc,rx_data); rs<= rx_data==0 ? 3'd5 : 3'd4; if (rx_data>8'd127) begin rs<=0; errs<=errs+1'b1; end end
      4: begin buffer[idx[6:0]]<=rx_data; rcrc<=crc8(rcrc,rx_data); idx<=idx+1'b1; if (idx+1'b1==len) rs<=5; end
      5: begin crch<=rx_data; rs<=6; end
      default: begin rs<=0; go<=1; bad <= {crch,rx_data}!=rcrc; if ({crch,rx_data}!=rcrc) errs<=errs+1'b1; end
    endcase
  end

  // ---------------- execucao e resposta ----------------
  reg [2:0] hn=0; reg [7:0] status=0, olen=0, oi=0, wi=0; reg [15:0] tcrc=0; reg [7:0] b0=0,b1=0,b2=0,b3=0; reg [1:0] an=0;
  reg [559:0] sh=0; reg [4:0] ti=0;
  wire busy = st!=I || go;
  wire [7:0] bq = buffer[wi[6:0]];
  wire [559:0] snap = {state, {run, reason, ir_valid, phase}, flags, virt, phys, rom_bus, div, trace_total, osc_cnt, errs, {6'd0,bp_hit}, ram_be};
  wire [255:0] ram_be; genvar g; generate for (g=0; g<32; g=g+1) begin: be assign ram_be[8*(31-g) +: 8] = ram[8*g +: 8]; end endgenerate
  wire [63:0] ident = {"RMCU", 8'd1, CORE_ID, CORE_VER, 8'd10};
  initial begin tx_start=0; tx_data=0; core_por=1; div=24'd89; flags=8'h30; virt=0; matrix=0; prog_we=0; prog_addr=0; prog_wdata=0; opla_we=0; opla_addr=0; opla_wdata=0;
    trace_clear=0; trace_mode=0; trace_addr=0; c_run=0; c_pause=0; c_reset=0; c_step=0; c_ustep=0; arg=0; end
  reg [7:0] ob;
  always @* case (src) S_PROG: ob=prog_rdata; S_OPLA: ob=opla_rdata; default: ob=sh[559:552]; endcase
  task send(input [7:0] d); begin tx_data<=d; tx_start<=1; tcrc<=crc8(tcrc,d); end endtask

  always @(posedge clk) begin
    tx_start<=0; core_por<=0; prog_we<=0; opla_we<=0; trace_clear<=0; c_run<=0; c_pause<=0; c_reset<=0; c_step<=0; c_ustep<=0;
    case (st)
      I: if (go) begin wi<=0; an<=0; olen<=0; oi<=0; hn<=0; status<= bad ? 8'd1 : 8'd0; st <= bad ? HDR : ARG; end
      ARG: begin case (an) 0: b0<=bq; 1: b1<=bq; 2: b2<=bq; 3: b3<=bq; endcase an<=an+1'b1; wi<=wi+1'b1; if (an==3) st<=EX; end
      EX: begin st<=HDR; case (cmd)
        8'h01: begin src<=S_ID; sh[559:496]<=ident; olen<=8; end
        8'h02: c_run<=1;
        8'h03: c_pause<=1;
        8'h04: begin c_reset<=1; core_por<=1; end
        8'h05: if (len!=2) status<=4; else if (!stopped) status<=3; else begin arg<={b0,b1}; c_step<=1; end
        8'h06: if (len!=1) status<=4; else if (!stopped) status<=3; else begin arg<={8'd0,b0}; c_ustep<=1; end
        8'h07: if (len!=3) status<=4; else div<={b0,b1,b2};
        8'h08: if (len!=2 && len!=4) status<=4; else begin flags<=b0; virt<=b1; matrix <= len==4 ? {b2,b3} : 16'd0; end
        8'h10: begin src<=S_SNAP; sh<=snap; olen<=70; end
        8'h11: if (len!=3 || b2==0) status<=4; else if (!stopped) status<=3; else begin src<=S_PROG; prog_addr<={b0[1:0],b1}; olen<=b2; end
        8'h12: if (len<3 || len>66) status<=4; else if (!stopped) status<=3; else begin prog_addr<={b0[1:0],b1}-10'd1; wi<=2; st<=WR; end
        8'h13: if (len<2 || len>33) status<=4; else if (!stopped) status<=3; else begin opla_addr<=b0[4:0]-5'd1; wi<=1; st<=WR; end
        8'h14: if (len!=2 || b1==0) status<=4; else begin src<=S_OPLA; opla_addr<=b0[4:0]; olen<=b1; end
        8'h16: if (len!=3 || b2==0 || b2>12) status<=4; else begin src<=S_TRACE; trace_addr<={b0[1:0],b1}; olen<=(b2<<4)+(b2<<2); ti<=0; end
        8'h17: if (len!=1) status<=4; else begin trace_mode<=b0[0]; trace_clear<=1; end
        8'h18: if (len!=4 || b0>3) status<=4; else begin bt[b0[1:0]]<=b1[2:0]; bv[b0[1:0]]<={b2[1:0],b3}; end
        default: status<=2; endcase end
      WR: begin
        if (cmd==8'h12) begin prog_we<=1; prog_addr<=prog_addr+1'b1; prog_wdata<=bq; end
        else begin opla_we<=1; opla_addr<=opla_addr+1'b1; opla_wdata<=bq; end
        wi<=wi+1'b1; if (wi+1'b1==len) st<=HDR; end
      HDR: if (!tx_busy && !tx_start) begin
        hn<=hn+1'b1;
        case (hn) 0: begin tx_data<=8'h5A; tx_start<=1; tcrc<=16'hFFFF; end
          1: send(seq); 2: send(cmd|8'h80); 3: send(status);
          default: begin send(olen); st <= olen==0 ? CRC : PREP; hn<=0; end endcase end
      PREP: st<=W1;                                          // latencia das BSRAM
      W1: st<=W2;
      W2: begin if (src==S_TRACE && ti==0) sh[559:400]<=trace_data; st<=SEND; end
      SEND: if (!tx_busy && !tx_start) begin
        send(ob); sh<={sh[551:0],8'd0}; oi<=oi+1'b1; prog_addr<=prog_addr+1'b1; if (src==S_OPLA) opla_addr<=opla_addr+1'b1;
        if (ti==19) begin ti<=0; trace_addr<=trace_addr+1'b1; end else ti<=ti+1'b1;
        st <= oi+1'b1==olen ? CRC : PREP; end
      CRC: if (!tx_busy && !tx_start) begin
        hn<=hn+1'b1; if (hn==0) begin tx_data<=tcrc[15:8]; tx_start<=1; end else begin tx_data<=tcrc[7:0]; tx_start<=1; st<=I; end end
      default: st<=I;
    endcase
  end
endmodule
