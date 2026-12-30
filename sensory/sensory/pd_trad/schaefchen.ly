\version "2.24.0"
% Wer hat die schönsten Schäfchen — German, words Hoffmann von Fallersleben 1830, melody J. F. Reichardt (d. 1814). German Wikipedia score block.
\language "deutsch"
mel = \relative f' { \key f \major \time 4/4 \partial 4
 f | c' c b b | a2 g4 c | c f, b a | g2 r4 g | b b a a | d2 c4 b | a a g g | f2 r4 }
\score { \mel \midi { \tempo 4 = 72 } }
