$( Hilbert system with K, S and modus ponens, and two rules with hypotheses
   ($e in a ${ $} block): a1i and syl, then syl used twice. Example for
   docs/comparison.md; checked by hand, not by a verifier. $)
$c ( ) -> wff |- $.
$v ph ps ch th $.
wph $f wff ph $.
wps $f wff ps $.
wch $f wff ch $.
wth $f wff th $.
wi  $a wff ( ph -> ps ) $.

ax-1 $a |- ( ph -> ( ps -> ph ) ) $.
ax-2 $a |- ( ( ph -> ( ps -> ch ) ) -> ( ( ph -> ps ) -> ( ph -> ch ) ) ) $.
${
  min $e |- ph $.
  maj $e |- ( ph -> ps ) $.
  ax-mp $a |- ps $.
$}

$( Rule a1i: from |- ph, infer |- ( ps -> ph ). $)
${
  a1i.1 $e |- ph $.
  a1i $p |- ( ps -> ph ) $=
    wph  wps wph wi  a1i.1  wph wps ax-1  ax-mp $.
$}

$( Rule syl (syllogism): from |- ( ph -> ps ) and |- ( ps -> ch ),
   infer |- ( ph -> ch ). $)
${
  syl.1 $e |- ( ph -> ps ) $.
  syl.2 $e |- ( ps -> ch ) $.
  syl $p |- ( ph -> ch ) $=
    wph wps wi  wph wch wi  syl.1
    wph wps wch wi wi  wph wps wi wph wch wi wi
    wps wch wi wph syl.2 a1i
    wph wps wch ax-2
    ax-mp
    ax-mp $.
$}

$( Using syl twice: a chain of three implications. $)
${
  ex.1 $e |- ( ph -> ps ) $.
  ex.2 $e |- ( ps -> ch ) $.
  ex.3 $e |- ( ch -> th ) $.
  chain $p |- ( ph -> th ) $=
    wph wch wth  wph wps wch ex.1 ex.2 syl  ex.3  syl $.
$}
