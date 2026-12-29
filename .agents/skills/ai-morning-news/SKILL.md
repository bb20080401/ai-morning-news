---
name: ai-morning-news
description: Generate daily AI morning news articles and rich 16:9 Japanese visual infographics using image-generator, plus quiz2, learning map/timeline metadata, pre-generated Discussion 6 openings, integrity checks, and GitHub Pages deploy.
---

# AI Morning News — Remote Agent Daily Skill

This skill executes the end-to-end daily AI Morning News generation inside an Antigravity Remote Agent (cloud, zero extra API cost within Google AI Pro/Ultra baseline quota).

## Delivery Continuity Policy（原則として配信を止めない）

本配信は**公開情報をもとに限定された読者向けに AI ニュースを整理・要約するもの**であり、クリティカルな停止条件は原則として発生しない。

**いかなる非クリティカルエラー（画像未生成・5時間枠上限・品質や文字数逸脱・一次ソース取得失敗・スクリプトや検証エラー等）を理由にも配信を止めてはならない。** 問題が発生した場合は、再実行・代替回避・データまたはスクリプトの修正を行って必ず当日分の `commit` & `push` まで完遂すること：
- **見た目・インフォグラフィックの問題**（未生成、生成ツールエラー、文字崩れ、無料枠上限 HTTP 429 等）→ 再生成リトライ、または Python/Pillow で文字ラベル部分をパッチ修正する。ツール障害やクォータ上限等で AI 画像が生成できない場合でも配信を止めず、`apply_daily_update.py --generate-fallback-images` で代替画像を生成して当日配信を完遂し、実行記録に残す（枠リセット後に AI 生成へ戻す）。
- **記事の品質・形式問題**（文字数逸脱、見出し不足、検証エラー、一次ソース取得失敗等）→ 記事のリライト・別候補への差し替え・Web 検索での本文補完を行って基準を満たし、続行する。
- **スクリプト・検証ツールのエラー**（`apply_daily_update.py` や `check_site.py` の失敗）→ エラー内容を確認し、データまたはスクリプト自体を修正して再実行し、必ず配信を完了する。

## Unattended Automation Command Rules（無人自動実行のコマンド規約）

- リポジトリ直下（ローカル Windows は `c:\Tame\AI\apps\ai-morning-news`、クラウド Remote Agent はワークスペースルート）で直接作業し、他ドライブの探索を行わない。
- **コマンドを連結しない**：`;`、`&&`、`||`、`if ($?)`、`Set-Location ...; ...` などの連結表現は自動権限照合（prefix matching）を壊すため禁止。各コマンドを 1 バイナリずつ単独で実行する（例：`py -3 scripts/prepare_daily_candidates.py ...`、`py -3 scripts/apply_daily_update.py --input-dir ...`、`py -3 scripts/check_site.py`、`git add site/`、`git commit -m "..."`、`git push origin main`）。
- 毎日の `site/` 一括反映にはアドホックな一時スクリプトではなく、リポジトリ常設の `scripts/apply_daily_update.py` を使用する。

## Reader Interest Profile & Editorial Selection Rules（読者の関心領域と選定基準）

想定読者は、**エンタープライズ／SI領域のAIストラテジスト・AIアーキテクト・エンジニアリングマネージャー**。単なる開発TIPSやハードウェア速報ではなく、「AI時代のアーキテクチャ設計」「人とAIの協働・判断設計」「組織変革・ガバナンス」「業界の大きな動き」を毎朝の最優先軸にする。

### 最優先で拾う5つの柱（毎朝ここからバランスよく選定）
1. **AIエージェントのメモリ・アーキテクチャ・オーケストレーション**（多層メモリ、コンテキスト設計、マルチエージェント連携、権限制御・監査・キルスイッチ、MCP/A2Aの設計思想）
2. **フロンティアモデル＆コーディングエージェントの進化と比較**（OpenAI / Anthropic Claude / Google Gemini、Claude Code / Codex / Antigravity 等の実務影響、長期間ベンチマークと実運用のギャップ、知能論）
3. **人とAIの協働・判断設計・組織変革・人材育成**（責任分界、人間承認ループ、現場との信頼ギャップ、若手育成・エンジニアリングマネジメント、SIモデルの転換）
4. **AI安全・ガバナンス・法規制・AI界隈で議論が起きている話題**（追従性/Sycophancy、暗号/セキュリティ境界、国家・国際規制、主要ラボの方針・資本動向）
5. **日本国内のAI戦略・エンタープライズ／SIerの本格実装**（国家AI戦略、国内大手企業・SIerの業務自律化・組織変革事例）

### 原則除外（低関心トピック）
以下の話題は「数合わせの5件目」としても原則採用しない：
- **GPU・半導体ハードウェア単体のドライバ／推論速度ベンチ／中古GPU市況**（例：特定ベンダーGPUのソフトウェア対応、単一GPUでのtok/s測定、中古GPU需給）
- **特定IDE・特定言語のマイナーなプラグイン更新やバグ修正パッチノート**（例：GitHub Copilot for JetBrainsの小更新、特定言語SDKのIPv6バグ修正、Android CLI更新、Webフレームワークのマイナー版変更など）
- **単体SEOツールや局所ライブラリの小改善**（業界・アーキテクチャ全体への示唆が大きい場合を除く）

