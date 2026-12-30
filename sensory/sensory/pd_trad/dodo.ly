\version "2.24.0"
% Dodo, l'enfant do — French traditional lullaby. French Wikipedia score block (played twice).
mel = \relative c'' { \key c \major \time 4/4
  \repeat unfold 2 { e,4 c e8 e c4 | d8 e f e d g e c | e4 c e8 e c4 | d8 e f e d g c,4 | } }
\score { \mel \midi { \tempo 4 = 66 } }
