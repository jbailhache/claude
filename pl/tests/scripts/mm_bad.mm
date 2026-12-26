$( Beginning of set.mm (public domain, https://github.com/metamath/set.mm), up to syl, comments
   removed: test of python/metamath_import.py. $)

  $c ( $.  
  $c ) $.  
  $c -> $.  
  $c -. $.  
  $c wff $.  
  $c |- $.  
  $c & $.  
  $c => $.  
  $v ph $.  
  $v ps $.  
  $v ch $.  
  $v th $.  
  $v ta $.  
  $v et $.  
  $v ze $.  
  $v si $.  
  $v rh $.  
  $v mu $.  
  $v la $.  
  $v ka $.  
  wph $f wff ph $.
  wps $f wff ps $.
  wch $f wff ch $.
  wth $f wff th $.
  wta $f wff ta $.
  wet $f wff et $.
  wze $f wff ze $.
  wsi $f wff si $.
  wrh $f wff rh $.
  wmu $f wff mu $.
  wla $f wff la $.
  wka $f wff ka $.
  ${
    idi.1 $e |- ph $.
    idi $p |- ph $=
      (  ) B $.
  $}
  ${
    a1ii.1 $e |- ph $.
    a1ii.2 $e |- ps $.
    a1ii $p |- ph $=
      (  ) C $.
  $}
  wn $a wff -. ph $.
  wi $a wff ( ph -> ps ) $.
  ${
    min $e |- ph $.
    maj $e |- ( ph -> ps ) $.
    ax-mp $a |- ps $.
  $}
  ax-1 $a |- ( ph -> ( ps -> ph ) ) $.
  ax-2 $a |- ( ( ph -> ( ps -> ch ) ) -> ( ( ph -> ps ) -> ( ph -> ch ) ) ) $.
  ax-3 $a |- ( ( -. ph -> -. ps ) -> ( ps -> ph ) ) $.
  ${
    mp2.1 $e |- ph $.
    mp2.2 $e |- ps $.
    mp2.3 $e |- ( ph -> ( ps -> ch ) ) $.
    mp2 $p |- ch $=
      ( wi ax-mp ) BCEABCGDFHH $.
  $}
  ${
    mp2b.1 $e |- ph $.
    mp2b.2 $e |- ( ph -> ps ) $.
    mp2b.3 $e |- ( ps -> ch ) $.
    mp2b $p |- ch $=
      ( ax-mp ) BCABDEGFG $.
  $}
  ${
    a1i.1 $e |- ph $.
    a1i $p |- ( ps -> ph ) $=
      ( wi ax-1 ax-mp ) ABADCABEF $.
  $}
  ${
    2a1i.1 $e |- ph $.
    2a1i $p |- ( ps -> ( ch -> ph ) ) $=
      ( wi a1i ) CAEBACDFF $.
  $}
  ax1w $p |- ( ph -> ( ps -> ( ch -> ps ) ) ) $=
    ( wi ax-1 a1i ) BCBDDABCEF $.
  ${
    mp1i.1 $e |- ph $.
    mp1i.2 $e |- ( ph -> ps ) $.
    mp1i $p |- ( ch -> ps ) $=
      ( ax-mp a1i ) BCABDEFG $.
  $}
  ${
    a2i.1 $e |- ( ph -> ( ps -> ch ) ) $.
    a2i $p |- ( ( ph -> ps ) -> ( ph -> ch ) ) $=
      ( wi ax-2 ax-mp ) ABCEEABEACEEDABCFG $.
  $}
  ${
    mpd.1 $e |- ( ph -> ps ) $.
    mpd.2 $e |- ( ph -> ( ps -> ch ) ) $.
    mpd $p |- ( ph -> ch ) $=
      ( wi a2i ax-mp ) ABFACFDABCEGH $.
  $}
  ${
    imim2i.1 $e |- ( ph -> ps ) $.
    imim2i $p |- ( ( ch -> ph ) -> ( ch -> ps ) ) $=
      ( wi a1i a2i ) CABABECDFG $.
  $}
  ${
    syl.1 $e |- ( ph -> ps ) $.
    syl.2 $e |- ( ps -> ch ) $.
    syl $p |- ( ph -> ch ) $=
      ( wi a1i mpd ) ABCDBCFAEGH $.
  $}
$( Test of python/metamath_import.py: a theorem with three hypotheses and a proof in the normal
   (uncompressed) format, then a setvar variable, where the import stops. $)
  ${
    mp3.1 $e |- ph $.
    mp3.2 $e |- ps $.
    mp3.3 $e |- ( ph -> ( ps -> ch ) ) $.
    mp3 $p |- ch $=
      wps wch mp3.1 wph wps wch wi mp3.2 mp3.3 ax-mp ax-mp $.
  $}
  $c setvar $.
  $v x $.
  vx $f setvar x $.
