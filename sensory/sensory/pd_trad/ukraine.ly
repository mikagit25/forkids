\version "2.24.0"
% Oi khodyt son kolo vikon (The Dream Passes by the Windows) — Ukrainian folk lullaby. Top note of the soprano part of the
% English Wikipedia score block (the choral harmony is not used).
mel = { \key e \minor \time 3/4
  b'4 b' g' | b'2. | a'4 a' e' | g'2. | b'4 b' g' | b'2. | a'4 b'8 a' g' fis' | e'2. |
  \time 2/4 g'4 g' | a' a' | g'8 fis' e'4 | e'2 | d'2~ | d' | g'4 g' | a' a' | g'8 fis' e'4 |
  \time 3/4 e'2.~ | e'2.~ | e'2. }
\score { \mel \midi { \tempo 4 = 60 } }
