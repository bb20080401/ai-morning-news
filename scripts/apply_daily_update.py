#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic, atomic, non-blocking daily site updater for AI Morning News PWA."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SITE = ROOT / "site"


def atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def load_js_assignment(path: Path) -> tuple[str, dict]:
    raw = path.read_text(encoding="utf-8")
    idx = raw.index("{")
    prefix = raw[:idx]
    data = json.loads(raw[idx:].rstrip(";\r\n "))
    return prefix, data


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def find_cjk_font() -> str | None:
    candidates = [
        r"C:\Windows\Fonts\YuGothB.ttc",
        r"C:\Windows\Fonts\meiryob.ttc",
        r"C:\Windows\Fonts\msgothic.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def generate_fallback_webp(dest: Path, article: dict) -> None:
    """Emergency fallback 1376x768 WebP generator used ONLY when AI image generation fails after retries."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 1376, 768
    img = Image.new("RGB", (width, height), (18, 28, 46))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width, 16], fill=(38, 128, 212))
    draw.rounded_rectangle([48, 56, width - 48, height - 56], radius=24, fill=(26, 39, 64), outline=(66, 114, 176), width=3)

    font_path = find_cjk_font()

    def load_font(size: int) -> ImageFont.ImageFont:
        if font_path:
            try:
                return ImageFont.truetype(font_path, size)
            except OSError:
                pass
        return ImageFont.load_default()

    font_badge = load_font(26)
    font_title = load_font(46)
    font_body = load_font(30)
    font_meta = load_font(24)

    brief = article.get("infographic_brief") or {}
    headline = str(brief.get("headline") or article.get("title") or "AI Morning News")
    sublabel = str(brief.get("sublabel") or article.get("category") or "AI News")
    takeaway = str(brief.get("takeaway") or "")
    key_numbers = brief.get("key_numbers") or []

    draw.rounded_rectangle([88, 92, 520, 146], radius=12, fill=(38, 128, 212))
    draw.text((108, 104), str(article.get("category") or "AI News")[:24], fill=(255, 255, 255), font=font_badge)

    sub_text = sublabel[:24]
    try:
        sub_bbox = draw.textbbox((0, 0), sub_text, font=font_badge)
        sub_w = max(240, min(520, (sub_bbox[2] - sub_bbox[0]) + 44))
    except Exception:
        sub_w = 372
    draw.rounded_rectangle([width - 88 - sub_w, 92, width - 88, 146], radius=12, fill=(44, 66, 104), outline=(110, 160, 224), width=2)
    draw.text((width - 88 - sub_w + 22, 104), sub_text, fill=(224, 238, 255), font=font_badge)

    y = 184
    for line in textwrap.wrap(headline, width=22, break_long_words=False)[:3]:
        draw.text((88, y), line, fill=(255, 255, 255), font=font_title)
        y += 64

    y = max(y + 24, 388)
    bullets = [str(item) for item in key_numbers[:3]]
    if not bullets and takeaway:
        bullets = textwrap.wrap(takeaway, width=36, break_long_words=False)[:3]
    for item in bullets:
        wrapped = textwrap.wrap(f"• {item}", width=36, break_long_words=False)[:2]
        for line in wrapped:
            draw.text((96, y), line, fill=(208, 224, 245), font=font_body)
            y += 42
        y += 10

    footer = "  |  ".join(p for p in (str(article.get("edition") or "").strip(), str(article.get("source") or "").strip()) if p)
    draw.text((88, height - 110), footer, fill=(148, 174, 208), font=font_meta)

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.webp")
    img.save(tmp, format="WEBP", quality=88)
    os.replace(tmp, dest)


def replace_sample_in_index(idx_html: str, today: dict, run_date_compact: str) -> str:
    new_articles = today["articles"]
    build_hash = sha256_hex(json.dumps(today, ensure_ascii=False))[:16]
    idx_html = re.sub(r'data-build-hash="[0-9a-f]+"', f'data-build-hash="{build_hash}"', idx_html, count=1)
    preload_href = str(new_articles[0].get("infographic_url") or f"./images/{new_articles[0]['id']}.webp?v={run_date_compact}")
    idx_html = re.sub(
        r'<link rel="preload" as="image" href="\./images/[^"]+" fetchpriority="high">',
        f'<link rel="preload" as="image" href="{preload_href}" fetchpriority="high">',
        idx_html,
        count=1,
    )
    sample_marker = "const SAMPLE = "
    start_pos = idx_html.index(sample_marker)
    brace_start = idx_html.index("{", start_pos)
    depth = 0
    in_str = False
    esc = False
    end_pos = -1
    for i in range(brace_start, len(idx_html)):
        ch = idx_html[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end_pos = i + 1
                    break
    if end_pos == -1:
        raise ValueError("Could not locate end of SAMPLE object in site/index.html")
    sample_json = json.dumps(today, ensure_ascii=False, indent=2)
    return idx_html[:brace_start] + sample_json + idx_html[end_pos:]


def main() -> int:
    parser = argparse.ArgumentParser(description="Atomically update AI Morning News site files from a daily draft bundle.")
    parser.add_argument(
        "--input-dir",
        required=True,
        help="Directory containing today_articles.json, quiz_entries.json, learning_entries.json, openings_entries.json",
    )
    parser.add_argument("--site-dir", default=str(DEFAULT_SITE), help="Target site directory (default: <repo>/site)")
    parser.add_argument(
        "--generate-fallback-images",
        action="store_true",
        help="Generate 1376x768 emergency fallback WebP images (requires --allow-emergency-fallback)",
    )
    parser.add_argument(
        "--allow-emergency-fallback",
        action="store_true",
        help="Explicitly permit low-quality fallback_generated infographics (prohibited in principle)",
    )
    parser.add_argument(
        "--cache-suffix",
        default="",
        help="Optional suffix appended to service-worker CACHE date (e.g. r2)",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    site_dir = Path(args.site_dir)

    today = json.loads((input_dir / "today_articles.json").read_text(encoding="utf-8"))
    quiz_new = json.loads((input_dir / "quiz_entries.json").read_text(encoding="utf-8"))
    learn_new = json.loads((input_dir / "learning_entries.json").read_text(encoding="utf-8"))
    open_new = json.loads((input_dir / "openings_entries.json").read_text(encoding="utf-8"))

    run_date = str(today["issueDate"])
    run_date_compact = run_date.replace("-", "")
    new_articles = today["articles"]
    if not new_articles:
        print("ERROR: today_articles.json contains no articles.", file=sys.stderr)
        return 1

    sha_map = {a["id"]: sha256_hex(a["reader_markdown"]) for a in new_articles}

    # Soft length warnings + hard infographic quality gate
    min_img_bytes = 15_000
    allow_fb = bool(args.generate_fallback_images and args.allow_emergency_fallback)
    img_errors: list[str] = []
    for a in new_articles:
        aid = a["id"]
        ln = len(a.get("reader_markdown", ""))
        if not (800 <= ln <= 1400):
            print(f"WARNING: {aid} reader_markdown length is {ln} (target 800..1400); continuing delivery.", file=sys.stderr)

        status = str(a.get("infographic_status") or "")
        if status == "fallback_generated" and not allow_fb:
            img_errors.append(
                f"{aid}: infographic_status is 'fallback_generated' (prohibited). "
                "Generate the 1-credit 2x3 AI contact sheet and run scripts/compose_daily_sheet.py."
            )
            continue

        img_url = str(a.get("infographic_url", "")).split("?", 1)[0]
        if img_url.startswith("./"):
            img_path = site_dir / img_url[2:]
            if not img_path.is_file() or img_path.stat().st_size < min_img_bytes:
                if allow_fb:
                    print(f"WARNING: {aid} infographic missing/tiny; generating emergency fallback at {img_path}.", file=sys.stderr)
                    generate_fallback_webp(img_path, a)
                    a["infographic_status"] = "fallback_generated"
                else:
                    img_errors.append(
                        f"{aid}: infographic missing or tiny (<{min_img_bytes}B) at {img_path}. "
                        "Generate the 1-credit 2x3 AI contact sheet and run scripts/compose_daily_sheet.py "
                        "(do NOT use fallback cards)."
                    )
        else:
            img_errors.append(f"{aid}: unexpected infographic_url '{img_url}'.")

    if img_errors:
        for msg in img_errors:
            print("ERROR:", msg, file=sys.stderr)
        return 1

    # 1. Update site/feeds/latest.json
    latest_path = site_dir / "feeds" / "latest.json"
    latest = json.loads(latest_path.read_text(encoding="utf-8"))
    existing_articles = [a for a in latest.get("articles", []) if a.get("publishedAt") != run_date]
    latest_updated = {
        "issueDate": run_date,
        "issueTitle": today["issueTitle"],
        "notice": today["notice"],
        "articles": (new_articles + existing_articles)[:250],
    }
    atomic_write_text(latest_path, json.dumps(latest_updated, ensure_ascii=False, indent=2) + "\n")

    # 2. Update site/quiz-data.js
    quiz_path = site_dir / "quiz-data.js"
    q_prefix, q_data = load_js_assignment(quiz_path)
    for aid, q_entry in quiz_new.items():
        qs = q_entry["questions"] if isinstance(q_entry, dict) else q_entry
        rev = sha256_hex(json.dumps(qs, ensure_ascii=False, sort_keys=True))[:16]
        q_data["articles"][aid] = {
            "revision": rev,
            "questions": qs,
            "article_sha256": sha_map.get(aid, q_entry.get("article_sha256", "") if isinstance(q_entry, dict) else ""),
        }
    atomic_write_text(quiz_path, q_prefix + json.dumps(q_data, ensure_ascii=False, indent=2) + ";\n")

    # 3. Update site/learning-data.js
    learn_path = site_dir / "learning-data.js"
    l_prefix, l_data = load_js_assignment(learn_path)
    for aid, l_entry in learn_new.items():
        merged = dict(l_entry)
        if aid in sha_map:
            merged["article_sha256"] = sha_map[aid]
        l_data["articles"][aid] = merged
    atomic_write_text(learn_path, l_prefix + json.dumps(l_data, ensure_ascii=False, indent=2) + ";\n")

    # 4. Update site/feeds/editorial-openings.json
    open_path = site_dir / "feeds" / "editorial-openings.json"
    o_data = json.loads(open_path.read_text(encoding="utf-8"))
    for aid, o_entry in open_new.items():
        msgs = o_entry["messages"] if isinstance(o_entry, dict) else o_entry
        o_data["articles"][aid] = {
            "article_sha256": sha_map.get(aid, o_entry.get("article_sha256", "") if isinstance(o_entry, dict) else ""),
            "messages": msgs,
        }
    atomic_write_text(open_path, json.dumps(o_data, ensure_ascii=False, indent=2) + "\n")

    # 5. Update site/index.html
    idx_path = site_dir / "index.html"
    idx_html = idx_path.read_text(encoding="utf-8")
    idx_html = replace_sample_in_index(idx_html, today, run_date_compact)
    atomic_write_text(idx_path, idx_html)

    # 6. Update site/service-worker.js
    sw_path = site_dir / "service-worker.js"
    sw_text = sw_path.read_text(encoding="utf-8")
    cache_tag = f"{run_date_compact}{args.cache_suffix}"
    sw_text = re.sub(
        r'const CACHE = "ai-news-gemini-[^"]+";',
        f'const CACHE = "ai-news-gemini-{cache_tag}";',
        sw_text,
        count=1,
    )
    atomic_write_text(sw_path, sw_text)

    print(f"All site files updated successfully ({run_date}, {len(new_articles)} articles).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
