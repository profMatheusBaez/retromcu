// PLA de instrucoes padrao do TMS1000/1200: 30 termos, 16 microinstrucoes (PRM Fig. 2-17.2, Tab. 3-3).
// Matriz AND = casez; matriz OR = conjunto de microinstrucoes de cada termo.
module instruction_pla(input [7:0] ir, output reg [15:0] mi);
  localparam CKP=16'h0001, YTP=16'h0002, MTP=16'h0004, ATN=16'h0008, NATN=16'h0010, MTN=16'h0020, F15TN=16'h0040, CKN=16'h0080,
             CIN=16'h0100, NE=16'h0200, C8=16'h0400, STO=16'h0800, CKM=16'h1000, AUTA=16'h2000, AUTY=16'h4000, STSL=16'h8000;
  always @* casez (ir)
    8'h0e: mi = ATN|CIN|AUTA;                 // IA
    8'h09: mi = CKP|NE;                       // KNEZ
    8'h08: mi = CKP|AUTA;                     // TKA
    8'h07: mi = CKP|ATN|CIN|C8|AUTA;          // DAN
    8'h06: mi = CKP|ATN|C8|AUTA;              // A6AAC
    8'h04: mi = STO|AUTA;                     // TAMZA
    8'h03: mi = STO;                          // TAM
    8'h02: mi = YTP|ATN|NE|STSL;              // YNEA
    8'b00000?01: mi = CKP|ATN|C8|AUTA;        // A8AAC, A10AAC (um unico termo)
    8'b001110??: mi = CKP|CKN|MTP|NE;         // TBIT1
    8'h2f: mi = AUTA;                         // CLA
    8'h2e: mi = MTP|STO|AUTA;                 // XMA
    8'h2d: mi = NATN|CIN|C8|AUTA;             // CPAIZ
    8'h2c: mi = YTP|F15TN|C8|AUTY;            // DYN
    8'h2b: mi = YTP|CIN|C8|AUTY;              // IYC
    8'h2a: mi = MTP|F15TN|C8|AUTA;            // DMAN
    8'h29: mi = MTP|NATN|CIN|C8;              // ALEM
    8'h28: mi = MTP|CIN|C8|AUTA;              // IMAC
    8'h27: mi = MTP|NATN|CIN|C8|AUTA;         // SAMAN
    8'h26: mi = MTP|NE;                       // MNEZ
    8'h25: mi = MTP|ATN|C8|AUTA;              // AMAAC
    8'h24: mi = ATN|AUTY;                     // TAY
    8'h23: mi = YTP|AUTA;                     // TYA
    8'h22: mi = MTP|AUTY;                     // TMY
    8'h21: mi = MTP|AUTA;                     // TMA
    8'h20: mi = STO|YTP|CIN|AUTY;             // TAMIY
    8'b0111????: mi = CKP|NATN|CIN|C8;        // ALEC
    8'b0110????: mi = CKM|YTP|CIN|AUTY;       // TCMIY
    8'b0101????: mi = YTP|CKN|NE;             // YNEC
    8'b0100????: mi = CKP|AUTY;               // TCY
    default: mi = 16'h0000;
  endcase
endmodule
