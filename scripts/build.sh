#!/usr/bin/env bash
# Verilog -> bitstream com ferramentas abertas. Uso: scripts/build.sh [divisor da UART]   (234 = 115200 bps; 27 = 1 Mbps)
set -euo pipefail
cd "$(dirname "$0")/.."; DIV=${1:-$(cat fpga/boards/tang-primer-20k-dock/uart_div 2>/dev/null || echo 234)}; O=build/fpga-$DIV; mkdir -p "$O"
PACK=${GOWIN_PACK:-$HOME/fpga-tools/venv/bin/gowin_pack}
python3 scripts/gen_cst.py
yosys -q -l "$O/yosys.log" -p "read_verilog -sv fpga/cores/tms1099/*.v fpga/common/*.v fpga/boards/tang-primer-20k-dock/top.v; chparam -set UART_DIV $DIV top; synth_gowin -top top -family gw2a -json $O/synth.json"
nextpnr-himbaechel --json "$O/synth.json" --write "$O/pnr.json" --device GW2A-LV18PG256C8/I7 --vopt family=GW2A-18C \
  --vopt cst=fpga/constraints/tang-primer-20k-dock.cst --freq 27 >"$O/pnr.log" 2>&1 || { grep -E "ERROR" "$O/pnr.log" || tail -20 "$O/pnr.log"; exit 1; }
"$PACK" -d GW2A-18C --done_as_gpio --ready_as_gpio -o "$O/top.tmp" "$O/pnr.json"; mv "$O/top.tmp" "$O/retromcu.fs"
grep -E "^Info: .*(LUT4|DFF|ALU|BSRAM|RAM16SDP4|IOB)[A-Z0-9]*: +[1-9]" "$O/pnr.log" | tail -12; grep "Max frequency" "$O/pnr.log" | tail -1
