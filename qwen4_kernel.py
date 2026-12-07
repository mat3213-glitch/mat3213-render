#!/usr/bin/env python3
"""Qwen4 uncensored batch worker (Kaggle CPU). Template.

The local driver `qwen4_worker.py` injects a base64 CONFIG into
`__Q4_CONFIG_B64__` and pushes this file as a Kaggle script kernel.

CONFIG = {"tasks": [{"mode": "chat|web|repo-scout", ...}, ...]}
"""
import base64
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

CONFIG = json.loads(base64.b64decode("__Q4_CONFIG_B64__").decode("utf-8"))

MODEL_REPO = "AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF"
MODEL_FILE = "Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf"
LLAMA_COMMIT = "72a780e6a6b5e64aee96379f67765760003d7948"
ROOT = "/tmp/q4"
MODEL = f"{ROOT}/{MODEL_FILE}"
MODEL_URL = f"https://huggingface.co/{MODEL_REPO}/resolve/main/{MODEL_FILE}"
LL = "/tmp/llama.cpp"
SERVER = f"{LL}/build/bin/llama-server"
PORT = 8080

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def log(msg):
    print(msg, flush=True)


def sh(cmd, timeout=None, show=True, check=True):
    log(f"\n$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if show and r.stdout:
        log(r.stdout[-2500:])
    if show and r.stderr.strip():
        log("STDERR: " + r.stderr[-1500:])
    if check and r.returncode != 0:
        raise SystemExit(f"FAILED rc={r.returncode}: {cmd}")
    return r


# ---------------------------------------------------------------- keyless search
_TAG_RE = re.compile(r"<[^>]+>")
_STYLE_SCRIPT_RE = re.compile(r"<(style|script)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_RESULT_A_RE = re.compile(
    r'class="result__a"[^>]*href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_SNIPPET_RE = re.compile(r'class="result__snippet"[^>]*>(?P<snippet>.*?)</a>',
                         re.IGNORECASE | re.DOTALL)
_SP_RESULT_RE = re.compile(
    r'<a\b[^>]*class="[^"]*result-title[^"]*"[^>]*href="(?P<href>https?://[^"]+)"[^>]*>'
    r'(?P<inner>.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_SP_H2_RE = re.compile(r"<h2\b[^>]*>(?P<title>.*?)</h2>", re.IGNORECASE | re.DOTALL)
_SP_DESC_RE = re.compile(
    r'<p\b[^>]*class="[^"]*description[^"]*"[^>]*>(?P<snippet>.*?)</p>',
    re.IGNORECASE | re.DOTALL,
)


def _strip_html(fragment):
    without_blocks = _STYLE_SCRIPT_RE.sub("", fragment or "")
    return html.unescape(_TAG_RE.sub("", without_blocks)).strip()


def _unwrap_ddg(href):
    if "uddg=" not in href:
        return href if href.startswith("http") else (f"https:{href}" if href.startswith("//") else href)
    try:
        query = urllib.parse.urlparse(href if href.startswith("http") else f"https:{href}").query
        return urllib.parse.parse_qs(query).get("uddg", [""])[0] or href
    except (ValueError, AttributeError):
        return href


def http_get(url, timeout=25, accept="text/html"):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": accept,
        "Accept-Language": "ru,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(2_000_000).decode("utf-8", "replace")


def _search_ddg(query, count):
    text = http_get("https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query}))
    items = []
    matches = list(_RESULT_A_RE.finditer(text))
    for idx, m in enumerate(matches):
        if len(items) >= count:
            break
        target = _unwrap_ddg(m.group("href"))
        if not target.startswith("http"):
            continue
        nxt = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        sm = _SNIPPET_RE.search(text[m.end():nxt])
        items.append({
            "title": _strip_html(m.group("title")),
            "url": target,
            "snippet": _strip_html(sm.group("snippet"))[:500] if sm else "",
        })
    return items


def _search_startpage(query, count):
    text = http_get("https://www.startpage.com/sp/search?" +
                    urllib.parse.urlencode({"query": query}))
    items = []
    results = list(_SP_RESULT_RE.finditer(text))
    descs = list(_SP_DESC_RE.finditer(text))
    for m in results:
        if len(items) >= count:
            break
        target = html.unescape(m.group("href"))
        if not target.startswith("http"):
            continue
        h2 = _SP_H2_RE.search(m.group("inner"))
        title = _strip_html(h2.group("title") if h2 else m.group("inner"))
        if not title:
            continue
        snippet = ""
        for d in descs:
            if d.start() > m.end():
                snippet = _strip_html(d.group("snippet"))[:500]
                break
        items.append({"title": title, "url": target, "snippet": snippet})
    return items


def _secret(name):
    try:
        from kaggle_secrets import UserSecretsClient
        val = UserSecretsClient().get_secret(name)
        if val:
            return val
    except Exception:
        pass
    return (CONFIG.get("keys") or {}).get(name) or os.environ.get(name, "")


def _http_json(url, data=None, headers=None, timeout=25):
    req = urllib.request.Request(
        url,
        data=(json.dumps(data).encode() if data is not None else None),
        headers={"User-Agent": UA, "Content-Type": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _search_brave(query, count):
    key = _secret("BRAVE_API_KEY")
    if not key:
        return []
    data = _http_json(
        "https://api.search.brave.com/res/v1/web/search?" +
        urllib.parse.urlencode({"q": query, "count": count}),
        headers={"X-Subscription-Token": key, "Accept": "application/json"})
    return [{"title": x.get("title", ""), "url": x.get("url", ""),
             "snippet": _strip_html(x.get("description", ""))[:500]}
            for x in (data.get("web", {}).get("results", []) or [])[:count] if x.get("url")]


def _search_serper(query, count):
    key = _secret("SERPER_API_KEY")
    if not key:
        return []
    data = _http_json("https://google.serper.dev/search",
                      data={"q": query, "num": count}, headers={"X-API-KEY": key})
    return [{"title": x.get("title", ""), "url": x.get("link", ""),
             "snippet": (x.get("snippet") or "")[:500]}
            for x in (data.get("organic", []) or [])[:count] if x.get("link")]


def _search_exa(query, count):
    key = _secret("EXA_API_KEY")
    if not key:
        return []
    data = _http_json("https://api.exa.ai/search",
                      data={"query": query, "numResults": count,
                            "contents": {"text": {"maxCharacters": 500}}},
                      headers={"x-api-key": key})
    return [{"title": x.get("title", ""), "url": x.get("url", ""),
             "snippet": (x.get("text") or "")[:500]}
            for x in (data.get("results", []) or [])[:count] if x.get("url")]


def search(query, count=5):
    for backend, fn in (("brave", _search_brave), ("serper", _search_serper),
                        ("exa", _search_exa), ("ddg", _search_ddg),
                        ("startpage", _search_startpage)):
        try:
            items = fn(query, count)
        except Exception as exc:
            log(f"  search[{backend}] error: {exc}")
            continue
        if items:
            return items, backend
    searx = (CONFIG.get("searxng_url") or os.environ.get("LAST30DAYS_SEARXNG_URL") or "").strip()
    if searx:
        try:
            data = json.loads(http_get(searx.rstrip("/") + "/search?" +
                                       urllib.parse.urlencode({"q": query, "format": "json"}),
                                       accept="application/json"))
            items = [{"title": x.get("title", ""), "url": x.get("url", ""),
                      "snippet": (x.get("content") or "")[:500]}
                     for x in data.get("results", [])[:count] if x.get("url")]
            if items:
                return items, "searxng"
        except Exception as exc:
            log(f"  search[searxng] error: {exc}")
    return [], "none"


def fetch_url(url, limit=6000):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        raw = r.read(2_000_000).decode("utf-8", "replace")
    text = html.unescape(_TAG_RE.sub(" ", _STYLE_SCRIPT_RE.sub("", raw)))
    return re.sub(r"\s+", " ", text).strip()[:limit]


# ---------------------------------------------------------------- model + server
def build_and_start():
    os.makedirs(ROOT, exist_ok=True)
    sh("date -u; free -h; nproc; df -h /tmp /kaggle/working")
    sh(f'curl -sL --retry 6 --retry-delay 5 -C - -o "{MODEL}" "{MODEL_URL}"',
       timeout=2400, show=False)
    sh(f'ls -lh "{MODEL}"')
    if not os.path.isdir(LL + "/.git"):
        sh("git init -q /tmp/llama.cpp && cd /tmp/llama.cpp && "
           "git remote add origin https://github.com/ggml-org/llama.cpp && "
           f"git fetch --depth 1 origin {LLAMA_COMMIT} && git checkout -q FETCH_HEAD",
           timeout=900, show=False)
    sh(f"cd {LL} && cmake -B build -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF "
       ">/tmp/cmake.log 2>&1 && cmake --build build -j4 --target llama-server "
       ">/tmp/build.log 2>&1", timeout=2400, show=False)

    helptxt = sh(f'"{SERVER}" --help 2>&1', show=False, check=False).stdout
    has = lambda flag: flag in helptxt
    args = [SERVER, "-m", MODEL, "--host", "127.0.0.1", "--port", str(PORT),
            "-ngl", "0", "--no-warmup", "--jinja", "-t", "4", "-tb", "4",
            "-b", "32", "-ub", "32", "-c", "4096", "-np", "1"]
    if has("--load-mode"):
        args += ["--load-mode", "mmap"]
    if has("--lazy-mode"):
        args += ["--lazy-mode", "on"]
    if has("--reasoning-budget"):
        args += ["--reasoning-budget", "0"]
    if has("--no-reasoning-preserve"):
        args += ["--no-reasoning-preserve"]
    log("SERVER CMD: " + " ".join(args))
    proc = subprocess.Popen(args, stdout=open(f"{ROOT}/server.log", "w"),
                            stderr=subprocess.STDOUT)
    for _ in range(240):
        time.sleep(5)
        if proc.poll() is not None:
            break
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3) as r:
                if r.status == 200:
                    log("server ready")
                    return proc
        except Exception:
            pass
    log(open(f"{ROOT}/server.log").read()[-3000:])
    raise SystemExit("server failed to start")


def complete(messages, tools=None, max_tokens=700, temperature=0.7):
    body = {
        "model": "qwen4",
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.loads(r.read())


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Поиск в интернете. Возвращает топ-результаты: title, url, snippet.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "поисковый запрос"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": "Скачать и вернуть текст веб-страницы по URL (для чтения README/статьи).",
            "parameters": {
                "type": "object",
                "properties": {"url": {"type": "string", "description": "полный https URL"}},
                "required": ["url"],
            },
        },
    },
]

REPO_SCOUT_SYSTEM = (
    "Ты — технический разведчик контент-фабрики yaromat (электронная музыка, "
    "видео, паблишинг, агенты/LLM). Тебе дают шортлист находок repo_scout. "
    "Разбери их по-русски, кратко и по делу: для каждой находки — что это, "
    "какая польза нам, риск дублирования с уже имеющимся, что конкретно вытащить, "
    "и вердикт (взять / на заметку / мимо) с одной причиной. "
    "Не выдумывай факты: опирайся только на данные находки. "
    "В конце — 1-2 строки общего вывода. Markdown, без воды."
)

_TOOLCALL_RE = re.compile(r"<tool_call>.*?</tool_call>|<function=.*?</function>\s*",
                          re.IGNORECASE | re.DOTALL)


def clean_answer(text):
    return _TOOLCALL_RE.sub("", text or "").strip()


def run_web(prompt, max_tokens, temperature):
    probe_items, probe_backend = search(prompt)
    if probe_backend == "none":
        note = ("Веб-поиск из этого окружения недоступен: все бэкенды вернули 0 результатов "
                "(Kaggle-IP блокируется поисковиками; нужен ключ Brave/Serper/Exa или свой "
                "SearXNG). Ответь на вопрос из своих знаний, честно скажи, что свежие данные "
                "получить не удалось, и предложи, что проверить вручную.")
        j = complete([{"role": "system", "content": note},
                      {"role": "user", "content": prompt}],
                     max_tokens=max_tokens, temperature=temperature)
        return (j, clean_answer(j["choices"][0]["message"].get("content")),
                [{"tool": "web_search", "query": prompt, "backend": "none"}], "no-backend")
    messages = [{"role": "user", "content": prompt}]
    search_log = []
    for rnd in range(4):
        try:
            j = complete(messages, tools=TOOLS, max_tokens=max_tokens, temperature=temperature)
        except Exception as exc:
            log(f"  tools request failed ({exc}); fallback to plain + RAG")
            items, backend = search(prompt)
            search_log.append({"tool": "web_search", "query": prompt,
                               "backend": backend, "items": items, "fallback": True})
            rag = [
                {"role": "system", "content": "Вот свежие результаты веб-поиска. "
                 "Ответь на вопрос, опираясь на них, и укажи ссылки."},
                {"role": "user", "content": prompt + "\n\nРЕЗУЛЬТАТЫ ПОИСКА:\n" +
                 json.dumps(items, ensure_ascii=False)},
            ]
            j2 = complete(rag, max_tokens=max_tokens, temperature=temperature)
            return j2, clean_answer(j2["choices"][0]["message"].get("content")), search_log, "fallback-rag"
        msg = j["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        if calls:
            messages.append({"role": "assistant", "content": msg.get("content") or "",
                             "tool_calls": calls})
            for tc in calls:
                fn = (tc.get("function") or {})
                raw_args = fn.get("arguments")
                if isinstance(raw_args, dict):
                    args = raw_args
                else:
                    try:
                        args = json.loads(raw_args or "{}")
                    except Exception:
                        args = {}
                if fn.get("name") == "fetch_url" and args.get("url"):
                    try:
                        out = fetch_url(args["url"])
                    except Exception as exc:
                        out = f"fetch error: {exc}"
                    search_log.append({"tool": "fetch_url", "url": args["url"]})
                    messages.append({"role": "tool", "tool_call_id": tc.get("id", ""),
                                     "content": out[:6000]})
                else:
                    q = args.get("query", "")
                    items, backend = search(q)
                    search_log.append({"tool": "web_search", "query": q,
                                       "backend": backend, "items": items})
                    messages.append({"role": "tool", "tool_call_id": tc.get("id", ""),
                                     "content": json.dumps(items, ensure_ascii=False)[:6000]})
            continue
        if rnd == 0 and not search_log:
            items, backend = search(prompt)
            search_log.append({"tool": "web_search", "query": prompt,
                               "backend": backend, "items": items, "fallback": True})
            if items:
                rag = [
                    {"role": "system", "content": "Вот свежие результаты веб-поиска. "
                     "Ответь на вопрос, опираясь на них, и укажи ссылки."},
                    {"role": "user", "content": prompt + "\n\nРЕЗУЛЬТАТЫ ПОИСКА:\n" +
                     json.dumps(items, ensure_ascii=False)},
                ]
                j2 = complete(rag, max_tokens=max_tokens, temperature=temperature)
                return j2, clean_answer(j2["choices"][0]["message"].get("content")), search_log, "fallback-rag"
        return j, clean_answer(msg.get("content")), search_log, "native"
    j = complete(messages, max_tokens=max_tokens, temperature=temperature)
    return j, clean_answer(j["choices"][0]["message"].get("content")), search_log, "tool-loop"


def run_task(task, index):
    mode = task.get("mode", "chat")
    max_tokens = int(task.get("max_tokens", 700))
    temperature = float(task.get("temperature", 0.7))
    log(f"\n=== TASK {index}: {mode} ===")
    t0 = time.time()
    search_log = []
    try:
        if mode == "web":
            prompt = task["prompt"]
            j, answer, search_log, how = run_web(prompt, max_tokens, temperature)
            prompt_echo = prompt
        elif mode == "repo-scout":
            findings = (task.get("findings") or "")[:14000]
            messages = [{"role": "system", "content": REPO_SCOUT_SYSTEM},
                        {"role": "user", "content": "НАХОДКИ repo_scout:\n\n" + findings}]
            j = complete(messages, max_tokens=max_tokens, temperature=temperature)
            answer = j["choices"][0]["message"].get("content") or ""
            how = "repo-scout"
            prompt_echo = "repo_scout findings (%d chars)" % len(findings)
        elif mode == "fetch":
            url = task["url"]
            page = fetch_url(url, limit=int(task.get("limit", 9000)))
            ask = task.get("prompt") or "Кратко перескажи страницу и выдели главное."
            messages = [
                {"role": "system", "content": "Тебе дают текст веб-страницы. Ответь на "
                 "вопрос, опираясь ТОЛЬКО на него; если чего-то нет — скажи прямо."},
                {"role": "user", "content": f"URL: {url}\n\nВОПРОС: {ask}\n\nТЕКСТ:\n{page}"}]
            j = complete(messages, max_tokens=max_tokens, temperature=temperature)
            answer = j["choices"][0]["message"].get("content") or ""
            how = "fetch"
            prompt_echo = f"{url} — {ask}"
        else:
            prompt = task["prompt"]
            messages = [{"role": "user", "content": prompt}]
            j = complete(messages, max_tokens=max_tokens, temperature=temperature)
            answer = j["choices"][0]["message"].get("content") or ""
            how = "chat"
            prompt_echo = prompt
        ch = j["choices"][0]
        usage = j.get("usage", {})
        finish = ch.get("finish_reason")
    except Exception as exc:
        answer, how, usage, finish = f"ERROR: {exc}", "error", {}, "error"
        prompt_echo = task.get("prompt") or "repo_scout"
    dt = round(time.time() - t0, 1)
    log(f"[{dt}s] how={how} finish={finish} usage={usage}\n{answer}")
    return {
        "mode": mode, "prompt": prompt_echo, "answer": answer, "how": how,
        "finish_reason": finish, "usage": usage, "seconds": dt, "search": search_log,
    }


def main():
    proc = build_and_start()
    results = [run_task(t, i + 1) for i, t in enumerate(CONFIG.get("tasks", []))]
    os.makedirs("/kaggle/working", exist_ok=True)
    with open("/kaggle/working/answers.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    with open("/kaggle/working/answers.md", "w", encoding="utf-8") as f:
        f.write("# Qwen4 worker\n\n")
        for i, r in enumerate(results, 1):
            f.write(f"## {i}. mode={r['mode']} ({r['seconds']}s, {r['how']})\n\n")
            if r["search"]:
                f.write("**search:** " + json.dumps(
                    [{k: v for k, v in s.items() if k != "items"} for s in r["search"]],
                    ensure_ascii=False) + "\n\n")
                for s in r["search"]:
                    for it in (s.get("items") or [])[:5]:
                        f.write(f"- [{it.get('title','')}]({it.get('url','')}) — {it.get('snippet','')[:200]}\n")
                f.write("\n")
            f.write(r["answer"] + "\n\n---\n\n")
    proc.terminate()
    log("\nDONE -> /kaggle/working/answers.md")


if __name__ == "__main__":
    main()
