#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate daily AI morning news using Gemini API (free tier) and update PWA feed."""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.request
from contextlib import nullcontext
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

from collect_candidates import collect
from render_fallback_infographic import render_infographic

JST = ZoneInfo("Asia/Tokyo")
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

LIGHT_MODELS = [
    os.environ.get("GEMINI_LIGHT_MODEL", "").strip(),
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-4-hydrogen",
]
MAIN_MODELS = [
    os.environ.get("GEMINI_MAIN_MODEL", "").strip(),
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-4-hydrogen",
]


def load_feed_safe(feed_path: Path) -> dict[str, Any]:
    """Load latest.json safely with corruption backup."""
    if not feed_path.exists():
        return {"issueDate": "", "issueTitle": "", "notice": "", "articles": []}
    try:
        raw = feed_path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("articles"), list):
            raise ValueError("Invalid feed structure")
        return data
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        ts = datetime.now(JST).strftime("%Y%m%d_%H%M%S")
        backup = feed_path.with_name(f"latest.corrupt.{ts}.json")
        shutil.copy2(feed_path, backup)
        print(f"[WARN] Corrupted feed backed up to {backup}: {exc}")
        return {"issueDate": "", "issueTitle": "", "notice": "", "articles": []}


def save_feed_atomic(feed_path: Path, data: dict[str, Any]) -> None:
    """Write JSON atomically via .tmp + os.replace."""
    feed_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = feed_path.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, feed_path)


def call_gemini(
    api_key: str,
    models: list[str],
    prompt: str,
    use_search: bool = False,
    json_mode: bool = False,
    max_retries: int = 3,
) -> tuple[str, str]:
    """Call Gemini REST API with model fallback and exponential backoff."""
    candidates = [m for m in models if m]
    last_err: Exception | None = None

    for model in candidates:
        url = f"{API_BASE}/{model}:generateContent?key={api_key}"
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        if use_search:
            body["tools"] = [{"google_search": {}}]
        elif json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"

        payload = json.dumps(body).encode("utf-8")

        for attempt in range(max_retries):
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=90) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                parts = (
                    res.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [])
                )
                text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
                if text.strip():
                    return text, model
                raise ValueError(f"Empty response from {model}")
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")
                last_err = RuntimeError(f"HTTP {exc.code} ({model}): {err_body[:300]}")
                if exc.code == 429:
                    if "limit: 0" in err_body or "PerDay" in err_body:
                        print(f"[INFO] Model {model} quota exhausted/zero (429), trying next...")
                        break
                    wait = 6 * (attempt + 1)
                    print(f"[WARN] {model} returned 429, retrying in {wait}s...")
                    time.sleep(wait)
                    continue
                if exc.code in (500, 503):
                    wait = 6 * (attempt + 1)
                    print(f"[WARN] {model} returned {exc.code}, retrying in {wait}s...")
                    time.sleep(wait)
                    continue
                if exc.code in (400, 403, 404):
                    print(f"[INFO] Model {model} unavailable ({exc.code}), trying next...")
                    break
                raise last_err
            except Exception as exc:
                last_err = exc
                time.sleep(3)

    raise RuntimeError(f"All Gemini models failed: {last_err}")


def extract_json_block(text: str) -> Any:
    """Extract JSON object or array from model text."""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
        if m:
            return json.loads(m.group(1))
        raise


