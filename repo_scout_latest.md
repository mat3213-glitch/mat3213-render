# Repo Scout — 2026-12-29T17:44:23.028389
Всего в шортлисте: 2
- **jiyooo63-droid/ai-video-camera-prompts** ⭐0 [craft]
  - https://github.com/jiyooo63-droid/ai-video-camera-prompts
  - ⚠️ fallback: query-grounded
  - 🎯 gap `camera_prompt_contracts` (priority 8): Проверяемые операторские словари и prompt-схемы для управляемой i2v-моторики через уже доступные облачные генераторы.
  - 🔎 evidence: query matched: camera movement prompt
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; high — camera_moves.json и prompt_writer уже есть; брать только новые проверяемые формулировки
  - 💡 Репозиторий содержит CSV-файл с готовыми промптами для движения камеры в генераторах видео и требованиями к исходным изображениям. Он закрывает нехватку проверяемых операторских словарей для облачной i2v-генерации артов. Интеграция имеет высокий риск дублирования, поэтому стоит брать только уникальные формулировки в дополнение к уже имеющимся.
  - 📄 Eight camera movement prompts for AI video, with what the starting picture needs. CSV included. By Lysmora (18+).
- **Kanvis-chen/kanvis-cut** ⭐10 [video]
  - https://github.com/Kanvis-chen/kanvis-cut
  - ⚠️ fallback: query-grounded
  - 🎯 gap `render_reproducibility` (priority 6): Усиление воспроизводимости CPU/GitHub Actions рендера: manifests, hashes, resumable chunks и проверяемые receipts.
  - 🔎 evidence: query matched: deterministic video render
  - 🧩 integration cost: low
  - ♻ duplicate-risk: high — fallback candidate; metadata did not contain exact evidence terms; high — chunk cache и Video Receipt частично внедрены; нужен конкретный незакрытый guardrail
  - 💡 Инструмент предоставляет детерминированные шаблоны видеомонтажа, стили и средства рендеринга для ИИ-агентов. Он помогает улучшить воспроизводимость рендеринга на GitHub Actions через манифесты и чанки. Интеграция избыточна при наличии собственных решений, но может пригодиться для точечных guardrails.
  - 📄 Kanvis Cut v4.0 (MIT): Open-source AI video editing & motion-graphics Skill for WorkBuddy / Codex / Claude Code — 37 deterministic 2D/3D & Screen-Studio tutoria