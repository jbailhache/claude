<?php
/**
 * Marque dans $apres les groupes de mots ajoutés ou modifiés par rapport à $avant,
 * en les entourant de $debut ... $fin.
 *
 * - Les modifications internes aux balises (attributs, styles, largeurs...) sont ignorées.
 * - Les balises $debut/$fin ne sont jamais insérées à l'intérieur d'une balise HTML
 *   et un groupe marqué ne chevauche jamais une balise (ex. </td><td>).
 * - Les insertions/suppressions de lignes et de colonnes sont gérées : la structure
 *   (<tr>, <td>, ...) participe à l'alignement, mais sans ses attributs.
 */
function ajouterBalisesModifications($avant, $apres, $debut, $fin)
{
    $tokAvant = _abm_tokeniser($avant);
    $tokApres = _abm_tokeniser($apres);

    // Séquences de comparaison : mots et balises normalisées (sans les blancs).
    $seqA = [];
    foreach ($tokAvant as $t) {
        if ($t['type'] !== 'blanc') $seqA[] = $t['cle'];
    }
    $seqB = [];
    $indexB = []; // position dans $seqB -> position dans $tokApres
    foreach ($tokApres as $i => $t) {
        if ($t['type'] !== 'blanc') {
            $seqB[] = $t['cle'];
            $indexB[] = $i;
        }
    }

    // Quels éléments de $apres sont communs avec $avant ?
    $communB = _abm_myers($seqA, $seqB);
    $estNouveau = array_fill(0, count($tokApres), false);
    foreach ($communB as $j => $commun) {
        if (!$commun && $tokApres[$indexB[$j]]['type'] === 'mot') {
            $estNouveau[$indexB[$j]] = true;
        }
    }

    // Reconstruction de $apres avec les balises de marquage.
    $res = '';
    $ouvert = false;
    $blancsEnAttente = '';
    foreach ($tokApres as $i => $t) {
        if ($t['type'] === 'blanc') {
            if ($ouvert) {
                $blancsEnAttente .= $t['texte']; // on ne sait pas encore si le groupe continue
            } else {
                $res .= $t['texte'];
            }
            continue;
        }
        if ($estNouveau[$i]) {
            if ($ouvert) {
                $res .= $blancsEnAttente;     // le groupe continue
            } else {
                $res .= $debut;
                $ouvert = true;
            }
            $blancsEnAttente = '';
            $res .= $t['texte'];
        } else {
            if ($ouvert) {
                $res .= $fin . $blancsEnAttente;
                $ouvert = false;
                $blancsEnAttente = '';
            }
            $res .= $t['texte'];
        }
    }
    if ($ouvert) {
        $res .= $fin . $blancsEnAttente;
    }
    return $res;
}

/**
 * Découpe un code HTML en jetons : balise, blanc ou mot.
 * 'cle' est la valeur utilisée pour la comparaison.
 */
function _abm_tokeniser($html)
{
    $morceaux = preg_split(
        '/(<!--.*?-->|<[^>]*>|(?:\s|&nbsp;|&#160;|&#xa0;)+)/is',
        $html, -1, PREG_SPLIT_DELIM_CAPTURE | PREG_SPLIT_NO_EMPTY
    );
    $jetons = [];
    foreach ($morceaux as $m) {
        if ($m[0] === '<' && substr($m, -1) === '>') {
            if (strncmp($m, '<!--', 4) === 0) {
                $cle = 'C:';
            } elseif (preg_match('/^<\s*(\/?)\s*([a-zA-Z][a-zA-Z0-9]*)/', $m, $r)) {
                // Seul le nom de la balise compte : les attributs sont ignorés.
                $cle = 'T:' . $r[1] . strtolower($r[2]);
            } else {
                $cle = 'T:!';
            }
            $jetons[] = ['type' => 'balise', 'texte' => $m, 'cle' => $cle];
        } elseif (preg_match('/^(?:\s|&nbsp;|&#160;|&#xa0;)+$/i', $m)) {
            $jetons[] = ['type' => 'blanc', 'texte' => $m, 'cle' => ''];
        } else {
            $jetons[] = ['type' => 'mot', 'texte' => $m, 'cle' => 'W:' . $m];
        }
    }
    return $jetons;
}

/**
 * Algorithme de diff de Myers (plus courte suite d'éditions).
 * Retourne un tableau de booléens : pour chaque élément de $b, true s'il est commun avec $a.
 */
function _abm_myers(array $a, array $b)
{
    $n = count($a);
    $m = count($b);
    $communB = array_fill(0, $m, false);
    if ($m === 0) return $communB;
    $max = $n + $m;
    $v = [1 => 0];
    $trace = [];

    for ($d = 0; $d <= $max; $d++) {
        $trace[] = $v;
        for ($k = -$d; $k <= $d; $k += 2) {
            if ($k === -$d || ($k !== $d && $v[$k - 1] < $v[$k + 1])) {
                $x = $v[$k + 1];
            } else {
                $x = $v[$k - 1] + 1;
            }
            $y = $x - $k;
            while ($x < $n && $y < $m && $a[$x] === $b[$y]) {
                $x++;
                $y++;
            }
            $v[$k] = $x;
            if ($x >= $n && $y >= $m) break 2;
        }
    }

    // Remontée du chemin pour retrouver les éléments communs (diagonales).
    $x = $n;
    $y = $m;
    for ($d = count($trace) - 1; $d >= 0; $d--) {
        $v = $trace[$d];
        $k = $x - $y;
        if ($k === -$d || ($k !== $d && $v[$k - 1] < $v[$k + 1])) {
            $pk = $k + 1;
        } else {
            $pk = $k - 1;
        }
        $px = $v[$pk];
        $py = $px - $pk;
        while ($x > $px && $y > $py) {
            $x--;
            $y--;
            $communB[$y] = true;
        }
        $x = $px;
        $y = $py;
    }
    return $communB;
}
