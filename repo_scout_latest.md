# Repo Scout — 2026-12-15T07:22:47.712309
Всего в шортлисте: 1
- **s6600010/ai-clip-qc** ⭐0 [vision]
  - https://github.com/s6600010/ai-clip-qc
  - 🎯 gap `motion_continuity_qc` (priority 9): Детерминированный CPU-QC фризов, дубликатов кадров, оптических разрывов и непрерывности движения.
  - 🔎 evidence: freeze detection
  - 🧩 integration cost: medium
  - ♻ duplicate-risk: medium — scene-count QC существует, но не проверяет органичность моторики
  - 💡 Инструмент проверяет ИИ-видео перед публикацией: ищет зависшие кадры, черные экраны, тишину и создает контактные листы. Он закрывает нехватку проверки плавности движения и фризов на легком железе через GitHub Actions. Интеграция оправдана, так как готовых легких CPU-решений для контроля качества видео у вас пока нет.
  - 📄 Pre-publish QC for AI-generated short videos: frame contact sheets, per-window audio levels, silence gaps, black/freeze detection