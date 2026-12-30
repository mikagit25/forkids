\version "2.24.0"
% Au clair de la lune — French folk song (18th century). From French Wikipedia score block.
mel = \relative c'' { \key c \major \time 2/2
  c4 c c d e2 d c4 e d d c1
  c4 c c d e2 d c4 e d d c1
  d4 d d d a2 a d4 c b a g1
  c4 c c d e2 d c4 e d d c1 }
\score { \mel \midi { \tempo 2 = 40 } }
