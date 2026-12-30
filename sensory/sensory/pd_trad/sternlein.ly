\version "2.24.0"
% Weißt du, wie viel Sternlein stehen — German folk melody (first printed 1837). From German Wikipedia score block.
global = { \key f \major \time 3/4 \partial 4 }
mel = \relative f' { \global
  \repeat volta 2 { f8 g | a4 a bes8 g | d'8 c c4 a8 c | c bes bes4 c8 bes | a2 }
  \repeat volta 2 { c8 a | a g g4 d'8 bes | bes a a4 }
  f8 g | a4 a bes8 g | d'4 c a8 c | c bes bes4 c8 bes | a2 }
\score { \unfoldRepeats \mel \midi { \tempo 4 = 72 } }
