from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


HOST = "127.0.0.1"
PORT = 8787
ALLOWED_ORIGINS = {
    "https://bb20080401.github.io",
    "https://ai-news-score.tame20080401.chatgpt.site",
}
LOCAL_ORIGIN_RE = re.compile(r"^http://(?:127\.0\.0\.1|localhost)(?::\d{1,5})?$")
MAX_BODY = 48_000
MAX_HISTORY = 18
MAX_TEXT = 1_500
MAX_ARTICLE = 10_000
TIMEOUT_SECONDS = 180

PROFILE_PATH = Path(__file__).with_name("discussion6-profiles.json")
PROFILE_BYTES = PROFILE_PATH.read_bytes()
PROFILE_REVISION = hashlib.sha256(PROFILE_BYTES).hexdigest()
AGENT_PROFILES = json.loads(PROFILE_BYTES)
AGENTS = set(AGENT_PROFILES)
AGENT_NAMES = {key: f"{p['name']}（{p['role']}）" for key, p in AGENT_PROFILES.items()}

SPECIALIST_TERM_EXPLANATIONS = (
    ("実行環境の分離", "エージェントごとに作業場所を分けること"),
    ("顧客別の分離", "顧客ごとに識別番号、作業場所、ログイン情報、外部への通信先を分けること"),
    ("顧客ごとの分離", "顧客ごとに識別番号、作業場所、ログイン情報、外部への通信先を分けること"),
    ("短期認証情報", "短い時間だけ使えるログイン情報"),
    ("サービス資格情報", "外部サービスへ接続するときに使う情報"),
    ("計算密度", "同じ計算資源で動かせるエージェントの数"),
    ("通信制御", "外部へ送る通信先や内容を制限すること"),
    ("通信経路", "情報がどこへ送られるか"),
    ("Agent Substrate", "エージェントが作業する環境を用意する基盤"),
    ("Agent Gateway", "外部との通信を受け渡し、記録する入口"),
    ("microVM", "小さく分けた独立の作業環境"),
    ("GKE", "Google Cloudでアプリを動かす環境を管理する仕組み"),
    ("コンテナ", "アプリを動かすためのソフトをまとめた箱"),
    ("ホスト", "仮想マシンを動かす側のコンピューター"),
    ("仮想マシン", "ソフトウェア上に作る独立した作業環境"),
    ("計算資源", "コンピューターの処理能力"),
    ("監査ログ", "操作を後から確認する記録"),
    ("認証情報", "ログインに使う情報"),
    ("MCP", "AIと外部ツールをつなぐ共通の約束"),
    ("A2A", "AIエージェント同士が連携する共通の約束"),
    ("PKCE", "ログイン認可の横取りを防ぐ確認仕組み"),
    ("OT", "工場や鉄道・電力などの現場機器を動かす制御技術"),
    ("RAG", "外部資料を検索して回答に使う方法"),
    ("LLM", "大量の文章から学んだ言語AI"),
)

