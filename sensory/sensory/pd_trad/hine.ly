\version "2.24.0"
% Hine e Hine — Māori lullaby by Fanny Rose Howie (Princess Te Rangi Pai), 1907 (d. 1916, public domain). English Wikipedia score block.
mel = \relative c'' { \key g \major \time 4/4
  \repeat volta 2 { g4 g8 g fis4 e8 fis | g2 a | b4 c8 b a4 e8 fis | g2. r4 | }
  b4 b8 b8 c4 g8 a | b2. r4 | b4 b8 b8 c4 d8 c | b2 r4 b4 |
  g4 g8 g fis4 e8 fis | g2 a | b4 c8 b a4 e8 fis | g2. r4 | b4 c8 b a4 e8 fis | g2. r4 }
\score { \unfoldRepeats \mel \midi { \tempo 4 = 66 } }
