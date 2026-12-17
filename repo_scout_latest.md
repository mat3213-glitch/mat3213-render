# Repo Scout — 2026-12-17T16:18:24.321428
Всего в шортлисте: 1
- **AhmadFarazKha/trailercut-ai** ⭐0 [video]
  - https://github.com/AhmadFarazKha/trailercut-ai
  - 🎯 gap `render_reproducibility` (priority 6): Усиление воспроизводимости CPU/GitHub Actions рендера: manifests, hashes, resumable chunks и проверяемые receipts.
  - 🔎 evidence: render manifest
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — chunk cache и Video Receipt частично внедрены; нужен конкретный незакрытый guardrail
  - 💡 Репозиторий генерирует манифесты рендеринга и управляет сборкой роликов на основе текстовых транскриптов и сегментов. Он частично закрывает потребность в воспроизводимости видео на GitHub Actions через структурированные инструкции для ffmpeg. Интеграция не оправдана из-за высокого риска дублирования уже имеющегося кэширования чанков.
  - 📄 TrailerCut AI — transcript-driven trailer planning: hook-scored segment selection, five-beat trailer assembly, spoiler guard, EDL + ffmpeg render manifest + re-