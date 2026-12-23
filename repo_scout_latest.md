# Repo Scout — 2026-12-23T17:02:23.375471
Всего в шортлисте: 1
- **cbevss/claude-seamless-transitions** ⭐0 [video]
  - https://github.com/cbevss/claude-seamless-transitions
  - ⚠️ fallback: query-grounded
  - 🎯 gap `organic_transitions` (priority 10): Органичные стыки поверх уже работающего FFmpeg xfade без дешёвого цифрового glitch-визуала.
  - 🔎 evidence: query matched: ffmpeg xfade transition
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; medium — базовые xfade и transition-router уже есть; нужен только новый органичный primitive
  - 💡 Репозиторий подбирает и строит органичные переходы между кадрами вроде наплывов, световых утечек и геометрических штор через Remotion, GLSL и FFmpeg xfade. Он закрывает потребность в качественных стыках видеоряда без дешёвых цифровых глитчей. Интеграция имеет средний риск дублирования, так как базовые xfade уже есть, но оправдана ради готовых органичных визуальных примитивов.
  - 📄 Claude Code skill for choosing and building motivated shot transitions: whip, zoom-through, shape and luma wipes, morphs and light leaks in Remotion, GL Transit