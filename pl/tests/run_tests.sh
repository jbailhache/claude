#!/bin/sh
# Tests de non-régression de pl-v12. Lancer depuis n'importe où : sh tests/run_tests.sh
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BIN=$(mktemp -d)/pl-v12
cc -g -fno-stack-protector -o "$BIN" "$ROOT/src/pl-v12.c" "$ROOT/src/schedule.c" || exit 2
fail=0
cd "$ROOT/scripts"
check () { # nom option script fichier_attendu
  "$BIN" "$2" "$3" > /tmp/pl_out.$$ 2>&1
  if cmp -s /tmp/pl_out.$$ "$ROOT/tests/expected/$4"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi
}
for s in deriv32 neg1 neg2 preuve_imp_p1_p1_court; do
  check "$s (défaut)" -Q $s.prf $s.default.txt
  check "$s (-f)"     -Qf $s.prf $s.f.txt
done
check "contrad_sans_barres (défaut)" -Q contrad_sans_barres.prf contrad_sans_barres.default.txt
check "eval_preuves (-f)" -Qf eval_preuves.prf eval_preuves.f.txt
# Avec -f, contrad_sans_barres ne termine pas (comportement attendu, section 7 du rapport)
timeout 10 "$BIN" -Qf contrad_sans_barres.prf >/dev/null 2>&1
[ $? -eq 124 ] && echo "ok   contrad_sans_barres (-f ne termine pas)" || { echo "FAIL contrad_sans_barres -f"; fail=1; }
# Réimplémentation Python
cd "$ROOT/python"
python3 lemma_check.py 2>&1 | tail -1
rm -f /tmp/pl_out.$$
exit $fail
