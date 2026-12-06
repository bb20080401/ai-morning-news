#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a structured Japanese infographic (1280x720 WebP) from an infographic_brief.

Used by the cloud pipeline when Gemini free tier cannot invoke image generation models.
Uses headless Chromium (Playwright) if available, with a Pillow fallback.
"""

from __future__ import annotations

import html
import json
import os
import tempfile
import textwrap
from pathlib import Path
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val or "").strip())


def build_infographic_html(brief: dict[str, Any], category: str = "") -> str:
    headline = _esc(brief.get("headline") or "AIニュース構造図")
    sublabel = _esc(brief.get("sublabel") or category or "技術動向")
    subject = _esc(brief.get("subject") or "")
    before = _esc(brief.get("before") or "従来の課題・制約")
    intervention = _esc(brief.get("intervention") or "今回の発表・技術介入")
    after = _esc(brief.get("after") or "変化後の状態・効果")
    takeaway = _esc(brief.get("takeaway") or "")
    numbers = brief.get("key_numbers") or []
    if not isinstance(numbers, list):
        numbers = [str(numbers)]
    numbers = [_esc(n) for n in numbers[:3] if str(n).strip()]

    metrics_html = "".join(
        f'<div class="metric-pill"><span class="metric-dot"></span><span>{n}</span></div>'
        for n in numbers
    )
    if not metrics_html:
        metrics_html = '<div class="metric-pill"><span class="metric-dot"></span><span>一次情報確認済み</span></div>'

    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1280px;
    height: 720px;
    overflow: hidden;
    font-family: "Noto Sans CJK JP", "Noto Sans JP", "Hiragino Sans", "Yu Gothic UI", "Meiryo", sans-serif;
    background: linear-gradient(135deg, #f3f7fa 0%, #e6eef5 55%, #dde9f2 100%);
    color: #14263d;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 36px 44px 32px;
    position: relative;
  }}
  .bg-grid {{
    position: absolute; inset: 0;
    background-image: radial-gradient(rgba(20, 38, 61, 0.06) 1.5px, transparent 1.5px);
    background-size: 28px 28px;
    pointer-events: none;
  }}
  .header {{
    position: relative; z-index: 2;
    background: #ffffff;
    border-radius: 20px;
    padding: 20px 28px;
    box-shadow: 0 10px 28px rgba(20, 38, 61, 0.08);
    border-left: 10px solid #267c72;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
  }}
  .header-left {{ flex: 1; }}
  .badge-row {{ display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }}
  .badge {{
    display: inline-block;
    background: #e8f5f1;
    color: #1a5c54;
    font-size: 20px;
    font-weight: 800;
    padding: 5px 16px;
    border-radius: 999px;
    border: 1.5px solid #8fd1c2;
  }}
  .subject-tag {{
    font-size: 20px;
    font-weight: 700;
    color: #4b5d73;
  }}
  .headline {{
    font-size: 38px;
    font-weight: 900;
    line-height: 1.25;
    color: #0f2036;
    letter-spacing: -0.01em;
  }}
  .main-stage {{
    position: relative; z-index: 2;
    display: grid;
    grid-template-columns: 1fr 70px 1fr 70px 1fr;
    align-items: stretch;
    gap: 8px;
    margin: 22px 0;
    flex: 1;
  }}
  .card {{
    background: #ffffff;
    border-radius: 22px;
    padding: 26px 24px;
    box-shadow: 0 12px 30px rgba(20, 38, 61, 0.08);
    display: flex;
    flex-direction: column;
    justify-content: center;
    border-top: 8px solid #94a3b8;
  }}
  .card.before {{ border-top-color: #64748b; background: #f8fafc; }}
  .card.intervention {{
    border-top-color: #267c72;
    background: linear-gradient(180deg, #ffffff 0%, #f0faf7 100%);
    box-shadow: 0 16px 36px rgba(38, 124, 114, 0.16);
    border: 2px solid #70c2ae;
    border-top-width: 8px;
  }}
  .card.after {{ border-top-color: #1d4ed8; background: #f5f9ff; }}
  .card-label {{
    font-size: 20px;
    font-weight: 900;
    letter-spacing: 0.04em;
    margin-bottom: 14px;
    display: inline-block;
  }}
  .before .card-label {{ color: #475569; }}
  .intervention .card-label {{ color: #1a5c54; }}
  .after .card-label {{ color: #1e40af; }}
  .card-text {{
    font-size: 27px;
    font-weight: 700;
    line-height: 1.45;
    color: #14263d;
  }}
  .arrow {{
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .footer {{
    position: relative; z-index: 2;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
  }}
  .takeaway-box {{
    flex: 1;
    background: #14263d;
    color: #ffffff;
    border-radius: 16px;
    padding: 16px 24px;
    font-size: 23px;
    font-weight: 700;
    line-height: 1.35;
    box-shadow: 0 8px 20px rgba(20, 38, 61, 0.18);
  }}
  .takeaway-prefix {{
    color: #70c2ae;
    font-weight: 900;
    margin-right: 8px;
  }}
  .metrics-col {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 310px;
    max-width: 380px;
  }}
  .metric-pill {{
    background: #ffffff;
    border: 2px solid #cbd5e1;
    border-radius: 12px;
    padding: 8px 16px;
    font-size: 21px;
    font-weight: 800;
    color: #0f2036;
    display: flex;
    align-items: center;
    gap: 10px;
    box-shadow: 0 4px 10px rgba(20, 38, 61, 0.06);
  }}
  .metric-dot {{
    width: 11px; height: 11px; border-radius: 50%;
    background: #267c72; flex-shrink: 0;
  }}
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="header">
    <div class="header-left">
      <div class="badge-row">
        <span class="badge">{sublabel}</span>
        <span class="subject-tag">{subject}</span>
      </div>
      <div class="headline">{headline}</div>
    </div>
  </div>

  <div class="main-stage">
    <div class="card before">
      <div class="card-label">BEFORE / 課題</div>
      <div class="card-text">{before}</div>
    </div>
    <div class="arrow">
      <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
        <path d="M8 24H38M38 24L27 13M38 24L27 35" stroke="#267c72" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </div>
    <div class="card intervention">
      <div class="card-label">INTERVENTION / 変化の核</div>
      <div class="card-text">{intervention}</div>
    </div>
    <div class="arrow">
      <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
        <path d="M8 24H38M38 24L27 13M38 24L27 35" stroke="#1d4ed8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
      </svg>
    </div>
    <div class="card after">
      <div class="card-label">AFTER / 実務への影響</div>
      <div class="card-text">{after}</div>
    </div>
  </div>

  <div class="footer">
    <div class="takeaway-box">
      <span class="takeaway-prefix">示唆:</span>{takeaway or after}
    </div>
    <div class="metrics-col">
      {metrics_html}
    </div>
  </div>
</body>
</html>
"""


