#!/bin/sh
# Tests de non-régression. Lancer depuis n'importe où :
#   sh tests/run_tests.sh           (pl-v12, version de référence)
#   sh tests/run_tests.sh pl-v13
#   sh tests/run_tests.sh pl-v14
#   sh tests/run_tests.sh pl-v15
# Les sorties attendues sont dans tests/expected/ ; une version peut en remplacer certaines
# par des fichiers de même nom dans tests/expected/<version>/ (écarts voulus, expliqués dans CLAUDE.md).
# pl-v15 utilise aussi ceux de tests/expected/pl-v14/.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
VER=${1:-pl-v12}
TMP=$(mktemp -d)
BIN=$TMP/$VER
case $VER in
  pl-v12|pl-v13)
    cc -g -fno-stack-protector -o "$BIN" "$ROOT/src/$VER.c" "$ROOT/src/schedule.c" || exit 2 ;;
  pl-v14|pl-v15)
    cc -g -O2 -DGLOBAL -o "$BIN" "$ROOT/src/$VER.c" || exit 2 ;;
  *)
    echo "Version inconnue : $VER (pl-v12, pl-v13, pl-v14 ou pl-v15)"; exit 2 ;;
esac
echo "Tests de $VER"
fail=0
cd "$ROOT/scripts"
check () { # nom option script fichier_attendu
  exp="$ROOT/tests/expected/$VER/$4"
  [ -f "$exp" ] || [ "$VER" != pl-v15 ] || exp="$ROOT/tests/expected/pl-v14/$4"
  [ -f "$exp" ] || exp="$ROOT/tests/expected/$4"
  "$BIN" "$2" "$3" > "$TMP/out" 2>&1
  if cmp -s "$TMP/out" "$exp"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi
}
for s in deriv32 neg1 neg2 preuve_imp_p1_p1_court; do
  check "$s (défaut)" -Q $s.prf $s.default.txt
  check "$s (-f)"     -Qf $s.prf $s.f.txt
done
check "contrad_sans_barres (défaut)" -Q contrad_sans_barres.prf contrad_sans_barres.default.txt
check "eval_preuves (-f)" -Qf eval_preuves.prf eval_preuves.f.txt
# Option -p (depuis pl-v13) : même résultat que -f sur eval_preuves, mais termine toujours
if [ "$VER" != pl-v12 ]; then
  check "eval_preuves (-p)" -Qp eval_preuves.prf eval_preuves.f.txt
fi
# Ordre de calcul des côtés de ";" avec une inconnue partagée, et réduction qui ne doit pas
# lier d'inconnue (corrigés dans pl-v14)
if [ "$VER" = pl-v14 ] || [ "$VER" = pl-v15 ]; then
  check "order (ordre de calcul de ;)" -Q ../tests/scripts/order.prf order.default.txt
  check "reduce_unknown (réduction sans liaison d'inconnue)" -Q ../tests/scripts/reduce_unknown.prf reduce_unknown.default.txt
fi
# Assertions | S P (pl-v15) : sorties et codes de sortie (0 toutes vraies, 2 une fausse, 3 une non vérifiée
# sans fausse), -a (assertions vraies non affichées), mode interactif (entrée redirigée)
if [ "$VER" = pl-v15 ]; then
  codeok () { # nom code_obtenu code_attendu
    if [ "$2" -eq "$3" ]; then echo "ok   $1 (code $3)"; else echo "FAIL $1 (code $2 au lieu de $3)"; fail=1; fi
  }
  check "assert" -Q ../tests/scripts/assert.prf assert.default.txt
  "$BIN" -Q ../tests/scripts/assert.prf > /dev/null 2>&1; codeok "assert" $? 2
  check "assert_vraies (-a)" -Qa ../tests/scripts/assert_vraies.prf assert_vraies.a.txt
  "$BIN" -Qa ../tests/scripts/assert_vraies.prf > /dev/null 2>&1; codeok "assert_vraies" $? 0
  check "assert_non_verifiee (-a)" -Qa ../tests/scripts/assert_non_verifiee.prf assert_non_verifiee.a.txt
  "$BIN" -Qa ../tests/scripts/assert_non_verifiee.prf > /dev/null 2>&1; codeok "assert_non_verifiee" $? 3
  # Assertions scellées || S P : se lisent comme l'énoncé si elles sont vraies, comme la preuve sinon
  check "assert_scelle" -Q ../tests/scripts/assert_scelle.prf assert_scelle.default.txt
  "$BIN" -Q ../tests/scripts/assert_scelle.prf > /dev/null 2>&1; codeok "assert_scelle" $? 2
  check "assert_red" -Q ../tests/scripts/assert_red.prf assert_red.default.txt
  "$BIN" -Q ../tests/scripts/assert_red.prf > /dev/null 2>&1; codeok "assert_red" $? 2
  check "abstraction" -Q ../tests/scripts/abstraction.prf abstraction.default.txt
  "$BIN" -Q ../tests/scripts/abstraction.prf > /dev/null 2>&1; codeok "abstraction" $? 0
  printf '| (f a = f a) (f a).\n| (f a = b) (f a).\n.\n' | "$BIN" > "$TMP/out" 2>&1; c=$?
  if cmp -s "$TMP/out" "$ROOT/tests/expected/pl-v15/assert_interactif.txt"; then echo "ok   assert (interactif)"
  else echo "FAIL assert (interactif)"; fail=1; fi
  codeok "assert (interactif)" $c 2
  "$BIN" -Q ../tests/scripts/absent.prf > /dev/null 2>&1; codeok "fichier absent" $? 1
