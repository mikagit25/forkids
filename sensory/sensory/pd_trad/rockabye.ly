\version "2.24.0"
% Rock-a-bye Baby — the best-known American tune (Effie Crockett, 1870s; public domain). German Wikipedia score block no. 2.
mel = \relative c' { \key c \major \time 6/8
  e8. g16 e'8 d4 c8 | e,8. g16 c8 b4. | f8. g16 f'8 e4 d8 | d8 c8 a8 g4.
  e8. g16 e'8 d4 c8 | e,8. g16 c8 b4. | g8. c16 f8 e4 c8 | d8 a8 b8 c4. }
\score { \mel \midi { \tempo 4. = 46 } }
