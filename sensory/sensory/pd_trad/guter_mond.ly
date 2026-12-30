\version "2.24.0"
% Guter Mond, du gehst so stille — German folk song (c. 1800). From German Wikipedia score block.
\language "deutsch"
mel = \relative c'' { \key f \major \partial 4
    \repeat unfold 2 {
      c8. b16 a4 a a8 b c d
      c8. b16 g4 r
      c8. b16 a4. a8 g8 f g a f2 r4
    }
    g8. a16 b4 g r
    a8. b16 c4 a r
    a8 c d4. c8 d c b a a4 g r
    c8. b16 a4 a a8 b c d c8. b16 g4 r
    c8. b16 a4. a8 g8 f g a f2 r4 }
\score { \mel \midi { \tempo 4 = 72 } }
