# Repo Scout — 2026-12-02T07:34:57.559330
Всего в шортлисте: 1
- **lazaro10/ScrubKit** ⭐0 [video]
  - https://github.com/lazaro10/ScrubKit
  - ⚠️ fallback: query-grounded
  - 🎯 gap `timeline_review` (priority 9): Компактное timeline/transcript-представление для дешёвого ревью режиссуры без передачи видео целиком в LLM.
  - 🔎 evidence: query matched: video timeline waveform
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; medium — WhisperX и EDL уже есть; ценен только компактный review surface
  - 💡 Библиотека на SwiftUI для создания таймлайнов видео и аудиоволн под macOS и iOS. Закрывает потребность в компактном визуальном превью для проверки режиссуры на слабоем железе без отправки тяжелых файлов в LLM. Интеграция избыточна из-за высокого риска дублирования, так как в стеке уже есть WhisperX и EDL, а ценность ограничивается только интерфейсом ревью.
  - 📄 SwiftUI video timeline/scrubber for iOS and macOS: thumbnails, audio waveform, Swift 6 concurrency.