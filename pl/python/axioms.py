# Extract the axioms of a Proof Logic script, as input for the proof search (prove.py and the three
# search programs).
#   python3 axioms.py FOO.prf [...]       writes axioms_FOO.prf next to each FOO.prf
#   python3 axioms.py --check FOO.prf     only says what would be kept and left out
# The scripts of scripts/ contain both the axioms of a theory and the proofs of theorems; the search
# needs the axioms only. Each statement (from "&" or the start of an expression to the final ".", over
# several lines if needed) is:
# - an axiom: a definition whose body contains an equality "l = r" (at the top, or under premises as
#   in the guarded clauses prop a (... (C = [*]))), without any proof operator (; $ / \ ` ? @ ~ | and the unknown _) and without any name of an axiom
#   or theorem defined before (AK, MP of safe_logic.prf, LS of lob.prf): kept;
# - a term definition: no equality at the top, no proof operator, no name of an axiom or theorem
#   (I = [*], combinators K, S, Y, a fixpoint plus = Y rplus): kept, the axioms may use it;
# - otherwise a theorem (definition using a proof operator or the name of an axiom or theorem: Step3 =
#   $(A3 (nec L) C)), or an expression to compute (a line without "&"): left out.
# The lines are copied as they are (comments at the end of a line included), each kept statement with
# the comment lines just above it. A script without any proof is not copied ("nothing to remove"), nor a
# script without any axiom.
#
# ------------------------------------------------------------------------------------------------
#
# Extrait les axiomes d'un script de la logique demonstrative, comme donnees de la recherche de preuve
# (prove.py et les trois programmes de recherche).
#   python3 axioms.py FOO.prf [...]       ecrit axioms_FOO.prf a cote de chaque FOO.prf
#   python3 axioms.py --check FOO.prf     dit seulement ce qui serait garde et ecarte
# Les scripts de scripts/ contiennent les axiomes d'une theorie et des demonstrations de theoremes ; la
# recherche n'a besoin que des axiomes. Chaque enonce est un axiome (egalite sans operateur de preuve ni
# nom d'axiome ou de theoreme : garde), une definition de terme (gardee, les axiomes peuvent l'utiliser),
# ou un theoreme / une expression a calculer (ecarte). Lignes copiees telles quelles, avec les lignes de
# commentaire juste au-dessus de chaque enonce garde.
import os
import re
import sys

OPERATEURS_PREUVE = set(';$/\\`?@~|')
IDENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_']*")

def enonces(lignes):
    """Decoupe le script en enonces : liste de (ligne vide au-dessus ?, commentaires au-dessus, lignes de
    l'enonce, texte sans commentaires). Les lignes qui restent a la fin (commentaires seuls) sont ignorees."""
    res, vide, commentaires, courant, texte = [], False, [], [], ''
    for ligne in lignes:
        code = ligne.split('#', 1)[0]
        if not courant and not code.strip():
            # ligne vide ou commentaire entre deux enonces : un bloc de commentaires finit a une ligne vide
            if ligne.strip():
                commentaires.append(ligne)
            else:
                vide, commentaires = True, []
            continue
        courant.append(ligne)
        texte += ' ' + code
        if '.' in code:
            res.append((vide or bool(commentaires), commentaires, courant, texte.strip()))
            vide, commentaires, courant, texte = False, [], [], ''
    return res

def classe(texte, preuves):
    """'axiom', 'term', 'theorem' ou 'expression' ; renvoie aussi le nom defini (ou None)."""
    texte = texte.rstrip()
    if texte.endswith('.'):
        texte = texte[:-1]
    if not texte.startswith('&'):
        return 'expression', None
    m = IDENT.match(texte[1:].strip())
    if not m:
        return 'expression', None
    nom = m.group(0)
    corps = texte[1:].strip()[m.end():]
    noms = set(IDENT.findall(corps))
    if OPERATEURS_PREUVE & set(corps) or '_' in noms or noms & preuves:
        return 'theorem', nom
    return ('axiom' if '=' in corps else 'term'), nom

def extrait(chemin):
    """Renvoie (lignes gardees, nombres par sorte, noms ecartes)."""
    lignes = open(chemin).read().split('\n')
    preuves, gardees, compte, ecartes = set(), [], {}, []
    for separe, commentaires, texte_lignes, texte in enonces(lignes):
        sorte, nom = classe(texte, preuves)
        compte[sorte] = compte.get(sorte, 0) + 1
        if sorte in ('axiom', 'theorem') and nom:
            preuves.add(nom)
        if sorte in ('axiom', 'term'):
            if gardees and separe and gardees[-1] != '':
                gardees.append('')
            gardees += commentaires + texte_lignes
        else:
            ecartes.append(nom or texte[:40])
    return gardees, compte, ecartes

def main(argv):
    verif = '--check' in argv
    fichiers = [x for x in argv if x != '--check']
    if not fichiers:
        print('usage: python3 axioms.py [--check] FOO.prf [...]'); return 2
    code = 0
    for chemin in fichiers:
        if not os.path.isfile(chemin):
            print('%s: no such file' % chemin); code = 2; continue
        gardees, compte, ecartes = extrait(chemin)
        resume = ', '.join('%d %s' % (compte[k], k + ('s' if compte[k] > 1 else ''))
                           for k in ('axiom', 'term', 'theorem', 'expression') if k in compte)
        sortie = os.path.join(os.path.dirname(chemin), 'axioms_' + os.path.basename(chemin))
        if not compte.get('axiom'):
            print('%s: %s; no axiom, not copied' % (chemin, resume)); continue
        if not ecartes:
            print('%s: %s; nothing to remove, not copied' % (chemin, resume)); continue
        print('%s: %s; left out: %s' % (chemin, resume, ', '.join(ecartes)))
        if verif:
            continue
        entete = ['# Axioms of %s (written by python/axioms.py: the axioms and the term definitions they may' % os.path.basename(chemin),
                  '# use; the proofs and the expressions to compute are left out).',
                  '# Axiomes de %s (ecrit par python/axioms.py : les axiomes et les definitions de termes qu\'ils' % os.path.basename(chemin),
                  '# peuvent utiliser ; les demonstrations et les expressions a calculer sont ecartees).', '']
        with open(sortie, 'w') as f:
            f.write('\n'.join(entete + gardees) + '\n')
        print('  -> %s' % sortie)
    return code

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
