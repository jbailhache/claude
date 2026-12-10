#!/bin/sh
# Forward chaining tests: examples of python/forward_chaining.py (approach 2), each proof checked by
# faith and by the tested version of pl.
# Run from anywhere:
#   sh tests/forward_chaining_tests.sh           (pl-v15)
#   sh tests/forward_chaining_tests.sh pl-v12    (or pl-v13, pl-v14)
# Output and exit code of each example compared with tests/expected/forward_chaining_examples/<name>.txt
# (and the written script with tests/expected/forward_chaining_examples/ecrit.prf for --write).
#
# ------------------------------------------------------------------------------------------------
#
# Tests du chainage avant : exemples de python/forward_chaining.py (approche 2), chaque preuve
# reverifiee par faith et par la version testee de pl.
# Lancer depuis n'importe ou :
#   sh tests/forward_chaining_tests.sh           (pl-v15)
#   sh tests/forward_chaining_tests.sh pl-v12    (ou pl-v13, pl-v14)
# Sortie et code de retour de chaque exemple compares a tests/expected/forward_chaining_examples/<nom>.txt
# (et le script ecrit a tests/expected/forward_chaining_examples/ecrit.prf pour --write).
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
echo "Forward chaining tests with $VER"
fail=0
cd "$ROOT/python"
T=../tests/scripts
H=../scripts/safe_logic.prf
EXP="$ROOT/tests/expected/forward_chaining_examples"
fc () { # name script goal [right-hand side and options...]
  nom=$1; f=$2; but=$3; shift 3
  python3 forward_chaining.py "$f" "$but" --pl "$BIN" "$@" > "$TMP/fc" 2>&1
  echo "exit code: $?" >> "$TMP/fc"
  # same expected output for all versions and whatever the temporary directory
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/fc" > "$TMP/out"
  if cmp -s "$TMP/out" "$EXP/$nom.txt"; then echo "ok   $nom"; else echo "FAIL $nom"; fail=1; fi
}
# 1-2. Simple goals (axioms_famille.prf), one with 4 premises
fc grandparent  axioms_famille.prf "grandparent allan charles"
fc cousin       axioms_famille.prf "cousin charles gina"
# 3. Definitive "no" (saturation complete)
fc non          axioms_famille.prf "grandparent brenda eve"
# 4. All answers of a goal with a variable
fc var          axioms_famille.prf "ancestor allan ?x"
# 5. Facts shown pass after pass
fc trace        "$T/axioms_nat.prf" "nat (s (s zero))" --trace
# 6. Repeated sub-proofs shared as lemmas
fc partage      "$T/axioms_partage.prf" "common brenda charles eve" --share
# 7. Result written to a script, read again by pl
rm -f "$TMP/gp.prf"
fc ecrit        axioms_famille.prf "grandparent allan charles" --write "$TMP/gp.prf"
if cmp -s "$TMP/gp.prf" "$EXP/ecrit.prf"; then echo "ok   ecrit (written script)"
else echo "FAIL ecrit (written script)"; fail=1; fi
# 8. Function symbols, bounded depth (the limit is raised to the depth of the goal: 3 answers)
fc peano        "$T/axioms_peano.prf" "plus ?a ?b (s (s zero))" --term-depth 2
# 9. No fact at all: definitive "no" (backward chaining needs a limit)
fc sans_fait    "$T/axioms_fonction_infinie.prf" "p zero"
# 10. Limit on the number of facts
fc limite       "$T/axioms_nat.prf" "nat ?n" --max 3
# 11. D+T (scripts/axioms_clauses.prf): the proof of deriv32.prf (AS, AK, MP)
fc deriv32      ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share
# 12. safe_logic.prf: higher-order MP
fc safe_mp      "$H" "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --share
# 13. RPA: goal l = top, ground and with a variable
fc rpa          "$H" "imp (imp (imp p1 bot) bot) p1" top --term-depth 3 --exclude p2,p3
fc rpa_var      "$H" "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3
# 14. Option of backward_chaining.py only: refused
fc option       axioms_famille.prf "ancestor eve allan" --id
# 15. Shortest proof: the proof with the fewest passes (big, 5 axioms) is not the shortest one (r, then q)
fc court_premiere "$T/axioms_court_avant.prf" "s"
fc court        "$T/axioms_court_avant.prf" "s" --shortest --trace
# 16. Explanation of a failure: failed sub-goals, discarded facts
fc why_ancestor axioms_famille.prf "ancestor eve allan" --why
fc why_td       ../scripts/axioms_clauses.prf "thm (imp p1 p2)" --term-depth 5 --why
# --magic: goal-directed saturation (magic sets)
fc magic_trace  axioms_famille.prf "grandparent allan charles" --magic --trace
fc magic_ak_rpa "$H" "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --exclude p2,p3 --magic
fc magic_rpa_var "$H" "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --magic
# Loeb's theorem written for the search (scripts/axioms_lob_search.prf): MP and necessitation as clauses
fc magic_lob    ../scripts/axioms_lob_search.prf "C" --term-depth 4 --magic
rm -rf "$TMP"
exit $fail