def select_candidates_with_gemini(
    api_key: str,
    candidates: list[dict[str, Any]],
    recent_titles: list[str],
    target_count: int = 8,
) -> list[dict[str, Any]]:
    """Use lightweight Gemini model to deduplicate against recent feed and rank top candidates."""
    compact_candidates = [
        {
            "id": c["ニュースID"],
            "title": c["タイトル"],
            "source": c["情報源"],
            "date": c["公開日"],
            "pool": c["収集枠"],
            "summary": c["概要"][:180],
        }
        for c in candidates[:80]
    ]
    recent_block = "\n".join(f"- {t}" for t in recent_titles[:45])

    prompt = f"""あなたはAI業界・SI・AIエージェント開発の編集長です。
以下の「新着候補リスト」から、既報と重複しない重要な独立イベントを最大{target_count}件選び、重要度順にJSON配列で返してください。

【選定基準】
1. 技術構造・AIエージェント設計・企業導入・SI実務・AI安全/規制への影響が大きいこと
2. 同じニュースの別媒体記事を重複して選ばないこと
3. AIエンジニアリング（エージェント設計・評価・推論基盤・MCP等）を最低2件含めること
4. 下の「直近14日間の既報タイトル」と同一イベントは除外すること

【直近14日間の既報タイトル】
{recent_block or "(なし)"}

【新着候補リスト】
{json.dumps(compact_candidates, ensure_ascii=False)}

【出力形式（JSONのみ・余計な文章禁止）】
{{
  "selected": [
    {{"id": "候補のid", "reason": "選定理由を1文で"}}
  ]
}}
"""
    raw, model_used = call_gemini(api_key, LIGHT_MODELS, prompt, use_search=False, json_mode=True)
    print(f"[select] Used lightweight model: {model_used}")
    parsed = extract_json_block(raw)
    selected_ids = [item["id"] for item in parsed.get("selected", []) if isinstance(item, dict) and item.get("id")]
    by_id = {c["ニュースID"]: c for c in candidates}
    result = [by_id[cid] for cid in selected_ids if cid in by_id]
    if not result:
        return candidates[:target_count]
    return result[:target_count]


def _clean_text(text: str, max_chars: int = 7000) -> str:
    """Normalize whitespace and truncate extracted article body."""
    cleaned = re.sub(r"[ \t\r\f\v]+", " ", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()[:max_chars]


def _urllib_fallback_fetch(url: str) -> dict[str, Any]:
    """Simple HTTP fallback when Playwright cannot fetch or yields sparse text."""
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            final_url = resp.geturl() or url
            raw_html = resp.read().decode("utf-8", errors="replace")
        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.IGNORECASE | re.DOTALL)
        page_title = html_lib.unescape(title_m.group(1)).strip() if title_m else ""
        stripped = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
        stripped = re.sub(r"<[^>]+>", "\n", stripped)
        body_text = _clean_text(html_lib.unescape(stripped))
        return {
            "final_url": final_url,
            "page_title": page_title,
            "body_text": body_text,
            "fetch_ok": len(body_text) >= 200 and "news.google.com" not in final_url,
        }
    except Exception as exc:
        print(f"[WARN] urllib fallback failed for {url}: {exc}")
        return {"final_url": url, "page_title": "", "body_text": "", "fetch_ok": False}


def fetch_article_content(url: str, browser: Any = None) -> dict[str, Any]:
    """Fetch real article URL (resolving Google News redirects) and extract body text."""
    final_url = url
    page_title = ""
    body_text = ""

    def _run_with_browser(br: Any) -> tuple[str, str, str]:
        ctx = br.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            locale="ja-JP",
            extra_http_headers={"Accept-Language": "ja,en-US;q=0.9,en;q=0.8"},
        )
        page = ctx.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            if "news.google.com" in page.url:
                try:
                    page.wait_for_url(lambda u: "news.google.com" not in u, timeout=8000)
                except Exception:
                    pass
            f_url = page.url or url
            p_title = page.title() or ""
            raw_text = page.evaluate(
                "() => (document.querySelector('article, main')?.innerText || document.body?.innerText || '')"
            )
            return f_url, p_title, _clean_text(str(raw_text or ""))
        finally:
            try:
                page.close()
            except Exception:
                pass
            try:
                ctx.close()
            except Exception:
                pass

    try:
        if browser is not None:
            final_url, page_title, body_text = _run_with_browser(browser)
        else:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                br = p.chromium.launch()
                try:
                    final_url, page_title, body_text = _run_with_browser(br)
                finally:
                    br.close()
    except Exception as exc:
        print(f"[WARN] Playwright fetch failed for {url}: {exc}")

    if len(body_text) < 200:
        fb = _urllib_fallback_fetch(final_url if "news.google.com" not in final_url else url)
        if len(fb["body_text"]) > len(body_text):
            return fb

    return {
        "final_url": final_url,
        "page_title": page_title,
        "body_text": body_text,
        "fetch_ok": len(body_text) >= 200 and "news.google.com" not in final_url,
    }


