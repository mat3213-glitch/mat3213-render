# Repo Scout — 2026-12-08T21:46:57.309929
Всего в шортлисте: 1
- **nrgeek00/nrg-framerate-analyzer** ⭐0 [vision]
  - https://github.com/nrgeek00/nrg-framerate-analyzer
  - 🎯 gap `motion_continuity_qc` (priority 9): Детерминированный CPU-QC фризов, дубликатов кадров, оптических разрывов и непрерывности движения.
  - 🔎 evidence: duplicate frame detection
  - 🧩 integration cost: medium
  - ♻ duplicate-risk: medium — scene-count QC существует, но не проверяет органичность моторики
  - 💡 Этот репозиторий представляет собой нативный фильтр для OBS Studio, который измеряет реальный фреймрейт, время кадров и обнаруживает дубликаты. Он закрывает потребность в детерминированном контроле качества движения, проверяя плавность видеоряда на слаборазвитом локальном железе. Интеграция оправдана, так как существующие проверки сцен не умеют анализировать органичность моторики кадров на таком уровне.
  - 📄 Native OBS Studio filter that measures the real frame rate and frame time of any video source - duplicate-frame detection, tear counter, FPS and frametime graph