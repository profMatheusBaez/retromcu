// Nucleo TMS1099 SE-1 (TMS1000/1200 com memoria de programa externa).
// Independente de placa. osc_en = um pulso do oscilador historico; 6 pulsos (T0..T5) = 1 ciclo de instrucao.
// A memoria externa deve entregar I ate 2 clk apos a mudanca de {PA,PC}.
module tms1099_core(
  input  wire        clk, por, osc_en,       // por: reset de energizacao (sincrono)
  input  wire        init,                   // pino INIT, ativo em 1
  input  wire [3:0]  k,                      // {K8,K4,K2,K1}
  output wire [9:0]  prog_addr,              // {PA3..0, PC5..0}
  input  wire [7:0]  prog_data,              // I
  output reg  [12:0] r,
  output reg  [4:0]  o,                      // {OSL,O8,O4,O2,O1}
  // ---- instrumentacao: somente saidas, nada aqui altera o nucleo ----
  output reg  [2:0]  dbg_phase,
  output reg  [7:0]  dbg_ir,
  output reg  [9:0]  dbg_ir_addr,
  output reg         dbg_ir_valid,
  output reg  [5:0]  dbg_pc, dbg_sr,
  output reg  [3:0]  dbg_pa, dbg_pb, dbg_a, dbg_y,
  output reg  [1:0]  dbg_x,
  output reg         dbg_s, dbg_sl, dbg_cl,
  output reg  [3:0]  dbg_p, dbg_n, dbg_k, dbg_mrd, dbg_mwr,
  output reg         dbg_cin, dbg_we,
  output wire [3:0]  dbg_sum,
  output wire        dbg_carry, dbg_noteq,
  output reg  [5:0]  dbg_mar,
  output wire [15:0] dbg_mi,
  output wire        dbg_reset,
  output wire [255:0] dbg_ram);

  localparam CKP=0, YTP=1, MTP=2, ATN=3, NATN=4, MTN=5, F15TN=6, CKN=7, CIN=8, NE=9, C8=10, STO=11, CKM=12, AUTA=13, AUTY=14, STSL=15;

  // ---- reset: energizacao ou INIT por 6 ciclos de instrucao ----
  reg [2:0] init_cnt;
  initial init_cnt = 0;
  wire rst = por | (init_cnt == 3'd6);
  assign dbg_reset = rst;
  always @(posedge clk)
    if (por | ~init) init_cnt <= 0;
    else if (osc_en && dbg_phase == 3'd5 && init_cnt != 3'd6) init_cnt <= init_cnt + 1'b1;

  // ---- decodificacao ----
  wire [15:0] pla;
  wire br, call, retn, ldp, ldx, comx, tdo, clo, setr, rstr, sbit, rbit;
  instruction_pla     u_pla(.ir(dbg_ir), .mi(pla));
  instruction_decoder u_dec(.ir(dbg_ir), .br(br), .call(call), .retn(retn), .ldp(ldp), .ldx(ldx), .comx(comx),
                            .tdo(tdo), .clo(clo), .setr(setr), .rstr(rstr), .sbit(sbit), .rbit(rbit));
  wire [15:0] mi = dbg_ir_valid ? pla : 16'd0;
  assign dbg_mi = mi;

  // ---- caminho de dados ----
  wire [3:0] cki, mem;
  wire [3:0] c = {dbg_ir[0], dbg_ir[1], dbg_ir[2], dbg_ir[3]};
  wire [1:0] b = {dbg_ir[0], dbg_ir[1]};
  cki_logic u_cki(.ir(dbg_ir), .k(k), .cki(cki));
  wire [3:0] p_mux = ({4{mi[CKP]}} & cki) | ({4{mi[YTP]}} & dbg_y) | ({4{mi[MTP]}} & mem);
  wire [3:0] n_mux = ({4{mi[ATN]}} & dbg_a) | ({4{mi[NATN]}} & ~dbg_a) | ({4{mi[MTN]}} & mem) | {4{mi[F15TN]}} | ({4{mi[CKN]}} & cki);
  wire status;
  alu u_alu(.p(dbg_p), .n(dbg_n), .cin(dbg_cin), .ne(mi[NE]), .c8(mi[C8]), .sum(dbg_sum), .carry(dbg_carry), .noteq(dbg_noteq), .status(status));

  // ---- RAM ----
  wire bitop = dbg_ir_valid & (sbit | rbit);
  wire ram_wr = mi[STO] | mi[CKM] | bitop;
  wire [3:0] bitmask = 4'b0001 << b;
  wire [3:0] wdata = bitop ? (sbit ? dbg_mrd | bitmask : dbg_mrd & ~bitmask) : mi[CKM] ? cki : dbg_a;
  data_ram u_ram(.clk(clk), .we(osc_en & ~rst & dbg_phase == 3'd2 & ram_wr), .addr(dbg_mar), .din(wdata), .dout(mem), .ram_all(dbg_ram));

  // ---- programa ----
  wire [5:0] pc_next;
  program_counter u_pc(.pc(dbg_pc), .next(pc_next));
  assign prog_addr = {dbg_pa, dbg_pc};
  reg [7:0] ibus;                                       // opcode capturado durante a busca

  initial begin
    dbg_phase=0; dbg_ir=0; dbg_ir_addr=10'h3c0; dbg_ir_valid=0; dbg_pc=0; dbg_sr=0; dbg_pa=4'hf; dbg_pb=4'hf; dbg_a=0; dbg_y=0; dbg_x=0;
    dbg_s=1; dbg_sl=0; dbg_cl=0; dbg_p=0; dbg_n=0; dbg_k=0; dbg_mrd=0; dbg_mwr=0; dbg_cin=0; dbg_we=0; dbg_mar=0; r=0; o=0; ibus=0;
  end

  always @(posedge clk)
    if (rst) begin
      dbg_phase <= 0; dbg_ir <= 0; dbg_ir_valid <= 0; dbg_ir_addr <= 10'h3c0;
      dbg_pc <= 0; dbg_pa <= 4'hf; dbg_pb <= 4'hf; dbg_cl <= 0; dbg_s <= 1; o <= 0; r <= 0; dbg_we <= 0;
    end else if (osc_en) begin
      dbg_phase <= dbg_phase == 3'd5 ? 3'd0 : dbg_phase + 1'b1;
      case (dbg_phase)
        3'd0: begin                                     // leitura e controle de fluxo
          dbg_k <= k; dbg_mrd <= mem; dbg_p <= p_mux; dbg_n <= n_mux; dbg_cin <= mi[CIN]; dbg_we <= 0;
          if (dbg_ir_valid) begin
            if (rstr && dbg_mar[3:0] <= 4'd12) r[dbg_mar[3:0]] <= 1'b0;
            if ((br | call) && dbg_s) dbg_pc <= dbg_ir[5:0];
            if (br && dbg_s && !dbg_cl) dbg_pa <= dbg_pb;
            if (call && dbg_s) begin
              dbg_pb <= dbg_pa; dbg_cl <= 1'b1;
              if (!dbg_cl) begin dbg_sr <= dbg_pc; dbg_pa <= dbg_pb; end   // PC ja' aponta para a instrucao seguinte
            end
            if (retn) begin dbg_pa <= dbg_pb; dbg_cl <= 1'b0; if (dbg_cl) dbg_pc <= dbg_sr; end
          end
        end
        3'd2: if (ram_wr) begin dbg_mwr <= wdata; dbg_we <= 1'b1; end      // escrita da RAM antes de A/Y mudarem
        3'd3: begin                                     // armazenamento nos registradores
          ibus <= prog_data;
          dbg_s <= dbg_ir_valid ? status : 1'b1;
          if (mi[AUTA]) dbg_a <= dbg_sum;
          if (mi[AUTY]) dbg_y <= dbg_sum;
          if (mi[STSL]) dbg_sl <= status;
          if (dbg_ir_valid) begin
            if (ldx)  dbg_x <= b;
            if (comx) dbg_x <= ~dbg_x;
            if (ldp)  dbg_pb <= c;
            if (tdo)  o <= {dbg_sl, dbg_a};
            if (clo)  o <= 5'd0;
            if (setr && dbg_mar[3:0] <= 4'd12) r[dbg_mar[3:0]] <= 1'b1;
          end
        end
        3'd4: begin                                     // fim da busca: IR carregado, PC avanca, RAM enderecada
          dbg_ir <= ibus; dbg_ir_addr <= {dbg_pa, dbg_pc}; dbg_ir_valid <= 1'b1;
          dbg_pc <= pc_next; dbg_mar <= {dbg_x, dbg_y};
        end
        default: ;
      endcase
    end
endmodule
