\version "2.24.0"
% Russian cradle-song "Spi, mladenets moi prekrasny" (Lermontov's Cossack Lullaby; tune as printed in R. L. Herman,
% "Cradle Songs of Many Nations" (1882), p. 36, archive.org/details/cradlesongsofman00herm/page/n41; voice part only).
mel = { \key g \minor \time 4/4
  g'4 g' fis' d' | g' g' fis' d' | g' a' bes' c'' | d''1 |
  d''4 d'' c'' a' | bes' bes' a' g' | fis' a' d''4. fis'8 | g'1 |
  bes'4 bes' a' a' | g' g' fis' d' | d' d' fis'4. a'8 | g'1 }
\score { \mel \midi { \tempo 4 = 66 } }