def render_infographic(
    brief: dict[str, Any], out_path: Path, category: str = "", browser: Any = None
) -> bool:
    """Render infographic HTML to WebP (1280x720) atomically."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_str = build_infographic_html(brief, category=category)

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_str)
        html_file = Path(tf.name)

    png_tmp = out_path.with_suffix(".tmp.png")
    webp_tmp = out_path.with_suffix(".tmp.webp")

    def _capture(br: Any) -> None:
        page = br.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        try:
            page.goto(html_file.as_uri(), wait_until="load")
            page.screenshot(path=str(png_tmp), type="png")
        finally:
            try:
                page.close()
            except Exception:
                pass

    try:
        try:
            if browser is not None:
                _capture(browser)
            else:
                from playwright.sync_api import sync_playwright

                with sync_playwright() as p:
                    br = p.chromium.launch()
                    try:
                        _capture(br)
                    finally:
                        br.close()

            from PIL import Image
            with Image.open(png_tmp) as im:
                im.convert("RGB").save(webp_tmp, format="WEBP", quality=88)
            os.replace(webp_tmp, out_path)
            return True
        except Exception as e:
            print(f"[render_fallback] Playwright render failed ({e}), trying Pillow fallback")
            return _pillow_fallback(brief, out_path, category)
    finally:
        html_file.unlink(missing_ok=True)
        png_tmp.unlink(missing_ok=True)
        webp_tmp.unlink(missing_ok=True)


def _pillow_fallback(brief: dict[str, Any], out_path: Path, category: str) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False

    img = Image.new("RGB", (1280, 720), "#eef3f8")
    draw = ImageDraw.Draw(img)

    font_candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        r"C:\Windows\Fonts\YuGothB.ttc",
        r"C:\Windows\Fonts\meiryob.ttc",
    ]
    font_path = next((f for f in font_candidates if Path(f).exists()), None)
    title_font = ImageFont.truetype(font_path, 36) if font_path else ImageFont.load_default()
    body_font = ImageFont.truetype(font_path, 24) if font_path else ImageFont.load_default()

    draw.rectangle([36, 36, 1244, 168], fill="#ffffff", outline="#267c72", width=4)
    headline_wrapped = textwrap.fill(str(brief.get("headline") or "AI News"), width=28)
    draw.multiline_text((60, 52), headline_wrapped, fill="#14263d", font=title_font, spacing=8)

    boxes = [
        ("BEFORE", brief.get("before", ""), 40),
        ("INTERVENTION", brief.get("intervention", ""), 450),
        ("AFTER", brief.get("after", ""), 860),
    ]
    for label, text, x in boxes:
        draw.rectangle([x, 200, x + 380, 560], fill="#ffffff", outline="#cbd5e1", width=3)
        draw.text((x + 24, 224), label, fill="#267c72", font=body_font)
        wrapped = textwrap.fill(str(text or ""), width=13)
        draw.multiline_text((x + 24, 276), wrapped, fill="#14263d", font=body_font, spacing=10)

    draw.rectangle([36, 586, 1244, 688], fill="#14263d")
    takeaway_wrapped = textwrap.fill(str(brief.get("takeaway") or ""), width=42)
    draw.multiline_text((60, 604), takeaway_wrapped, fill="#ffffff", font=body_font, spacing=8)

    tmp = out_path.with_suffix(".tmp.webp")
    img.save(tmp, format="WEBP", quality=88)
    os.replace(tmp, out_path)
    return True


if __name__ == "__main__":
    sample = {
        "headline": "テスト：Gemini無料枠＋PWA自動更新パイプライン",
        "sublabel": "AI基盤・自動化",
        "subject": "GitHub Actions × Gemini",
        "before": "ChatGPT定期タスクに依存し、品質が不安定で解約不可",
        "intervention": "Gemini軽量選別＋Search Grounding深掘りへ移行",
        "after": "完全無料で毎朝6:55までにiPhone PWAへ自動公開",
        "key_numbers": ["追加課金 0円", "毎朝 06:15 JST", "1日5記事"],
        "takeaway": "クラウド無料枠で配信を止めず、PC起動時に高品質画像へ差し替える。",
    }
    ok = render_infographic(sample, Path(r"c:\Tame\AI\apps\ai-morning-news\site\images\_test_fallback.webp"))
    print("Rendered:", ok)
