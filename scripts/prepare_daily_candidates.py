#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collect RSS candidates, filter error pages, and fetch real article text without API keys.

Designed to be called by Antigravity Remote Agent during daily scheduled runs.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

from collect_candidates import collect

JST = ZoneInfo("Asia/Tokyo")

ERROR_MARKERS = (
    "error 520",
    "web server is returning an unknown error",
    "attention required! | cloudflare",
    "just a moment...",
    "403 forbidden",
    "access denied",
    "enable javascript and cookies to continue",
)


def _clean_text(text: str, max_chars: int = 7000) -> str:
    cleaned = re.sub(r"[ \t\r\f\v]+", " ", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()[:max_chars]


def _is_error_page(title: str, body: str) -> bool:
    sample = (title + "\n" + body[:1200]).lower()
    return any(m in sample for m in ERROR_MARKERS)


def fetch_batch(urls: list[str]) -> dict[str, dict[str, Any]]:
    from playwright.sync_api import sync_playwright

    results: dict[str, dict[str, Any]] = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        try:
            for url in urls:
                ctx = br.new_context(
                    user_agent=(
                        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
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
                    final_url = page.url or url
                    title = page.title() or ""
                    raw_text = page.evaluate(
                        "() => (document.querySelector('article, main')?.innerText || document.body?.innerText || '')"
                    )
                    body = _clean_text(str(raw_text or ""))
                    valid = (
                        len(body) >= 300
                        and "news.google.com" not in final_url
                        and not _is_error_page(title, body)
                    )
                    results[url] = {
                        "final_url": final_url,
                        "page_title": html_lib.unescape(title).strip(),
                        "body_text": body,
                        "valid": valid,
                    }
                except Exception as exc:
                    results[url] = {
                        "final_url": url,
                        "page_title": "",
                        "body_text": "",
                        "valid": False,
                        "error": str(exc),
                    }
                finally:
                    try:
                        page.close()
                        ctx.close()
                    except Exception:
                        pass
        finally:
            br.close()
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare daily AI news candidates for Antigravity Remote Agent")
    parser.add_argument("--site-dir", type=Path, default=Path("site"))
    parser.add_argument("--output", type=Path, default=Path("/tmp/daily_candidates.json"))
    parser.add_argument("--fetch-top", type=int, default=18, help="Number of top candidates to pre-fetch full text for")
    parser.add_argument("--lookback-hours", type=int, default=36)
    ns = parser.parse_args()

    now = datetime.now(JST)
    feed_path = ns.site_dir / "feeds" / "latest.json"
    recent_titles: list[str] = []
    if feed_path.exists():
        feed = json.loads(feed_path.read_text(encoding="utf-8"))
        cutoff = (now - timedelta(days=14)).date().isoformat()
        recent_titles = [
            f"{a.get('publishedAt', '')}: {a.get('title', '')}"
            for a in feed.get("articles", [])
            if str(a.get("publishedAt", "")) >= cutoff
        ]

    collect_ns = SimpleNamespace(
        max_candidates=100,
        max_general=70,
        max_engineering=30,
        lookback_hours=ns.lookback_hours,
    )
    candidates, meta = collect(collect_ns)

    # Pre-fetch balanced top slice (half engineering, half general)
    eng = [c for c in candidates if c.get("AIエンジニアリング候補")][: ns.fetch_top // 2]
    gen = [c for c in candidates if not c.get("AIエンジニアリング候補")][: ns.fetch_top - len(eng)]
    to_fetch = eng + gen
    fetched_map = fetch_batch([c["URL"] for c in to_fetch]) if ns.fetch_top > 0 else {}

    for c in candidates:
        if c["URL"] in fetched_map:
            c["fetched"] = fetched_map[c["URL"]]

    out_payload = {
        "run_date": now.date().isoformat(),
        "edition_label": f"{now.month}月{now.day}日 朝",
        "recent_published_titles": recent_titles[:60],
        "meta": meta,
        "candidates": candidates,
    }
    ns.output.parent.mkdir(parents=True, exist_ok=True)
    ns.output.write_text(json.dumps(out_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    valid_count = sum(1 for v in fetched_map.values() if v.get("valid"))
    print(f"Prepared {len(candidates)} candidates ({valid_count}/{len(to_fetch)} pre-fetched cleanly) -> {ns.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
