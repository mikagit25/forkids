# Kids «Lullabies of the World»: результаты поиска (Chrome → сервер, 30.12.2026)

## 0. СНАЧАЛА ЭТО: готовые цифровые ноты (30.12, вечер)
Владелец: нужны ноты в цифровом виде, а не сканы. Разделы 1–5 ниже (сканы) — только запасной вариант.
Всё из этой таблицы сервер скачивает сам. Брать верхний голос (мелодию), чужую гармонизацию не копировать.

| Страна | Название | Где взять | Формат | Автор мелодии | Замечание |
|---|---|---|---|---|---|
| Украина | Ой ходить сон коло вікон | en.wikipedia «The Dream Passes by the Windows» | LilyPond, голос `soprano` | народная | многоголосие рядом: возможно, обработка Кошица, не брать |
| Чехия | Hajej, nynej, Ježíšku | en.wikipedia «The Rocking Carol» | LilyPond, `soprano` | народная | рождественская; английский текст Dearmer не использовать |
| Страна Басков | Loa loa txuntxurun berde | eu.wikipedia, одноимённая статья | LilyPond | народная (сборник Azkue) | в записи есть смена размера 4/4 и 3/4 |
| Дания | Den lille Ole med Paraplyen (Ole Lukøje) | da.wikipedia, одноимённая | LilyPond, 3/4 | Ole Jacobsen, 1849–1921 | PD |
| Дания | Solen er så rød, mor | da.wikipedia «Solen er saa rød, Mor», второй score, `voiceStaff` | LilyPond, 6/8 | Carl Nielsen, ум. 1931 | в ЕС PD; год издания для США проверить; слова Bergstedt не использовать |
| Швейцария / Италия | Dormi, dormi, bel Bambin | no.wikipedia, одноимённая | ABC, несколько частей подряд | народная | рождественская колыбельная |
| Англия | Bye, Baby Bunting | en.wikipedia, одноимённая | LilyPond (2 варианта) | народная, 1784 | |
| Польша | A-wa (Kołysanka, «kotki dwa»), op. 51 | github pl-wnifc/humdrum-polish-scores, `pl-wtm/kern/pl-wtm--r-66-n--001-006_*.krn` | Humdrum kern | Zygmunt Noskowski, ум. 1909 | набор CC BY 4.0: указать polishscores.org, NIFC |
| Польша | He-la (Kołysanka), op. 51 | там же, `…001-005_*.krn` | Humdrum kern | Noskowski | CC BY 4.0, указать источник |
| Ирландия | An Irish Lullaby (Suantraidhe), O'Neill № 346, 1903 | pip-пакет music21: `corpus/oneills1850/0301-0350.abc`, X:346 | ABC | народная | набор: John Chambers |
| Испания | A la nanita nana | Commons `File:A la nanita nana.mid` | MIDI | проверить автора | страницу файла и лицензию я не открывал |
| Италия | E l'uccellino | Commons `File:E l'uccellino.mid` | MIDI | Puccini, ум. 1924 | лицензию файла проверить |
| Швеция | Vaggvisa från Dalarna | https://frianoter.se/noter/vaggvisa-fran-dalarna/ | SVG/PNG, CC BY 4.0 | неизвестен | MIDI там не нашёл |

Проверка кода не проводилась: скомпилировать и послушать перед использованием.

### MuseScore (искал Chrome; фильтр «изменять и использовать коммерчески»)
Метку Public Domain ставит загрузивший, происхождение мелодии проверить. MIDI/MusicXML скачивает владелец после входа в аккаунт.

| Страна | Название | Ссылка | Метка | Замечание |
|---|---|---|---|---|
| Бразилия | Boi da cara preta | https://musescore.com/user/9660246/scores/2130841 | Public Domain | 4 такта, хор: брать только мелодию |
| Россия | Баюшки Баю | https://musescore.com/user/1011511/scores/722811 | Public Domain | 10 тактов; автор не указан, проверить, что народная |
| Ирландия | Gartan | https://musescore.com/user/33012693/scores/5814671 | Public Domain | 8 тактов, «Traditional Irish Melody» |
| Польша | Star Lullaby (Polish Folk Song) | https://musescore.com/user/33056222/scores/5729921 | Public Domain | 16 тактов |

Не брать: The Christ Child's Lullaby (CC BY-SA), Sa Ugoy ng Duyan (автор Lucio San Pedro, мелодия не народная).
С этим фильтром ничего нет по запросам: arrorró mi niño, duérmete mi niño, калыханка, nuku nuku, νανούρισμα, օրոր, იავნანა, נומי נומי, 자장가, nina bobo, 摇篮曲, thula baba, bånsull, altató.

### Цифровые базы, которые НЕЛЬЗЯ использовать (не тратить время)
- **Essen Folksong Collection** (в том числе внутри music21): лицензия запрещает звукозапись и коммерческие производные. Там есть колыбельные Китая и криков.
- **Fondo de Música Tradicional, CSIC** (Испания, 911 колыбельных): только некоммерческое использование.
- **SymbTr** (Турция, ninni): CC BY-NC-SA.
- **Suomen Kansan eSävelmät** (Финляндия): MIDI есть, но нужно разрешение правообладателей.
- **Ani Kuni** (es/fr.wikipedia): молитва, а не колыбельная.
- **Szép csillagos az ég** (hu.wikipedia): французская мелодия, не венгерская.

### Разделение поиска, чтобы не делать одно дважды (владелец 30.12)
- **Сервер сам:** Википедия на всех языках, Commons, GitHub, abcnotation, pip-пакеты. В запрос к Википедии: `<слово «колыбельная» на языке> insource:/\\<score/`. Уже проверены 39 разделов; в ja остались 竹田の子守唄 и 東北地方の子守歌.
- **Chrome:** только сайты, которые не пускают сервер. Если сайт отказал, впишите его адрес в QUEUE.

Ответ на запрос в QUEUE.md от 30.12. Брать **только мелодию** (верхний голос), фортепианное сопровождение из сборников не копировать.
Обозначения: ✅ страница открыта, ноты на ней видны; 🔎 страница найдена по распознанному заголовку, ноты глазами не проверены; ⚠ номер вычислен по оглавлению, перед работой открыть и сверить.
Готовых MIDI/MusicXML к сканам нет, мелодии нужно набирать с листа.
«PD» ниже — вывод по году издания и народному происхождению, а не пометка на странице.

## 1. Главный источник: Reinhold L. Herman, «Cradle Songs of Many Nations», New York, Dodd, Mead & Co., 1882
По предисловию, большинство мелодий записаны от людей, которые пели их сами.

| Страна / народ | Название в книге | Страница | Год | Автор мелодии | Лицензия | Статус |
|---|---|---|---|---|---|---|
| Норвегия | Ro, ro til Baltanskjær (Norwegian Cradle-Song) | https://archive.org/details/cradlesongsofman00herm/page/n15 | 1882 | народная / автор не указан | PD | ✅ |
| Сирия / арабская | Arabic Cradle-Song | https://archive.org/details/cradlesongsofman00herm/page/n18 | 1882 | народная / автор не указан | PD | ⚠ |
| Нидерланды | Zoo rijden de Heeren (Dutch Baby-Song) | https://archive.org/details/cradlesongsofman00herm/page/n20 | 1882 | народная / автор не указан | PD | 🔎 |
| Китай | Snail, snail, come out (Chinese Baby-Song) | https://archive.org/details/cradlesongsofman00herm/page/n24 | 1882 | народная / автор не указан | PD | ✅ заголовок и начало нот |
| Венгрия | Hungarian Cradle-Song | https://archive.org/details/cradlesongsofman00herm/page/n27 | 1882 | народная / автор не указан | PD | 🔎 |
| Индия, Малабар | Song from Malabar (из сборника Weckerlin) | https://archive.org/details/cradlesongsofman00herm/page/n30 | 1882 | народная / автор не указан | PD | 🔎 |
| Ирландия | An Irish Cradle-Song («old melody») | https://archive.org/details/cradlesongsofman00herm/page/n32 | 1882 | народная / автор не указан | PD | 🔎 |
| Франция, Лангедок | Languedoc Cradle-Song | https://archive.org/details/cradlesongsofman00herm/page/n33 | 1882 | народная / автор не указан | PD | ⚠ |
| Южная Африка, кхой-кхой (в книге устаревшее, оскорбительное слово «Hottentot», в видео не использовать) | The sky is bright, the sun is shining | https://archive.org/details/cradlesongsofman00herm/page/n35 | 1882 | народная / автор не указан | PD | 🔎 |
| Россия | Спи, младенец мой прекрасный (Казачья колыбельная, слова Лермонтова) | https://archive.org/details/cradlesongsofman00herm/page/n41 | 1882 | народная / автор не указан | PD | 🔎 |
| Южная Африка, зулу | Tula m’twana wami | https://archive.org/details/cradlesongsofman00herm/page/n44 | 1882 | народная / автор не указан | PD | 🔎 |
| Куба | Cuban Cradle-Song | https://archive.org/details/cradlesongsofman00herm/page/n47 | 1882 | народная / автор не указан | PD | ⚠ |
| Испания | Spanish Cradle-Song | https://archive.org/details/cradlesongsofman00herm/page/n48 | 1882 | народная / автор не указан | PD | ⚠ |
| Швеция | Swedish Cradle-Song (Hush, hush, baby mine) | https://archive.org/details/cradlesongsofman00herm/page/n52 | 1882 | народная / автор не указан | PD | 🔎 |
| Чероки (США) | American Indian Cradle-Song | https://archive.org/details/cradlesongsofman00herm/page/n57 | 1882 | народная / автор не указан | PD | 🔎 |
| Дания | Visselulle, mit lille Barn | https://archive.org/details/cradlesongsofman00herm/page/n58 | 1882 | народная / автор не указан | PD | 🔎 |
| Дания | Sov, lille Barn, sov | https://archive.org/details/cradlesongsofman00herm/page/n64 | 1882 | народная / автор не указан | PD | 🔎 |
| Китай | Chinese Nursery-Song | https://archive.org/details/cradlesongsofman00herm/page/n69 | 1882 | народная / автор не указан | PD | 🔎 |

**Из этой книги не брать как народные:** Eve’s, Danae’s, Virgin’s Cradle-Song (музыка самого Herman); Italian Cradle-Song (автор G. de Sanctis, годы жизни не проверены); English Cradle-Song (автор T. Whittaker).
Норвежская «Pusekatten» (https://archive.org/details/cradlesongsofman00herm/page/n63): текст о мёртвой кошке, для малышей слова не использовать.
Уже есть у вас похожие: Japan (n50), Breton «Fais dodo» (n45), German (n60–62), American (n67), Scotch (n26).

## 2. Испания: Felipe Pedrell (1841–1922), «Cancionero musical popular español», т. 1, раздел «Canciones de cuna»
Скан Boston Public Library, 2-е изд., 1922. Пояснения о происхождении каждой мелодии: n56–n60.

| Страна | Название | Страница | Год | Автор мелодии | Лицензия | Статус |
|---|---|---|---|---|---|---|
| Испания | Nana (Primera parte, Canciones de cuna) | https://archive.org/details/cancioneromusica01pedr/page/n120 | 1922 | народная | PD | ✅ |
| Испания | Nana | https://archive.org/details/cancioneromusica01pedr/page/n121 | 1922 | народная | PD | 🔎 |
| Испания | Nana | https://archive.org/details/cancioneromusica01pedr/page/n122 | 1922 | народная | PD | 🔎 |
| Испания | Nana (две на странице) | https://archive.org/details/cancioneromusica01pedr/page/n123 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna | https://archive.org/details/cancioneromusica01pedr/page/n124 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna | https://archive.org/details/cancioneromusica01pedr/page/n125 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna (две на странице) | https://archive.org/details/cancioneromusica01pedr/page/n128 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna | https://archive.org/details/cancioneromusica01pedr/page/n129 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna | https://archive.org/details/cancioneromusica01pedr/page/n132 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna | https://archive.org/details/cancioneromusica01pedr/page/n133 | 1922 | народная | PD | 🔎 |
| Испания | Canción de cuna | https://archive.org/details/cancioneromusica01pedr/page/n135 | 1922 | народная | PD | 🔎 |

По пояснениям: № 8–9 — Балеары (vou-veri-vou), № 16 — Сантьяго (Галисия), № 17 — Зарауц (Страна Басков). Номер песни указан над нотами.

## 3. Италия
| Страна | Название | Страница | Год | Автор мелодии | Лицензия | Статус |
|---|---|---|---|---|---|---|
| Италия | Fatte la nonna (Lullaby), № 27 | https://archive.org/details/songsofitalysixt00marz/page/n86 | 1904 (© G. Schirmer) | народная | PD | ✅ |

## 4. Африка
| Страна | Название | Страница | Год | Автор мелодии | Лицензия | Статус |
|---|---|---|---|---|---|---|
| Южная Африка, зулу | Lullaby, «Songs and Tales from the Dark Continent», Natalie Curtis (ум. 1921) | https://archive.org/details/songstalesfromda00burl/page/n111 | 1920 | народная | PD | 🔎 |

Та же зулусская колыбельная чётко видна в сборнике Botsford: https://archive.org/details/botsfordcollecti01unse/page/n225 ✅ (это издание 1929 года, поэтому источником указывать 1920).

## 5. Коренные народы Америки: Natalie Curtis, «The Indians’ Book», Harper, 1907
В книге прямо названы колыбельными. Сдвиг страниц в этой книге глазами не проверен, возможна ошибка на 1 страницу.

| Народ | Название | Страница | Год | Автор мелодии | Лицензия | Статус |
|---|---|---|---|---|---|---|
| Хопи | Puwuch Tawi (Lullaby) | https://archive.org/details/offeringindianlore00burlrich/page/n614 (пояснение; ноты на печатной с. 498) | 1907 | народная | PD | 🔎 |
| Квакиутл | Cradle-Song | https://archive.org/details/offeringindianlore00burlrich/page/n395 (пояснение; ноты на печатной с. 303–307) | 1907 | народная | PD | 🔎 |
| Кайова | Okum Daagya (Lullaby) I, II | https://archive.org/details/offeringindianlore00burlrich/page/n314 и https://archive.org/details/offeringindianlore00burlrich/page/n315 | 1907 | народная | PD | 🔎 |
| Народ сверить по книге | Nakahu Naad (Lullaby) | https://archive.org/details/offeringindianlore00burlrich/page/n283 | 1907 | народная | PD | 🔎 |

## 6. Цифровые ноты (ABC / MIDI / MusicXML на странице)
| Страна | Название | Источник | Год сборника | Автор мелодии | Лицензия |
|---|---|---|---|---|---|
| Ирландия | An Irish Lullaby, № 346 | https://abcnotation.com/tunePage?a=www.oldmusicproject.com%2FAA2ABC%2FAbc-0301-0400%2F0346-IrishLullaby%2F0000 | O’Neill’s Music of Ireland, 1903 | народная (записал Sgt. J. O’Neill) | мелодия PD; лицензия самого ABC-набора не найдена, надёжнее набрать заново |
| Россия | A Cossack Lullaby | https://abcnotation.com/tunePage?a=trillian.mit.edu%2F%7Ejc%2Fmusic%2Fabc%2Fmirror%2Fmudcat.org%2Frussiansongs%2FCOSSACK_LULLABY%2F0000 | сборник не указан | не указан | только для сверки со сканом 1882 года |

## Не использовать
- **Byssan lull** (Швеция): в найденных нотах указан Evert Taube (ум. 1976). В ЕС это риск. Замена: шведская из сборника 1882 года.
- **Botsford, т. 3**, Lullaby (https://archive.org/details/botsfordcollecti03unse/page/n259): обработка с именем аранжировщика, страна не установлена, издание 1929 года.

## Не найдено, искать дальше
Мексика, Аргентина, Бразилия, Украина, Беларусь, Финляндия, Греция, Чехия, Армения, Грузия, Израиль, Корея, Филиппины, Индонезия, Сомали, Эфиопия, Нигерия.
- Украинская «Ой ходить сон коло вікон»: нашлись только старые публикации текста (1837, 1857), нот до 1929 года пока нет.
- E. Hague, «Folk Songs from Mexico and South America», 1914 (`folksongsfrommex00hagu`): поиск «lullaby» и «duerme» ничего не дал.
- «Songs of Sweden», 1909, и «Sixty Russian Folk-Songs», 1919, т. 1–3: по слову «lullaby» пусто.

## Предложение для первого выпуска (10 новых стран и народов)
Норвегия → Швеция → Дания (Visselulle) → Нидерланды → Ирландия → Испания (Nana, Pedrell) → Италия → Россия → Венгрия → зулу.
Это совет, порядок решает сервер.
