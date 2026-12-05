#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""Collect AI-news candidates without using GPT.

The collector intentionally stays shallow: title, publication date, source, URL,
and a short RSS summary only. It does not open article bodies or verify primary
sources. That work is reserved for the post-Jev GPT stage.

Candidate discovery is split into two independent pools:
- general AI news: up to 70
- AI engineering news: up to 30

This prevents high-volume general AI coverage from crowding out engineering news.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo


JST = ZoneInfo("Asia/Tokyo")
DEFAULT_MAX = 100
DEFAULT_GENERAL_MAX = 70
DEFAULT_ENGINEERING_MAX = 30

GENERAL_QUERIES = (
    "OpenAI when:1d",
    "Anthropic Claude when:1d",
    "Google Gemini AI when:1d",
    "Meta Llama AI when:1d",
    "NVIDIA AI when:1d",
    "\"enterprise AI\" when:1d",
    "\"AI governance\" when:1d",
    "\"AI regulation\" when:1d",
    "\"AI cybersecurity\" when:1d",
    "生成AI when:1d",
    "AI 規制 ガバナンス when:1d",
    "企業 AI 導入 when:1d",
)

AI_ENGINEERING_QUERIES = (
    "\"AI agent\" architecture when:1d",
    "\"agentic AI\" architecture when:1d",
    "\"agent orchestration\" AI when:1d",
    "\"AI agent runtime\" when:1d",
    "\"agent runtime\" LLM when:1d",
    "\"context engineering\" AI when:1d",
    "\"context management\" LLM when:1d",
    "\"AI memory\" agent when:1d",
    "\"agent memory\" LLM when:1d",
    "\"Model Context Protocol\" when:1d",
    "\"MCP\" AI agent when:1d",
    "\"agent protocol\" AI when:1d",
    "\"A2A\" AI agent protocol when:1d",
    "\"AI evals\" when:1d",
    "\"agent evaluation\" AI when:1d",
    "\"AI observability\" when:1d",
    "\"agent observability\" when:1d",
    "\"AI monitoring\" LLM when:1d",
    "\"LLM tracing\" when:1d",
    "\"model serving\" AI when:1d",
    "\"AI inference\" serving when:1d",
    "\"inference platform\" AI when:1d",
    "\"model routing\" LLM when:1d",
    "\"AI data platform\" when:1d",
    "\"AI knowledge platform\" when:1d",
    "\"knowledge graph\" AI when:1d",
    "\"graph engineering\" AI when:1d",
    "\"ontology\" AI agent when:1d",
    "\"semantic layer\" AI when:1d",
    "\"retrieval augmented generation\" architecture when:1d",
    "\"RAG\" evaluation AI when:1d",
    "\"AI agent SDK\" when:1d",
    "\"agent framework\" AI when:1d",
    "\"AI SDK\" agent when:1d",
    "\"tool calling\" AI agent when:1d",
    "\"structured outputs\" AI when:1d",
    "\"AI guardrails\" engineering when:1d",
    "\"AI sandbox\" agent when:1d",
    "AI エージェント 設計 when:1d",
    "AI エージェント 実装 when:1d",
    "AI エージェント 評価 when:1d",
    "AI コンテキスト 設計 when:1d",
    "AI メモリ 設計 when:1d",
    "AI 推論 基盤 when:1d",
    "AI 知識基盤 when:1d",
    "AI データ基盤 when:1d",
)

TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")
TITLE_SUFFIX_RE = re.compile(r"\s+-\s+[^-]{2,80}$")


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--output", type=Path, default=Path("/tmp/jev-request.json"))
    p.add_argument("--max-candidates", type=int, default=DEFAULT_MAX)
    p.add_argument("--max-general", type=int, default=DEFAULT_GENERAL_MAX)
    p.add_argument("--max-engineering", type=int, default=DEFAULT_ENGINEERING_MAX)
    p.add_argument("--lookback-hours", type=int, default=36)
    return p.parse_args()


def clean_text(value: str | None, limit: int = 320) -> str:
    text = html.unescape(value or "")
    text = TAG_RE.sub(" ", text)
    text = SPACE_RE.sub(" ", text).strip()
    return text[:limit]


def normalize_title(title: str) -> str:
    t = html.unescape(title).lower()
    t = TITLE_SUFFIX_RE.sub("", t)
    t = re.sub(r"[^0-9a-z\u3040-\u30ff\u3400-\u9fff]+", "", t)
    return t


def rss_url(query: str) -> str:
    encoded = urllib.parse.quote_plus(query)
    return (
        "https://news.google.com/rss/search?q="
        + encoded
        + "&hl=en-US&gl=US&ceid=US:en"
    )


