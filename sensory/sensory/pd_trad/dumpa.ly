\version "2.24.0"
% Es wird scho glei dumpa — Austrian lullaby-carol, words Anton Reidinger 1884 to an old folk tune. German Wikipedia score block.
\language "deutsch"
mel = \relative es' { \key as \major \time 3/4 \partial 4
  es4 as as b | c8. es16 es4. des8 c4 c b as2 es4 as4 as b c8. es16 es4. des8 c4 c b as2
  c8 des es4 c es es8 des8 b4. des8 c4 as c b2
  es,4 as4 as b c8. es16 es4. des8 c4 c b as2
  c8 es,8 as2 c8 es,8 as4. es8 as8 c8 es4 c8 as8 b8 es,8 as2 }
\score { \mel \midi { \tempo 4 = 66 } }
