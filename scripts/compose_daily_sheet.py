#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Slice a single AI-generated zero-text contact sheet and composite crisp 1376x768 Japanese infographics via Chromium.

Designed for a strict 1-credit-per-day budget:
  1. Generate ONE 4:3 zero-text contact sheet (2x3 for 5 articles, or 2x2 for up to 4).
  2. Run this script to deterministically slice each cell, upscale to 1376x768,
     and overlay publication-grade glassmorphism Japanese editorial graphics.
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageFilter

TARGET_W = 1376
TARGET_H = 768
MIN_WEBP_BYTES = 25_000

DEFAULT_ARCHETYPES = [
    "glass-infra",
    "architectural-story",
    "photo-overlay",
    "cinematic-lab",
    "glass-infra-warm",
]

ARCHETYPE_ALIASES = {
    "ref-1": "glass-infra",
    "ref-1-3d-glass-infra": "glass-infra",
    "glass-infra": "glass-infra",
    "glass-infra-warm": "glass-infra-warm",
    "ref-2": "photo-overlay",
    "ref-2-photo-field-overlay": "photo-overlay",
    "photo-overlay": "photo-overlay",
    "ref-3": "cinematic-lab",
    "ref-3-cinematic-lab-3d": "cinematic-lab",
    "cinematic-lab": "cinematic-lab",
    "ref-4": "architectural-story",
    "ref-4-3d-architectural-story": "architectural-story",
    "architectural-story": "architectural-story",
}

SVG_ICONS = {
    "shield": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v6c0 4.5-3 7.8-7 9-4-1.2-7-4.5-7-9V6l7-3z"/><path d="M9.5 12l1.8 1.8 3.5-3.6"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 12 12 17 22 12"/><polyline points="2 17 12 22 22 17"/></svg>',
    "bolt": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>',
    "chart": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><line x1="6" y1="20" x2="6" y2="14"/><line x1="12" y1="20" x2="12" y2="8"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="3" y1="20" x2="21" y2="20"/></svg>',
    "globe": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="3" y1="12" x2="21" y2="12"/><path d="M12 3a14.5 14.5 0 0 0 0 18 14.5 14.5 0 0 0 0-18"/></svg>',
    "lock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "spark": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l2.4 7.2L22 12l-7.6 2.8L12 22l-2.4-7.2L2 12l7.6-2.8L12 2z"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.2l2.4 2.4 4.8-5"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="13 6 19 12 13 18"/></svg>',
    "key": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.8 12.2L20 3"/><path d="M16 7l3 3"/><path d="M18.5 4.5l2 2"/></svg>',
    "building": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="3" width="16" height="18" rx="1"/><path d="M9 7h1m4 0h1M9 11h1m4 0h1M9 15h1m4 0h1"/><path d="M10 21v-3h4v3"/></svg>',
}

NUM_HIGHLIGHT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?\s*(?:%|％|倍|件|社|人|体|時間|秒|日|カ月|か月|週間|億円|万円|ドル|\$|TB|GB|GW|〜\d+(?:[.,]\d+)?%?))"
)


def atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _line_stats(gray: bytes, w: int, h: int, axis: str, index: int) -> tuple[float, float]:
    """Compute (mean, stdev) of a row (axis='y') or column (axis='x') on an 8-bit grayscale buffer."""
    if axis == "y":
        start = index * w
        vals = gray[start : start + w]
        n = w
    else:
        vals = gray[index::w]
        n = h
    if n == 0:
        return 0.0, 0.0
    s = sum(vals)
    mean = s / n
    var = sum((v - mean) ** 2 for v in vals) / n
    return mean, math.sqrt(var)


def _is_divider(mean: float, stdev: float, mean_dark: float = 45.0, mean_light: float = 220.0, max_std: float = 24.0) -> bool:
    return stdev < max_std and (mean < mean_dark or mean > mean_light)


def _find_divider_band(
    gray: bytes,
    w: int,
    h: int,
    axis: str,
    approx_pos: int,
    search_radius: int,
    min_bound: int,
    max_bound: int,
) -> tuple[int, int]:
    """Find (band_start, band_end) of a uniform dark/light divider near approx_pos."""
    lo = max(min_bound, approx_pos - search_radius)
    hi = min(max_bound - 1, approx_pos + search_radius)
    if lo >= hi:
        return approx_pos, approx_pos

    candidates: list[tuple[int, float, float]] = []
    for pos in range(lo, hi + 1):
        mean, stdev = _line_stats(gray, w, h, axis, pos)
        if _is_divider(mean, stdev):
            candidates.append((pos, mean, stdev))

    if not candidates:
        return approx_pos, approx_pos

    # Score candidate bands: pick the contiguous run whose center is closest to approx_pos
    # and whose uniformity is strong.
    runs: list[list[tuple[int, float, float]]] = []
    for item in candidates:
        if not runs or item[0] != runs[-1][-1][0] + 1:
            runs.append([item])
        else:
            runs[-1].append(item)

    def run_score(run: list[tuple[int, float, float]]) -> float:
        center = (run[0][0] + run[-1][0]) / 2.0
        dist_penalty = abs(center - approx_pos) / max(1, search_radius)
        avg_std = sum(x[2] for x in run) / len(run)
        # Prefer genuine divider lines (1..24px thick) close to the expected seam with low variance.
        len_bonus = min(len(run), 18) * 0.4
        return avg_std + dist_penalty * 18.0 - len_bonus

    best = min(runs, key=run_score)
    return best[0][0], best[-1][0] + 1


def _fit_and_upscale(cell: Image.Image, target_w: int = TARGET_W, target_h: int = TARGET_H) -> Image.Image:
    """Center-crop cell to exact 16:9 ratio, upscale with LANCZOS, and apply gentle unsharp mask."""
    cw, ch = cell.size
    target_ratio = target_w / target_h
    cell_ratio = cw / max(1, ch)
    if cell_ratio > target_ratio:
        new_w = max(1, int(round(ch * target_ratio)))
        left = (cw - new_w) // 2
        crop_box = (left, 0, left + new_w, ch)
    else:
        new_h = max(1, int(round(cw / target_ratio)))
        top = (ch - new_h) // 2
        crop_box = (0, top, cw, top + new_h)
    cropped = cell.crop(crop_box)
    resized = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return resized.filter(ImageFilter.UnsharpMask(radius=1.1, percent=60, threshold=3))


