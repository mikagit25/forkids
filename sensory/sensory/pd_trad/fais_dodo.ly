\version "2.24.0"
% Fais dodo, Colas mon p'tit frère — French traditional lullaby. French Wikipedia score block (A B A, D.C. al fine).
A = \relative c' { d4 d8 e d e fis4 d8 fis4 e8 d4 d8 e fis e d4 }
mel = \relative c' { \key d \major \time 6/8 \partial 4. fis4 e8
  \A r8 \relative c'' { \repeat unfold 2 { a8 a g fis e4 } a8 a g fis e e e a8 g fis e4. fis4 e8 } \A r8 }
\score { \mel \midi { \tempo 4. = 50 } }
