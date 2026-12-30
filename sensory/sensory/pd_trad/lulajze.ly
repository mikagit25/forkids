\version "2.24.0"
% Lulajże, Jezuniu — Polish traditional carol-lullaby (17th century). Polish Wikipedia score block.
mel = { \key f \major \time 3/4
 a'4 a'4 a'4 bes'4 bes'4. a'8 g'4 g'4 g'4 bes'4 a'4 r4 f'4 f'4 f'4 g'4 g'4. f'8 e'4 d'4 e'4 g'4 f'4 r4
 \repeat volta 2 {c''4 c''4 c''4 d''4 d''4. c''8 bes'4 bes'4 d''4 d''4 c''4 r4 a'4 a'4 a'4 bes'4 bes'4. a'8 g'4 c''4. bes'8 bes'4 a'4 r4} }
\score { \unfoldRepeats \mel \midi { \tempo 4 = 72 } }
