# Sacred Drift — задачи для сервера

## НОВОЕ 27.12.2026 (владелец одобрил; из сессии Claude в чате)

**Цифры Studio:** 96 просмотров за 28 дней, 27 подписчиков. Пик — 18–24.10 (≈820 за неделю), 20–26.12 — 15.
Рекомендации дали ≈430 просмотров в неделю пика, сейчас ≈0. CTR часовых видео 1,4–2,7 %.
Последние 6 длинных видео — медитации (0–3 просмотра), Бах «Fugues» — 10.
**Курс:** на первом месте спокойное фортепиано, медитации — не больше одной в неделю.

Порядок: A → B → C → D → E. Квота общая с EN: сначала плановые загрузки, потом эти задачи.

### A. Описание канала (уже изменено в Studio 27.12)
- Перенести текст ниже в `sacred_drift/config/channel_metadata_sd.yaml` → `channel.description`, иначе
  `update_sd_channel.py` вернёт старое. Сам `update_sd_channel.py` для этого запускать не нужно.
- Ключевые слова канала в том же файле: убрать healing / anxiety / chakra с первых мест, вперёд поставить
  classical piano for sleep, calm piano, bach piano, satie, debussy, chopin, study music, sleep music, rain sounds.
  Показать владельцу до отправки на YouTube.

```
Quiet piano and calm soundscapes for sleep, reading and focus.

Sacred Drift plays Bach, Chopin, Satie, Debussy and Mozart slowly and softly, at an even volume, so the music can stay in the background while you fall asleep, study or rest.

On this channel:
🎹 Calm classical piano, with a tracklist for every programme
🌙 Long sessions for the night
🌧 Rain, singing bowls and ambient music

How it is made: our piano programmes are rendered from public-domain scores with our own performance software and a sampled concert grand. No existing recordings are used. Ambient sessions are synthesized or made with AI music tools.

New piano programmes are added regularly. Tell us in the comments which composer you would like to hear next.
```

### B. Неправильный хэндл — ссылка ведёт на ЧУЖОЙ канал
- Наш канал: **@Sacred-Drift** (UCTAAc0Ih4PpwY9agi2tT8Gg). `@SacredDrift` — чужой канал (UC43gnMYXiO9IAmB3gw12DSw).
- Заменить `@SacredDrift` → `@Sacred-Drift` в шаблонах описаний: `generate_sd_compilation.py` (2 места), `make_sd_short.py`,
  `make_sd_video.py`, `make_sd_piano.py`, `generate_sacred_drift_short.py`, `generate_fire_shader.py`, `generate_fire_ambient.py`,
  `generate_ambient_video.py`, `adapt_cnr_to_sd.py`, `live_stream.py`; в промпте `localize_video.py` (стр. ~431);
  в комментарии `publish_queue.py` и в `CLAUDE.md` (2 места).
- НЕ трогать: хэштег `#SacredDrift`, User-Agent `SacredDrift/1.0`. В `_TITLE_STRIP_SUFFIXES` (`localize_video.py`) старый
  вариант оставить и добавить новый.
- Заменить также во всех `meta_*.yaml` очереди `sacred_drift/output/queue/` и `sacred_drift/output/piano/`.
- Уже загруженные видео (публичные и запланированные): описание и локализации через `videos.update` (50 единиц),
  партиями не больше 90 в день, по образцу `sd_enable_embed.py`: сначала `--dry-run`, состояние в `data/`.
  Порядок: запланированные, потом длинные по просмотрам, потом Shorts. Передавать snippet целиком (title, tags, categoryId,
  язык), чтобы ничего не стереть. Старые описания сохранить в журнал.

### C. Расписание: Ср + Сб — фортепиано, Пн — одна медитация
- Проверить `schedule_ahead.py --list` и ответить, почему в слотах Ср/Сб вышли медитации. Предположение: в очереди кончились
  `sd_piano_*`, и `_sort_key` в `publish_queue.py` взял `sd_comp_*`.
