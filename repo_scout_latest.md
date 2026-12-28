# Repo Scout — 2026-12-28T20:39:20.910192
Всего в шортлисте: 1
- **balnaimi/Parebyte** ⭐0 [video]
  - https://github.com/balnaimi/Parebyte
  - 🎯 gap `timeline_review` (priority 9): Компактное timeline/transcript-представление для дешёвого ревью режиссуры без передачи видео целиком в LLM.
  - 🔎 evidence: waveform timeline
  - 🧩 integration cost: high
  - ♻ duplicate-risk: medium — WhisperX и EDL уже есть; ценен только компактный review surface
  - 💡 Предоставляет локальный интерфейс с таймлайном и аудиоволной для точного просмотра и нарезки клипов. Закрывает потребность в компактном review surface для оценки режиссуры без отправки тяжелого видео в LLM. Интеграция неоправданно сложна для слабого железа, так как это десктопное приложение под Linux с высоким риском дублирования уже имеющихся инструментов.
  - 📄 A local, offline lossless audio and video cutter for Linux desktop with a waveform timeline and deep zoom, precise preview controls, undo/redo, session restore,