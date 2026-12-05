#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Helper for PC-side Antigravity image upgrade (定額枠 image-generator 用)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="List or mark articles for Antigravity image upgrade")
    parser.add_argument("--site-dir", type=Path, default=Path("site"))
    parser.add_argument("--mark-id", type=str, default="", help="Mark article ID as ai_generated")
    parser.add_argument("--limit", type=int, default=5)
    ns = parser.parse_args()

    feed_path = ns.site_dir / "feeds" / "latest.json"
    data = json.loads(feed_path.read_text(encoding="utf-8"))

    if ns.mark_id:
        updated = False
        for art in data.get("articles", []):
            if art.get("id") == ns.mark_id:
                art["infographic_status"] = "ai_generated"
                updated = True
                break
        if updated:
            tmp = feed_path.with_suffix(".tmp.json")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, feed_path)
            print(f"Marked {ns.mark_id} as ai_generated.")
            return 0
        print(f"Article {ns.mark_id} not found.")
        return 1

    targets = [
        a for a in data.get("articles", [])[:15]
        if a.get("infographic_status") == "fallback_diagram"
    ][: ns.limit]

    print(json.dumps([
        {
            "id": a["id"],
            "title": a["title"],
            "image_path": str(ns.site_dir / a["infographic_url"].lstrip("./")),
            "brief": a.get("infographic_brief", {}),
        }
        for a in targets
    ], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