- Сделать так, чтобы Ср/Сб без готового `sd_piano_*` оставались ПУСТЫМИ, а не заполнялись медитацией.
- Уже запланированные медитации на Ср/Сб: снять `publishAt` (оставить private), НЕ удалять.

### D. Повторы
- «Awakening Journey — Morning, Yoga & Cosmic 🌅 • 1 Hour» вышло дважды за ~3 недели. Проверить, почему не сработал
  анти-дубль: по `CLAUDE.md` в `upload_registry.json` было только 7 видео SD. Перестроить реестр для SD
  (`build_upload_registry.py`) и проверить запланированные и очередь на одинаковые названия.
- Повтор на канале не удалять: прислать владельцу список пар с просмотрами.

### E. Следующие фортепианные программы (рендер ночью, последовательно)
- Прислать владельцу список: какие программы 1–6 уже вышли, какие есть в запасе, у каких были заявки Content ID и чем кончились.
- Затем предложить 4 новые, каждая с одной ясной темой: Шопен для сна; Сати целиком; Бах — медленные части; Дебюсси и Шуман вечером.
  Только партитуры PD / CC BY (CC BY-SA нельзя). Рендер — после ответа владельца.
- Длина: 1 час (часовые дают ≈3× просмотров против 3–10 ч); ОДНУ программу для сна сделать на 3 часа как проверку.
- Превью: 2–3 крупных слова, портрет композитора, читается на телевизоре. Цель CTR ≥ 4 %.
- Описание честное: «rendered from public-domain scores with our own performance software». Не писать, что играет живой пианист.
- Без обещаний: «healing», «anxiety relief», «stay asleep all night», «No ads».

### Не делать
- Эфиры не включать. Предупреждение YouTube от 8.10 (эфир «Nature & Earth Sounds», правило «Сторонний контент») действует до 18.01.2027.
- Shorts остаются на паузе (исправить строку «14/нед» в `CLAUDE.md`).
- Видео закрытого канала Classical Night Relax на SD не переносить (`adapt_cnr_to_sd.py` не запускать): жалоба по DSA ещё рассматривается.
- Ничего не удалять с канала без «да» владельца.

### Отчёт (сервер, 27.12.2026)
- **A.** `channel_metadata_sd.yaml`: новое описание, ключевые слова (фортепиано впереди, без healing/anxiety/chakra в начале),
  заодно исправлены `handle: @Sacred-Drift` и `youtube_id: UCTAAc0Ih4PpwY9agi2tT8Gg` (там стоял id ЧУЖОГО канала). На YouTube не отправлялось.
- **B.** `@SacredDrift → @Sacred-Drift` во всех шаблонах из списка, в промпте `localize_video.py` (старый вариант оставлен в
  `_TITLE_STRIP_SUFFIXES`), в `CLAUDE.md`; 152 `meta_*.yaml` в `queue/` и `piano/` (копии: `data/sd_handle_fix_backup/`).
  Загруженные: `scripts/sd_fix_handle.py` (snippet + локализации целиком, журнал `data/sd_handle_fix_log.jsonl`, состояние
  `data/sd_handle_fix_done.json`). Dry-run: 243 видео (10 запланированных, 132 длинных, 101 Shorts) = 12 150 ед. → 3 дня по 90. **Ждёт «да».**
- **C.** Причина: в `sacred_drift/output/queue/` нет ни одного `sd_piano_*` (все 6 программ вышли, файлы в `output/piano/`), а `_sort_key`
  давал фортепиано приоритет, но не запрещал остальное → брались `sd_comp_*`. Исправлено: `SD_PIANO_DOWS = {2, 5}` в `publish_queue.py` —
  на Ср/Сб в очереди SD только `sd_piano_*`, иначе «slot left empty» (и в кроне 20:00, и в `schedule_ahead --slot`); в другие дни фортепиано не берётся.
  Проверено dry-run: 20.01 и 23.01 пусто, 25.01 (Пн) — одна медитация. Снять publishAt с 6 медитаций Ср/Сб: `scripts/sd_unschedule.py`
  (остаются private, слоты освобождаются в `schedule_ahead.json`). Dry-run: 6 видео = 300 ед. **Ждёт «да».**