def slice_contact_sheet(sheet_path: Path, cols: int, rows: int, count: int) -> list[Image.Image]:
    """Trim outer frames, detect divider seams, inset-crop cells, and upscale to 1376x768."""
    raw = Image.open(sheet_path).convert("RGB")
    w, h = raw.size
    gray = raw.convert("L").tobytes()

    # 1. Trim uniform outer border frames (up to 4% inward from each side).
    max_trim_x = int(w * 0.04)
    max_trim_y = int(h * 0.04)

    top = 0
    while top < max_trim_y:
        m, s = _line_stats(gray, w, h, "y", top)
        if _is_divider(m, s, mean_dark=32.0, mean_light=232.0, max_std=20.0):
            top += 1
        else:
            break

    bottom = h
    while bottom > h - max_trim_y:
        m, s = _line_stats(gray, w, h, "y", bottom - 1)
        if _is_divider(m, s, mean_dark=32.0, mean_light=232.0, max_std=20.0):
            bottom -= 1
        else:
            break

    left = 0
    while left < max_trim_x:
        m, s = _line_stats(gray, w, h, "x", left)
        if _is_divider(m, s, mean_dark=32.0, mean_light=232.0, max_std=20.0):
            left += 1
        else:
            break

    right = w
    while right > w - max_trim_x:
        m, s = _line_stats(gray, w, h, "x", right - 1)
        if _is_divider(m, s, mean_dark=32.0, mean_light=232.0, max_std=20.0):
            right -= 1
        else:
            break

    trimmed = raw.crop((left, top, right, bottom))
    tw, th = trimmed.size
    tgray = trimmed.convert("L").tobytes()

    # 2. Detect internal vertical & horizontal divider bands within ±6%.
    x_ranges: list[tuple[int, int]] = []
    v_splits: list[tuple[int, int]] = []
    search_rx = int(tw * 0.06)
    for k in range(1, cols):
        approx_x = int(round(tw * k / cols))
        band = _find_divider_band(tgray, tw, th, "x", approx_x, search_rx, 0, tw)
        v_splits.append(band)

    prev_x = 0
    for b_start, b_end in v_splits:
        x_ranges.append((prev_x, b_start))
        prev_x = b_end
    x_ranges.append((prev_x, tw))

    y_ranges: list[tuple[int, int]] = []
    h_splits: list[tuple[int, int]] = []
    search_ry = int(th * 0.06)
    for j in range(1, rows):
        approx_y = int(round(th * j / rows))
        band = _find_divider_band(tgray, tw, th, "y", approx_y, search_ry, 0, th)
        h_splits.append(band)

    prev_y = 0
    for b_start, b_end in h_splits:
        y_ranges.append((prev_y, b_start))
        prev_y = b_end
    y_ranges.append((prev_y, th))

    # 3. Extract cells left-to-right, top-to-bottom with safety inset trim.
    slices: list[Image.Image] = []
    for r in range(rows):
        for c in range(cols):
            if len(slices) >= count:
                break
            x0, x1 = x_ranges[c]
            y0, y1 = y_ranges[r]
            cw = max(1, x1 - x0)
            ch = max(1, y1 - y0)

            pad_l = int(round(cw * (0.012 if c == 0 else 0.022)))
            pad_r = int(round(cw * (0.012 if c == cols - 1 else 0.022)))
            pad_t = int(round(ch * (0.012 if r == 0 else 0.022)))
            pad_b = int(round(ch * (0.012 if r == rows - 1 else 0.022)))

            box = (
                min(x1 - 2, x0 + pad_l),
                min(y1 - 2, y0 + pad_t),
                max(x0 + pad_l + 2, x1 - pad_r),
                max(y0 + pad_t + 2, y1 - pad_b),
            )
            cell = trimmed.crop(box)
            slices.append(_fit_and_upscale(cell))
        if len(slices) >= count:
            break

    return slices


