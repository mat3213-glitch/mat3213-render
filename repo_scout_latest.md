# Repo Scout — 2026-12-30T17:28:13.411772
Всего в шортлисте: 1
- **Guptaji-ai/short-video-qc** ⭐0 [vision]
  - https://github.com/Guptaji-ai/short-video-qc
  - 🎯 gap `motion_continuity_qc` (priority 9): Детерминированный CPU-QC фризов, дубликатов кадров, оптических разрывов и непрерывности движения.
  - 🔎 evidence: freeze detection
  - 🧩 integration cost: medium
  - ♻ duplicate-risk: medium — scene-count QC существует, но не проверяет органичность моторики
  - 💡 Этот репозиторий проверяет готовые короткие видео перед публикацией на громкость звука, пики и зависание кадров с помощью Python и ffmpeg. Он закрывает нехватку проверки фризов и разрывов движения, используя детерминированный CPU-анализ. Интеграция оправдана, так как готового инструмента для контроля качества видео на слабом локальном железе нет.
  - 📄 Pre-publish QC for short-form video renders: loudness (LUFS), true peak, black/freeze detection, faststart and contact sheets. Python + ffmpeg.