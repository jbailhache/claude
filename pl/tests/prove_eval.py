# Evaluation of python/prove.py: for each goal of the test cases of backward_chaining.py,
# forward_chaining.py and equational_search.py in tests/run_tests.sh, tests/rpa_tests.sh and
# tests/forward_chaining_tests.sh (options chosen by hand), runs
# prove.py WITHOUT any option and compares its exit code with the best exit code of the test cases of
# that goal (0 proof, 1 no proof, 2 not handled). Prints one line per goal, then a summary.
# prove.py is given the axioms only: axioms_FOO.prf (written by python/axioms.py) instead of FOO.prf when
# it exists (scripts/safe_logic.prf contains proofs too); the scripts with axioms only are named axioms_*.prf.
# Long (several minutes): not part of run_tests.sh.
# Usage: python3 tests/prove_eval.py [--time-limit S] [--only DIFF]   (from anywhere)
#   --only DIFF: print only the goals where prove.py differs from the test cases
# ------------------------------------------------------------------------------------------------
# Evaluation de python/prove.py : pour chaque but des cas de test des trois programmes dans
# tests/run_tests.sh, tests/rpa_tests.sh et tests/forward_chaining_tests.sh (options choisies a la main), lance prove.py SANS option et compare son code de sortie
# au meilleur code de sortie des cas de test de ce but (0 preuve, 1 pas de preuve, 2 non traite). Une
# ligne par but, puis un resume. prove.py recoit les axiomes seuls : axioms_FOO.prf (ecrit par
# python/axioms.py) au lieu de FOO.prf s'il existe ; les scripts d'axiomes seuls s'appellent axioms_*.prf. Long (plusieurs minutes) : pas lance par run_tests.sh.
import os, re, shlex, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VARIABLES = {'T': '../tests/scripts', 'C': '../scripts/axioms_clauses.prf', 'H': '../scripts/safe_logic.prf',
             'F': 'imp (imp (imp p1 bot) bot) p1', 'ROOT': '..', 'TMP': '/tmp'}
PROGRAMMES = {'bc': 'backward_chaining', 'bcw': 'backward_chaining', 'fc': 'forward_chaining',
              'fcd': 'forward_chaining', 'eqs': 'equational_search'}

# fichier de tests, fonctions de test qu'il contient
SOURCES = [('run_tests.sh', ('bc', 'bcw', 'fc', 'fcd', 'eqs')),
           ('rpa_tests.sh', ('rpa',)),
           ('forward_chaining_tests.sh', ('fc',))]
ATTENDUS = {'rpa_tests.sh': {'rpa': 'rpa'}, 'forward_chaining_tests.sh': {'fc': 'forward_chaining_examples'}}

def buts_des_tests():
    """{(script, l, r): [(fonction de test, nom, code attendu, options)]} dans l'ordre des fichiers de tests."""
    buts = {}
    for source, fonctions in SOURCES:
        lignes = open(os.path.join(ROOT, 'tests', source)).read().split('\n')
        variables = dict(VARIABLES)
        for ligne in lignes:
            if re.match(r'^[A-Z][A-Z0-9_]*=', ligne):
                affecte(ligne, variables)
                continue
            m = re.match(r'^(%s) +([A-Za-z0-9_]+) +(.*)$' % '|'.join(fonctions), ligne)
            if m:
                lit_cas(source, m.groups(), buts, variables)
    return buts

def remplace_variables(texte, variables):
    return re.sub(r'\$\{?(\w+)\}?', lambda x: variables.get(x.group(1), x.group(0)), texte)

def affecte(ligne, variables):
    """Affectations d'une ligne du fichier de tests (Q=..., PZ="..."; PT="...") : les buts qui suivent les
    utilisent (avant, $Q restait tel quel et le but etait illisible)."""
    lex = shlex.shlex(ligne, posix=True, punctuation_chars=';')
    lex.whitespace_split = True
    lex.commenters = '#'
    for mot in lex:
        m = re.match(r'^([A-Z][A-Z0-9_]*)=(.*)$', mot, re.S)
        if m and m.group(1) not in VARIABLES:     # T, ROOT, TMP... : valeurs fixes ci-dessus
            variables[m.group(1)] = remplace_variables(m.group(2), variables)

def lit_cas(source, groupes, buts, variables=VARIABLES):
    """Ajoute a buts le cas de test d'une ligne (fonction de test, nom, arguments)."""
    prog, nom, reste = groupes
    reste = remplace_variables(reste, variables)
    a = shlex.split(reste, comments=True)
    if prog == 'rpa':                 # rpa nom but [r] [options] : script safe_logic.prf
        a = [VARIABLES['H']] + a
    if prog == 'eqs':
        f, l, r, opts = a[0], a[1], a[2], a[3:]
    elif len(a) < 3 or a[2].startswith('--'):
        f, l, r, opts = a[0], a[1], '[*]', a[2:]
    else:
        f, l, r, opts = a[0], a[1], a[2], a[3:]
    rep = ATTENDUS.get(source, {}).get(prog, PROGRAMMES.get(prog))
    attendu = open(os.path.join(ROOT, 'tests', 'expected', rep, nom + '.txt')).read()
    code = int(re.findall(r'exit code: (\d+)', attendu)[-1])
    buts.setdefault((f, l, r), []).append((prog, nom, code, ' '.join(opts)))

def axiomes(f):
    """Le fichier des axiomes seuls de f : axioms_f a cote de f s'il existe, sinon f."""
    a = os.path.join(os.path.dirname(f), 'axioms_' + os.path.basename(f))
    return a if os.path.isfile(os.path.join(ROOT, 'python', a)) else f

def main(argv):
    limite, seulement_diff = '10', '--only' in argv
    if '--time-limit' in argv:
        limite = argv[argv.index('--time-limit') + 1]
    buts = buts_des_tests()
    bilan = {}
    for (f, l, r), cas in buts.items():
        debut = time.time()
        p = subprocess.run([sys.executable, 'prove.py', axiomes(f), l, r, '--time-limit', limite],
                           cwd=os.path.join(ROOT, 'python'), capture_output=True, text=True)
        duree = time.time() - debut
        essais = len(re.findall(r'^attempt ', p.stdout, re.M))
        fin = [x for x in p.stdout.split('\n') if ' by attempt ' in x or x.startswith('no proof found:')
               or x.startswith('plan:')]
        ref = min(c for _, _, c, _ in cas)
        cle = (ref, p.returncode)
        bilan[cle] = bilan.get(cle, 0) + 1
        if seulement_diff and ref == p.returncode:
            continue
        print('%s "%s" "%s"\n  tests: %s\n  prove.py: exit %d, %d attempt(s), %.1f s: %s'
              % (os.path.basename(axiomes(f)), l, r, '; '.join('%s %s (exit %d%s)' % (pr, n, c, ', ' + o if o else '')
                                                     for pr, n, c, o in cas),
                 p.returncode, essais, duree, fin[-1] if fin else (p.stdout + p.stderr)[-300:]), flush=True)
    print('summary (best exit code of the tests -> exit code of prove.py: number of goals):')
    for (ref, code), n in sorted(bilan.items()):
        print('  %d -> %d: %d' % (ref, code, n))

if __name__ == '__main__':
    main(sys.argv[1:])
