#!/usr/bin/env python3
"""
tg_peek.py — облачное чтение последнего сообщения темы из Telegram.

Зачем: на буке бот слепой — SNI `*.workers.dev` режется (TCP ok, TLS не
завершается). Облачный раннер GH за этим фильтром не стоит, поэтому он может
забрать pending-апдейты через тот же CF Worker и положить результат на ЯД.
Локально читаем `rclone cat`, не логируя секреты в публичные логи рана.

ВАЖНО:
  * getUpdates зовём с `offset=0` — НЕ подтверждаем и НЕ забываем апдейты,
    поэтому очередь локального бота не перехватывается (просто peek).
  * Текст сообщения НЕ печатаем в stdout (в нём может быть API-ключ). Тело
    уходит в файл `latest.json` и дальше на ЯД.
  * `offset=-1` НЕ используем: он забывает все предыдущие апдейты.

ENV:
  CLOUDFLARE_WORKER, TELEGRAM_BOT_TOKEN — как у bot_service / repo_scout.
  WORKER_SECRET  — (опц.) для скачивания document через /file/bot...
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

MAX_DOC_BYTES = 10 * 1024 * 1024


def _post(worker: str, token: str, method: str, payload: dict, timeout: int = 60) -> dict:
    url = f"{worker.rstrip('/')}/bot{token}/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "curl"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _get_bytes(worker: str, path: str, headers: dict | None = None, timeout: int = 90) -> bytes:
    url = f"{worker.rstrip('/')}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "curl", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _msg(update: dict) -> dict | None:
    return (update.get("message") or update.get("channel_post")
            or update.get("edited_message") or update.get("edited_channel_post"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chat", default=os.environ.get("FACTORY_CHAT_ID", "-1003946370426"))
    ap.add_argument("--thread", default="5")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--outdir", default="tg_peek_out")
    args = ap.parse_args()

    worker = os.environ.get("CLOUDFLARE_WORKER", "").strip()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not worker or not token:
        print("нет CLOUDFLARE_WORKER / TELEGRAM_BOT_TOKEN", file=sys.stderr)
        return 2

    chat, thread = str(args.chat), str(args.thread)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    data = _post(worker, token, "getUpdates", {
        "offset": 0,
        "timeout": 0,
        "limit": max(1, min(args.limit, 100)),
        "allowed_updates": ["message", "edited_message", "channel_post", "edited_channel_post"],
    })
    if not data.get("ok"):
        print("getUpdates not ok:", json.dumps(data, ensure_ascii=False)[:300])
        return 1

    updates = data.get("result", [])
    matches = []
    dist: dict[str, int] = {}
    for u in updates:
        m = _msg(u)
        if not m:
            continue
        cid = str((m.get("chat") or {}).get("id", ""))
        tid = str(m.get("message_thread_id", ""))
        dist[f"{cid}:{tid}"] = dist.get(f"{cid}:{tid}", 0) + 1
        if cid == chat and (thread in ("", "*", tid)):
            matches.append((u.get("update_id", 0), m))

    print(f"pending updates: {len(updates)}; matches chat={chat} thread={thread}: {len(matches)}")
    if not matches:
        (outdir / "none.json").write_text(
            json.dumps({"match": False, "distribution": dist}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print("distribution:", json.dumps(dist, ensure_ascii=False))
        return 0

    uid, m = sorted(matches, key=lambda x: x[0])[-1]
    text = m.get("text") or m.get("caption") or ""
    rec = {
        "update_id": uid,
        "msg_id": m.get("message_id"),
        "date": m.get("date"),
        "from": (m.get("from") or {}).get("username"),
        "thread": m.get("message_thread_id"),
        "text": text,
    }
    (outdir / "latest.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"latest msg_id={rec['msg_id']} thread={rec['thread']} chars={len(text)}")

    doc = m.get("document")
    if doc:
        rec["document"] = {
            "file_name": doc.get("file_name"),
            "mime": doc.get("mime_type"),
            "file_id": doc.get("file_id"),
        }
        (outdir / "latest.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        try:
            info = _post(worker, token, "getFile", {"file_id": doc["file_id"]})
            fp = (info.get("result") or {}).get("file_path")
            if fp:
                hdr = {"X-Worker-Secret": os.environ.get("WORKER_SECRET", "")}
                raw = _get_bytes(worker, f"/file/bot{token}/{fp}", hdr)
                if len(raw) <= MAX_DOC_BYTES:
                    name = doc.get("file_name") or Path(fp).name
                    (outdir / name).write_bytes(raw)
                    print(f"document saved: {name} ({len(raw)} bytes)")
                else:
                    print(f"document too big: {len(raw)} bytes, skipped")
        except Exception as exc:  # best-effort
            print(f"document download failed: {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