- **D.** Реестр SD перестроен: 7 → 334. Причина повторов: реестр никогда не пополнялся после загрузок. Теперь `publish_queue.py` после каждой
  загрузки сам дописывает видео в реестр (`register_upload` в `duplicate_check.py`). На канале 22 группы одинаковых названий (список — владельцу);
  в очереди SD с новым реестром отсеются 18 файлов (16 длинных, 2 Shorts) — при публикации они уйдут в `output/rejected_duplicates/` (не удаляются).
- **E.** Список и предложения отправлены владельцу (в чате). Рендер — после ответа.
- **27.12, вечер — выполнено по «да» владельца:** `sd_unschedule.py` снял publishAt с 6 медитаций Ср/Сб и 2 понедельников-повторов
  (11.01 Root Chakra, 18.01 Ambient Piano & Strings) — 8 видео private, ничего не удалено. `sd_fix_handle.py`: первая партия 90 исправлена,
  осталось 153; крон 12:00 UTC `#SD-HANDLE-FIX-271226#` (28 и 29.12), убрать после завершения.
- **Исправления по замечаниям Claude (чат):**
  1. `schedule_ahead.py`: «slot left empty» — не ошибка, слот пропускается (continue). Dry-run: после пустых Ср/Сб SD доходит до EN 20.01/22.01.
     Заодно `publish_queue.py`: отсеянный повтор больше не съедает попытку — берётся следующий файл (раньше понедельник падал на
     первом же повторе и тоже останавливал цикл); настоящая ошибка загрузки — стоп, без перебора всей очереди.
  2. `sd_fix_handle.py`: ошибка по одному видео → журнал `data/sd_handle_fix_log.jsonl`, дальше; quotaExceeded → стоп.
  4. Токен Telegram убран из 5 файлов (`duplicate_check.py`, `live_watchdog.py`, `reauth_youtube.py`, `render_watchdog.sh`,
     `scenario_orchestrator.py`), читается из `credentials/telegram_bot_token.txt` (credentials/ в .gitignore; `scripts/tg_token.py`).
     Пока туда положен старый токен, чтобы уведомления не пропали. **Старый токен остаётся в истории git — перевыпустить в @BotFather
     (/revoke) и заменить содержимое файла.**
- **E:** по Mutopia у Шопена (ноктюрны), Сати (Гносиенны) и Дебюсси почти всё CC BY-SA; PD-Бах почти весь уже звучал в программах 1/2/5/6.
  Владелец выбрал другого автора: **программа 7 — Schubert, 8 Impromptus D. 899 + D. 935 complete** (все PD, ~70–80 мин), портрет Rieder 1875
  (Commons PD). Рендер в очереди `heavy.sh` (`sd-piano7`), после рендера сам попадает в очередь SD на Ср/Сб.

Дописать сюда, что сделано по A–E. Контроль: 10.01 и 24.01.2027 — просмотры, показы и CTR отдельно по фортепиано и медитациям.

---

# Задачи от 9.12.2026

Время есть, торопиться не нужно: всё делать в пределах дневной квоты API (проект kids-chanel-497308, 10 000 единиц
в день, ОБЩИЙ с загрузками EN-канала). Загрузка = 1600, videos.update = 50, list = 1.
Сначала оставлять квоту на плановые загрузки EN/SD (schedule_ahead 08:30), остальное — на эти задачи.

## Почему
Проверка 9.12: просмотры канала обвалились — Shorts 517 (1–15 окт) → 11 (1–9 дек), длинные 594 (16–31 окт) → 9.
Новые видео декабря: 0–3 просмотра. Вероятные причины: однообразные Shorts («Glacier Ice Cave — …» 18 подряд),
архивы стримов с одинаковыми названиями («Deep Sleep & Rain | Sacred Drift», «Cosmic Space Meditation | Sacred Drift»),
заявки Content ID на фортепиано (оспорены 4.12, по словам владельца понемногу снимаются).

