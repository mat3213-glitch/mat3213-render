#!/usr/bin/env python3
"""Local driver for the Qwen4 uncensored Kaggle worker.

Builds a tiny Kaggle script kernel from `qwen4_kernel.py`, injects the task
config, pushes it, waits for completion and prints the answer.

Examples:
  python3 qwen4_worker.py --mode chat --prompt "Привет, кто ты?"
  python3 qwen4_worker.py --mode web  --prompt "Найди 2 свежие новости про LLM"
  python3 qwen4_worker.py --mode repo-scout --findings-file repo_scout_latest.md
  python3 qwen4_worker.py --combo      # smoke: web + repo-scout в одном прогоне
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "qwen4_kernel.py"
DEFAULT_SLUG = "mat3213/qwen4-worker"
DEFAULT_FINDINGS = HERE / "repo_scout_latest.md"
POLL_SECONDS = 20

WEB_SMOKE_PROMPT = (
    "Найди в интернете 2 свежие новости (декабрь 2026) про открытые LLM "
    "и дай ссылки. Ответь по-русски, кратко."
)


def say(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def fail(msg: str) -> None:
    say(msg)
    raise SystemExit(1)


def run(cmd: list[str], *, timeout: int | None = None) -> subprocess.CompletedProcess[str]:
    say("$ " + " ".join(cmd))
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        fail("kaggle CLI не найден в PATH")
    except subprocess.TimeoutExpired:
        fail(f"таймаут команды: {' '.join(cmd)}")


def build_tasks(args: argparse.Namespace) -> list[dict]:
    if getattr(args, "tasks_file", ""):
        path = Path(args.tasks_file)
        if not path.is_file():
            fail(f"нет файла задач: {path}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            fail(f"невалидный JSON задач: {exc}")
        if not isinstance(data, list) or not data:
            fail("--tasks-file должен быть непустым JSON-массивом задач")
        for i, t in enumerate(data):
            if not isinstance(t, dict) or "mode" not in t:
                fail(f"задача #{i} должна быть объектом с полем mode")
        return data
    if getattr(args, "prompt_file", ""):
        path = Path(args.prompt_file)
        if not path.is_file():
            fail(f"нет файла промпта: {path}")
        args.prompt = path.read_text(encoding="utf-8")
    if args.combo:
        findings = ""
        if DEFAULT_FINDINGS.is_file():
            findings = DEFAULT_FINDINGS.read_text(encoding="utf-8")
        tasks = [
            {"mode": "web", "prompt": WEB_SMOKE_PROMPT, "max_tokens": 700},
            {"mode": "repo-scout", "findings": findings, "max_tokens": 900},
            {"mode": "fetch", "url": "https://en.wikipedia.org/wiki/Large_language_model",
             "prompt": "Перескажи в 3 пунктах, что такое большая языковая модель, по этой странице.",
             "limit": 9000, "max_tokens": 350},
        ]
        return tasks

    if args.mode == "fetch":
        if not args.url:
            fail("--mode fetch требует --url")
        return [{"mode": "fetch", "url": args.url, "prompt": args.prompt,
                 "limit": args.limit, "max_tokens": args.max_tokens, "temperature": args.temperature}]

    if args.mode in ("chat", "web"):
        if not args.prompt:
            fail(f"--mode {args.mode} требует --prompt")
        return [{"mode": args.mode, "prompt": args.prompt,
                 "max_tokens": args.max_tokens, "temperature": args.temperature}]

    findings = ""
    if args.findings_file:
        path = Path(args.findings_file)
        if not path.is_file():
            fail(f"нет файла находок: {path}")
        findings = path.read_text(encoding="utf-8")
    elif args.findings:
        findings = args.findings
    elif DEFAULT_FINDINGS.is_file():
        findings = DEFAULT_FINDINGS.read_text(encoding="utf-8")
    if not findings.strip():
        fail("repo-scout: нет находок (--findings-file/--findings и repo_scout_latest.md пусты)")
    return [{"mode": "repo-scout", "findings": findings,
             "max_tokens": args.max_tokens, "temperature": args.temperature}]


def make_metadata(slug: str, title: str, gpu: bool, secrets_dataset: str = "") -> dict:
    return {
        "id": slug,
        "title": title,
        "code_file": "qwen4_kernel.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": gpu,
        "enable_tpu": False,
        "enable_internet": True,
        "dataset_sources": [secrets_dataset] if secrets_dataset else [],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }


def wait_complete(slug: str, timeout_min: int) -> str:
    deadline = time.time() + timeout_min * 60
    started = False
    while time.time() < deadline:
        r = run(["kaggle", "kernels", "status", slug], timeout=120)
        text = "\n".join(p for p in (r.stdout, r.stderr) if p).strip()
        upper = text.upper()
        if "RUNNING" in upper or "QUEUED" in upper:
            started = True
        say(time.strftime("[%H:%M:%S] ") + text.splitlines()[-1][:160])
        if "COMPLETE" in upper:
            return "COMPLETE"
        if any(x in upper for x in ("ERROR", "FAILED", "CANCEL")):
            return "FAILED"
        if r.returncode != 0 and not started and "NOT FOUND" in upper:
            fail(f"кирнел не найден: {slug}")
        time.sleep(POLL_SECONDS)
    fail(f"таймаут {timeout_min} мин ожидания {slug}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Qwen4 uncensored Kaggle worker")
    ap.add_argument("--mode", choices=["chat", "web", "fetch", "repo-scout"], default="chat")
    ap.add_argument("--tasks-file", help="JSON-список задач [...] — батч с одной загрузкой модели")
    ap.add_argument("--prompt", help="промпт для chat/web/fetch")
    ap.add_argument("--prompt-file", help="файл с промптом (приоритетнее --prompt)")
    ap.add_argument("--url", help="URL для --mode fetch")
    ap.add_argument("--limit", type=int, default=9000, help="лимит символов страницы для fetch")
    ap.add_argument("--findings-file", help="markdown с находками repo_scout")
    ap.add_argument("--findings", help="находки repo_scout строкой")
    ap.add_argument("--combo", action="store_true", help="smoke: web + repo-scout за один прогон")
    ap.add_argument("--slug", default=DEFAULT_SLUG, help=f"Kaggle slug (по умолчанию {DEFAULT_SLUG})")
    ap.add_argument("--title", default="", help="заголовок ядра (по умолчанию из slug)")
    ap.add_argument("--gpu", action="store_true", help="включить GPU (P100; может не ускорить)")
    ap.add_argument("--bench", action="store_true", help="бенч tok/s: mmap vs --no-mmap(+fa)")
    ap.add_argument("--server-extra", default="", help="доп. флаги llama-server через пробел")
    ap.add_argument("--ngl", type=int, default=0, help="-ngl (слоёв на GPU; при --gpu по умолчанию 99)")
    ap.add_argument("--tensor-split", default="", help="--tensor-split для мульти-GPU, напр. 1,1")
    ap.add_argument("--n-ctx", type=int, default=4096, help="размер контекста llama-server (-c)")
    ap.add_argument("--secrets-dataset", default="", help="приватный Kaggle-датасет со secrets.json")
    ap.add_argument("--max-tokens", type=int, default=700)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--timeout", type=int, default=45, help="минут ожидания")
    ap.add_argument("--out", default="", help="куда сохранить локальную копию ответов")
    args = ap.parse_args()

    if not TEMPLATE.is_file():
        fail(f"нет шаблона ядра: {TEMPLATE}")

    tasks = [] if args.bench else build_tasks(args)
    config = {"tasks": tasks, "n_ctx": args.n_ctx}
    if args.bench:
        config["bench"] = True
    if args.gpu:
        config["gpu"] = True
        if not args.ngl:
            args.ngl = 99
        config["tensor_split"] = args.tensor_split or "1,1"
    elif args.tensor_split:
        config["tensor_split"] = args.tensor_split
    if args.server_extra:
        config["server_extra"] = args.server_extra.split()
    if args.ngl:
        config["n_gpu_layers"] = args.ngl
    if os.environ.get("Q4_SEARXNG_URL"):
        config["searxng_url"] = os.environ["Q4_SEARXNG_URL"]
    b64 = base64.b64encode(json.dumps(config, ensure_ascii=False).encode("utf-8")).decode("ascii")

    workdir = Path(tempfile.mkdtemp(prefix="qwen4-kernel-"))
    try:
        title = args.title or args.slug.split("/")[-1].replace("-", " ").replace("_", " ")
        script = TEMPLATE.read_text(encoding="utf-8").replace("__Q4_CONFIG_B64__", b64)
        (workdir / "qwen4_kernel.py").write_text(script, encoding="utf-8")
        (workdir / "kernel-metadata.json").write_text(
            json.dumps(make_metadata(args.slug, title, args.gpu, args.secrets_dataset), indent=2),
            encoding="utf-8")

        push = run(["kaggle", "kernels", "push", "-p", str(workdir)], timeout=180)
        say((push.stdout or push.stderr).strip()[-800:])
        if push.returncode != 0:
            fail("kaggle kernels push не удался")

        status = wait_complete(args.slug, args.timeout)

        outdir = Path(args.out) if args.out else Path(tempfile.mkdtemp(prefix="qwen4-out-"))
        outdir.mkdir(parents=True, exist_ok=True)
        run(["kaggle", "kernels", "output", args.slug, "-p", str(outdir)], timeout=300)

        answers_md = outdir / "answers.md"
        bench_md = outdir / "bench.md"
        answers_json = outdir / "answers.json"
        if answers_md.is_file():
            print(answers_md.read_text(encoding="utf-8"))
        elif bench_md.is_file():
            print(bench_md.read_text(encoding="utf-8"))
        if answers_json.is_file():
            say(f"JSON: {answers_json}")
        if status != "COMPLETE":
            log = outdir / f"{args.slug.split('/')[-1]}.log"
            if log.is_file():
                say("--- kernel log tail ---")
                say(log.read_text(encoding="utf-8", errors="replace")[-4000:])
            fail(f"кирнел завершился со статусом {status}")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
