#!/usr/bin/env python3
"""Kado движок облачного чат-бота @ghmimo_bot (kimi ИСКЛЮЧЁН; Gemini/OpenRouter-брейн
для этого бота заменён на Kado, решение yaromat 2026-12-08).

Протокол тредов/памяти/сборка промпта — переиспользуется из openrouter_chat (build_prompt),
поэтому переписка и файлы тредов совместимы с gemini_chat.yml/kimi_chat.yml.

run → POST https://api.kado.so/v1/chat/completions (OpenAI-compat).
  Модели: kado (дефолт) → фолбэк kado-overflow при 429/5xx.
  ОБЯЗАТЕЛЕН стабильный non-PII `safety_identifier` (sha256 ≤128, НЕ ротировать):
  ключ боевой (kado_live_*), без него — HTTP 400.
Совместимо с шагом голоса: /tmp/kimirun/{clean,err,model}.txt.

Режимы (argv[1]): build | run
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import openrouter_chat  # reuse prompt building + memory/threads

BASE = os.environ.get("KADO_BASE_URL", "https://api.kado.so/v1").rstrip("/")
MODEL = os.environ.get("KADO_MODEL", "kado")
FALLBACK = os.environ.get("KADO_FALLBACK_MODEL", "kado-overflow")


def _safety_id() -> str:
    """Стабильный per-user идентификатор для Kado ToS (не ротировать между сессиями)."""
    explicit = os.environ.get("KADO_SAFETY_ID", "").strip()
    if explicit:
        return explicit[:128]
    seed = os.environ.get("KADO_SAFETY_SEED", "ghmimo_bot:yaromat")
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _post(model: str, prompt: str, timeout: int) -> dict:
    key = os.environ.get("KADO_API_KEY", "").strip()
    if not key:
        raise RuntimeError("KADO_API_KEY не задан")
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": int(os.environ.get("KADO_MAX_TOKENS", "4096")),
        "temperature": float(os.environ.get("KADO_TEMPERATURE", "0.7")),
        "safety_identifier": _safety_id(),
    }
    req = urllib.request.Request(
        BASE + "/chat/completions", data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _call(prompt: str, timeout: int) -> dict:
    models = [MODEL] + ([FALLBACK] if FALLBACK and FALLBACK != MODEL else [])
    last = ""
    for model in models:
        for attempt in range(3):
            try:
                j = _post(model, prompt, timeout)
                ch = (j.get("choices") or [{}])[0]
                msg = ch.get("message") or {}
                text = (msg.get("content") or "").strip()
                if text:
                    return {"text": text, "model": j.get("model") or model}
                last = f"{model}: пустой content (finish={ch.get('finish_reason')})"
                break
            except urllib.error.HTTPError as e:
                code = e.code
                txt = e.read().decode("utf-8", "replace")[:200]
                last = f"{model} HTTP {code}: {txt}"
                if code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(3 * (attempt + 1)); continue
                break
            except Exception as e:
                last = f"{model}: {str(e)[:160]}"
                if attempt < 2:
                    time.sleep(2 * (attempt + 1)); continue
                break
    raise RuntimeError(last or "kado: нет ответа")


def run_engine(prompt_path: str = "/tmp/prompt.txt", out_dir: str = "/tmp/kimirun") -> int:
    prompt = pathlib.Path(prompt_path).read_text(encoding="utf-8")
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.txt").write_text("", encoding="utf-8")
    (out / "err.txt").write_text("", encoding="utf-8")
    timeout = int(os.environ.get("KADO_TIMEOUT", "300"))
    try:
        res = _call(prompt, timeout)
        (out / "clean.txt").write_text(res["text"], encoding="utf-8")
        (out / "model.txt").write_text(str(res["model"]), encoding="utf-8")
        print(f"[kado_chat] model={res['model']} chars={len(res['text'])}")
        return 0
    except Exception as exc:  # fail-closed: пустой clean + rc!=0
        (out / "clean.txt").write_text("", encoding="utf-8")
        (out / "err.txt").write_text(str(exc)[:500], encoding="utf-8")
        print(f"[kado_chat] error: {exc}", file=sys.stderr)
        return 1


def main() -> int:
    mode = (sys.argv[1] if len(sys.argv) > 1 else "").lower()
    if mode == "build":
        openrouter_chat.build_prompt()
        return 0
    if mode == "run":
        return run_engine()
    print("usage: kado_chat.py build|run", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
