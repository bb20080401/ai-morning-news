#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Release integrity checks for AI Morning News PWA (feed, images, quiz2, learning, Discussion 6)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def load_js_assignment(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    return json.loads(raw[raw.index("{") :].rstrip(";\r\n "))


def main() -> int:
    errors: list[str] = []
    feed = json.loads((SITE / "feeds" / "latest.json").read_text(encoding="utf-8"))
    quizzes = load_js_assignment(SITE / "quiz-data.js")
    learning = load_js_assignment(SITE / "learning-data.js")
    openings = json.loads((SITE / "feeds" / "editorial-openings.json").read_text(encoding="utf-8"))

    articles = feed.get("articles", [])
    if not articles:
        errors.append("latest.json has no articles")

    topics = learning.get("topics", {})
    q_map = quizzes.get("articles", {})
    l_map = learning.get("articles", {})
    o_map = openings.get("articles", {})

    for a in articles:
        aid = a.get("id", "")
        pub = str(a.get("publishedAt", ""))
        if not aid:
            errors.append("article missing id")
            continue

        # Local images are guaranteed for all migrated/new articles >= 2026-11-22
        if pub >= "2026-11-22":
            min_bytes = 15_000 if pub >= "2027-01-01" else 10_000
            img_url = str(a.get("infographic_url", "")).split("?", 1)[0]
            if img_url.startswith("./"):
                img_path = SITE / img_url[2:]
                if not img_path.is_file() or img_path.stat().st_size < min_bytes:
                    errors.append(f"{aid}: missing or tiny image (<{min_bytes}B) {img_path}")
            else:
                errors.append(f"{aid}: unexpected infographic_url {img_url}")

            status = str(a.get("infographic_status") or "")
            if pub >= "2027-01-01":
                if status not in ("ai_generated", "ai_sheet_composited"):
                    errors.append(
                        f"{aid}: disallowed infographic_status '{status}' "
                        "(must be 'ai_generated' or 'ai_sheet_composited'; fallback images are prohibited)"
                    )

        md = a.get("reader_markdown", "")
        if pub >= "2026-12-05":
            for marker in ("**記事概要**", "**出典**", "**SI/AI業務との関わり**"):
                if marker not in md:
                    errors.append(f"{aid}: missing section {marker}")

        qrec = q_map.get(aid)
        if not qrec or len(qrec.get("questions", [])) != 2:
            errors.append(f"{aid}: missing 2-question quiz entry")
        else:
            for qi, q in enumerate(qrec["questions"]):
                if len(q.get("options", [])) != 4 or len(q.get("optionReasons", [])) != 4:
                    errors.append(f"{aid} q{qi+1}: must have 4 options and 4 optionReasons")
                c = q.get("correct")
                if not isinstance(c, int) or not (0 <= c <= 3):
                    errors.append(f"{aid} q{qi+1}: invalid correct index {c}")

        lrec = l_map.get(aid)
        if not lrec:
            errors.append(f"{aid}: missing learning entry")
        else:
            t = lrec.get("topic")
            r = lrec.get("role")
            if t not in topics or r not in topics[t].get("roles", {}):
                errors.append(f"{aid}: invalid topic/role {t}/{r}")

        if pub >= "2026-12-05":
            orec = o_map.get(aid)
            expected = ["synline", "varen", "reflow", "sivarc", "carvia", "polara"]
            if not orec or [m.get("agent") for m in orec.get("messages", [])] != expected:
                errors.append(f"{aid}: missing or incomplete 6-agent opening in editorial-openings.json")

    idx_html = (SITE / "index.html").read_text(encoding="utf-8")
    if "2026-11-27" in idx_html:
        errors.append("site/index.html still contains stale 2026-11-27 sample data")
    if '<a id="editorialLink" href="./editorial/" hidden>' in idx_html:
        errors.append("site/index.html still hides #editorialLink")

    ed_html = (SITE / "editorial" / "index.html").read_text(encoding="utf-8")
    if ">All<" in ed_html or "All ·" in ed_html:
        errors.append("site/editorial/index.html still contains prohibited 'All' label")
    if "Agent Skills" in ed_html:
        errors.append("site/editorial/index.html still contains stale 'Agent Skills' prompt")

    if errors:
        for e in errors:
            print("ERROR:", e, file=sys.stderr)
        return 1

    print(f"OK: {len(articles)} articles, {len(q_map)} quizzes, {len(l_map)} learning records, {len(o_map)} editorial openings verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
