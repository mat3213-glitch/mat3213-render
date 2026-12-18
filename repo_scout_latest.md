# Repo Scout — 2026-12-18T16:05:23.813040
Всего в шортлисте: 1
- **PHPSmoker/Video-Director-MCP** ⭐0 [video]
  - https://github.com/PHPSmoker/Video-Director-MCP
  - ⚠️ fallback: query-grounded
  - 🎯 gap `organic_transitions` (priority 10): Органичные стыки поверх уже работающего FFmpeg xfade без дешёвого цифрового glitch-визуала.
  - 🔎 evidence: query matched: ffmpeg xfade transition
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; medium — базовые xfade и transition-router уже есть; нужен только новый органичный primitive
  - 💡 Локальный MCP-сервер для пакетной нарезки видео и сборки комплиляций с переходами. Закрывает потребность в органичных стыках видеоряда через продвинутые переходы вместо базового ffmpeg xfade. Интеграция неоправданна из-за высокого риска дублирования уже имеющейся логики нарезки и слабого локального железа.
  - 📄 Local MCP server & AI skill that lets AI agents watch video storyboards, detect highlights, batch-trim clips, and render compilations with xfade transitions, Im