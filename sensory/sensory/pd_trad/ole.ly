\version "2.24.0"
% Den lille Ole med Paraplyen (Ole Lukøje) — Danish, melody Ole Jacobsen (1849-1921). Danish Wikipedia score block.
mel = { \time 3/4 \key f \major \partial 8*3
  c'8 f'8 a'8 | d''4 c''8 f'8 e'8 f'8 | a'4 g'8 d'8 g'8 bes'8 | e''4 d''8 g'8 fis'8 g'8 | gis'4 a'8
  c''8 d''8 e''8 | g''4 f''8 a'8 bes'8 c''8 | d''4. d''8 e''8 d''8 | d''4 c''8 c'8 d'8 e'8 | f'4. }
\score { \mel \midi { \tempo 4 = 66 } }