### 選定バランス
- 一次情報（公式発表・論文・調査レポート）を優先しつつ、**AI界隈で議論が起きている話題**および**人・組織・日本企業への影響**を最低1件は含める。
- 重大ニュースが少ない日でも、マイナーなパッチノートやハード速報で埋めず、評価研究・メモリ/設計論・組織調査・政策議論から実質的に判断へ効く話題を選ぶ。

## Core Non-Negotiable Rules

1. **Real AI-Generated Editorial Artwork ONLY (`image-generator` required — NO flat 2D PowerPoint slides)**:
   - **NEVER** generate code-drawn 3-box cards, Pillow text boxes, HTML/CSS slide templates, **OR flat 2D vector PowerPoint-style diagrams** (plain white/gray solid backgrounds, thin 1px outline boxes, generic monochrome line-art icons, numbered bullet-list cards).
   - Every article **MUST** have a unique, 16:9 horizontal rich editorial infographic generated via the `image-generator` subagent, matching the visual craft, spatial depth, lighting, and storytelling density of the **4 mandatory gold-standard reference images** stored in `.agents/skills/ai-morning-news/references/`:
     - `ref-1-3d-glass-infra.jpg`: **3D Glass Infrastructure** (isometric translucent hub, glowing optical conduits, frosted cards, sunlit glass atrium, dark bottom stat pills)
     - `ref-2-photo-field-overlay.jpg`: **Photorealistic Scene + Step Overlay** (vivid full-bleed real-world editorial photo, crisp overlaid flow, bold bottom summary banner)
     - `ref-3-cinematic-lab-3d.jpg`: **Cinematic 3D Lab / Hero Object** (dramatic lighting & atmosphere, luminous foreground centerpiece, high-contrast hero metric ribbon + red caveat pill)
     - `ref-4-3d-architectural-story.jpg`: **3D Architectural Narrative** (sunlit glass interior, 3D protagonist/metaphor vs translucent 3D shield/gate, bottom-right framed visual card)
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
Assign each of the 5 daily articles one of the **4 mandatory gold-standard visual archetypes** in `.agents/skills/ai-morning-news/references/` (vary archetypes across the 5 articles so the daily feed never looks like one sterile repeated template):
- `.agents/skills/ai-morning-news/references/ref-1-3d-glass-infra.jpg`
- `.agents/skills/ai-morning-news/references/ref-2-photo-field-overlay.jpg`
- `.agents/skills/ai-morning-news/references/ref-3-cinematic-lab-3d.jpg`
- `.agents/skills/ai-morning-news/references/ref-4-3d-architectural-story.jpg`

**CRITICAL**: Instruct every `image-generator` subagent (you can launch 5 in parallel) to **FIRST inspect its assigned reference image(s) via `read_file`**, pass it as style reference if supported, and call `generate_image` **ONCE only** per invocation (no internal multi-pass edit/retry loop).

Each brief to `image-generator` MUST specify:
1. **Explicit Bans**: NO flat 2D vector PowerPoint slides, NO plain white/solid backgrounds, NO thin 1px outline rectangles, NO monochrome line-art icons, NO bullet-list text boxes.
2. **Atmosphere, Spatial Depth & Lighting**: Real 3D isometric / photorealistic / frosted glassmorphism / sunlit architectural or cinematic lab backdrop matching the assigned `ref-1..4` image.
3. **Action-oriented Japanese Headline** at the top (verb phrase explaining *what changes*, not a generic noun label) + crisp subheadline.
4. **Top-right Status/Certainty Badge** (warm frosted-glass pill, e.g., `公式発表・一般提供`, `共同声明・移行計画`, `調査報告・実証段階`, `公式警告・法的争点`).
5. **Concrete Hero Protagonist & Glowing Causal Flow**: Physical 3D devices, translucent glass gates, luminous optical conduits, characters/scenes, and frosted-glass cards.
6. **High-Contrast Bottom Metric Ribbon / Caveat Pill**: Exact verified numbers, dates, or `対象 / 非対応` conditions readable at `390px` smartphone width.

### Step 4: High-Resolution Visual Craft Gate & WebP Conversion
For every generated image:
1. View the generated image with `read_file(ImageOptions={"MediaResolution": "high"})` and compare it directly against `.agents/skills/ai-morning-news/references/ref-1..4-*.jpg`:
   - **Visual Craft Check**: Reject and regenerate (up to 1 retry per article with stronger 3D/photo direction) if the output looks like a flat 2D white-background PowerPoint diagram, thin outline boxes, or sterile clipart instead of matching `ref-1..4`.
   - **Japanese Typography Check**: Check every Japanese character for garbled kanji/katakana, typos, and readability at `390px` width.
2. If only minor 1–2 character artifacts exist inside a clean solid/glass badge, cleanly patch just that label strip locally with Python/Pillow using a bold CJK font and re-verify the cropped repair via `read_file`. If major text garbling occurs, regenerate that image (up to 1 retry; per the Delivery Continuity Policy, never abort the whole daily delivery).
3. Convert the approved image to `1376x768` RGB WebP (`quality=88`) at `site/images/<article_id>.webp` atomically (`.tmp.webp` -> `os.replace`). Append `?v=<YYYYMMDD>` (or `?v=<YYYYMMDD>r2` on same-day regeneration) to `infographic_url` in `latest.json` and bump `CACHE` in `service-worker.js`.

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
