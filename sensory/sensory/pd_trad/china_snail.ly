\version "2.24.0"
% Snail, snail, come out (Chinese baby-song). Transcribed from R. L. Herman, "Cradle Songs of Many Nations" (1882), p. 19,
% archive.org/details/cradlesongsofman00herm/page/n24 (voice part; "repeated ad infinitum" → played twice).
mel = \relative c'' { \key d \major \time 2/4
  \repeat unfold 2 { a4 a8. g16 | \tuplet 3/2 { a8 a a } b8. g16 | a8 a b8. b16 | a8 a b4 |
  fis8 fis g g | fis fis e e | d d fis g | a4 a | } }
\score { \mel \midi { \tempo 4 = 60 } }