def _img_to_data_uri(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _highlight_numbers(text: str, accent_class: str = "num-hl") -> str:
    escaped = _esc(text)
    return NUM_HIGHLIGHT_RE.sub(rf'<span class="{accent_class}">\1</span>', escaped)


def _split_item(raw: Any, fallback_icon: str) -> dict[str, str]:
    if isinstance(raw, dict):
        label = str(raw.get("label") or raw.get("title") or "").strip()
        detail = str(raw.get("detail") or raw.get("text") or raw.get("value") or "").strip()
        icon = str(raw.get("icon") or fallback_icon).strip()
        if icon not in SVG_ICONS:
            icon = fallback_icon
        return {"label": label, "detail": detail, "icon": icon}

    text = str(raw or "").strip()
    for sep in ("：", ":"):
        if sep in text:
            left, right = text.split(sep, 1)
            left = left.strip()
            right = right.strip()
            if left and right and len(left) <= 18:
                return {"label": left, "detail": right, "icon": fallback_icon}
    # If there's a slash split and no colon
    if "／" in text:
        parts = [p.strip() for p in text.split("／", 1)]
        if len(parts) == 2 and parts[0] and parts[1]:
            return {"label": parts[0], "detail": parts[1], "icon": fallback_icon}
    return {"label": "", "detail": text, "icon": fallback_icon}


def _choose_icon(text: str, idx: int) -> str:
    lower = text.lower()
    if any(k in lower for k in ("削除", "危険", "注意", "禁止", "リスク", "通過", "突破", "警戒", "漏", "境界")):
        return "alert"
    if any(k in lower for k in ("権限", "鍵", "失効", "認証", "id", "lock", "遮断", "制御", "監視")):
        return "lock" if idx % 2 == 0 else "key"
    if any(k in lower for k in ("安全", "保護", "承認", "証明", "監査", "盾")):
        return "shield"
    if any(k in lower for k in ("予算", "コスト", "億", "万", "ドル", "%", "％", "率", "件", "社")):
        return "chart"
    if any(k in lower for k in ("世界", "主権", "国内", "海外", "送信", "公開", "外部", "グローバル")):
        return "globe"
    if any(k in lower for k in ("政府", "企業", "行政", "組織", "制度")):
        return "building"
    if any(k in lower for k in ("新", "理論", "研究", "幾何", "推論", "発見")):
        return "spark"
    defaults = ("layers", "bolt", "shield", "chart")
    return defaults[idx % len(defaults)]


def _parse_badge(sublabel: str, category: str, source_date: str) -> tuple[str, str]:
    sub = sublabel.strip()
    if sub:
        # e.g. "企業調査 12/31" or "国内調査・権限統制 2026年12月31日"
        parts = sub.rsplit(" ", 1)
        if len(parts) == 2 and any(ch.isdigit() for ch in parts[1]):
            return parts[0].strip(), parts[1].strip()
        parts_full = sub.rsplit("　", 1)
        if len(parts_full) == 2 and any(ch.isdigit() for ch in parts_full[1]):
            return parts_full[0].strip(), parts_full[1].strip()
        return sub, source_date
    return category, source_date


def _compact_headline_size(headline: str) -> int:
    n = len(headline)
    if n <= 20:
        return 46
    if n <= 25:
        return 42
    if n <= 31:
        return 38
    return 34


def _build_model(article: dict[str, Any], index: int) -> dict[str, Any]:
    brief = article.get("infographic_brief") or {}
    headline = str(brief.get("headline") or article.get("title") or "AI Morning News").strip()
    subheadline = str(brief.get("subject") or "").strip()
    if not subheadline:
        subheadline = str(brief.get("takeaway") or "").strip()
    takeaway = str(brief.get("takeaway") or "").strip()
    category = str(article.get("category") or "AI News").strip()
    source = str(article.get("source") or "").strip()
    source_date = str(article.get("sourceDate") or article.get("publishedAt") or "").strip()
    edition = str(article.get("edition") or "").strip()
    badge_top, badge_bottom = _parse_badge(str(brief.get("sublabel") or ""), category, source_date)

    raw_items = brief.get("flow_steps") or brief.get("key_numbers") or []
    items: list[dict[str, str]] = []
    for i, r in enumerate(raw_items[:3]):
        text_probe = json.dumps(r, ensure_ascii=False) if isinstance(r, dict) else str(r)
        items.append(_split_item(r, _choose_icon(text_probe, i)))
    if not items and takeaway:
        items.append({"label": "要点", "detail": takeaway, "icon": "spark"})

    caveat = str(brief.get("caveat") or "").strip()
    if not caveat:
        # Try finding an explicit caveat/boundary item in items
        for it in items:
            merged = f"{it['label']} {it['detail']}"
            if any(k in merged for k in ("境界", "注意", "課題", "非対応", "限界", "論点", "未テスト", "検証")):
                caveat = f"{it['label']}：{it['detail']}" if it["label"] else it["detail"]
                break
        if not caveat:
            caveat = takeaway if len(takeaway) <= 44 else (f"{items[-1]['label']}：{items[-1]['detail']}" if items[-1]["label"] else items[-1]["detail"])

    raw_arch = str(brief.get("archetype") or "").strip().lower()
    archetype = ARCHETYPE_ALIASES.get(raw_arch, DEFAULT_ARCHETYPES[index % len(DEFAULT_ARCHETYPES)])

    return {
        "headline": headline,
        "headline_px": _compact_headline_size(headline),
        "subheadline": subheadline,
        "takeaway": takeaway,
        "category": category,
        "source": source,
        "source_date": source_date,
        "edition": edition,
        "badge_top": badge_top,
        "badge_bottom": badge_bottom,
        "items": items,
        "caveat": caveat,
        "archetype": archetype,
    }


COMMON_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1376px;
    height: 768px;
    overflow: hidden;
    font-family: 'Noto Sans CJK JP', 'Yu Gothic UI', 'Meiryo', sans-serif;
    -webkit-font-smoothing: antialiased;
    word-break: auto-phrase;
    overflow-wrap: anywhere;
  }
  .canvas {
    position: relative;
    width: 1376px;
    height: 768px;
    overflow: hidden;
    background: #0d1626;
  }
  .bg-img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    z-index: 0;
  }
  .layer { position: relative; z-index: 2; width: 100%; height: 100%; }
  .scrim { position: absolute; inset: 0; z-index: 1; pointer-events: none; }
  .jp-head {
    text-wrap: balance;
    word-break: auto-phrase;
    overflow-wrap: anywhere;
    letter-spacing: -0.02em;
  }
  .svg-ico svg { width: 100%; height: 100%; display: block; }
