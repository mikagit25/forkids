\version "2.24.0"
% Loa loa txuntxurun berde — Basque traditional lullaby (R. M. de Azkue collection). Basque Wikipedia score block.
mel = \relative c'' { \key d \major \time 4/4
    b8 a8 b8 cis8 d4 cis8 b8 d4 cis2 r4 b8 a8 b8 cis8 d4 b4 cis2 ~ cis8 r8 r8 cis8 cis8 d8 e8 e8 fis4 fis8 d8
  \time 3/4 cis8 d8 e4 e8 d8
  \time 4/4 b4 cis8 d8 b4 a4 b2 r4 r8 cis8 b2 r4 r8 \tuplet 3/2 {cis16 d16 cis16} b1 ~ b8 r8 r4 r4 r8 b8
    b8 a8 b8 cis8 d4 cis8 b8 d4 cis2 r8 b8 b8 a8 b8 cis8 d4 b4 cis2 ~ cis8 r8 r8 cis8 cis8 d8 e8 e8 fis4 fis8 d8
  \time 3/4 cis8 d8 e4 e8 d8
  \time 4/4 b4 cis8 d8 b4 a4 b2 r4 r8 cis8 b2 ~ b8 r8 r8 \tuplet 3/2 {cis16 d16 cis16} b1 ~ b8 r8 r4 r2 }
\score { \mel \midi { \tempo 4 = 66 } }