SCHEMA = {
    "type": "object",
    "properties": {
        "messages": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "object",
                "properties": {
                    "agent": {"type": "string", "enum": sorted(AGENTS)},
                    "text": {"type": "string", "minLength": 1, "maxLength": 1400},
                    "link": {
                        "anyOf": [
                            {
                                "type": "object",
                                "properties": {
                                    "label": {"type": "string", "maxLength": 90},
                                    "url": {"type": "string", "maxLength": 600},
                                },
                                "required": ["label", "url"],
                                "additionalProperties": False,
                            },
                            {"type": "null"},
                        ]
                    },
                },
                "required": ["agent", "text", "link"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["messages"],
    "additionalProperties": False,
}


def is_allowed_origin(origin: str | None) -> bool:
    if not origin:
        return False
    return origin in ALLOWED_ORIGINS or bool(LOCAL_ORIGIN_RE.match(origin))


def agy_executable() -> str | None:
    found = shutil.which("agy") or shutil.which("agy.exe")
    if found:
        return found
    candidate = Path.home() / ".gemini" / "bin" / "agy.exe"
    return str(candidate) if candidate.is_file() else None


def move_leading_emoji_to_end(text: str) -> str:
    unit = r"(?:[\U0001F1E6-\U0001F1FF]{2}|[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF](?:\uFE0F|\uFE0E)?(?:[\U0001F3FB-\U0001F3FF])?(?:\u200D[\U0001F000-\U0001FAFF\u2600-\u27BF](?:\uFE0F)?(?:[\U0001F3FB-\U0001F3FF])?)*)"
    match = re.match(r"^\s*((?:" + unit + r"\s*)+)(.+?)\s*$", text, re.DOTALL)
    if not match:
        return text
    emojis, body = match.group(1).strip(), match.group(2).strip()
    return f"{body} {emojis}" if body else text


def clarify_specialist_terms(text: str) -> str:
    japanese = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
    explanations = dict(SPECIALIST_TERM_EXPLANATIONS)
    terms = sorted(explanations, key=len, reverse=True)
    pattern = re.compile(
        r"(?P<term>" + "|".join(re.escape(term) for term in terms) + r")"
        r"(?:[（(](?P<existing>[^）)]*)[）)])?"
    )

    def clarify(match: re.Match[str]) -> str:
        term = match.group("term")
        existing = match.group("existing")
        if existing and japanese.search(existing):
            return match.group(0)
        explanation = explanations[term]
        if existing:
            return f"{term}（{explanation}。正式名称: {existing}）"
        return f"{term}（{explanation}）"

    return pattern.sub(clarify, text)


def profile_line(key: str, p: dict) -> str:
    tone = "ベテラン口語（丁寧語不要・対等）" if key in {"sivarc", "polara"} else "柔らかい丁寧語"
    emoji_note = "絵文字は文意に合う時だけ文末・文中に1〜2個（Reflowは🔎📎、Carviaは🌱✨）" if key in {"reflow", "carvia"} else "絵文字は原則使わない"
    calls = " / ".join(f"{k}={v}" for k, v in p["calls"].items())
    return (
        f"- {key} ({p['name']} / {p['role']}): {p['profile']} "
        f"問い={p['question']} 最初に見る点={p['notices']} 判断軸={'・'.join(p['criteria'][:2])} "
        f"口調={tone}、{emoji_note}。呼び方=ためさん / {calls}"
    )


def build_prompt(payload: dict) -> str:
    article = payload["article"]
    sources = article.get("sources", [])
    history = payload.get("history", [])
    kind = payload.get("kind", "reply")
    target_agent = payload.get("targetAgent")

    lines = [
        "あなたはAIニュースを読んだ6人の編集部です。利用者の質問に、関係するメンバーだけが自然なグループチャットで日本語返答してください。",
        "メタ説明（「画像の説明：」「要約：」「検索・ツール・モデルについて」等）は書かない。記事にない数値・導入実績・反応は創作せず、未確認は未確認と言う。",
        "平易な日本語（一文一論点・専門語は直後に平易な説明を補う）で話す。絵文字を文頭に置かない。発言冒頭に「Synline:」等の名札を付けない。",
        "",
        "## 6人のメンバー",
        *(profile_line(k, v) for k, v in AGENT_PROFILES.items()),
        "",
        "## 読んでいる記事",
        f"発行日: {article.get('issueDate', '不明')} / 掲載日: {article.get('publishedAt', '不明')}",
        f"タイトル: {article.get('title', '不明')}",
        f"本文:\n{article.get('body', '')[:7000]}",
        "出典URL: " + json.dumps(sources, ensure_ascii=False),
        "",
        "## これまでの会話（新しい方を優先・最大12件）",
    ]
    for item in history[-12:]:
        speaker = "ためさん" if item["agent"] == "user" else AGENT_NAMES.get(item["agent"], "メンバー")
        lines.append(f"{speaker}: {item['text'][:500]}")

    lines.append("")
    lines.append("## 今回の指示・質問")
    lines.append(payload["message"])
    lines.append("")
    if kind == "opening":
        lines.append("synline, varen, reflow, sivarc, carvia, polara の順で6人全員が1件ずつ、互いに異なる論点で1〜2文の感想をJSONで返してください。")
    elif target_agent and target_agent in AGENTS:
        tname = AGENT_PROFILES[target_agent]["name"]
        lines.append(f"今回は「{tname} ({target_agent})」への指名質問です。必ず最初の1発話を agent=\"{target_agent}\" にして直接答え、必要なら関連する他の1〜2名だけ補足してください（合計1〜3名）。")
    else:
        lines.append("今回の質問に直接答える2〜4人だけを選び、先に結論を短く示してから理由・記事根拠を補ってJSONで返してください。")
    lines.append("link は必要な発言のみ上記出典URLから選び、不要なら null にしてください。")

    prompt = "\n".join(lines)
    # Stay safely under Windows 32,767 CreateProcess command line limit
    if len(prompt) > 22_000:
        prompt = prompt[:22_000]
    return prompt


def run_agy(prompt: str, kind: str = "reply") -> dict:
    exe = agy_executable()
    if not exe:
        raise RuntimeError("agy executable is unavailable")
    with tempfile.TemporaryDirectory(prefix="ai-news-agy-") as temp_dir:
        root = Path(temp_dir)
        schema_path = root / "schema.json"
        schema = copy.deepcopy(SCHEMA)
        if kind == "opening":
            schema["properties"]["messages"]["minItems"] = 6
            schema["properties"]["messages"]["maxItems"] = 6
        else:
            schema["properties"]["messages"]["minItems"] = 1
            schema["properties"]["messages"]["maxItems"] = 4
        schema_path.write_text(json.dumps(schema), encoding="utf-8")

        command = [
            exe,
            "--output-format", "json",
            "--disable-slash-commands",
            "--effort", "low",
            "--json-schema", str(schema_path),
            "--print-timeout", f"{TIMEOUT_SECONDS}s",
            "--print", prompt,
        ]
        result = subprocess.run(
            command,
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS + 15,
            creationflags=0x08000000 if os.name == "nt" else 0,
        )
        if result.returncode != 0:
            raise RuntimeError(f"agy failed rc={result.returncode}: {result.stderr[:300]}")
        outer = json.loads(result.stdout)
        structured = outer.get("structured_output")
        if not isinstance(structured, dict):
            raw_resp = str(outer.get("response") or "").strip()
            if raw_resp.startswith("```"):
                raw_resp = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_resp, flags=re.DOTALL)
            structured = json.loads(raw_resp)
        if not isinstance(structured, dict) or not isinstance(structured.get("messages"), list):
            raise RuntimeError("agy returned invalid structured_output")
        return structured


class Handler(BaseHTTPRequestHandler):
    server_version = "AI-News-Gemini-Editorial/1.0"

    def log_message(self, *_args):
        return

    def send_json(self, status: int, body: dict):
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        origin = self.headers.get("Origin")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(encoded)))
        if is_allowed_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(encoded)

    def do_OPTIONS(self):
        origin = self.headers.get("Origin")
        if not is_allowed_origin(origin) or urlparse(self.path).path != "/chat":
            self.send_json(403, {"error": "forbidden"})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Vary", "Origin")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        origin = self.headers.get("Origin")
        # Allow originless health probes from localhost check scripts, or allowed browser origins
        if path != "/health" or (origin is not None and not is_allowed_origin(origin)):
            self.send_json(404, {"error": "not found"})
            return
        ready = bool(agy_executable())
        self.send_json(200 if ready else 503, {"ready": ready, "engine": "agy-gemini", "profilesRevision": PROFILE_REVISION})

    def do_POST(self):
        origin = self.headers.get("Origin")
        if urlparse(self.path).path != "/chat" or (origin is not None and not is_allowed_origin(origin)):
            self.send_json(403, {"error": "forbidden"})
            return
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            self.send_json(415, {"error": "unsupported media type"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length < 1 or length > MAX_BODY:
            self.send_json(413, {"error": "request too large"})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            message = payload.get("message")
            article = payload.get("article")
            history = payload.get("history", [])
            kind = payload.get("kind", "reply")
            target_agent = payload.get("targetAgent")
            if kind not in {"opening", "reply"}:
                raise ValueError("invalid kind")
            if target_agent is not None and target_agent != "" and target_agent not in AGENTS:
                raise ValueError("invalid targetAgent")
            if not isinstance(message, str) or not message.strip() or len(message) > MAX_TEXT:
                raise ValueError("invalid message")
            if not isinstance(article, dict) or not isinstance(article.get("body"), str):
                raise ValueError("invalid article")
            if not isinstance(history, list) or len(history) > MAX_HISTORY:
                raise ValueError("invalid history")
            safe_history = []
            for item in history:
                if not isinstance(item, dict) or item.get("agent") not in (AGENTS | {"user"}) or not isinstance(item.get("text"), str):
                    continue
                safe_history.append({"agent": item["agent"], "text": item["text"][:MAX_TEXT]})
            payload["message"] = message.strip()
            payload["history"] = safe_history
            article["body"] = article["body"][:MAX_ARTICLE]
            sources = article.get("sources", [])
            if not isinstance(sources, list):
                sources = []
            article["sources"] = [url for url in sources[:10] if isinstance(url, str) and url.startswith("https://")][:10]

            answer = run_agy(build_prompt(payload), kind)
            messages = []
            allowed_sources = set(article["sources"])
            for item in answer["messages"][:6 if kind == "opening" else 4]:
                if not isinstance(item, dict) or item.get("agent") not in AGENTS or not isinstance(item.get("text"), str):
                    continue
                cleaned_text = move_leading_emoji_to_end(clarify_specialist_terms(item["text"].strip()[:1400]))
                if not cleaned_text:
                    continue
                entry = {"agent": item["agent"], "text": cleaned_text, "link": None}
                link = item.get("link")
                if isinstance(link, dict) and link.get("url") in allowed_sources and isinstance(link.get("label"), str):
                    entry["link"] = {"url": link["url"], "label": link["label"][:90]}
                messages.append(entry)
            if not messages:
                raise RuntimeError("agy returned no valid messages")
            if kind == "opening":
                expected = ["synline", "varen", "reflow", "sivarc", "carvia", "polara"]
                if [m["agent"] for m in messages] != expected:
                    raise RuntimeError("agy returned incomplete opening")
            self.send_json(200, {"messages": messages})
        except (ValueError, json.JSONDecodeError):
            self.send_json(400, {"error": "invalid request"})
        except subprocess.TimeoutExpired:
            self.send_json(504, {"error": "response timed out"})
        except Exception as exc:
            self.send_json(502, {"error": "response unavailable", "detail": str(exc)[:180]})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 8


if __name__ == "__main__":
    if not agy_executable():
        raise SystemExit("agy.exe is required; subscription CLI not found.")
    Server((HOST, PORT), Handler).serve_forever()
