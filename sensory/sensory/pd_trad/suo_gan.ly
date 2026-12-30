\version "2.24.0"
% Suo Gân — traditional Welsh lullaby. Melody from the English Wikipedia article "Suo Gân" (score block).
global = { \key d \major \time 4/4 }
introV = \relative c' { d4. e8 fis a4. | e4. d8 fis e4. | d4. e8 fis a4. | e4 fis d2 }
mel = \relative c' { \global \repeat volta 2 { \introV }
  fis4. g8 a fis4. | b4. g8 a fis4. | fis4. g8 a fis4. | d'4. b8 a2 | \introV }
\score { \unfoldRepeats \mel \midi { \tempo 4 = 72 } }