## 1. Включить встраивание — ГОТОВО 12.12 (left 0, строка cron убрана)
- 280 из 316 видео SD с `embeddable: false` (на EN и Archive Tales — true). Владелец одобрил включение 9.12.
- Скрипт: `python3 scripts/sd_enable_embed.py --max 90` (меняет только флаг, остальной status сохраняет;
  состояние `data/sd_embed_done.json`; сначала длинные по просмотрам, потом Shorts, потом запланированные).
- 9.12 сделано 2 из 217. Дальше по 90 в день, пока скрипт не напишет `left 0` (≈3 дня).
- Строка крона (добавлена 9.12 с разрешения владельца):
  `45 9 * * * cd /opt/kids_channel && python3 scripts/sd_enable_embed.py --max 90 >> logs/sd_embed.log 2>&1  #SD-EMBED-091226#`
  После `left 0` строку убрать.
- Владелец: в Studio SD → Настройки → Загрузка видео → Дополнительно → «Разрешить встраивание», чтобы новые
  загрузки были со встраиванием.

## 2. Shorts SD — ОСТАНОВЛЕНЫ 9.12
- Крон публикации 10:00 закомментирован: `#PAUSED-SD-SHORTS-091226#`. 114 готовых Shorts лежат в очереди, не трогать.
- Не возобновлять без владельца. Когда будем возобновлять: не больше 1 в день, без серий с одинаковым началом
  названия подряд (ротация тем как у EN, `en_theme()`-подобно), сначала проверить, что длинные снова получают показы.

## 3. Архивы стримов — СДЕЛАНО 12.12 (владелец: SD не больше 3–4 видео в неделю)
- Стримы SD остановлены: строки cron `#PAUSED-SD-LIVE-121226#` (schedule/start; stop оставлен, безвреден). Возобновлять только с владельцем.
- 49 публичных архивов получили уникальные названия `<тема> — Night Session, <дата> • <длительность>` (локализации: `<тема> • 10h • 2026-12-11`):
  `scripts/sd_rename_archives.py`, журнал старых/новых названий — `data/sd_archives_renamed.json`.
- Превью архивов с прямоугольниками вместо эмодзи перерисовываются `scripts/sd_fix_archive_thumbs.py --max 10` (cron 09:20 `#SD-THUMBFIX-121226#`, лимит YouTube на загрузку превью); после «left 0» строку убрать.
- Итого SD публикует только 3 длинных видео в неделю (пн, ср, сб 20:00).

### Было (9.12)
- Архивы стримов публикуются с одинаковыми названиями — это похоже на повторяющийся контент. Варианты:
  уникальные названия по содержанию (тема + номер/дата + длительность) или не оставлять архив публичным.

## 4. Заявки Content ID (только смотреть)
- Через Data API заявки не видны. Признак — блокировка по регионам. На 9.12 заблокированы в BY/RU:
  8T4qLjN1_uA (Bach Partitas), _NunWmbDIDg (Beethoven 9), vv_rSrUgc7A (Franck), ljiLwvcYABs (архив стрима «Nature & Earth Sounds», 19.11).
- Раз в неделю проверять regionRestriction у всех видео SD и сообщать об изменениях; список заявок — в Studio
  (Контент → фильтр «Авторские права»), это делает владелец/Chrome.
- Фортепиано: не возвращаться к старому темпу рендера (см. память про SD piano Content ID).

## 5. Мусор на канале (только с разрешения владельца)
- Приватные: 3 копии «1918: The Pandemic That Hid Behind a War» (hWiKh32Pejs, 1BWfDcTnIrU, iJeVa4Ez8L0 — Archive Tales,
  ушли не на тот канал) и ~60 арабских детских Shorts от бывшего AR-канала. Удаление — только после «да» владельца.

## 6. Контроль
- Через неделю (≈16.12) повторить сводку просмотров по половинам месяцев (как 9.12) и доложить владельцу:
  восстанавливаются ли показы длинных после остановки Shorts и включения встраивания.
