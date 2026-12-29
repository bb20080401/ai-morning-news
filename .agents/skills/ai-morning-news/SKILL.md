---
name: ai-morning-news
description: Generate daily AI morning news articles and rich 16:9 Japanese visual infographics using image-generator, plus quiz2, learning map/timeline metadata, pre-generated Discussion 6 openings, integrity checks, and GitHub Pages deploy.
---

# AI Morning News — Remote Agent Daily Skill

This skill executes the end-to-end daily AI Morning News generation inside an Antigravity Remote Agent (cloud, zero extra API cost within Google AI Pro/Ultra baseline quota).

## Delivery Continuity Policy（原則として配信を止めない）

配信を停止してよいのは、**次の2条件に該当する場合のみ**である：
1. **誰か特定の個人への攻撃・誹謗中傷が含まれる場合**
2. **オーナー（運営者）の個人情報が使われている・露出している場合**

**上記2件以外のすべてのエラー（非クリティカルエラー）を理由に配信を止めてはならない。** 問題が発生した場合は、再実行・代替回避・データまたはスクリプトの修正を行って必ず当日分の `commit` & `push` まで完遂すること：
- **見た目・インフォグラフィックの問題**（未生成、生成ツールエラー、文字崩れ等）→ 再生成リトライ、または Python/Pillow で文字ラベル部分をパッチ修正する。ツール障害やクォータ制約等でどうしても AI 画像が生成できない場合でも配信を止めず、`apply_daily_update.py --generate-fallback-images` で代替画像を生成して当日配信を完遂し、実行記録に残す（翌日は通常の AI 生成へ戻す）。
- **記事の品質・形式問題**（文字数逸脱、見出し不足、検証エラー、一次ソース取得失敗等）→ 記事のリライト・別候補への差し替え・Web 検索での本文補完を行って基準を満たし、続行する。
- **スクリプト・検証ツールのエラー**（`apply_daily_update.py` や `check_site.py` の失敗）→ エラー内容を確認し、データまたはスクリプト自体を修正して再実行し、必ず配信を完了する。

## Unattended Automation Command Rules（無人自動実行のコマンド規約）

- リポジトリ直下（ローカル Windows は `c:\Tame\AI\apps\ai-morning-news`、クラウド Remote Agent はワークスペースルート）で直接作業し、他ドライブの探索を行わない。
- **コマンドを連結しない**：`;`、`&&`、`||`、`if ($?)`、`Set-Location ...; ...` などの連結表現は自動権限照合（prefix matching）を壊すため禁止。各コマンドを 1 バイナリずつ単独で実行する（例：`py -3 scripts/prepare_daily_candidates.py ...`、`py -3 scripts/apply_daily_update.py --input-dir ...`、`py -3 scripts/check_site.py`、`git add site/`、`git commit -m "..."`、`git push origin main`）。
- 毎日の `site/` 一括反映にはアドホックな一時スクリプトではなく、リポジトリ常設の `scripts/apply_daily_update.py` を使用する。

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
Run (Windows: `py -3`, Linux/cloud: `python3`):
```bash
py -3 scripts/prepare_daily_candidates.py --site-dir site --output daily_candidates.json --fetch-top 18
```
Read `daily_candidates.json`. Pick **5 independent, high-value news events** (including at least 2 AI engineering/agent architecture items) that:
- Do NOT duplicate `recent_published_titles`
- Have `fetched.valid == true` (if you want a candidate that wasn't in the initial 18, fetch its real page or verify body facts via web search first; never halt delivery if a single source fails — pick the next verified candidate).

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
1. Write the 4 daily draft JSON files (`today_articles.json`, `quiz_entries.json`, `learning_entries.json`, `openings_entries.json`) into a working directory (e.g., scratch dir), then run the repo updater (Windows: `py -3`, Linux/cloud: `python3`):
   - `py -3 scripts/apply_daily_update.py --input-dir <draft_dir>`
   - (If an AI infographic could not be generated after retries due to tool outage, pass `--generate-fallback-images` so delivery still completes.)
   - This atomically updates `site/feeds/latest.json` (idempotent by `publishedAt == run_date`, keeping up to 250 articles), `site/quiz-data.js`, `site/learning-data.js`, `site/feeds/editorial-openings.json`, `site/index.html` (`SAMPLE`, preload `<link>`, `data-build-hash`), and `site/service-worker.js` (`CACHE` version bump).
2. Run `py -3 scripts/check_site.py` and verify exit code 0 (if any non-critical integrity error appears, fix the data or script and re-run until exit code 0).
3. Stage, commit, and push `site/` as **separate single commands** (never chained) so `deploy-pages.yml` publishes to GitHub Pages:
   - `git add site/`
   - `git commit -m "chore: publish YYYY-MM-DD AI morning news"`
   - `git push origin main`
