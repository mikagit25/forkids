# Series «Declassified» (Archive Tales) — owner 6.12.2026: maximum safety for the channel

Stories told from officially declassified US government files. episode.yaml: `series: declassified`.

1. **Sources**: only official public releases — CIA FOIA Reading Room, National Archives (NARA), FBI Vault, NSA, State Dept FRUS.
   Works of US federal employees are public domain (17 USC 105). Third-party items inside the files (press clippings,
   private letters, foreign photos) only if separately PD/CC.
2. **Era**: closed stories, ≥ ~40 years old (Cold War and earlier). No ongoing operations, current politics, elections,
   or politically contested recent releases (JFK files, 9/11 PDBs, 2016+ intelligence) for now.
3. **Framing**: "the declassified documents say…"; every key claim tied to a document — doc ID / date on screen (quote card
   source line), all doc links in the description. Separate fact / official claim / historians' view. No conspiracy framing,
   no "they don't want you to know", no "leaked" (officially released).
4. **Visuals**: real document scans (redaction bars are the series look), period photos (NARA / LoC / US Navy, PD), maps
   drawn by code. No AI images of real people or events, no fake "TOP SECRET" stamps on real documents; thumbnail = real
   document or real photo.
5. **Harm**: no step-by-step methods (drugs/doses, weapons, tradecraft); names only of people already public in the
   releases and published history; graphic material → `content_warning` (RULES.md 5.12); neutral tone to agencies/countries.
6. **Description**: "Sources: declassified documents (doc IDs + links). This video is a historical summary; interpretations
   are labelled."

Order (proposal): AZORIAN 1968–75 → U-2 / Powers 1960 → Berlin Tunnel 1955–56 → Cuban missile crisis U-2 photos 1962 →
Stargate 1972–95 → CORONA satellites → Acoustic Kitty.
Tools: `ocr_pdf.sh <pdf> <out>` (tesseract) → page PNGs (150 dpi) + text; cia.gov/readingroom is not reachable from
the server (302 bot check) — Chrome uploads PDFs to loc_exchange/inbox/other/.