"""


def _render_glass_infra(bg_uri: str, m: dict[str, Any], warm: bool = False) -> str:
    theme_accent = "#c8962e" if warm else "#0ea5c6"
    theme_deep = "#1d2740" if warm else "#0c2b3d"
    hl_color = "#ffd66b" if warm else "#5eead4"
    pill_bg = "rgba(255, 248, 232, 0.90)" if warm else "rgba(255, 249, 235, 0.92)"
    pill_border = "rgba(196, 152, 62, 0.75)" if warm else "rgba(194, 155, 86, 0.72)"
    pill_text = "#3c2f14"
    sub_color = "#28354d" if warm else "#0e4359"
    top_scrim = (
        "linear-gradient(180deg, rgba(252,249,242,0.92) 0%, rgba(252,249,242,0.74) 17%, rgba(252,249,242,0.0) 34%)"
        if warm
        else "linear-gradient(180deg, rgba(242,248,252,0.92) 0%, rgba(242,248,252,0.72) 17%, rgba(242,248,252,0.0) 34%)"
    )
    bot_scrim = (
        "linear-gradient(0deg, rgba(16,24,42,0.60) 0%, rgba(16,24,42,0.18) 14%, rgba(16,24,42,0.0) 28%)"
    )
    icon_bg = "linear-gradient(135deg, #273c63, #b58429)" if warm else "linear-gradient(135deg, #0284c7, #0d9488)"

    side_cards = ""
    if len(m["items"]) >= 1:
        it0 = m["items"][0]
        side_cards += f"""
        <div class="float-card card-left">
          <div class="ico-circle" style="background:{icon_bg}">
            <span class="svg-ico">{SVG_ICONS[it0['icon']]}</span>
          </div>
          <div class="fc-body">
            {f'<div class="fc-label">{_esc(it0["label"])}</div>' if it0["label"] else ''}
            <div class="fc-detail">{_highlight_numbers(it0["detail"], "num-dark")}</div>
          </div>
        </div>"""
    if len(m["items"]) >= 2:
        it1 = m["items"][1]
        side_cards += f"""
        <div class="float-card card-right">
          <div class="ico-circle" style="background:{icon_bg}">
            <span class="svg-ico">{SVG_ICONS[it1['icon']]}</span>
          </div>
          <div class="fc-body">
            {f'<div class="fc-label">{_esc(it1["label"])}</div>' if it1["label"] else ''}
            <div class="fc-detail">{_highlight_numbers(it1["detail"], "num-dark")}</div>
          </div>
        </div>"""

    # Bottom 3 dark high-contrast stat pills (wrap inner HTML in <span> so flex centering keeps inline highlights flowing)
    stat_pills = []
    for it in m["items"][:3]:
        txt = f"{it['label']}：{it['detail']}" if it["label"] else it["detail"]
        stat_pills.append(f'<div class="stat-pill"><span class="sp-txt">{_highlight_numbers(txt, "num-hl")}</span></div>')
    while len(stat_pills) < 3 and m["takeaway"]:
        stat_pills.append(f'<div class="stat-pill"><span class="sp-txt">{_esc(m["takeaway"][:28])}</span></div>')

    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .scrim {{ background: {top_scrim}, {bot_scrim}; }}
    .hdr {{
      position: absolute; top: 24px; left: 40px; right: 40px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 22px;
    }}
    .hdr-left {{ flex: 1; max-width: 1030px; min-width: 0; }}
    .cat-tag {{
      display: inline-flex; align-items: center; gap: 8px;
      padding: 5px 13px; border-radius: 999px; margin-bottom: 8px;
      background: rgba(12, 43, 61, 0.84); backdrop-filter: blur(10px);
      color: #fff; font-size: 13.5px; font-weight: 800; line-height: 1.2;
      border: 1px solid rgba(255,255,255,0.28);
    }}
    .cat-dot {{ width: 8px; height: 8px; border-radius: 50%; background: {hl_color}; flex-shrink: 0; }}
    .headline {{
      font-size: {m['headline_px']}px; font-weight: 900; line-height: 1.18;
      color: #0b192c;
      text-shadow: 0 2px 14px rgba(255,255,255,0.88);
    }}
    .subhead {{
      margin-top: 7px; font-size: 19.5px; font-weight: 700; line-height: 1.3;
      color: {sub_color};
      text-shadow: 0 1px 10px rgba(255,255,255,0.92);
      display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden;
    }}
    .status-pill {{
      flex-shrink: 0; margin-top: 4px;
      padding: 10px 22px;
      border-radius: 999px;
      background: {pill_bg};
      border: 2px solid {pill_border};
      box-shadow: 0 8px 24px rgba(15,23,42,0.14), inset 0 1px 0 rgba(255,255,255,0.9);
      backdrop-filter: blur(12px);
      text-align: center;
      color: {pill_text};
      min-width: 196px;
    }}
    .status-pill .sp-top {{ font-size: 16px; font-weight: 800; line-height: 1.25; }}
    .status-pill .sp-bot {{ font-size: 13.5px; font-weight: 700; opacity: 0.85; margin-top: 2px; }}
    .float-card {{
      position: absolute;
      width: 344px;
      padding: 14px 16px;
      border-radius: 18px;
      background: rgba(255, 255, 255, 0.82);
      backdrop-filter: blur(16px) saturate(140%);
      border: 1.5px solid rgba(255, 255, 255, 0.94);
      box-shadow: 0 14px 36px rgba(12, 30, 52, 0.22), inset 0 1px 0 rgba(255,255,255,0.95);
      display: flex; align-items: center; gap: 13px;
    }}
    .card-left {{ left: 36px; bottom: 118px; }}
    .card-right {{ right: 36px; bottom: 118px; }}
    .ico-circle {{
      width: 44px; height: 44px; border-radius: 12px; flex-shrink: 0;
      display: grid; place-items: center; color: #fff; padding: 9px;
      box-shadow: 0 6px 14px rgba(12,30,52,0.22);
    }}
    .fc-body {{ min-width: 0; }}
    .fc-label {{ font-size: 14px; font-weight: 800; color: {theme_accent}; line-height: 1.2; margin-bottom: 3px; }}
    .fc-detail {{ font-size: 16.5px; font-weight: 800; color: #0f1d30; line-height: 1.32; }}
    .num-dark {{ color: {theme_deep}; font-weight: 900; }}
    .bottom-bar {{
      position: absolute; left: 32px; right: 32px; bottom: 24px;
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px;
    }}
    .stat-pill {{
      background: linear-gradient(135deg, {theme_deep}f4, #0f1e33eb);
      border: 1.5px solid rgba(255,255,255,0.22);
      border-bottom: 3px solid {theme_accent};
      backdrop-filter: blur(14px);
      border-radius: 16px;
      padding: 13px 18px;
      color: #f8fafc;
      font-size: 17px; font-weight: 800; line-height: 1.32;
      display: flex; align-items: center; justify-content: center; text-align: center;
      box-shadow: 0 12px 28px rgba(4, 12, 24, 0.36);
      min-height: 70px;
    }}
    .sp-txt {{ display: block; width: 100%; text-wrap: balance; }}
    .num-hl {{ color: {hl_color}; font-weight: 900; }}
    </style></head><body>
    <div class="canvas">
      <img class="bg-img" src="{bg_uri}" alt="">
      <div class="scrim"></div>
      <div class="layer">
        <div class="hdr">
          <div class="hdr-left">
            <div class="cat-tag"><span class="cat-dot"></span>{_esc(m['category'])} ・ {_esc(m['source'])}</div>
            <div class="headline jp-head">{_esc(m['headline'])}</div>
            <div class="subhead">{_esc(m['subheadline'])}</div>
          </div>
          <div class="status-pill">
            <div class="sp-top">{_esc(m['badge_top'])}</div>
            <div class="sp-bot">{_esc(m['badge_bottom'])}</div>
          </div>
        </div>
        {side_cards}
        <div class="bottom-bar">
          {''.join(stat_pills[:3])}
        </div>
      </div>
    </div></body></html>"""


