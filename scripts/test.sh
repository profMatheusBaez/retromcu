#!/usr/bin/env bash
# test.sh: testes sem a placa, em paralelo.  test.sh hw: testes na placa, em sequencia (uma serial so').
cd "$(dirname "$0")/.." || exit 1; L=build/testlog; mkdir -p $L; rc=0; P=.venv/bin/python
if [ "${1:-}" = hw ]; then
  curl -sf -m 5 http://127.0.0.1:8100/api/info >/dev/null || { echo "Ligue o servidor antes."; exit 1; }
  for t in api ui licoes fases; do if $P tests/test_$t.py hw >$L/$t-hw.log 2>&1; then echo "PASS $t: $(tail -1 $L/$t-hw.log)"; else echo "FALHA $t ($L/$t-hw.log)"; rc=1; fi; done
  echo "Para hw_test.py e test_experiments.py hw, desconecte antes em Placa: eles abrem a serial direto."; exit $rc
fi
pids=(); T=(test_core mutation_core test_asm_ti test_micro test_system test_simdevice test_experiments test_chip_js test_reconexao)
for t in "${T[@]}"; do $P tests/$t.py >$L/$t.log 2>&1 & pids+=($!); done
for i in "${!T[@]}"; do if wait "${pids[$i]}"; then echo "PASS ${T[$i]}: $(tail -1 $L/${T[$i]}.log)"; else echo "FALHA ${T[$i]} ($L/${T[$i]}.log)"; rc=1; fi; done; exit $rc