def fetch(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ai-work-news-collector/1.1"},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def parse_pubdate(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(JST)
    except (TypeError, ValueError, OverflowError):
        return None


def collect_pool(
    queries: tuple[str, ...],
    pool_name: str,
    engineering: bool,
    now: datetime,
    cutoff: datetime,
) -> tuple[list[tuple[datetime, dict]], int, list[str]]:
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    raw_count = 0
    rows: list[tuple[datetime, dict]] = []
    query_errors: list[str] = []

    for query in queries:
        try:
            root = ET.fromstring(fetch(rss_url(query)))
        except Exception as exc:
            query_errors.append(f"{pool_name} | {query}: {type(exc).__name__}")
            continue

        for item in root.findall(".//item"):
            raw_count += 1
            title = clean_text(item.findtext("title"), 240)
            link = clean_text(item.findtext("link"), 1000)
            source_node = item.find("source")
            source = clean_text(source_node.text if source_node is not None else "", 120)
            summary = clean_text(item.findtext("description"), 320)
            published = parse_pubdate(item.findtext("pubDate"))

            if not title or not link or published is None:
                continue
            if published < cutoff or published > now + timedelta(hours=2):
                continue

            title_key = normalize_title(title)
            if not title_key or link in seen_urls or title_key in seen_titles:
                continue

            seen_urls.add(link)
            seen_titles.add(title_key)
            rows.append(
                (
                    published,
                    {
                        "タイトル": title,
                        "情報源": source or "Google News RSS",
                        "情報源の種類": "ニュース検索（自動収集）",
                        "公開日": published.date().isoformat(),
                        "公開日時": published.isoformat(),
                        "評価日": now.date().isoformat(),
                        "URL": link,
                        "概要": summary or title,
                        "一次情報確認済み": False,
                        "収集枠": pool_name,
                        "AIエンジニアリング候補": engineering,
                    },
                )
            )

    rows.sort(key=lambda pair: pair[0], reverse=True)
    return rows, raw_count, query_errors


def dedupe_cross_pool(
    engineering_rows: list[tuple[datetime, dict]],
    general_rows: list[tuple[datetime, dict]],
) -> tuple[list[tuple[datetime, dict]], list[tuple[datetime, dict]]]:
    """Deduplicate globally while giving engineering classification precedence."""
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()

    engineering_unique: list[tuple[datetime, dict]] = []
    for published, row in engineering_rows:
        title_key = normalize_title(row["タイトル"])
        if row["URL"] in seen_urls or title_key in seen_titles:
            continue
        seen_urls.add(row["URL"])
        seen_titles.add(title_key)
        engineering_unique.append((published, row))

    general_unique: list[tuple[datetime, dict]] = []
    for published, row in general_rows:
        title_key = normalize_title(row["タイトル"])
        if row["URL"] in seen_urls or title_key in seen_titles:
            continue
        seen_urls.add(row["URL"])
        seen_titles.add(title_key)
        general_unique.append((published, row))

    return engineering_unique, general_unique


def collect(ns: argparse.Namespace) -> tuple[list[dict], dict]:
    now = datetime.now(JST)
    cutoff = now - timedelta(hours=ns.lookback_hours)

    engineering_rows, engineering_raw, engineering_errors = collect_pool(
        AI_ENGINEERING_QUERIES,
        "AIエンジニアリング",
        True,
        now,
        cutoff,
    )
    general_rows, general_raw, general_errors = collect_pool(
        GENERAL_QUERIES,
        "一般AI",
        False,
        now,
        cutoff,
    )

    engineering_rows, general_rows = dedupe_cross_pool(
        engineering_rows,
        general_rows,
    )

    selected_engineering = engineering_rows[: ns.max_engineering]
    selected_general = general_rows[: ns.max_general]

    selected = selected_engineering + selected_general
    selected.sort(key=lambda pair: pair[0], reverse=True)
    selected = selected[: ns.max_candidates]

    candidates: list[dict] = []
    run_date = now.date().isoformat()
    for i, (_, row) in enumerate(selected, 1):
        row = dict(row)
        row["ニュースID"] = f"{run_date.replace('-', '')}-{i:03d}"
        candidates.append(row)

    engineering_count = sum(
        1 for row in candidates if row.get("AIエンジニアリング候補") is True
    )
    general_count = len(candidates) - engineering_count

    meta = {
        "schema": "ai-news-candidate-collection-v2",
        "収集日時": now.isoformat(),
        "lookback_hours": ns.lookback_hours,
        "query_count": len(GENERAL_QUERIES) + len(AI_ENGINEERING_QUERIES),
        "general_query_count": len(GENERAL_QUERIES),
        "engineering_query_count": len(AI_ENGINEERING_QUERIES),
        "rss_item_count": general_raw + engineering_raw,
        "general_deduplicated_pool_count": len(general_rows),
        "engineering_deduplicated_pool_count": len(engineering_rows),
        "output_candidate_count": len(candidates),
        "output_general_count": general_count,
        "output_engineering_count": engineering_count,
        "max_candidates": ns.max_candidates,
        "max_general": ns.max_general,
        "max_engineering": ns.max_engineering,
        "query_errors": engineering_errors + general_errors,
        "collector": "github-actions-rss-no-gpt",
    }
    return candidates, meta


def main() -> int:
    ns = args()

    if not 1 <= ns.max_candidates <= 100:
        raise SystemExit("--max-candidates must be between 1 and 100")
    if ns.max_general < 0 or ns.max_engineering < 0:
        raise SystemExit("--max-general and --max-engineering must be zero or greater")
    if ns.max_general + ns.max_engineering > ns.max_candidates:
        raise SystemExit(
            "--max-general + --max-engineering must not exceed --max-candidates"
        )

    candidates, meta = collect(ns)
    if not candidates:
        raise SystemExit("No AI-news candidates were collected.")

    payload = {"候補ニュース": candidates, "収集メタ": meta}
    ns.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        f"Collected {len(candidates)} candidates without GPT: "
        f"AI engineering={meta['output_engineering_count']}, "
        f"general={meta['output_general_count']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