def _render_photo_overlay(bg_uri: str, m: dict[str, Any]) -> str:
    # Keep left ~40% open for real-world photo subject; right side holds crisp frosted step cards.
    cards_html = []
    icons_colors = ("#0369a1", "#0f766e", "#b45309")
    items = m["items"][:3]
    for i, it in enumerate(items):
        col = icons_colors[i % len(icons_colors)]
        cards_html.append(f"""
        <div class="step-card">
          <div class="step-ico" style="color:{col}; background:{col}18; border:1.5px solid {col}40;">
            <span class="svg-ico">{SVG_ICONS[it['icon']]}</span>
          </div>
          <div class="step-txt">
            {f'<div class="step-lbl" style="color:{col}">{_esc(it["label"])}</div>' if it["label"] else f'<div class="step-lbl" style="color:{col}">POINT 0{i+1}</div>'}
            <div class="step-det">{_highlight_numbers(it["detail"], "num-blue")}</div>
          </div>
        </div>""")
        if i < len(items) - 1:
            cards_html.append(f'<div class="step-arrow"><span class="svg-ico">{SVG_ICONS["arrow"]}</span></div>')

    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .scrim {{
      background:
        linear-gradient(180deg, rgba(255,255,255,0.92) 0%, rgba(255,255,255,0.72) 16%, rgba(255,255,255,0.0) 31%),
        linear-gradient(90deg, rgba(6,16,32,0.06) 0%, rgba(6,16,32,0.06) 36%, rgba(10,25,47,0.34) 100%);
    }}
    .top-bar {{
      position: absolute; top: 0; left: 0; right: 0;
      padding: 24px 38px 18px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 20px;
    }}
    .title-wrap {{ max-width: 980px; }}
    .headline {{
      font-size: {m['headline_px']}px; font-weight: 900; color: #0a1931; line-height: 1.24;
      display: inline;
      border-bottom: 6px solid #facc15;
      padding-bottom: 2px;
      box-decoration-break: clone;
      -webkit-box-decoration-break: clone;
      text-shadow: 0 2px 12px rgba(255,255,255,0.95);
    }}
    .badge {{
      flex-shrink: 0; margin-top: 4px;
      padding: 9px 18px; border-radius: 999px;
      background: rgba(10, 25, 49, 0.88); color: #f8fafc;
      border: 1.5px solid rgba(250, 204, 21, 0.72);
      font-size: 15px; font-weight: 800; line-height: 1.25; text-align: center;
      backdrop-filter: blur(10px);
    }}
    .badge small {{ display: block; font-size: 12.5px; color: #fde68a; font-weight: 700; margin-top: 2px; }}
    .flow-zone {{
      position: absolute; right: 34px; top: 204px; width: 760px;
      display: flex; flex-direction: column; gap: 14px;
      align-items: stretch;
    }}
    .step-card {{
      flex: 1;
      background: rgba(255, 255, 255, 0.90);
      backdrop-filter: blur(16px);
      border-radius: 18px;
      border: 2px solid rgba(255,255,255,0.95);
      box-shadow: 0 14px 32px rgba(8, 22, 44, 0.24);
      padding: 16px 20px;
      display: flex; align-items: center; gap: 16px;
      min-height: 92px;
    }}
    .step-ico {{
      width: 50px; height: 50px; border-radius: 14px; flex-shrink: 0;
      padding: 10px; display: grid; place-items: center;
    }}
    .step-lbl {{ font-size: 14px; font-weight: 900; letter-spacing: 0.02em; margin-bottom: 3px; }}
    .step-det {{ font-size: 19px; font-weight: 800; color: #0f172a; line-height: 1.3; }}
    .num-blue {{ color: #0b4a8b; font-weight: 900; }}
    .step-arrow {{
      align-self: center;
      width: 34px; height: 26px; color: #facc15;
      transform: rotate(90deg);
      filter: drop-shadow(0 2px 6px rgba(0,0,0,0.45));
      margin: -6px 0;
    }}
    .bottom-banner {{
      position: absolute; left: 0; right: 0; bottom: 0; height: 112px;
      display: grid; grid-template-columns: 340px 1fr;
      box-shadow: 0 -10px 30px rgba(0,0,0,0.22);
    }}
    .bb-left {{
      background: linear-gradient(135deg, #0b2a5b, #123e7c);
      color: #fff; padding: 18px 28px;
      display: flex; flex-direction: column; justify-content: center;
      border-right: 4px solid #facc15;
    }}
    .bb-cat {{ font-size: 14px; font-weight: 800; color: #fde047; letter-spacing: 0.04em; }}
    .bb-src {{ font-size: 22px; font-weight: 900; margin-top: 4px; line-height: 1.2; }}
    .bb-date {{ font-size: 13px; color: #cbd5e1; margin-top: 3px; font-weight: 600; }}
    .bb-right {{
      background: rgba(255, 255, 255, 0.96);
      padding: 18px 34px;
      display: flex; align-items: center;
      color: #0b1930; font-size: 22px; font-weight: 900; line-height: 1.38;
    }}
    </style></head><body>
    <div class="canvas">
      <img class="bg-img" src="{bg_uri}" alt="">
      <div class="scrim"></div>
      <div class="layer">
        <div class="top-bar">
          <div class="title-wrap">
            <div class="headline jp-head">{_esc(m['headline'])}</div>
          </div>
          <div class="badge">{_esc(m['badge_top'])}<small>{_esc(m['badge_bottom'])}</small></div>
        </div>
        <div class="flow-zone">
          {''.join(cards_html)}
        </div>
        <div class="bottom-banner">
          <div class="bb-left">
            <div class="bb-cat">{_esc(m['category'])}</div>
            <div class="bb-src">{_esc(m['source'] or 'AI Morning News')}</div>
            <div class="bb-date">{_esc(m['edition'] or m['source_date'])}</div>
          </div>
          <div class="bb-right jp-head">{_esc(m['takeaway'] or m['subheadline'])}</div>
        </div>
      </div>
    </div></body></html>"""


def _render_cinematic_lab(bg_uri: str, m: dict[str, Any]) -> str:
    # Keep left foreground open for dramatic 3D centerpiece; right side holds dark-indigo frosted cards + angled ribbon.
    raw_stack = m["items"][1:3] if len(m["items"]) >= 2 else m["items"][:1]
    caveat_txt = m["caveat"]
    stack_items = [
        it for it in raw_stack
        if (f"{it['label']}：{it['detail']}" if it["label"] else it["detail"]) != caveat_txt
    ]
    if len(stack_items) < 2 and m["takeaway"] and m["takeaway"] != caveat_txt:
        stack_items.append({"label": "実務の要点", "detail": m["takeaway"], "icon": "spark"})
    pills = []
    for it in stack_items:
        pills.append(f"""
        <div class="lab-card">
          <div class="lab-ico"><span class="svg-ico">{SVG_ICONS[it['icon']]}</span></div>
          <div>
            {f'<div class="lab-lbl">{_esc(it["label"])}</div>' if it["label"] else ''}
            <div class="lab-det">{_highlight_numbers(it["detail"], "num-gold")}</div>
          </div>
        </div>""")

    ribbon_text = m["items"][0]
    ribbon_main = f"{ribbon_text['label']}：{ribbon_text['detail']}" if ribbon_text["label"] else ribbon_text["detail"]

    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .scrim {{
      background:
        linear-gradient(180deg, rgba(16,12,38,0.82) 0%, rgba(16,12,38,0.38) 18%, rgba(16,12,38,0.0) 35%),
        linear-gradient(270deg, rgba(14,10,36,0.72) 0%, rgba(14,10,36,0.36) 38%, rgba(14,10,36,0.0) 64%),
        linear-gradient(0deg, rgba(11,8,28,0.82) 0%, rgba(11,8,28,0.18) 26%, rgba(11,8,28,0.0) 42%);
    }}
    .hdr {{
      position: absolute; top: 26px; left: 40px; right: 40px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 22px;
    }}
    .headline {{
      max-width: 1020px;
      font-size: {m['headline_px']}px; font-weight: 900; line-height: 1.18;
      color: #ffffff;
      text-shadow: 0 4px 24px rgba(139, 92, 246, 0.55), 0 2px 8px rgba(0,0,0,0.65);
    }}
    .subhead {{
      margin-top: 7px; font-size: 19px; font-weight: 700; color: #ddd6fe;
      text-shadow: 0 2px 10px rgba(0,0,0,0.7);
      display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden;
    }}
    .badge {{
      flex-shrink: 0;
      padding: 10px 20px; border-radius: 999px;
      background: rgba(30, 21, 66, 0.72); backdrop-filter: blur(14px);
      border: 1.5px solid rgba(196, 181, 253, 0.65);
      color: #f5f3ff; text-align: center; min-width: 185px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.35);
    }}
    .badge .bt {{ font-size: 15.5px; font-weight: 800; }}
    .badge .bb {{ font-size: 13px; color: #c4b5fd; margin-top: 2px; font-weight: 700; }}
    .right-stack {{
      position: absolute; right: 40px; top: 184px; width: 490px;
      display: flex; flex-direction: column; gap: 14px;
    }}
    .lab-card {{
      background: rgba(24, 17, 56, 0.72);
      backdrop-filter: blur(16px);
      border: 1.5px solid rgba(167, 139, 250, 0.42);
      border-left: 4px solid #a78bfa;
      border-radius: 16px;
      padding: 14px 18px;
      display: flex; align-items: center; gap: 14px;
      box-shadow: 0 12px 30px rgba(0,0,0,0.36);
    }}
    .lab-ico {{
      width: 42px; height: 42px; border-radius: 11px; flex-shrink: 0;
      background: linear-gradient(135deg, #6d28d9, #4f46e5);
      color: #fff; padding: 9px; display: grid; place-items: center;
    }}
    .lab-lbl {{ font-size: 13.5px; font-weight: 800; color: #c4b5fd; margin-bottom: 2px; }}
    .lab-det {{ font-size: 17.5px; font-weight: 800; color: #f8fafc; line-height: 1.3; }}
    .num-gold {{ color: #fde047; font-weight: 900; }}
    .bottom-right {{
      position: absolute; right: 40px; bottom: 26px; width: 760px;
      display: flex; flex-direction: column; align-items: flex-end; gap: 11px;
    }}
    .hero-ribbon {{
      background: linear-gradient(90deg, rgba(76,29,149,0.95) 0%, rgba(55,48,163,0.95) 100%);
      border: 2px solid rgba(196, 181, 253, 0.72);
      border-radius: 14px;
      transform: skewX(-7deg);
      padding: 15px 30px;
      box-shadow: 0 14px 36px rgba(10, 6, 30, 0.55);
      max-width: 100%;
    }}
    .hero-ribbon > span {{
      display: block; transform: skewX(7deg);
      color: #ffffff; font-size: 24px; font-weight: 900; line-height: 1.25;
      text-align: center;
    }}
    .caveat-pill {{
      display: inline-flex; align-items: center; gap: 10px;
      background: rgba(255, 255, 255, 0.96);
      border: 2px solid #dc2626;
      border-radius: 999px;
      padding: 8px 20px;
      color: #7f1d1d; font-size: 16.5px; font-weight: 900;
      box-shadow: 0 8px 22px rgba(0,0,0,0.34);
      max-width: 100%;
    }}
    .caveat-ico {{ width: 22px; height: 22px; color: #dc2626; flex-shrink: 0; }}
    .src-tag {{
      position: absolute; left: 40px; bottom: 30px;
      color: rgba(241,245,249,0.88); font-size: 14.5px; font-weight: 700;
      background: rgba(15,12,34,0.58); backdrop-filter: blur(8px);
      padding: 6px 14px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.18);
    }}
    </style></head><body>
    <div class="canvas">
      <img class="bg-img" src="{bg_uri}" alt="">
      <div class="scrim"></div>
      <div class="layer">
        <div class="hdr">
          <div>
            <div class="headline jp-head">{_esc(m['headline'])}</div>
            <div class="subhead">{_esc(m['subheadline'])}</div>
          </div>
          <div class="badge">
            <div class="bt">{_esc(m['badge_top'])}</div>
            <div class="bb">{_esc(m['badge_bottom'])}</div>
          </div>
        </div>
        <div class="right-stack">
          {''.join(pills)}
        </div>
        <div class="src-tag">{_esc(m['category'])} ・ {_esc(m['source'])}</div>
        <div class="bottom-right">
          <div class="hero-ribbon"><span>{_highlight_numbers(ribbon_main, "num-gold")}</span></div>
          <div class="caveat-pill"><span class="caveat-ico svg-ico">{SVG_ICONS['alert']}</span><span>{_esc(m['caveat'])}</span></div>
        </div>
      </div>
    </div></body></html>"""


def _render_architectural_story(bg_uri: str, m: dict[str, Any]) -> str:
    # Sunlit glass interior + translucent teal center-left checkpoint pillar + bottom-right framed card.
    checkpoints = []
    nums = ("①", "②", "③")
    for i, it in enumerate(m["items"][:3]):
        checkpoints.append(f"""
        <div class="cp-item">
          <div class="cp-ico"><span class="svg-ico">{SVG_ICONS[it['icon']]}</span></div>
          <div class="cp-txt">
            <div class="cp-title">{nums[i]} {_esc(it['label'] or f'ポイント{i+1}')}</div>
            <div class="cp-det">{_highlight_numbers(it['detail'], 'num-teal')}</div>
          </div>
        </div>""")

    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><style>
    {COMMON_CSS}
    .scrim {{
      background:
        linear-gradient(180deg, rgba(247,250,252,0.92) 0%, rgba(247,250,252,0.72) 17%, rgba(247,250,252,0.0) 34%),
        linear-gradient(0deg, rgba(16,32,48,0.22) 0%, rgba(16,32,48,0.0) 24%);
    }}
    .hdr {{
      position: absolute; top: 26px; left: 40px; right: 40px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 22px;
    }}
    .headline {{
      max-width: 1010px;
      font-size: {m['headline_px']}px; font-weight: 900; line-height: 1.18;
      color: #0b1c33;
      text-shadow: 0 2px 12px rgba(255,255,255,0.92);
    }}
    .subhead {{
      margin-top: 8px; font-size: 20px; font-weight: 700; color: #243b53;
      text-shadow: 0 1px 10px rgba(255,255,255,0.95);
      display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden;
    }}
    .status-box {{
      flex-shrink: 0;
      padding: 10px 20px; border-radius: 14px;
      background: rgba(255, 250, 238, 0.92);
      border: 2px solid #b48a4e;
      outline: 2px solid rgba(255,255,255,0.85);
      outline-offset: -5px;
      box-shadow: 0 10px 26px rgba(15, 23, 42, 0.14);
      text-align: center; color: #433219; min-width: 196px;
    }}
    .status-box .st {{ font-size: 16px; font-weight: 900; }}
    .status-box .sb {{ font-size: 13px; font-weight: 700; opacity: 0.85; margin-top: 2px; }}
    .pillar {{
      position: absolute; left: 42px; bottom: 32px; width: 416px;
      border-radius: 20px;
      background: rgba(15, 118, 110, 0.24);
      backdrop-filter: blur(18px) saturate(135%);
      border: 2px solid rgba(94, 234, 212, 0.65);
      box-shadow: 0 18px 44px rgba(10, 42, 48, 0.26), inset 0 1px 0 rgba(255,255,255,0.7);
      padding: 14px;
      display: flex; flex-direction: column; gap: 10px;
    }}
    .pillar-hdr {{
      background: linear-gradient(135deg, #0f5f68, #0f766e);
      color: #fff; font-size: 15.5px; font-weight: 900;
      text-align: center; padding: 8px 14px; border-radius: 12px;
      letter-spacing: 0.03em;
    }}
    .cp-item {{
      background: rgba(255, 255, 255, 0.90);
      border-radius: 14px;
      padding: 11px 14px;
      display: flex; align-items: center; gap: 12px;
      box-shadow: 0 4px 12px rgba(12, 32, 48, 0.12);
    }}
    .cp-ico {{
      width: 38px; height: 38px; border-radius: 10px; flex-shrink: 0;
      background: #e6f7f5; color: #0f766e; padding: 8px; display: grid; place-items: center;
      border: 1px solid #99e2d8;
    }}
    .cp-title {{ font-size: 14px; font-weight: 900; color: #0f5f68; line-height: 1.2; }}
    .cp-det {{ font-size: 15.5px; font-weight: 800; color: #0f1d30; line-height: 1.28; margin-top: 2px; }}
    .num-teal {{ color: #0f766e; font-weight: 900; }}
    .data-card {{
      position: absolute; right: 38px; bottom: 32px; width: 470px;
      border-radius: 18px; overflow: hidden;
      background: rgba(255, 255, 255, 0.94);
      border: 2px solid #8c6a38;
      box-shadow: 0 18px 40px rgba(10, 22, 38, 0.28);
    }}
    .dc-hdr {{
      background: linear-gradient(135deg, #273248, #1a2438);
      color: #fde68a; padding: 10px 20px;
      font-size: 15.5px; font-weight: 900;
      display: flex; justify-content: space-between; align-items: center;
    }}
    .dc-hdr span.src {{ color: #cbd5e1; font-size: 13px; font-weight: 700; }}
    .dc-body {{
      padding: 16px 20px 18px;
      color: #0f1d30; font-size: 19px; font-weight: 900; line-height: 1.42;
    }}
    .dc-foot {{
      margin-top: 8px; padding-top: 8px; border-top: 1px solid #e2e8f0;
      font-size: 13.5px; font-weight: 700; color: #475569;
    }}
    </style></head><body>
    <div class="canvas">
      <img class="bg-img" src="{bg_uri}" alt="">
      <div class="scrim"></div>
      <div class="layer">
        <div class="hdr">
          <div>
            <div class="headline jp-head">{_esc(m['headline'])}</div>
            <div class="subhead">{_esc(m['subheadline'])}</div>
          </div>
          <div class="status-box">
            <div class="st">{_esc(m['badge_top'])}</div>
            <div class="sb">{_esc(m['badge_bottom'])}</div>
          </div>
        </div>
        <div class="pillar">
          <div class="pillar-hdr">{_esc(m['category'])} ・ 検証ポイント</div>
          {''.join(checkpoints)}
        </div>
        <div class="data-card">
          <div class="dc-hdr">
            <span>実務への示唆</span>
            <span class="src">{_esc(m['source'])}</span>
          </div>
          <div class="dc-body jp-head">{_highlight_numbers(m['takeaway'] or m['subheadline'], 'num-teal')}
            <div class="dc-foot">{_esc(m['edition'] or m['source_date'])}</div>
          </div>
        </div>
      </div>
    </div></body></html>"""


def render_html(bg_uri: str, model: dict[str, Any]) -> str:
    arch = model["archetype"]
    if arch == "glass-infra":
        return _render_glass_infra(bg_uri, model, warm=False)
    if arch == "glass-infra-warm":
        return _render_glass_infra(bg_uri, model, warm=True)
    if arch == "photo-overlay":
        return _render_photo_overlay(bg_uri, model)
    if arch == "cinematic-lab":
        return _render_cinematic_lab(bg_uri, model)
    return _render_architectural_story(bg_uri, model)


def parse_grid(grid_str: str) -> tuple[int, int]:
    """Parse 'COLSxROWS' (default 2x3 = 2 columns, 3 rows for 4:3 -> ~2:1 landscape cells)."""
    parts = grid_str.lower().split("x")
    if len(parts) != 2:
        raise ValueError(f"Invalid --grid '{grid_str}', expected e.g. 2x3, 2x2, or 3x2")
    cols, rows = int(parts[0]), int(parts[1])
    if cols < 1 or rows < 1:
        raise ValueError(f"Grid dimensions must be positive: {grid_str}")
    return cols, rows


def load_articles(articles_path: Path) -> tuple[dict[str, Any] | list[Any], list[dict[str, Any]]]:
    data = json.loads(articles_path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data, data
    if isinstance(data, dict) and isinstance(data.get("articles"), list):
        return data, data["articles"]
    raise ValueError(f"Unsupported articles JSON shape in {articles_path}")


def select_articles(all_articles: list[dict[str, Any]], article_ids: str | None, grid_cap: int, cols: int, rows: int) -> list[dict[str, Any]]:
    if article_ids:
        wanted = [x.strip() for x in article_ids.split(",") if x.strip()]
        by_id = {str(a.get("id")): a for a in all_articles}
        selected = []
        for aid in wanted:
            if aid not in by_id:
                raise KeyError(f"Article ID not found in JSON: {aid}")
            selected.append(by_id[aid])
        if len(selected) > grid_cap:
            raise ValueError(f"Selected {len(selected)} articles, exceeds grid capacity {grid_cap} ({cols}x{rows})")
        return selected

    default_take = min(5, grid_cap) if (cols, rows) == (2, 3) else min(4, grid_cap) if (cols, rows) == (2, 2) else min(5, grid_cap)
    return all_articles[:default_take]


def main() -> int:
    parser = argparse.ArgumentParser(description="Slice a single 4:3 zero-text AI contact sheet and composite 1376x768 WebP infographics.")
    parser.add_argument("--sheet", required=True, type=Path, help="Path to single AI-generated contact sheet image")
    parser.add_argument("--articles", required=True, type=Path, help="Path to today_articles.json or site/feeds/latest.json")
    parser.add_argument("--site-dir", default=Path("site"), type=Path, help="Target site directory (default: site)")
    parser.add_argument("--output-dir", default=None, type=Path, help="Override output directory for generated .webp files")
    parser.add_argument("--grid", default="2x3", help="Grid layout COLSxROWS (default: 2x3; supports 2x2, 3x2)")
    parser.add_argument("--article-ids", default=None, help="Comma-separated article IDs in panel order")
    parser.add_argument("--version", default=None, help="Cache-bust version suffix for infographic_url (e.g. 20270101r2)")
    parser.add_argument("--update-articles-json", action="store_true", help="Atomically update infographic_url and infographic_status in --articles")
    parser.add_argument("--save-slices-dir", default=None, type=Path, help="Optional directory to save raw upscaled 1376x768 slices")
    args = parser.parse_args()

    if not args.sheet.is_file():
        print(f"ERROR: Sheet image not found: {args.sheet}", file=sys.stderr)
        return 1

    cols, rows = parse_grid(args.grid)
    grid_cap = cols * rows
    container, all_articles = load_articles(args.articles)
    selected = select_articles(all_articles, args.article_ids, grid_cap, cols, rows)
    if not selected:
        print("ERROR: No target articles selected.", file=sys.stderr)
        return 1

    slices = slice_contact_sheet(args.sheet, cols, rows, len(selected))
    out_dir = args.output_dir if args.output_dir is not None else (args.site_dir / "images")
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.save_slices_dir is not None:
        args.save_slices_dir.mkdir(parents=True, exist_ok=True)
        for art, sl in zip(selected, slices):
            sl.save(args.save_slices_dir / f"{art['id']}_raw.jpg", format="JPEG", quality=92)

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": TARGET_W, "height": TARGET_H}, device_scale_factor=1)
            for idx, (art, sl) in enumerate(zip(selected, slices)):
                aid = str(art["id"])
                model = _build_model(art, idx)
                bg_uri = _img_to_data_uri(sl)
                doc = render_html(bg_uri, model)
                page.set_content(doc, wait_until="load")
                page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
                png_bytes = page.screenshot(type="png")

                rendered = Image.open(io.BytesIO(png_bytes)).convert("RGB")
                if rendered.size != (TARGET_W, TARGET_H):
                    rendered = rendered.resize((TARGET_W, TARGET_H), Image.Resampling.LANCZOS)

                dest = out_dir / f"{aid}.webp"
                tmp = dest.with_suffix(".tmp.webp")
                rendered.save(tmp, format="WEBP", quality=88, method=6)
                os.replace(tmp, dest)
                size = dest.stat().st_size
                if size < MIN_WEBP_BYTES:
                    print(f"ERROR: Rendered infographic too small ({size} bytes < {MIN_WEBP_BYTES}): {dest}", file=sys.stderr)
                    return 1
                print(f"[{idx + 1}/{len(selected)}] {aid} ({model['archetype']}) -> {dest} ({size:,} bytes)")

                if args.update_articles_json:
                    ver = args.version or str(art.get("publishedAt") or "").replace("-", "")
                    url_base = f"./images/{aid}.webp"
                    art["infographic_url"] = f"{url_base}?v={ver}" if ver else url_base
                    art["infographic_status"] = "ai_sheet_composited"
        finally:
            browser.close()

    if args.update_articles_json:
        atomic_write_text(args.articles, json.dumps(container, ensure_ascii=False, indent=2) + "\n")
        print(f"Updated infographic metadata in {args.articles}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
