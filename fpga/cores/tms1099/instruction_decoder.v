// Decodificador fixo: 12 microinstrucoes que nao podem ser reprogramadas (PRM 2-17.2).
module instruction_decoder(input [7:0] ir, output br, call, retn, ldp, ldx, comx, tdo, clo, setr, rstr, sbit, rbit);
  assign br   = ir[7:6] == 2'b10;
  assign call = ir[7:6] == 2'b11;
  assign ldp  = ir[7:4] == 4'h1;
  assign sbit = ir[7:2] == 6'b001100;
  assign rbit = ir[7:2] == 6'b001101;
  assign ldx  = ir[7:2] == 6'b001111;
  assign comx = ir == 8'h00;
  assign tdo  = ir == 8'h0a;
  assign clo  = ir == 8'h0b;
  assign rstr = ir == 8'h0c;
  assign setr = ir == 8'h0d;
  assign retn = ir == 8'h0f;
endmodule