def research_and_write_article(
    api_key: str,
    candidate: dict[str, Any],
    fetched: dict[str, Any],
    run_date: str,
    slot_num: int,
    edition_label: str,
) -> dict[str, Any]:
    """Use Gemini free tier JSON mode on fetched article text to write article + infographic brief."""
    article_id = f"{run_date.replace('-', '')}-morning-{slot_num}"
    final_url = fetched.get("final_url") or candidate["URL"]
    page_title = fetched.get("page_title") or candidate["タイトル"]
    body_text = fetched.get("body_text") or candidate["概要"]

    prompt = f"""あなたは日本のITエンジニアリングマネージャ・SI責任者・AI推進者向けの「AI朝ニュース」専門記者です。
以下の取得済み記事テキストと候補メタデータのみを根拠として、記事とインフォグラフィック設計JSONを作成してください。

【候補ニュース】
- タイトル: {candidate['タイトル']}
- 情報源: {candidate['情報源']}
- 公開日: {candidate['公開日']}
- 取得先URL: {final_url}
- 取得ページタイトル: {page_title}
- RSS概要: {candidate['概要']}

【取得済み記事本文（抜粋・最大7000文字）】
{body_text}

【厳守事項】
- 上記の取得済みテキスト・候補情報に無い数値・日付・機能・事実を絶対に創作しない。確認できた事実と企業主張・推測を明確に分ける。
- `**出典**` のリンクURLには必ず取得先URL `{final_url}` を使うこと（例: `[{candidate['情報源']}（{candidate['公開日']}）]({final_url})`）。
- `reader_markdown` は日本語で800〜1400文字程度とし、以下の見出し構成を必ず使うこと：
  **記事概要**
  **出典**
  **（何が起きたか・仕組みを表す具体的な小見出し）**
  **（比較・制約・トレードオフを表す小見出し、必要ならMarkdown表を含む）**
  **SI/AI業務との関わり**（実務上の判断基準を2つ以上と具体的な設計アクション）
  **出典**
- `infographic_brief` は日本語主体の構造図設計として、見出し(22文字以内)、主体、Before(35文字以内)、Intervention(35文字以内)、After(35文字以内)、重要数字(最大3つ・各18文字以内)、示唆(45文字以内)、およびPC側画像生成AI向けの `image_prompt` を出力すること。

【出力形式（JSONのみ・コードブロック不要）】
{{
  "title": "主体＋何が起きたかを25〜38文字の日本語で",
  "category": "AIエージェント・設計 / AI基盤・モデル / SI・企業導入 / AI安全・ガバナンス のいずれか近いもの",
  "source": "一次情報または主要媒体名",
  "sourceDate": "YYYY-MM-DD",
  "reader_markdown": "...",
  "infographic_brief": {{
    "headline": "22文字以内の日本語大見出し",
    "sublabel": "短い分野タグ",
    "subject": "中心となる企業・技術名",
    "before": "変化前の課題（35文字以内）",
    "intervention": "今回の介入・技術（35文字以内）",
    "after": "変化後の実務効果（35文字以内）",
    "key_numbers": ["数字1", "数字2"],
    "takeaway": "このニュースが示すこと（45文字以内）",
    "image_prompt": "16:9横長、明るい自然光とモダンなテック背景、上部に見出し『...』、中央にBefore→Intervention→Afterの視覚的構造図、右下に重要数字バッジを配置した日本語インフォグラフィック"
  }}
}}
"""
    raw, model_used = call_gemini(api_key, MAIN_MODELS, prompt, use_search=False, json_mode=True)
    print(f"[article {slot_num}] Used model: {model_used}")
    data = extract_json_block(raw)

    md = str(data.get("reader_markdown", "")).strip()
    if len(md) < 300:
        raise ValueError(f"Generated article too short ({len(md)} chars)")

    return {
        "id": article_id,
        "title": str(data.get("title") or candidate["タイトル"]).strip(),
        "category": str(data.get("category") or "AI動向").strip(),
        "publishedAt": run_date,
        "source": str(data.get("source") or candidate["情報源"]).strip(),
        "sourceDate": str(data.get("sourceDate") or candidate["公開日"]).strip(),
        "edition": edition_label,
        "infographic_url": f"./images/{article_id}.webp",
        "infographic_status": "fallback_diagram",
        "infographic_brief": data.get("infographic_brief") or {},
        "reader_markdown": md,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate daily AI news for PWA via Gemini")
    parser.add_argument("--site-dir", type=Path, default=Path("site"))
    parser.add_argument("--count", type=int, default=5, help="Target number of daily articles")
    parser.add_argument("--lookback-hours", type=int, default=36)
    parser.add_argument("--dry-run", action="store_true", help="Collect candidates without calling Gemini")
    ns = parser.parse_args()

    now = datetime.now(JST)
    run_date = now.date().isoformat()
    edition_label = f"{now.month}月{now.day}日 朝"

    feed_path = ns.site_dir / "feeds" / "latest.json"
    feed = load_feed_safe(feed_path)

    cutoff_date = (now - timedelta(days=14)).date().isoformat()
    recent_titles = [
        f"{a.get('publishedAt', '')}: {a.get('title', '')}"
        for a in feed.get("articles", [])
        if str(a.get("publishedAt", "")) >= cutoff_date
    ]

    collect_ns = SimpleNamespace(
        max_candidates=100,
        max_general=70,
        max_engineering=30,
        lookback_hours=ns.lookback_hours,
    )
    candidates, meta = collect(collect_ns)
    print(f"[collect] Collected {len(candidates)} candidates (eng={meta['output_engineering_count']}, gen={meta['output_general_count']})")

    if ns.dry_run:
        print("[dry-run] Skipping Gemini API calls. Top 5 candidate titles:")
        for c in candidates[:5]:
            print(" -", c["タイトル"])
        return 0

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("GEMINI_API_KEY environment variable is required.")

    shortlist = select_candidates_with_gemini(api_key, candidates, recent_titles, target_count=max(ns.count + 4, 8))
    print(f"[select] Shortlisted {len(shortlist)} candidates")

    new_articles: list[dict[str, Any]] = []
    try:
        from playwright.sync_api import sync_playwright
        pw_cm = sync_playwright()
    except Exception:
        pw_cm = None

    with (pw_cm if pw_cm is not None else nullcontext(None)) as pw:
        browser = pw.chromium.launch() if pw is not None else None
        try:
            for idx, cand in enumerate(shortlist):
                if len(new_articles) >= ns.count:
                    break
                slot_num = len(new_articles) + 1
                try:
                    fetched = fetch_article_content(cand["URL"], browser=browser)
                    remaining = len(shortlist) - idx - 1
                    needed = ns.count - len(new_articles)
                    if (
                        "news.google.com" in fetched.get("final_url", "")
                        and len(fetched.get("body_text", "")) < 250
                        and remaining >= needed
                    ):
                        print(f"[SKIP] Unresolved Google News URL with sparse text: {cand['タイトル']}")
                        continue
                    print(
                        f"[fetch {slot_num}] url={fetched.get('final_url', '')[:80]} "
                        f"chars={len(fetched.get('body_text', ''))}"
                    )
                    art = research_and_write_article(
                        api_key, cand, fetched, run_date, slot_num, edition_label
                    )
                    img_rel = art["infographic_url"].lstrip("./")
                    img_path = ns.site_dir / img_rel
                    ok = render_infographic(
                        art["infographic_brief"], img_path, category=art["category"], browser=browser
                    )
                    if not ok:
                        print(f"[WARN] Infographic render failed for {art['id']}")
                    new_articles.append(art)
                    time.sleep(5)
                except Exception as exc:
                    print(f"[WARN] Failed candidate '{cand['タイトル']}': {exc}")
                    continue
        finally:
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass

    if len(new_articles) < 2:
        raise SystemExit(f"Only {len(new_articles)} articles succeeded; aborting feed update.")

    # Idempotent merge: remove existing articles for today's run_date, prepend new_articles
    existing_others = [
        a for a in feed.get("articles", [])
        if str(a.get("publishedAt", "")) != run_date
        and not str(a.get("id", "")).startswith(run_date.replace("-", "") + "-morning-")
    ]
    merged = (new_articles + existing_others)[:250]

    feed["issueDate"] = run_date
    feed["issueTitle"] = f"{edition_label}のAIニュース"
    feed["notice"] = f"新着{len(new_articles)}記事を公開しました（Gemini生成）。"
    feed["articles"] = merged

    save_feed_atomic(feed_path, feed)
    print(f"[done] Updated {feed_path} with {len(new_articles)} new articles (total {len(merged)}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
