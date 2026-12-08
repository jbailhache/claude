#!/bin/sh
# RPA tests: examples of proof search with the rule RPA of scripts/safe_logic.prf
#     & RPA ^p (prop p (imp (imp (imp p bot) bot) p) = top).
# (top undefined: a mark; a goal l = top is given as a third argument "top"), run by
# python/backward_chaining.py, each proof checked by faith and by the tested version of pl.
# Run from anywhere:
#   sh tests/rpa_tests.sh           (pl-v15)
#   sh tests/rpa_tests.sh pl-v12    (or pl-v13, pl-v14)
# Output and exit code of each example compared with tests/expected/rpa/<name>.txt
# (and the written script with tests/expected/rpa/<name>.prf for --write).
#
# ------------------------------------------------------------------------------------------------
#
# Tests de RPA : exemples de recherche de preuve avec la regle RPA de scripts/safe_logic.prf
#     & RPA ^p (prop p (imp (imp (imp p bot) bot) p) = top).
# (top non defini : une marque ; un but l = top se donne par un troisieme argument "top"), lances par
# python/backward_chaining.py, chaque preuve reverifiee par faith et par la version testee de pl.
# Lancer depuis n'importe ou :
#   sh tests/rpa_tests.sh           (pl-v15)
#   sh tests/rpa_tests.sh pl-v12    (ou pl-v13, pl-v14)
# Sortie et code de retour de chaque exemple compares a tests/expected/rpa/<nom>.txt
# (et le script ecrit a tests/expected/rpa/<nom>.prf pour --write).
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
VER=${1:-pl-v15}
TMP=$(mktemp -d)
BIN=$TMP/$VER
case $VER in
  pl-v12|pl-v13)
    cc -g -fno-stack-protector -o "$BIN" "$ROOT/src/$VER.c" "$ROOT/src/schedule.c" || exit 2 ;;
  pl-v14|pl-v15)
    cc -g -O2 -DGLOBAL -o "$BIN" "$ROOT/src/$VER.c" || exit 2 ;;
  *)
    echo "Unknown version: $VER (pl-v12, pl-v13, pl-v14 or pl-v15)"; exit 2 ;;
esac
echo "RPA tests with $VER"
fail=0
cd "$ROOT/python"
H=../scripts/safe_logic.prf
F="imp (imp (imp p1 bot) bot) p1"          # double negation law for p1
rpa () { # name goal [right-hand side and options...]
  nom=$1; but=$2; shift 2
  exp="$ROOT/tests/expected/rpa/$nom.txt"
  python3 backward_chaining.py "$H" "$but" --pl "$BIN" "$@" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  # same expected output for all versions and whatever the temporary directory
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$exp"; then echo "ok   $nom"; else echo "FAIL $nom"; fail=1; fi
}
# 1-3. RPA alone, on an atom, on bot, on a compound formula (guard proved by propimp)
rpa atome       "$F" top --term-depth 3
rpa bot         "imp (imp (imp bot bot) bot) bot" top --term-depth 3
rpa compose     "imp (imp (imp (imp p1 p2) bot) bot) (imp p1 p2)" top --term-depth 4
# 4. Old method (iterative deepening), no --term-depth needed here
rpa id          "imp (imp (imp (imp p1 p2) bot) bot) (imp p1 p2)" top --id
# 5. All instances: variable ?p (deeper instances discarded by --term-depth 3)
rpa variable    "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3
# 6. Classical MP: p proved by RPA, the conclusion keeps the mark (top q = [*])
rpa mp          "top (imp p1 ($F))" --term-depth 5 --exclude p2,p3 --share
rpa mp_p2       "top (imp p2 ($F))" --term-depth 5 --exclude p3
# 7. Result written to a script, read again by pl
rm -f "$TMP/rpa_mp.prf"
rpa ecrit       "top (imp p1 ($F))" --term-depth 5 --exclude p2,p3 --write "$TMP/rpa_mp.prf"
if cmp -s "$TMP/rpa_mp.prf" "$ROOT/tests/expected/rpa/ecrit.prf"; then echo "ok   ecrit (written script)"
else echo "FAIL ecrit (written script)"; fail=1; fi
# 8. Not proved: the law without RPA (= [*]), top p1, a right-hand side that is no axiom value
rpa sans_rpa    "$F" --term-depth 3 --exclude p2,p3
rpa top_p1      "top p1" --term-depth 3 --exclude p2,p3
rpa mauvais     "$F" bot
rm -rf "$TMP"
exit $fail
