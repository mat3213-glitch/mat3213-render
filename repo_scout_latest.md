# Repo Scout — 2026-12-31T17:43:34.750326
Всего в шортлисте: 1
- **santosh-work10/shortcheck** ⭐0 [vision]
  - https://github.com/santosh-work10/shortcheck
  - 🎯 gap `motion_continuity_qc` (priority 9): Детерминированный CPU-QC фризов, дубликатов кадров, оптических разрывов и непрерывности движения.
  - 🔎 evidence: freeze detection
  - 🧩 integration cost: medium
  - ♻ duplicate-risk: medium — scene-count QC существует, но не проверяет органичность моторики
  - 💡 Этот репозиторий выполняет оффлайн-проверку качества вертикальных видео с помощью FFmpeg, включая поиск зависших кадров, тишины и проблем с метаданными. Он закрывает потребность в детерминированном контроле качества фризов и разрывов движения на CPU без использования видеокарты. Интеграция оправдана, так как позволяет автоматизировать отбраковку брака перед публикацией в GitHub Actions без риска дублирования существующего функционала.
  - 📄 Offline FFmpeg-based quality checks for vertical short videos: metadata, audio, silence, black and freeze detection.