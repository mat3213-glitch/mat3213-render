# Repo Scout — 2026-12-24T17:03:24.855806
Всего в шортлисте: 2
- **Refloow/Refloow-Video-Editor** ⭐13 [video]
  - https://github.com/Refloow/Refloow-Video-Editor
  - ⚠️ fallback: query-grounded
  - 🎯 gap `timeline_review` (priority 9): Компактное timeline/transcript-представление для дешёвого ревью режиссуры без передачи видео целиком в LLM.
  - 🔎 evidence: query matched: video timeline waveform
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; medium — WhisperX и EDL уже есть; ценен только компактный review surface
  - 💡 Этот репозиторий предоставляет десктопный видеоредактор с поддержкой таймлайна и работы с аудиоволнами. Он закрывает нехватку компактного интерфейса для проверки режиссуры без передачи тяжелых видео в LLM. Интеграция не оправдана из-за высокого риска дублирования уже имеющихся инструментов WhisperX и EDL.
  - 📄 Free, open-source, privacy-first desktop video editor for Windows, macOS & Linux. No watermarks, ads, or accounts. Features multi-track timeline, waveforms, tex
- **myselfshravan/wiz-hack** ⭐31 [source]
  - https://github.com/myselfshravan/wiz-hack
  - ⚠️ fallback: query-grounded
  - 🎯 gap `stock_source_adapters` (priority 7): Надёжные headless-адаптеры легального stock-видео с лицензией, retry и метаданными происхождения.
  - 🔎 evidence: query matched: stock video api
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; high — Coverr/Pexels/Wikimedia уже работают; ценен только новый источник или provenance
  - 💡 Этот проект содержит Python-инструменты для управления умным освещением и синхронизации с музыкой и видео. Он заявлен как адаптер для получения легального сток-видео, хотя по факту занимается другим. Интеграция не имеет смысла, так как в системе уже работают Coverr, Pexels и Wikimedia, а данный репо не несет ценности как источник видео.
  - 📄 Beyond the app: A Python-powered toolkit to take over Philips Wiz smart lights. Features include local API control, music visualization, DIY Ambilight video syn