fi
# Avec -f, contrad_sans_barres ne termine pas (comportement attendu, section 7 du rapport)
timeout 10 "$BIN" -Qf contrad_sans_barres.prf >/dev/null 2>&1
[ $? -eq 124 ] && echo "ok   contrad_sans_barres (-f ne termine pas)" || { echo "FAIL contrad_sans_barres -f"; fail=1; }
# Réimplémentation Python
cd "$ROOT/python"
python3 lemma_check.py 2>&1 | tail -1
# Assertions | S P dans faith.py (python3 faith.py [-a] FICHIER.prf) : mêmes verdicts et codes que pl-v15
for a in "assert:" "assert_vraies:-a" "assert_non_verifiee:-a" "assert_scelle:" "assert_red:-a" "abstraction:"; do
  n=${a%%:*}; o=${a#*:}
  python3 faith.py $o "../tests/scripts/$n.prf" > "$TMP/out" 2>&1; echo "exit code: $?" >> "$TMP/out"
  if cmp -s "$TMP/out" "$ROOT/tests/expected/faith/$n.txt"; then echo "ok   faith $n"; else echo "FAIL faith $n"; fail=1; fi
done
# Recherche de preuve par chaînage arrière (python/backward_chaining.py), preuves reverifiees par
# faith et par la version testée. Sortie et code de retour comparés à tests/expected/backward_chaining/.
bc () { # nom script but [options...]
  nom=$1; f=$2; but=$3; shift 3
  exp="$ROOT/tests/expected/backward_chaining/$nom.txt"
  python3 backward_chaining.py "$f" "$but" --pl "$BIN" "$@" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  # même attendu pour toutes les versions et quel que soit le répertoire temporaire
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$exp"; then echo "ok   backward_chaining $nom"; else echo "FAIL backward_chaining $nom"; fail=1; fi
}
bcw () { # nom script but [options...] : avec --write, compare aussi le script écrit à <nom>.prf
  nom=$1; rm -f "$TMP/ecrit.prf"
  bc "$@" --write "$TMP/ecrit.prf"
  if cmp -s "$TMP/ecrit.prf" "$ROOT/tests/expected/backward_chaining/$nom.prf"; then echo "ok   backward_chaining $nom (script écrit)"
  else echo "FAIL backward_chaining $nom (script écrit)"; fail=1; fi
}
T=$ROOT/tests/scripts
bc grandparent      axioms_famille.prf "grandparent allan charles"
bc ancestor_droite  axioms_famille.prf "ancestor allan eve"
bc cousin           axioms_famille.prf "cousin charles gina"
bc non_grandparent  axioms_famille.prf "grandparent brenda eve"
bc non_cousin       axioms_famille.prf "cousin dave hugo"
bc non_ancestor     axioms_famille.prf "ancestor eve allan"
bc ancestor_gauche  "$T/axioms_famille_gauche.prf" "ancestor allan eve"
bc non_ancestor_gauche "$T/axioms_famille_gauche.prf" "ancestor eve allan"
bc grandparent_v9a  ../scripts/grandparent-v9a.prf "grandparent allan charles"
bc nat              "$T/axioms_nat.prf" "nat (s (s zero))"
# Calcul des séquents (scripts/axioms_seq.prf) : logique classique et GL, règles seulement
Q=../scripts/axioms_seq.prf
bc seq_as           $Q "seq nil (cons (imp (imp p (imp q r)) (imp (imp p q) (imp p r))) nil)" --term-depth 6
bc seq_peirce       $Q "seq nil (cons (imp (imp (imp p q) p) p) nil)" --term-depth 5
bc seq_non          $Q "seq nil (cons (imp (imp p q) q) nil)" --term-depth 5
bc seq_lob          $Q "seq nil (cons (imp (nec (imp (nec p) p)) (nec p)) nil)" --term-depth 6
bc seq_t_non        $Q "seq nil (cons (imp (nec p) p) nil)" --term-depth 5
bc seq_hyp          $Q "seq (cons (imp (nec C) C) (cons (nec (imp (nec C) C)) nil)) (cons C nil)" --term-depth 6
# Logique classique seule, avec and, or, not (scripts/axioms_seq_classical.prf)
Q=../scripts/axioms_seq_classical.prf
bc seqc_tiers       $Q "seq nil (cons (or p (not p)) nil)" --term-depth 4
bc seqc_demorgan    $Q "seq nil (cons (imp (not (and p q)) (or (not p) (not q))) nil)" --term-depth 6
bc seqc_distrib     $Q "seq nil (cons (imp (and p (or q r)) (or (and p q) (and p r))) nil)" --term-depth 5
bc seqc_non         $Q "seq nil (cons (imp (or p q) (and p q)) nil)" --term-depth 5
# But sans forme normale (paradoxe de Curry) : erreur, code 2, au lieu d'une lecture sans fin
bc seqc_curry       $Q "seq nil (cons ((^x (imp (x x) bot)) (^x (imp (x x) bot))) nil)"
bc but_illisible    axioms_famille.prf "parent (allan"
bc def_illisible    ../tests/scripts/illisible.prf "q a"
# Coupure (scripts/axioms_seq_cut_curry.prf : non gardée, paradoxe de Curry ; axioms_seq_cut.prf : gardée par prop)
Q=../scripts/axioms_seq_cut_curry.prf
bc cut_curry        $Q "seq2 nil (cons bot nil)" --term-depth 5
Q=../scripts/axioms_seq_cut.prf
bc cut_theorie      $Q "seq1 nil (cons q nil)" --term-depth 4
bc cut_sans         $Q "seq nil (cons q nil)" --term-depth 4
bc cut_prop_c       $Q "prop c"
bc cut_garde        $Q "seq2 nil (cons bot nil)" --term-depth 5
# Logique intuitionniste, G4ip de Dyckhoff (scripts/axioms_seq_intuitionistic.prf) : une seule conclusion
Q=../scripts/axioms_seq_intuitionistic.prf
bc ipc_as           $Q "seq nil (imp (imp p (imp q r)) (imp (imp p q) (imp p r)))" --term-depth 6
bc ipc_nn_tiers     $Q "seq nil (imp (imp (or p (imp p bot)) bot) bot)" --term-depth 6
bc ipc_demorgan     $Q "seq nil (imp (imp (or p q) bot) (and (imp p bot) (imp q bot)))" --term-depth 6
bc ipc_hyp          $Q "seq (cons (or p q) (cons (imp p r) (cons (imp q r) nil))) r" --term-depth 6
bc ipc_tiers        $Q "seq nil (or p (imp p bot))" --term-depth 6
bc ipc_peirce       $Q "seq nil (imp (imp (imp p q) p) p)" --term-depth 6
bc ipc_dummett      $Q "seq nil (or (imp p q) (imp q p))" --term-depth 6
# Logique classique du premier ordre (scripts/axioms_seq_quant.prf) : de Bruijn, témoins, candidates, multiplicités
Q=../scripts/axioms_seq_quant.prf
bc seqq_inst        $Q "seq nil (cons (imp (all (p (v z))) (p a)) nil)" --term-depth 8
bc seqq_distr       $Q "seq nil (cons (imp (all (imp (p (v z)) (q (v z)))) (imp (all (p (v z))) (all (q (v z))))) nil)" --term-depth 11
bc seqq_exall       $Q "seq nil (cons (imp (ex (all (r (v (s z)) (v z)))) (all (ex (r (v z) (v (s z)))))) nil)" --term-depth 10
bc seqq_allex_non   $Q "seq nil (cons (imp (all (ex (r (v z) (v (s z))))) (ex (all (r (v (s z)) (v z))))) nil)" --term-depth 10
bc seqq_negall      $Q "seq nil (cons (imp (not (all (p (v z)))) (ex (not (p (v z))))) nil)" --term-depth 9
bc seqq_const_dom   $Q "seq nil (cons (imp (all (or P (q (v z)))) (or P (all (q (v z))))) nil)" --term-depth 9
bc seqq_shift       $Q "seq nil (cons (imp (imp P (ex (q (v z)))) (ex (imp P (q (v z))))) nil)" --term-depth 9
bc seqq_all_ex      $Q "seq nil (cons (imp (all (p (v z))) (ex (p (v z)))) nil)" --term-depth 8
bc seqq_buveur1     $Q "seq nil (cons (ex (imp (p (v z)) (all (p (v z))))) nil)" --term-depth 9
bc seqq_buveur      $Q "seq nil (cons (exm (s z) (imp (p (v z)) (all (p (v z))))) nil)" --term-depth 9
bc seqq_deux1       $Q "seq nil (cons (imp (all (imp (p (v z)) (p (f (v z))))) (imp (p a) (p (f (f a))))) nil)" --term-depth 10
bc seqq_deux        $Q "seq nil (cons (imp (allm (s z) (imp (p (v z)) (p (f (v z))))) (imp (p a) (p (f (f a))))) nil)" --term-depth 10
# Ordre supérieur (--higher-order) : unification des motifs de Miller, bêta-réduction après unification
O=$T/axioms_ordre_sup.prf
bc os_comprehension "$O" "in b (set (^x (not (q x))))" --higher-order
bc os_russell       "$O" "in a R" --higher-order
bc os_russell_po    "$O" "in a R"
bc os_motif         "$O" "all (^x (and (p x) (q x)))" --higher-order
bc os_permute       "$O" "all (^y (all (^x (r x y))))" --higher-order
bc os_inst          "$O" "p c" --higher-order
bc os_inst_non      "$O" "in b R" --higher-order
bc os_reponse       "$O" "ok ?g" --higher-order
bc os_echappement   "$O" "bad ?y" --higher-order
bc os_simp          "$O" "p c" --higher-order --simp
# Le calcul de axioms_seq_quant.prf avec des lambdas (all (^x ...)) et un compteur de variables propres
Q=../scripts/axioms_seq_ho.prf
bc seqho_inst       $Q "seq nil (cons (imp (all (^x (p x))) (p a)) nil)" --higher-order
bc seqho_distr      $Q "seq nil (cons (imp (all (^x (imp (p x) (q x)))) (imp (all (^x (p x))) (all (^x (q x))))) nil)" --higher-order
bc seqho_exall      $Q "seq nil (cons (imp (ex (^x (all (^y (r x y))))) (all (^y (ex (^x (r x y)))))) nil)" --higher-order
bc seqho_allex_non  $Q "seq nil (cons (imp (all (^y (ex (^x (r x y))))) (ex (^x (all (^y (r x y)))))) nil)" --higher-order
bc seqho_negall     $Q "seq nil (cons (imp (not (all (^x (p x)))) (ex (^x (not (p x))))) nil)" --higher-order
bc seqho_const_dom  $Q "seq nil (cons (imp (all (^x (or P (q x)))) (or P (all (^x (q x))))) nil)" --higher-order
bc seqho_and_all    $Q "seq nil (cons (imp (all (^x (and (p x) (q x)))) (and (all (^x (p x))) (all (^x (q x))))) nil)" --higher-order
bc seqho_buveur1    $Q "seq nil (cons (ex (^x (imp (p x) (all (^y (p y)))))) nil)" --higher-order
bc seqho_buveur     $Q "seq nil (cons (exm (s z) (^x (imp (p x) (all (^y (p y)))))) nil)" --higher-order
bc seqho_deux       $Q "seq nil (cons (imp (allm (s z) (^x (imp (p x) (p (f x))))) (imp (p a) (p (f (f a))))) nil)" --higher-order
bc seqho_sans_os    $Q "seq nil (cons (imp (all (^x (imp (p x) (q x)))) (imp (all (^x (p x))) (all (^x (q x))))) nil)"
# Arithmétique de Peano (scripts/axioms_seq_peano.prf) : égalité, calcul, réécriture, induction (alli)
Q=../scripts/axioms_seq_peano.prf
bc pa_2plus2        $Q "seq nil (cons (eq (plus (succ (succ zero)) (succ (succ zero))) (succ (succ (succ (succ zero))))) nil)" --term-depth 8
bc pa_2fois2        $Q "seq nil (cons (eq (times (succ (succ zero)) (succ (succ zero))) (succ (succ (succ (succ zero))))) nil)" --term-depth 12
bc pa_non_2plus2    $Q "seq nil (cons (eq (plus (succ (succ zero)) (succ (succ zero))) (succ (succ zero))) nil)" --term-depth 8
bc pa_s_ne_0        $Q "seq nil (cons (all (not (eq (succ (v z)) zero))) nil)" --term-depth 8
bc pa_inj           $Q "seq nil (cons (all (all (imp (eq (succ (v (s z))) (succ (v z))) (eq (v (s z)) (v z))))) nil)" --term-depth 9
bc pa_zero_plus     $Q "seq nil (cons (alli (eq (plus zero (v z)) (v z))) nil)" --term-depth 9
bc pa_sans_ind      $Q "seq nil (cons (all (eq (plus zero (v z)) (v z))) nil)" --term-depth 9
bc pa_succ_plus     $Q "seq nil (cons (all (alli (eq (plus (succ (v (s z))) (v z)) (succ (plus (v (s z)) (v z)))))) nil)" --term-depth 10
bc pa_assoc         $Q "seq nil (cons (all (all (alli (eq (plus (plus (v (s (s z))) (v (s z))) (v z)) (plus (v (s (s z))) (plus (v (s z)) (v z))))))) nil)" --term-depth 10
bc pa_un_fois       $Q "seq nil (cons (alli (eq (times (succ zero) (v z)) (v z))) nil)" --term-depth 10
bc pa_pred          $Q "seq nil (cons (alli (or (eq (v z) zero) (ex (eq (v (s z)) (succ (v z)))))) nil)" --term-depth 9
bc pa_non_all0      $Q "seq nil (cons (alli (eq (v z) zero)) nil)" --term-depth 9
# Règle Thm (utiliser un théorème, scripts/axioms_seq_peano_thm.prf) : but seqt L G D, théorèmes de L démontrés
# puis mis en hypothèses
Q=../scripts/axioms_seq_peano_thm.prf
PZ="(alli (eq (plus zero (v z)) (v z)))"; PT="(alli (eq (times zero (v z)) zero))"
PG="(all (eq (plus (plus zero (v z)) zero) (v z)))"
bc pth_sans         $Q "seq nil (cons $PG nil)" --term-depth 9
bc pth_zero_plus    $Q "seqt (cons $PZ nil) nil (cons $PG nil)" --term-depth 9
bc pth_deux         $Q "seqt (cons $PZ (cons $PT nil)) nil (cons (all (eq (plus zero (times zero (v z))) zero)) nil)" --term-depth 9
bc pth_faux         $Q "seqt (cons (alli (eq (v z) zero)) nil) nil (cons (all (eq (v z) zero)) nil)" --term-depth 9
# Théorie naïve des ensembles gardée (scripts/axioms_sets.prf) : compréhension, prop, Russell
Q=../scripts/axioms_sets.prf
bc ens_inter_comm   $Q "seq nil (cons (imp (in a (inter A B)) (in a (inter B A))) nil)" --term-depth 6
bc ens_demorgan     $Q "seq nil (cons (imp (in a (compl (union A B))) (in a (inter (compl A) (compl B)))) nil)" --term-depth 7
bc ens_distrib      $Q "seq nil (cons (imp (in a (inter A (union B C))) (in a (union (inter A B) (inter A C)))) nil)" --term-depth 6
bc ens_non          $Q "seq nil (cons (imp (in a (union A B)) (in a (inter A B))) nil)" --term-depth 6
bc ens_russell      $Q "seq nil (cons (in R R) nil)" --term-depth 6
bc ens_prop_russell $Q "prop (in R R)"
bc ens_coupe_gardee $Q "seq2 nil (cons bot nil)" --term-depth 6
bc ens_coupe_libre  $Q "useq2 nil (cons bot nil)" --term-depth 6
# Théorie des ensembles gardée avec quantificateurs (scripts/axioms_sets_quant.prf) : de Bruijn, témoins, candidates
Q=../scripts/axioms_sets_quant.prf
X='(all (and (imp (in (v z) (set (not (in (v z) (v z))))) (not (in (v z) (v z)))) (imp (not (in (v z) (v z))) (in (v z) (set (not (in (v z) (v z))))))))'
bc ensq_inter_incl  $Q "seq nil (cons (all (imp (in (v z) (inter A B)) (in (v z) A))) nil)" --term-depth 9
bc ensq_compr       $Q "seq nil (cons (all (imp (in (v z) (set (and (in (v z) A) (in (v z) B)))) (in (v z) B))) nil)" --term-depth 11
bc ensq_all_and     $Q "seq nil (cons (imp (all (and (in (v z) A) (in (v z) B))) (and (all (in (v z) A)) (all (in (v z) B)))) nil)" --term-depth 9
bc ensq_neg_ex      $Q "seq nil (cons (imp (not (ex (in (v z) A))) (all (not (in (v z) A)))) nil)" --term-depth 10
bc ensq_vide        $Q "seq nil (cons (not (ex (in (v z) empty))) nil)" --term-depth 8
bc ensq_non         $Q "seq nil (cons (imp (ex (in (v z) A)) (all (in (v z) A))) nil)" --term-depth 8
bc ensq_russell_thm $Q "seq nil (cons (not (ex (all (and (imp (in (v z) (v (s z))) (not (in (v z) (v z)))) (imp (not (in (v z) (v z))) (in (v z) (v (s z)))))))) nil)" --term-depth 14
bc ensq_x           $Q "seq nil (cons $X nil)" --term-depth 14
bc ensq_non_x       $Q "seq nil (cons (not $X) nil)" --term-depth 14
bc ensq_pr_x        $Q "pr $X"
bc ensq_coupe_gardee $Q "seq2 nil (cons bot nil)" --term-depth 14
bc ensq_coupe_libre $Q "useq2 nil (cons bot nil)" --term-depth 14
# Lambda-calcul simplement typé (scripts/axioms_types.prf) : typage, inférence, recherche de termes normaux
Q=../scripts/axioms_types.prf
bc typ_id           $Q "type nil (lam (var z)) (arr p p)" --term-depth 5
bc typ_k            $Q "type nil (lam (lam (var (s z)))) ?T" --term-depth 5
bc typ_s            $Q "type nil (lam (lam (lam (app (app (var (s (s z))) (var z)) (app (var (s z)) (var z)))))) ?T" --term-depth 6
bc typ_delta        $Q "type nil (lam (app (var z) (var z))) ?T" --term-depth 6
bc typ_plus         $Q "type nil (lam (lam (iter (var (s z)) (var z) (lam (succ (var z)))))) ?T" --term-depth 7
bc typ_erreur       $Q "type nil (succ (lam (var z))) ?T" --term-depth 5
bc hab_k            $Q "chk nil ?M (arr p (arr q p))" --term-depth 5
bc hab_prod         $Q "chk nil ?M (arr (prod p q) (prod q p))" --term-depth 5
bc hab_deux         $Q "chk nil ?M (arr p (arr p p))" --term-depth 5
bc hab_peirce       $Q "chk nil ?M (arr (arr (arr p q) p) p)" --term-depth 5
bc chk_s            $Q "chk nil (lam (lam (lam (app (app (var (s (s z))) (var z)) (app (var (s z)) (var z)))))) (arr (arr p (arr q r)) (arr (arr p q) (arr p r)))" --term-depth 9
bc non_nat          "$T/axioms_nat.prf" "nat foo"
bc limite           "$T/axioms_fonction_infinie.prf" "p zero" --max 200
bc id_ancestor      axioms_famille.prf "ancestor allan eve" --id
bc id_non_ancestor  axioms_famille.prf "ancestor eve allan" --id
# Buts avec variables ?x : toutes les réponses, chacune avec sa preuve vérifiée
bc var_ancestor     axioms_famille.prf "ancestor allan ?x"
bc var_gauche       "$T/axioms_famille_gauche.prf" "ancestor ?x hugo"
bc var_cousin       axioms_famille.prf "cousin ?a ?b"
bc var_aucune       axioms_famille.prf "ancestor ?x ?x"
bc var_limite       "$T/axioms_nat.prf" "nat ?n" --max 12
bc var_libre        "$T/axioms_variables.prf" "egal ?a ?b"
bc var_renommage    "$T/axioms_variables.prf" "p ?a ?b"
bc var_id           axioms_famille.prf "ancestor allan ?x" --id
# Preuve la plus courte (--shortest) : sans l'option, la première preuve trouvée est plus longue
bc court_premiere   "$T/axioms_court.prf" "ch z d"
bc court            "$T/axioms_court.prf" "ch z d" --shortest
bc court_var        "$T/axioms_court.prf" "ch ?x d" --shortest
bc court_non        "$T/axioms_court.prf" "ch d a" --shortest
bc court_id         "$T/axioms_court.prf" "ch z d" --shortest --id
# Écriture du résultat dans un script (--write), relu par la version testée
bcw ecrit           axioms_famille.prf "grandparent allan charles"
bcw ecrit_var       "$T/axioms_court.prf" "ch ?x d" --shortest
# Partage des sous-preuves (--share) : lemmes & lemma1 (...).
bc partage          "$T/axioms_partage.prf" "common brenda charles eve" --share
bc partage_var      axioms_famille.prf "ancestor ?x eve" --share
bc partage_aucun    axioms_famille.prf "grandparent allan charles" --share
bc partage_id       axioms_famille.prf "grandparent allan charles" --share --id
bcw partage_ecrit   "$T/axioms_court.prf" "ch ?x d" --shortest --share
# Explication d'un « non » (--why) : sous-buts en échec et feuilles qu'aucun axiome ne conclut
bc why_gp           axioms_famille.prf "grandparent brenda eve" --why
bc why_ancestor     axioms_famille.prf "ancestor eve allan" --why
bc why_var          "$T/axioms_court.prf" "ch d ?y" --why
bc why_limite       "$T/axioms_fonction_infinie.prf" "p zero" --max 8 --why
bc why_coupe        "$T/axioms_fonction_infinie.prf" "p zero" --max 300 --why
bc why_oui          axioms_famille.prf "grandparent allan charles" --why
bc why_id           axioms_famille.prf "ancestor eve allan" --why --id
# Symboles de fonction (--term-depth N) : appels généralisés, réponses plus profondes écartées
bc td_non           "$T/axioms_fonction_infinie.prf" "p zero" --term-depth 3
bc td_why           "$T/axioms_fonction_infinie.prf" "p zero" --term-depth 3 --why
bc td_nat           "$T/axioms_nat.prf" "nat ?n" --term-depth 4
bc td_but           "$T/axioms_nat.prf" "nat (s (s (s zero)))" --term-depth 1
bc td_peano         "$T/axioms_peano.prf" "plus ?a ?b (s (s zero))" --term-depth 2
bc td_peano_inf     "$T/axioms_peano.prf" "plus ?a (s zero) ?c" --term-depth 3
bc td_id            "$T/axioms_nat.prf" "nat zero" --term-depth 3 --id
# Axiome écrit pour le noyau (MP (imp [*] = [*])) : ignoré, pas lu comme le fait imp [*]
bc style_noyau      ../scripts/axioms_prop-v10.prf "imp p p" --term-depth 3
# Clauses gardées ^x… (P1 (… (C = [*]))) de D+T (scripts/axioms_clauses.prf) : preuve $(D G ; A t… ; D [*])
C=../scripts/axioms_clauses.prf
bc gardee_prop      $C "prop (imp p1 (imp p1 p1))"
bc gardee_ak        $C "thm (imp p1 (imp p1 p1))" --term-depth 4
bc gardee_premiere  $C "thm (imp p1 (imp p1 p1))"   # arrêt à la première réponse (MP sans fin)
bc gardee_id        $C "thm (imp p1 (imp p1 p1))" --id
bc gardee_why       $C "thm (imp p2 (imp p1 p2))" --term-depth 4 --why
bcw gardee_mp       $C "thm (imp p1 p1)" --term-depth 5 --share
# Ordre supérieur (scripts/safe_logic.prf) : MP ^p ^q (prop p (prop q (imp p q (p q))) = I), la variable
# p en position de fonction est une prémisse ; --exclude écarte les réponses contenant p2, p3, bot
H=../scripts/safe_logic.prf
bc ho_ak            $H "imp p2 (imp p1 p2)" --term-depth 4
bcw ho_mp           $H "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --share
bc ho_var           $H "imp ?x ?x" --term-depth 3 --exclude p2,p3,bot
bc ho_why           $H "imp p1 p2" --term-depth 3 --exclude p3,bot --why
bc ho_id_exclude    $H "imp p1 p1" --exclude p2 --id
# Clauses de valeur (RPA ^p (prop p (imp (imp (imp p bot) bot) p) = top), top non défini) : buts l = top ;
# une prémisse démontrée avec la valeur top laisse la marque (MP conclut top q = [*])
F="imp (imp (imp p1 bot) bot) p1"
bc top_rpa          $H "$F" top --term-depth 3
bc top_id           $H "$F" top --id
bc top_var          $H "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3
bcw top_mp          $H "top (imp p1 ($F))" --term-depth 5 --exclude p2,p3 --share
bc top_non          $H "$F" --term-depth 3 --exclude p2,p3
bc top_mauvais      $H "$F" bot
# --forward (point 8) : predicats satures en avant, consultes par le chainage arriere
bc fw_trace         axioms_famille.prf "grandparent allan charles" --forward parent --trace
bc fw_why           axioms_famille.prf "ancestor eve allan" --forward parent --why
bc fw_safe          $H "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --forward prop --share
bc fw_court         $H "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --forward prop --shortest --share
bc fw_var           $H "imp ?p ?p" --term-depth 4 --exclude p2,p3,bot --forward prop
bc fw_max           $H "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --exclude p2,p3 --forward prop --forward-max 100
bc fw_id            axioms_famille.prf "ancestor eve allan" --forward parent --id
# Chaînage avant (python/forward_chaining.py, approche 2) : saturation semi-naïve à partir des faits,
# mêmes clauses et mêmes preuves ; attendus dans tests/expected/forward_chaining/
fc () { # nom script but [options...]
  nom=$1; f=$2; but=$3; shift 3
  exp="$ROOT/tests/expected/forward_chaining/$nom.txt"
  python3 forward_chaining.py "$f" "$but" --pl "$BIN" "$@" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$exp"; then echo "ok   forward_chaining $nom"; else echo "FAIL forward_chaining $nom"; fail=1; fi
}
fc grandparent      axioms_famille.prf "grandparent allan charles"
fc cousin           axioms_famille.prf "cousin charles gina"
fc non              axioms_famille.prf "grandparent brenda eve"
fc var              axioms_famille.prf "ancestor allan ?x"
fc gauche           "$T/axioms_famille_gauche.prf" "ancestor allan eve"
fc partage          "$T/axioms_partage.prf" "common brenda charles eve" --share
fc trace            "$T/axioms_nat.prf" "nat (s (s zero))" --trace
fc peano            "$T/axioms_peano.prf" "plus ?a ?b (s (s zero))" --term-depth 2
fc peano_td1        "$T/axioms_peano.prf" "plus ?a ?b (s (s zero))" --term-depth 1
fc sans_fait        "$T/axioms_fonction_infinie.prf" "p zero"
fc limite           "$T/axioms_nat.prf" "nat ?n" --max 3
fc deriv32          ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share
fc safe_mp          ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --share
fc rpa              ../scripts/safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --term-depth 3 --exclude p2,p3
fc rpa_var          ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3
fc option           axioms_famille.prf "ancestor eve allan" --id
# --magic : saturation guidee par le but (magic sets)
fc magic_trace      axioms_famille.prf "grandparent allan charles" --magic --trace
fc magic_non        axioms_famille.prf "grandparent brenda eve" --magic
fc magic_var        axioms_famille.prf "ancestor allan ?x" --magic
fc magic_peano      "$T/axioms_peano.prf" "plus ?a ?b (s (s zero))" --term-depth 2 --magic
fc magic_limite     "$T/axioms_fonction_infinie.prf" "p zero" --magic --max 50
fc magic_deriv32    ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share --magic
fc magic_safe_mp    ../scripts/safe_logic.prf "imp p1 p1" --term-depth 4 --exclude p2,p3,bot --share --magic
fc magic_rpa_var    ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --magic
fc magic_ak_rpa     ../scripts/safe_logic.prf "top (imp p1 (imp (imp (imp p1 bot) bot) p1))" --term-depth 5 --magic
# faits clos (point 3) : chaine de 40 faits
fc chaine           "$T/axioms_chaine.prf" "ancestor n0 n40" --share
fc magic_chaine     "$T/axioms_chaine.prf" "ancestor n0 n40" --share --magic
# --shortest (point 5) : la preuve qui a le moins de passes n'est pas la plus courte ; propagation
fc court_premiere   "$T/axioms_court_avant.prf" "s"
fc court            "$T/axioms_court_avant.prf" "s" --shortest --trace
fc court_magic      "$T/axioms_court_avant.prf" "s" --shortest --magic
fc court_var        "$T/axioms_court.prf" "ch ?x d" --shortest
fc court_non        "$T/axioms_court.prf" "ch d a" --shortest
fc court_deriv32    ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --shortest --share
# --why (point 6) : explication d'un echec a partir des faits calcules
fc why_ancestor     axioms_famille.prf "ancestor eve allan" --why
fc why_var          "$T/axioms_court.prf" "ch d ?y" --why
fc why_oui          axioms_famille.prf "grandparent allan charles" --why
fc why_limite       "$T/axioms_nat.prf" "nat (s (s (s zero)))" --max 3 --why
fc why_td           ../scripts/axioms_clauses.prf "thm (imp p1 p2)" --term-depth 5 --why
fc why_exclude      ../scripts/safe_logic.prf "imp p1 p2" --term-depth 3 --exclude p2,p3,bot --why
fc why_magic        axioms_famille.prf "ancestor eve allan" --magic --why
fc but_sans_forme_normale ../scripts/axioms_seq_classical.prf "seq nil (cons ((^x (imp (x x) bot)) (^x (imp (x x) bot))) nil)"
fc def_illisible    ../tests/scripts/illisible.prf "q a"
rm -f "$TMP/ecrit.prf"
fc ecrit            axioms_famille.prf "grandparent allan charles" --write "$TMP/ecrit.prf"
if cmp -s "$TMP/ecrit.prf" "$ROOT/tests/expected/forward_chaining/ecrit.prf"; then echo "ok   forward_chaining ecrit (script écrit)"
else echo "FAIL forward_chaining ecrit (script écrit)"; fail=1; fi
# --dump (point 9) : tous les faits calcules ecrits comme lemmes & factN (...), relus par pl
fcd () { # nom script but [options...] : comme fc, puis compare le fichier ecrit
  nom=$1; rm -f "$TMP/$nom.prf"
  fc "$@" --dump "$TMP/$nom.prf"
  if cmp -s "$TMP/$nom.prf" "$ROOT/tests/expected/forward_chaining/$nom.prf"; then echo "ok   forward_chaining $nom (faits écrits)"
  else echo "FAIL forward_chaining $nom (faits écrits)"; fail=1; fi
}
fcd dump_famille    axioms_famille.prf "ancestor ?x ?y"
fcd dump_non        axioms_famille.prf "ancestor eve allan"
fcd dump_peano      "$T/axioms_peano.prf" "plus ?a ?b (s (s zero))" --term-depth 3
fcd dump_top        ../scripts/safe_logic.prf "imp (imp (imp ?p bot) bot) ?p" top --term-depth 3 --exclude p2,p3 --magic
# Recherche équationnelle (python/equational_search.py) : buts l = r par réécriture
eqs () { # nom script l r [options...] : comme bc, attendu dans tests/expected/equational_search/
  nom=$1; f=$2; l=$3; r=$4; shift 4
  exp="$ROOT/tests/expected/equational_search/$nom.txt"
  python3 equational_search.py "$f" "$l" "$r" --pl "$BIN" "$@" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$exp"; then echo "ok   equational_search $nom"; else echo "FAIL equational_search $nom"; fail=1; fi
}
eqs groupe          "$T/axioms_groupe.prf" "mul (inv a) (mul a b)" "b"
eqs groupe_long     "$T/axioms_groupe.prf" "mul (mul a b) (mul (inv b) (inv a))" "e"
eqs cote_droit      "$T/axioms_groupe.prf" "b" "mul (inv a) (mul a b)"
# Réécriture sous des lambdas : pl-v12 ne calcule pas la conclusion d'une instance d'axiome placée
# sous deux lambdas ([[assoc (inv '*) '* *]]) et bloque la chaîne ; accepté depuis pl-v13 (et par faith)
if [ "$VER" != pl-v12 ]; then
  eqs lambda        "$T/axioms_groupe.prf" "^y ^w (mul (inv y) (mul y w))" "^y ^w w"
fi
eqs trivial         "$T/axioms_groupe.prf" "[*] a" "a"
eqs non             "$T/axioms_groupe.prf" "mul a b" "mul b a" --max-size 9
eqs limite          "$T/axioms_groupe.prf" "mul (inv a) (mul a b)" "b" --max 3
eqs combinateurs    "$T/axioms_combinateurs.prf" "s k k a" "a"
eqs peano           "$T/axioms_combinateurs.prf" "add (suc (suc zero)) (suc zero)" "suc (suc (suc zero))"
eqs etoile          "$T/axioms_combinateurs.prf" "f a" "[*]"
eqs horn            axioms_famille.prf "grandparent allan charles" "[*]"
eqs variables       "$T/axioms_groupe.prf" "mul a ?x" "a"
# Sens expansifs (amelioration 1 : x -> mul x e, e -> mul (inv ?x) ?x) et recherche meilleur d'abord
# (amelioration 3) ; --breadth : en largeur niveau par niveau (chaine la plus courte) ; --no-expand
eqs inverse         "$T/axioms_groupe.prf" "inv (inv a)" "a"
eqs inverse_e       "$T/axioms_groupe.prf" "inv e" "e"
eqs inverse_mul     "$T/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)"
eqs largeur         "$T/axioms_groupe.prf" "inv (inv a)" "a" --breadth
eqs sans_expansion  "$T/axioms_groupe.prf" "inv (inv a)" "a" --no-expand
eqs option          "$T/axioms_groupe.prf" "inv (inv a)" "a" --depth 3
# Completion de Knuth-Bendix (amelioration 2) : --complete, --precedence, --max-rules
eqs kb_groupe       "$T/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)" --complete
eqs kb_non          "$T/axioms_groupe.prf" "mul a b" "mul b a" --complete
eqs kb_peano        "$T/axioms_combinateurs.prf" "add (suc zero) (suc zero)" "add zero (suc (suc zero))" --complete
eqs kb_precedence   "$T/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)" --precedence mul,inv,e
eqs kb_commutatif   "$T/axioms_commutatif.prf" "plus a zero" "a" --complete
eqs kb_divergent    "$T/axioms_divergent.prf" "f (g (f a))" "g (f a)" --max-rules 5
rm -f "$TMP/kb_ecrit.prf"
eqs kb_ecrit        "$T/axioms_groupe.prf" "mul (inv (inv a)) b" "mul a b" --complete --write "$TMP/kb_ecrit.prf"
if cmp -s "$TMP/kb_ecrit.prf" "$ROOT/tests/expected/equational_search/kb_ecrit.prf"; then echo "ok   equational_search kb_ecrit (script écrit)"
else echo "FAIL equational_search kb_ecrit (script écrit)"; fail=1; fi
# Variables dans le but (amelioration 4) : surreduction (normalisante avec --complete)
eqs var_groupe      "$T/axioms_groupe.prf" "mul ?x a" "e" --complete
eqs var_deux        "$T/axioms_groupe.prf" "mul ?x ?y" "e" --complete
eqs var_peano       "$T/axioms_combinateurs.prf" "add ?x ?y" "suc (suc zero)" --complete
eqs var_reponses    "$T/axioms_combinateurs.prf" "add ?x (suc zero)" "suc (suc zero)" --answers 3
eqs var_etoile      axioms_famille.prf "ancestor ?x" "[*]"
rm -f "$TMP/var_ecrit.prf"
eqs var_ecrit       "$T/axioms_groupe.prf" "mul (mul a ?x) ?y" "b" --complete --answers 2 --write "$TMP/var_ecrit.prf"
if cmp -s "$TMP/var_ecrit.prf" "$ROOT/tests/expected/equational_search/var_ecrit.prf"; then echo "ok   equational_search var_ecrit (script écrit)"
else echo "FAIL equational_search var_ecrit (script écrit)"; fail=1; fi
# Completion ordonnee (amelioration 5) : --ordered, equations non orientables (commutativite) gardees
eqs ord_commutatif  "$T/axioms_commutatif.prf" "plus a (plus b zero)" "plus b a" --ordered
eqs ord_monoide     "$T/axioms_monoide_commutatif.prf" "plus (plus a zero) (plus b a)" "plus a (plus a b)" --ordered
eqs ord_non         "$T/axioms_monoide_commutatif.prf" "plus a b" "plus a c" --ordered
eqs ord_var         "$T/axioms_monoide_commutatif.prf" "plus ?x a" "plus a b" --ordered --max 300
eqs ord_abelien     "$T/axioms_groupe_abelien.prf" "inv (mul a b)" "mul (inv a) (inv b)" --ordered --max-rules 20
eqs ord_defaut      "$T/axioms_groupe_abelien.prf" "mul a (mul b (inv a))" "b" --ordered
# Options reprises des autres prototypes (amelioration 6) : --why, --share, script ecrit relu comme bibliotheque
eqs why_expand      "$T/axioms_groupe.prf" "inv (inv a)" "a" --no-expand --why
eqs why_taille      "$T/axioms_groupe.prf" "mul a (mul b (mul a b))" "e" --why --max-size 9 --max 3000
eqs share_var       "$T/axioms_groupe.prf" "mul (mul a ?x) ?y" "b" --complete --answers 3 --share
eqs but_sans_forme_normale ../scripts/axioms_seq_classical.prf "a" "(^x (imp (x x) bot)) (^x (imp (x x) bot))"
eqs def_illisible   ../tests/scripts/illisible.prf "q a" "b"
rm -f "$TMP/share_ecrit.prf"
eqs share_ecrit     "$T/axioms_monoide_commutatif.prf" "plus (plus a (plus b c)) (plus (plus d e) (plus a b))" "plus (plus b a) (plus (plus e d) (plus (plus c b) a))" --ordered --share --write "$TMP/share_ecrit.prf"
if cmp -s "$TMP/share_ecrit.prf" "$ROOT/tests/expected/equational_search/share_ecrit.prf"; then echo "ok   equational_search share_ecrit (script écrit)"
else echo "FAIL equational_search share_ecrit (script écrit)"; fail=1; fi
eqs bibliotheque    "$ROOT/tests/expected/equational_search/kb_ecrit.prf" "mul (inv (inv a)) (inv (inv b))" "mul a b"
rm -f "$TMP/ecrit.prf"
eqs ecrit           "$T/axioms_groupe.prf" "mul (inv a) (mul a b)" "b" --write "$TMP/ecrit.prf"
if cmp -s "$TMP/ecrit.prf" "$ROOT/tests/expected/equational_search/ecrit.prf"; then echo "ok   equational_search ecrit (script écrit)"
else echo "FAIL equational_search ecrit (script écrit)"; fail=1; fi
# Clôture par congruence (python/congruence_closure.py) : égalité entre termes clos, attendus dans
# tests/expected/congruence_closure/ ; « non » définitif sauf lambda dans un terme
ccl () { # nom script l r [options...]
  nom=$1; f=$2; l=$3; r=$4; shift 4
  exp="$ROOT/tests/expected/congruence_closure/$nom.txt"
  python3 congruence_closure.py "$f" "$l" "$r" --pl "$BIN" "$@" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$exp"; then echo "ok   congruence_closure $nom"; else echo "FAIL congruence_closure $nom"; fail=1; fi
}
ccl f_a             "$T/axioms_congruence.prf" "f a" "a"
ccl deux_args       "$T/axioms_congruence.prf" "g c d" "e"
ccl fonction        "$T/axioms_congruence.prf" "h (f a)" "k a"
ccl chemin          "$T/axioms_congruence.prf" "f (f a)" "f (f (f (f a)))"
ccl reflexif        "$T/axioms_congruence.prf" "a" "a"
ccl non             "$T/axioms_congruence.prf" "f a" "b"
ccl quantifie       "$T/axioms_congruence.prf" "m a a" "a"
ccl classes         "$T/axioms_congruence.prf" "g b d" "g c d" --classes
ccl share           "$T/axioms_congruence.prf" "f (f a)" "f (f (f (f a)))" --share
ccl chaine          "$T/axioms_congruence_chaine.prf" "g (f c0) c30" "g (f c30) c0"
ccl chaine_non      "$T/axioms_congruence_chaine.prf" "f c0" "c5"
ccl lambda          "$T/axioms_congruence_lambda.prf" "u" "^x x"
ccl lambda_non      "$T/axioms_congruence_lambda.prf" "u a" "a"
ccl variables       "$T/axioms_congruence.prf" "f ?x" "a"
ccl option          "$T/axioms_congruence.prf" "f a" "a" --foo
ccl def_illisible   ../tests/scripts/illisible.prf "q a" "b"
rm -f "$TMP/ecrit.prf"
ccl ecrit           "$T/axioms_congruence.prf" "h (f a)" "k a" --write "$TMP/ecrit.prf"
if cmp -s "$TMP/ecrit.prf" "$ROOT/tests/expected/congruence_closure/ecrit.prf"; then echo "ok   congruence_closure ecrit (script écrit)"
else echo "FAIL congruence_closure ecrit (script écrit)"; fail=1; fi
# Simplification (python/simp.py) : règles orientées par la LPO, formes normales, preuves recollées (--simp de
# backward_chaining.py, forward_chaining.py, equational_search.py)
sp () { # nom script l [r] [options...] : attendu dans tests/expected/simp/
  nom=$1; shift
  python3 simp.py "$@" --pl "$BIN" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$ROOT/tests/expected/simp/$nom.txt"; then echo "ok   simp $nom"; else echo "FAIL simp $nom"; fail=1; fi
}
SG="$T/axioms_groupe.prf"; SM="$T/axioms_simp_mixte.prf"
sp preuve           "$SG" "mul (mul e a) (mul (inv b) b)" "a"
sp formes_differentes "$SG" "inv (inv (mul e a))" "mul a e"
sp non_confluent    "$SG" "mul (mul (inv a) a) b" "b"
sp un_terme         "$SG" "mul (mul e a) (inv a)" --trace
sp non_orientee     "$T/axioms_monoide_commutatif.prf" "plus (plus zero a) b" "plus b a"
sp variables        "$SG" "mul ?x a" "a"
sp lambda           "$T/axioms_combinateurs.prf" "k [*] a" "[*]"
sp max_pas          "$SG" "mul (mul e a) (mul (inv b) b)" "a" --max-steps 2
sp option           "$SG" "a" "a" --foo
rm -f "$TMP/ecrit.prf"
sp ecrit            "$SG" "mul (mul e a) (mul (inv b) b)" "a" --write "$TMP/ecrit.prf"
if cmp -s "$TMP/ecrit.prf" "$ROOT/tests/expected/simp/ecrit.prf"; then echo "ok   simp ecrit (script écrit)"
else echo "FAIL simp ecrit (script écrit)"; fail=1; fi
eqs simp_egales     "$SG" "mul (mul e a) (mul (inv b) b)" "a" --simp
eqs simp_recolle    "$SG" "inv (inv (mul e a))" "mul a e" --simp
eqs simp_complete   "$SG" "inv (mul (mul e a) b)" "mul (inv b) (inv a)" --simp --complete
bc simp_sans        "$SM" "pair (plus (succ zero) (succ zero))"
bc simp_but         "$SM" "pair (plus (succ zero) (succ zero))" --simp
bc simp_clause      "$SM" "bon (plus zero (succ (succ zero)))" --simp
bc simp_variables   "$SM" "pair ?x" --simp
fc simp_but         "$SM" "pair (plus (succ zero) (succ zero))" --simp
fc simp_clause      "$SM" "bon (plus zero (succ (succ zero)))" --simp --magic
# Bibliothèque de lemmes (--library, --lemma, --generalize) : la bibliothèque grandit d'un cas au suivant
# (ordre des cas important), sorties attendues et bibliothèques écrites dans tests/expected/lemma/
mkdir "$TMP/lib"
lem () { # nom programme script l [r] [options...]
  nom=$1; shift
  python3 "$@" --pl "$BIN" > "$TMP/bc" 2>&1
  echo "exit code: $?" >> "$TMP/bc"
  sed -e "s#$BIN#PL#g" -e "s/^$VER check/pl check/" -e "s#$TMP/##g" "$TMP/bc" > "$TMP/out"
  if cmp -s "$TMP/out" "$ROOT/tests/expected/lemma/$nom.txt"; then echo "ok   lemma $nom"; else echo "FAIL lemma $nom"; fail=1; fi
}
G1="inv (mul (mul c d) f)"; G2="mul (inv f) (mul (inv d) (inv c))"
F="(imp (and q r) (or q r))"
lem es_general       equational_search.py "$T/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)" --library "$TMP/lib/groupe.prf" --lemma inv_mul --generalize a,b
lem es_sans          equational_search.py "$T/axioms_groupe.prf" "$G1" "$G2"
lem es_utilise       equational_search.py "$T/axioms_groupe.prf" "$G1" "$G2" --library "$TMP/lib/groupe.prf"
lem es_lemme_lemme   equational_search.py "$T/axioms_groupe.prf" "$G1" "$G2" --library "$TMP/lib/groupe.prf" --lemma inv_mul3 --generalize c,d,f
lem es_utilise3      equational_search.py "$T/axioms_groupe.prf" "$G1" "$G2" --library "$TMP/lib/groupe.prf"
lem es_completion    equational_search.py "$T/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)" --complete --library "$TMP/lib/kb.prf" --lemma im --generalize a,b
lem es_completion_lu equational_search.py "$T/axioms_groupe.prf" "inv (mul c d)" "mul (inv d) (inv c)" --library "$TMP/lib/kb.prf"
lem bc_tiers         backward_chaining.py ../scripts/axioms_seq_classical.prf "seq nil (cons (or p (not p)) nil)" --term-depth 4 --library "$TMP/lib/seq.prf" --lemma tiers --generalize p
lem bc_tiers_lu      backward_chaining.py ../scripts/axioms_seq_classical.prf "seq nil (cons (or $F (not $F)) nil)" --term-depth 7 --library "$TMP/lib/seq.prf"
lem bc_share         backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --share --library "$TMP/lib/share.prf" --lemma id_p1
lem bc_share_lu      backward_chaining.py ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --term-depth 5 --library "$TMP/lib/share.prf"
lem fc_lemme         forward_chaining.py axioms_famille.prf "grandparent allan charles" --library "$TMP/lib/famille.prf" --lemma gac
lem fc_lu            forward_chaining.py axioms_famille.prf "grandparent allan charles" --library "$TMP/lib/famille.prf"
lem cc_lemme         congruence_closure.py "$T/axioms_congruence.prf" "f a" "a" --library "$TMP/lib/cc.prf" --lemma fa
lem cc_lu            congruence_closure.py "$T/axioms_congruence.prf" "g (f a) d" "g a d" --library "$TMP/lib/cc.prf"
lem sans_bibliotheque  equational_search.py "$T/axioms_groupe.prf" "inv e" "e" --lemma inv_e
lem nom_pris         equational_search.py "$T/axioms_groupe.prf" "inv e" "e" --library "$TMP/lib/err.prf" --lemma mul
lem nom_de_la_bibliotheque  equational_search.py "$T/axioms_groupe.prf" "inv e" "e" --library "$TMP/lib/groupe.prf" --lemma inv_mul
lem generalise_axiome  equational_search.py "$T/axioms_groupe.prf" "inv e" "e" --library "$TMP/lib/err.prf" --lemma inv_e --generalize e
lem generalise_absent  equational_search.py "$T/axioms_groupe.prf" "inv c" "c" --library "$TMP/lib/err.prf" --lemma inv_c --generalize zz
lem generalise_seul  equational_search.py "$T/axioms_groupe.prf" "inv e" "e" --generalize e
lem generalise_share equational_search.py "$T/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)" --library "$TMP/lib/err.prf" --lemma im2 --generalize a,b --share
lem but_variables    backward_chaining.py axioms_famille.prf "ancestor allan ?x" --library "$TMP/lib/err.prf" --lemma anc
lem bibliotheque_script  congruence_closure.py "$T/axioms_congruence.prf" "f a" "a" --library "$T/axioms_congruence.prf" --lemma fa2
lem pas_de_preuve    backward_chaining.py axioms_famille.prf "parent charles allan" --library "$TMP/lib/err.prf" --lemma pca
lem hb_lemme         hilbert.py ../scripts/axioms_prop-v10.prf "imp p p" --library "$TMP/lib/hilbert.prf" --lemma id --generalize p
lem hb_lu            hilbert.py ../scripts/axioms_prop-v10.prf "imp (imp q r) (imp q r)" --library "$TMP/lib/hilbert.prf"
lem hb_variables     hilbert.py ../scripts/axioms_ltn.prf "nec ?x" --library "$TMP/lib/err.prf" --lemma nx
lem pv_lemme         prove.py ../tests/scripts/axioms_groupe.prf "inv (mul a b)" "mul (inv b) (inv a)" --library "$TMP/lib/prove.prf" --lemma inv_mul --generalize a,b
lem pv_lu            prove.py ../tests/scripts/axioms_groupe.prf "$G1" "$G2" --library "$TMP/lib/prove.prf"
lem pv_plan          prove.py ../tests/scripts/axioms_groupe.prf "$G1" "$G2" --library "$TMP/lib/prove.prf" --lemma inv_mul3 --generalize c,d,f --plan
lem pv_variables     prove.py axioms_famille.prf "ancestor allan ?x" --library "$TMP/lib/err.prf" --lemma anc
lem pv_sans_bibliotheque  prove.py ../tests/scripts/axioms_groupe.prf "inv e" "e" --lemma inv_e
if [ -f "$TMP/lib/err.prf" ]; then echo "FAIL lemma pas_de_bibliotheque (lib/err.prf written)"; fail=1
else echo "ok   lemma pas_de_bibliotheque"; fi
# Règle Thm : 0 + x = x gardé dans une bibliothèque, puis prémisse de Thm lue dans la bibliothèque
lem pth_garde        backward_chaining.py ../scripts/axioms_seq_peano_thm.prf "seq nil (cons $PZ nil)" --term-depth 9 --library "$TMP/lib/peano.prf" --lemma zero_plus
lem pth_utilise      backward_chaining.py ../scripts/axioms_seq_peano_thm.prf "seqt (cons $PZ nil) nil (cons $PG nil)" --term-depth 9 --library "$TMP/lib/peano.prf"
for b in groupe kb seq share famille cc hilbert prove peano; do
  if cmp -s "$TMP/lib/$b.prf" "$ROOT/tests/expected/lemma/lib_$b.prf"; then echo "ok   lemma lib_$b (bibliothèque écrite)"
  else echo "FAIL lemma lib_$b (bibliothèque écrite)"; fail=1; fi
done
# Unification d'ordre supérieur (motifs de Miller) de backward_chaining.py --higher-order
python3 "$ROOT/tests/scripts/ordre_sup.py" > "$TMP/os" 2>&1
if cmp -s "$TMP/os" "$ROOT/tests/expected/backward_chaining/ordre_sup_unification.txt"; then echo "ok   backward_chaining ordre_sup_unification"
else echo "FAIL backward_chaining ordre_sup_unification"; fail=1; fi
# Fonction recherche_preuve des trois programmes (résultat structuré, pour les enchaîner)
python3 "$ROOT/tests/scripts/recherche_preuve.py" "$BIN" > "$TMP/api" 2>&1
if cmp -s "$TMP/api" "$ROOT/tests/expected/recherche_preuve/api.txt"; then echo "ok   recherche_preuve api"
else echo "FAIL recherche_preuve api"; fail=1; fi
# Axiomes seuls (python/axioms.py) : scripts/axioms_*.prf, données de prove.py, à jour avec les scripts
# copies écrites retirées (axioms_FOO.prf dont FOO.prf existe), scripts déjà réduits aux axiomes gardés
mkdir "$TMP/ax"; cp "$ROOT"/scripts/*.prf "$TMP/ax/"
for f in "$TMP"/ax/axioms_*.prf; do
  b=$(basename "$f"); [ -f "$TMP/ax/${b#axioms_}" ] && rm -f "$f"
done
python3 axioms.py "$TMP"/ax/*.prf > "$TMP/axout" 2>&1
echo "exit code: $?" >> "$TMP/axout"
ok=1
sed "s#$TMP/ax/##g" "$TMP/axout" | cmp -s - "$ROOT/tests/expected/prove/axioms.txt" || ok=0
for f in "$ROOT"/scripts/axioms_*.prf "$TMP"/ax/axioms_*.prf; do
  cmp -s "$ROOT/scripts/$(basename "$f")" "$TMP/ax/$(basename "$f")" || ok=0
done
if [ $ok = 1 ]; then echo "ok   prove axioms (scripts/axioms_*.prf)"; else echo "FAIL prove axioms (scripts/axioms_*.prf)"; fail=1; fi
# Choix de la méthode et des options (python/prove.py, étape 2 : analyse et plan, --plan)
pv () { # nom script l [r] [options...] : sortie et code comparés à tests/expected/prove/<nom>.txt
  nom=$1; shift
  python3 prove.py "$@" > "$TMP/pv" 2>&1
  echo "exit code: $?" >> "$TMP/pv"
  if cmp -s "$TMP/pv" "$ROOT/tests/expected/prove/$nom.txt"; then echo "ok   prove $nom"; else echo "FAIL prove $nom"; fail=1; fi
}
pv datalog          axioms_famille.prf "ancestor allan ?x" --plan
pv safe_logic       ../scripts/axioms_safe_logic.prf "imp p1 p1" --plan
pv valeur           ../scripts/axioms_safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top --plan
pv gardees          ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --plan
pv peano            "../tests/scripts/axioms_peano.prf" "plus ?a ?b (s (s zero))" --plan
pv groupe           "../tests/scripts/axioms_groupe.prf" "inv (mul a b)" "mul (inv b) (inv a)" --plan
pv surreduction     "../tests/scripts/axioms_groupe.prf" "mul ?x a" "e" --plan
pv seulement_eqs    "../tests/scripts/axioms_groupe.prf" "mul a b" --plan
pv commutatif       "../tests/scripts/axioms_monoide_commutatif.prf" "plus a b" "plus b a" --plan
pv melange          "../tests/scripts/axioms_combinateurs.prf" "f a" --plan
pv constante_gardee ../scripts/axioms_safe_logic.prf "imp ?x ?x" --plan
pv lob              ../scripts/axioms_lob_search.prf "C" --plan
pv option_inconnue  axioms_famille.prf "grandparent allan charles" --planx
pv ecrit_entree     axioms_famille.prf "grandparent allan charles" --write axioms_famille.prf
pv pl_absent        axioms_famille.prf "grandparent allan charles" --pl ../src/pl-absent
pv sans_forme_normale ../scripts/axioms_contrad-v12.prf "false" --plan
pv def_illisible    ../tests/scripts/illisible.prf "q a" --plan
pv but_illisible    axioms_famille.prf "parent (allan" --plan
pv but_sans_forme_normale ../scripts/axioms_seq_classical.prf "seq nil (cons ((^x (imp (x x) bot)) (^x (imp (x x) bot))) nil)" --plan
pv hilbert         ../scripts/axioms_ltn.prf "f" --plan
# Exécution du plan (étape 3) : essais dans l'ordre, preuves revérifiées par faith et la version testée
pvr () { # nom script l [r] [options...] : comme pv, avec --pl (chemin et nom de la version effacés)
  nom=$1; shift
  python3 prove.py "$@" --pl "$BIN" > "$TMP/pv" 2>&1
  echo "exit code: $?" >> "$TMP/pv"
  sed -e "s#$BIN#PL#g" -e "s/$VER check/pl check/" -e "s#$TMP/##g" "$TMP/pv" > "$TMP/out"
  if cmp -s "$TMP/out" "$ROOT/tests/expected/prove/$nom.txt"; then echo "ok   prove $nom"; else echo "FAIL prove $nom"; fail=1; fi
}
pvr run_datalog     axioms_famille.prf "grandparent allan charles"
pvr run_non         axioms_famille.prf "parent charles allan"
pvr run_reponses    axioms_famille.prf "ancestor allan ?x"
pvr run_safe_logic  ../scripts/axioms_safe_logic.prf "imp p1 p1"
pvr run_valeur      ../scripts/axioms_safe_logic.prf "imp (imp (imp p1 bot) bot) p1" top
pvr run_limite      ../scripts/axioms_clauses.prf "thm (imp p1 p1)" --time-limit 1
pvr run_peano       "../tests/scripts/axioms_peano.prf" "plus ?a ?b (s (s zero))"
pvr run_kb_non      "../tests/scripts/axioms_groupe.prf" "mul a b" "mul b a"
pvr run_ordonne     "../tests/scripts/axioms_monoide_commutatif.prf" "plus (plus a (plus b c)) (plus (plus d e) (plus (plus f g) h))" "plus h (plus (plus g f) (plus (plus e d) (plus c (plus b a))))"
pvr run_surreduction "../tests/scripts/axioms_groupe.prf" "mul ?x a" "e"
pvr run_melange     "../tests/scripts/axioms_combinateurs.prf" "f a"
pvr run_simp        "../tests/scripts/axioms_groupe.prf" "mul (mul e a) (mul (inv b) b)" "a"
pvr run_simp_recolle "../tests/scripts/axioms_groupe.prf" "inv (inv (mul e a))" "mul a e"
pv simp_mixte        "../tests/scripts/axioms_simp_mixte.prf" "bon (plus zero (succ (succ zero)))" --plan
pvr run_simp_mixte   "../tests/scripts/axioms_simp_mixte.prf" "bon (plus zero (succ (succ zero)))"
pv ordre_sup         ../scripts/axioms_seq_ho.prf "seq nil (cons (imp (all (^x (p x))) (ex (^x (p x)))) nil)" --plan
pvr run_ordre_sup    ../scripts/axioms_seq_ho.prf "seq nil (cons (imp (all (^x (p x))) (ex (^x (p x)))) nil)"
pvr run_ordre_sup_os "../tests/scripts/axioms_ordre_sup.prf" "all (^y (all (^x (r x y))))"
pvr run_constante  ../scripts/axioms_safe_logic.prf "imp ?x ?x"
pvr run_style_noyau ../scripts/axioms_prop-v10.prf "imp p p"
pvr run_hilbert     ../scripts/axioms_ltn.prf "f"
pvr run_verbose     axioms_famille.prf "grandparent allan charles" --verbose
rm -f "$TMP/prove_ecrit.prf"
pvr run_ecrit       axioms_famille.prf "ancestor ?x charles" --share --write "$TMP/prove_ecrit.prf"
if cmp -s "$TMP/prove_ecrit.prf" "$ROOT/tests/expected/prove/run_ecrit.prf"; then echo "ok   prove run_ecrit (script écrit)"
else echo "FAIL prove run_ecrit (script écrit)"; fail=1; fi
# Recherche à la Hilbert (python/hilbert.py) : modus ponens primitif, preuves revérifiées par la version testée
hb () { # nom script but [options...]
  nom=$1; f=$2; but=$3; shift 3
  python3 hilbert.py "$f" "$but" --pl "$BIN" "$@" > "$TMP/hb" 2>&1
  echo "exit code: $?" >> "$TMP/hb"
  sed -e "s/^$VER check/pl check/" -e "s#$TMP/##" "$TMP/hb" > "$TMP/out"
  if cmp -s "$TMP/out" "$ROOT/tests/expected/hilbert/$nom.txt"; then echo "ok   hilbert $nom"; else echo "FAIL hilbert $nom"; fail=1; fi
}
hb ltn_f            ../scripts/axioms_ltn.prf "f"
hb ltn_nec_f        ../scripts/axioms_ltn.prf "nec f"
hb ltn_reponse      ../scripts/axioms_ltn.prf "nec ?x"
hb prop_imp_p_p     ../scripts/axioms_prop-v10.prf "imp p p"
hb mpn              ../scripts/axioms_mpn.prf "Q"
hb lob_limite       ../scripts/axioms_lob.prf "C" --max 300
hb famille          axioms_famille.prf "grandparent allan charles"
hb option_inconnue  ../scripts/axioms_ltn.prf "f" --maxx
hb def_illisible    ../tests/scripts/illisible.prf "q a"
hb fichier_absent   ../scripts/absent.prf "f"
hb but_sans_forme_normale ../scripts/axioms_seq_classical.prf "seq nil (cons ((^x (imp (x x) bot)) (^x (imp (x x) bot))) nil)"
rm -f "$TMP/ecrit.prf"
hb ecrit            ../scripts/axioms_ltn.prf "f" --write "$TMP/ecrit.prf"
if cmp -s "$TMP/ecrit.prf" "$ROOT/tests/expected/hilbert/ecrit.prf"; then echo "ok   hilbert ecrit (script écrit)"
else echo "FAIL hilbert ecrit (script écrit)"; fail=1; fi
# Export vers Dedukti (python/dedukti_export.py) : sortie et fichier .dk comparés aux attendus ; si la
# variable DK donne le programme dk de Dedukti, chaque fichier écrit est aussi vérifié par « dk check ».
dke () { # nom script [options...] ; fichier .dk comparé s'il est attendu
  nom=$1; f=$2; shift 2
  rm -f "$TMP/$nom.dk"
  python3 dedukti_export.py "$f" -o "$TMP/$nom.dk" "$@" > "$TMP/dke" 2>&1
  echo "exit code: $?" >> "$TMP/dke"
  sed -e "s#$TMP/##" "$TMP/dke" > "$TMP/out"
  r=ok
  cmp -s "$TMP/out" "$ROOT/tests/expected/dedukti_export/$nom.txt" || r=FAIL
  if [ -f "$ROOT/tests/expected/dedukti_export/$nom.dk" ]; then
    cmp -s "$TMP/$nom.dk" "$ROOT/tests/expected/dedukti_export/$nom.dk" || r=FAIL
  fi
  if [ -n "${DK:-}" ] && [ -f "$TMP/$nom.dk" ]; then
    "$DK" check "$TMP/$nom.dk" > /dev/null 2>&1 || r=FAIL
  fi
  if [ $r = ok ]; then echo "ok   dedukti_export $nom"; else echo "FAIL dedukti_export $nom"; fail=1; fi
}
dke id               ../scripts/id.prf
dke abstraction      ../tests/scripts/abstraction.prf
dke assert_scelle    ../tests/scripts/assert_scelle.prf
dke export_scelle    ../tests/scripts/export_scelle.prf
dke hyp              ../scripts/hyp.prf
dke hyp_schema       ../scripts/hyp_schema.prf
dke assert_red       ../tests/scripts/assert_red.prf
dke deriv32          ../scripts/deriv32.prf
dke paradoxes        ../scripts/paradoxes.prf
dke extension_pl_v12 ../scripts/mp.prf
dke inconnue         ../scripts/ltn.prf
dke sans_forme_normale ../scripts/contrad_sans_barres.prf --fuel 2000
dke illisible        ../tests/scripts/illisible.prf
dke fichier_absent   ../scripts/absent.prf
dke option_inconnue  ../scripts/id.prf --fuell 3
# Import du calcul propositionnel de Metamath (python/metamath_import.py) : sortie et script écrit comparés aux
# attendus, script vérifié par faith (code 0 : toutes les assertions vraies) et, avec pl-v15, par la version testée.
mmi () { # nom fichier.mm [options...]
  nom=$1; f=$2; shift 2
  rm -rf "$TMP/$nom.prf" "$TMP/${nom}_parts"
  case " $* " in *" --split "*) set -- "$@" "$TMP/${nom}_parts"; sortie="";; *) sortie="$TMP/$nom.prf"; set -- -o "$sortie" "$@";; esac
  python3 metamath_import.py "$f" "$@" > "$TMP/mmi" 2>&1
  echo "exit code: $?" >> "$TMP/mmi"
  sed -e "s#$TMP/##" "$TMP/mmi" > "$TMP/out"
  r=ok
  cmp -s "$TMP/out" "$ROOT/tests/expected/metamath_import/$nom.txt" || r=FAIL
  for p in "$TMP/$nom.prf" "$TMP/${nom}_parts"/*.prf; do
    [ -f "$p" ] || continue
    b=$(basename "$p")
    [ "$p" = "$TMP/$nom.prf" ] || b="${nom}_$b"
    cmp -s "$p" "$ROOT/tests/expected/metamath_import/$b" || r=FAIL
    python3 faith.py -a "$p" > /dev/null 2>&1 || r=FAIL
    if [ "$VER" = pl-v15 ]; then "$BIN" -Qa "$p" > /dev/null 2>&1 || r=FAIL; fi
  done
  if [ $r = ok ]; then echo "ok   metamath_import $nom"; else echo "FAIL metamath_import $nom"; fail=1; fi
}
mmi id               ../scripts/id.mm
mmi hyp              ../scripts/hyp.mm
mmi hyp_sans_scelle  ../scripts/hyp.mm --no-seal
mmi setmm_syl        ../tests/scripts/setmm_syl.mm
mmi max              ../tests/scripts/setmm_syl.mm --max 3
mmi upto             ../tests/scripts/setmm_syl.mm --upto mp2b
mmi split            ../tests/scripts/setmm_syl.mm --part-size 5 --split
mmi hyp3_setvar      ../tests/scripts/mm_hyp3.mm
mmi preuve_fausse    ../tests/scripts/mm_bad.mm
mmi fichier_absent   ../scripts/absent.mm
mmi option_inconnue  ../scripts/id.mm --maxx 3
# Exemples avec la règle RPA de scripts/safe_logic.prf (tests/rpa_tests.sh), avec la version testée
sh "$ROOT/tests/rpa_tests.sh" "$VER" > "$TMP/rpa" 2>&1 || fail=1
grep -v "^RPA tests with" "$TMP/rpa" | sed -e 's/^ok   /ok   rpa /' -e 's/^FAIL /FAIL rpa /'
# Exemples du chaînage avant (tests/forward_chaining_tests.sh), avec la version testée
sh "$ROOT/tests/forward_chaining_tests.sh" "$VER" > "$TMP/fct" 2>&1 || fail=1
grep -v "^Forward chaining tests with" "$TMP/fct" | sed -e 's/^ok   /ok   forward_chaining_tests /' -e 's/^FAIL /FAIL forward_chaining_tests /'
rm -rf "$TMP"
exit $fail
