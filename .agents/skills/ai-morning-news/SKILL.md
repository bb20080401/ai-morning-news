---
name: ai-morning-news
description: Generate daily AI morning news articles and rich 16:9 Japanese visual infographics using image-generator, plus quiz2, learning map/timeline metadata, pre-generated Discussion 6 openings, integrity checks, and GitHub Pages deploy.
---

# AI Morning News — Remote Agent Daily Skill

This skill executes the end-to-end daily AI Morning News generation inside an Antigravity Remote Agent (cloud, zero extra API cost within Google AI Pro/Ultra baseline quota).

## Core Non-Negotiable Rules

1. **Real AI-Generated Infographics ONLY (`image-generator` required)**:
   - **NEVER** generate code-drawn 3-box cards, Pillow text boxes, or HTML/CSS slide templates.
   - Every article **MUST** have a unique, 16:9 horizontal illustrated editorial infographic generated via the `image-generator` subagent, matching the visual storytelling density of the approved reference images in `site/images/20261124-morning-3.webp`, `site/images/20261125-morning-2.webp`, and `site/images/20261205-morning-5.webp`.
2. **Exclude Error / Unverified Pages**:
   - Never write an article from a Cloudflare `Error 520`, `403`, paywall stub, or unresolved `news.google.com` redirect. Skip to another candidate with verified body text.
3. **Fact Integrity**:
   - Distinguish verified facts from forecasts, plans, or vendor claims. Never invent numbers, dates, or capabilities.

## Step-by-Step Execution Procedure

### Step 1: Collect Candidates & Pre-Fetch Real Articles
Run:
```bash
python3 scripts/prepare_daily_candidates.py --site-dir site --output /tmp/daily_candidates.json --fetch-top 18
```
Read `/tmp/daily_candidates.json`. Pick **5 independent, high-value news events** (including at least 2 AI engineering/agent architecture items) that:
- Do NOT duplicate `recent_published_titles`
- Have `fetched.valid == true` (if you want a candidate that wasn't in the initial 18, fetch its real page via Playwright first and verify `len(body_text) >= 300`).

### Step 2: Write Articles (`reader_markdown`)
For each of the 5 selected news items (`YYYYMMDD-morning-1` .. `5`), write `reader_markdown` (800–1,400 Japanese chars) with these exact bold section headers:
- `**記事概要**`
- `**出典**` (`[媒体名（YYYY-MM-DD）](実記事URL)`)
- `**（仕組み・何が起きたかの具体的見出し）**`
- `**（比較・制約・トレードオフの見出し、必要に応じてMarkdown表）**`
- `**SI/AI業務との関わり**`（実務の判断基準2つ以上＋具体的設計アクション）
- `**出典**`

### Step 3: Design & Generate 16:9 Infographics via `image-generator`
Before invoking `image-generator` (you can launch 5 `image-generator` subagents in parallel), read `site/images/20261205-morning-5.webp` and `site/images/20261125-morning-2.webp` for visual calibration.

To stay safely inside the 5-hour baseline quota, instruct each `image-generator` subagent to call `generate_image` **ONCE only** per article (no internal multi-pass edit/retry loops).

Each brief to `image-generator` MUST specify:
1. **Action-oriented Japanese Headline** at the top (verb phrase explaining *what changes*, not a generic noun label).
2. **Top-right Status/Certainty Badge** (e.g., `公式発表・一般提供`, `共同声明・移行計画`, `調査報告・実証段階`, `業界予測・設計論考`).
3. **Concrete Central Visual Protagonist & Causal Flow**:
   - Depict specific actors, systems, devices, boundaries, and directional arrows. Never use 3 equal plain text boxes.
4. **Key Numbers / Scope / Boundary Callouts**:
   - Exact verified metrics, dates, or `対象 / 対象外` conditions from the article.
5. **Short, Crisp Japanese Labels** large enough to read at `390px` smartphone width.

### Step 4: Full-Resolution Visual Inspection & WebP Conversion
For every generated image:
1. View the generated image with `read_file` and check every Japanese label for garbled characters/typos and check readability at `390px` width.
2. If minor 1–2 character katakana/kanji artifacts exist inside a solid/gradient badge, cleanly patch just that label strip locally with Python/Pillow using a bold CJK font and re-verify the cropped repair via `read_file`.
3. Convert the approved image to `1376x768` RGB WebP (`quality=88`) at `site/images/<article_id>.webp` atomically (`.tmp.webp` -> `os.replace`). Append `?v=<YYYYMMDD>` to `infographic_url` in `latest.json`.

### Step 5: Generate `quiz2`, `learning` & `Discussion 6` Opening Data
For all 5 new articles, keeping existing entries intact:
1. **`site/quiz-data.js`**: Add 2 questions per article (Q1 mechanism/causality, Q2 SI/AI practical judgment; 4 options each; all 4 `optionReasons`; varied `correct` index `0..3`; `revision` 16-hex hash; `article_sha256` matching `reader_markdown`). Use `"AIエージェント"` consistently.
2. **`site/learning-data.js`**: Classify each article into one of the 8 existing `topics` and valid `roles`, adding `short_title`, `stage`, `source_date`, `date_kind`, `event_key`, and `follows` (`[]` unless directly following an earlier reported event).
3. **`site/feeds/editorial-openings.json`**: Pre-generate 6 opening impressions per article in exact order (`synline`, `varen`, `reflow`, `sivarc`, `carvia`, `polara`) matching `site/editorial/VOICE_SPEC.md` (plain Japanese, Sivarc/Polara natural veteran speech, others soft polite speech, Reflow `🔎`/`📎` and Carvia `🌱`/`✨` never at start of sentence, `link` strictly from article source URLs or `null`).

### Step 6: Atomic Feed Update, Integrity Check & Git Push
1. Prepend the 5 new articles (removing any existing entries with `publishedAt == run_date` for idempotency, keeping up to 250 total articles) into `site/feeds/latest.json` atomically via `.tmp.json` + `os.replace`.
2. Update `SAMPLE` and `<link rel="preload">` in `site/index.html` to reflect today's lead articles and update `data-build-hash`.
3. Bump the `CACHE` version string in `site/service-worker.js` (e.g., `ai-news-gemini-YYYYMMDD`).
4. Run `python3 scripts/check_site.py` and verify exit code 0.
5. Commit `site/` and push to `origin main` so `deploy-pages.yml` publishes to GitHub Pages.
