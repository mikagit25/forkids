\version "2.24.0"
% Schlaf, Kindlein, schlaf — German folk lullaby (tune printed 1781, J. F. Reichardt). From German Wikipedia score block.
\language "deutsch"
mel = \relative c'' { \key f \major \time 2/4
  a4 g8 g8 | f4 r8 f16 a16 | c8 c8 b8 b8 | a4 r8 a8 | b8 b8 g8 g8 |
  c8 c8 a8 a8 | b8 b8 g8 g8 | c8 c8 a4 | b4 g8 g8 | f4 r }
\score { \mel \midi { \tempo 4 = 66 } }
