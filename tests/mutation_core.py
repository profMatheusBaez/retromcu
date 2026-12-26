"""Injeta defeitos no RTL (em copia) e exige que test_core os detecte."""
import os, shutil, subprocess, sys, tempfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = [("program_counter.v", "6'h3f) ? 1'b0", "6'h3f) ? 1'b1"), ("tms1099_core.v", "dbg_mar[3:0] <= 4'd12) r[dbg_mar[3:0]] <= 1'b1", "dbg_mar[3:0] <= 4'd10) r[dbg_mar[3:0]] <= 1'b1"),
     ("instruction_pla.v", "mi = ATN|CIN|AUTA;", "mi = ATN|CIN|C8|AUTA;"), ("tms1099_core.v", "if (!dbg_cl) begin dbg_sr", "if (1) begin dbg_sr"),
     ("cki_logic.v", "{ir[0], ir[1]};", "ir[1:0];"), ("tms1099_core.v", "3'd2: if (ram_wr)", "3'd2: if (1)")]
ok = 0
for f, a, b in M:
    with tempfile.TemporaryDirectory() as d:
        for p in ("fpga", "tests", "simulator", "assembler"): shutil.copytree(f"{R}/{p}", f"{d}/{p}")
        p = f"{d}/fpga/cores/tms1099/{f}"; t = open(p).read(); assert a in t, a; open(p, "w").write(t.replace(a, b, 1))
        r = subprocess.run([sys.executable, "-c", "import sys;sys.path.insert(0,'tests');import test_core;test_core.test_cosim(60,500)"], cwd=d, capture_output=True, text=True)
        det = "ciclo" in r.stderr; ok += det; print("detectado" if det else "NAO DETECTADO", "-", f, "-", b)
sys.exit(ok != len(M))
