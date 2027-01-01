---
name: ai-morning-news
description: Generate daily AI morning news articles and rich 16:9 Japanese visual infographics using image-generator, plus quiz2, learning map/timeline metadata, pre-generated Discussion 6 openings, integrity checks, and GitHub Pages deploy.
---

# AI Morning News — Remote Agent Daily Skill

This skill executes the end-to-end daily AI Morning News generation inside an Antigravity Remote Agent (cloud, zero extra API cost within Google AI Pro/Ultra baseline quota).

## Delivery Continuity Policy & Quality Floor（低品質フォールバック禁止・1日1クレジット厳守）

本配信は**公開情報をもとに限定された読者向けに AI ニュースを整理・要約するもの**である。

- **原則禁止：低品質フォールバック画像（Pillow の青枠テキストカード）**：`--generate-fallback-images` は通常運用で**使用禁止**とする（`apply_daily_update.py` は `--allow-emergency-fallback` を併用しない限り拒否し、`check_site.py` も `2027-01-01` 以降は `fallback_generated` をエラーとして落とす）。
- **1日5記事＝AI画像生成 1クレジット（`generate_image` 1回のみ）厳守**：5記事を個別に生成してクォータを枯渇させないこと。必ず **「2×3・文字ゼロ（Zero-Text）の純アートコンタクトシート 1枚」** を `generate_image` 1回だけ呼び出して生成し、常設スクリプト `scripts/compose_daily_sheet.py`（Pillow スライス + Chromium 高精細ガラスモーフィズム合成）で5枚の `1376x768` WebP インフォグラフィックを仕上げる。文字・数値・見出し・レイアウトの修正は**0クレジット**で `infographic_brief` を直して再合成する（`generate_image` の再呼出しはしない）。
- **記事の品質・形式問題**（文字数逸脱、見出し不足、検証エラー、一次ソース取得失敗等）→ 記事のリライト・別候補への差し替え・Web 検索での本文補完を行って基準を満たし、続行する。
- **スクリプト・検証ツールのエラー**（`compose_daily_sheet.py`、`apply_daily_update.py`、`check_site.py` の失敗）→ エラー内容を確認し、データまたはスクリプト自体を修正して再実行する。
- **クォータ上限等で1枚のシートすら生成できない場合**：低品質な Pillow カードを黙って公開せず、記事・quiz2・learning・editorial データの準備まで完了したうえで、エラー内容と回復予定時刻をユーザーへ明確に報告する。

## Unattended Automation Command Rules（無人自動実行のコマンド規約）

- リポジトリ直下（ローカル Windows は `c:\Tame\AI\apps\ai-morning-news`、クラウド Remote Agent はワークスペースルート）で直接作業し、他ドライブの探索を行わない。
- **コマンドを連結しない**：`;`、`&&`、`||`、`if ($?)`、`Set-Location ...; ...` などの連結表現は自動権限照合（prefix matching）を壊すため禁止。各コマンドを 1 バイナリずつ単独で実行する（例：`python3 scripts/prepare_daily_candidates.py ...`、`python3 scripts/compose_daily_sheet.py ...`、`python3 scripts/apply_daily_update.py --input-dir ...`、`python3 scripts/check_site.py`、`git add site/`、`git commit -m "..."`、`git push origin main`）。
- 毎日の `site/` 一括反映にはアドホックな一時スクリプトではなく、リポジトリ常設の `scripts/compose_daily_sheet.py` と `scripts/apply_daily_update.py` を使用する。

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

1. **1 Credit / Day — Zero-Text AI Artwork Sheet + Chromium Glassmorphism Compositing**:
   - **NEVER** burn 5–10 image credits by calling `generate_image` once per article or retrying text typos.
   - **NEVER** publish plain flat 2D PowerPoint slides or Pillow fallback text cards (`fallback_generated`).
   - Call `generate_image` **ONCE ONLY** per daily run (`AspectRatio: "4:3"`, strict `2x3` grid = 2 columns × 3 rows with thin solid `#000000` divider lines) to create **5 unique, ZERO-TEXT pure 3D / photorealistic editorial hero backgrounds** (Cells 1–5) + 1 clean unused filler cell (Cell 6), referencing the visual craft, depth, and lighting of `.agents/skills/ai-morning-news/references/`:
     - `ref-1-3d-glass-infra.jpg`: **3D Glass Infrastructure** (`glass-infra` / `glass-infra-warm`)
     - `ref-2-photo-field-overlay.jpg`: **Photorealistic Scene + Step Overlay** (`photo-overlay`)
     - `ref-3-cinematic-lab-3d.jpg`: **Cinematic 3D Lab / Hero Object** (`cinematic-lab`)
     - `ref-4-3d-architectural-story.jpg`: **3D Architectural Narrative** (`architectural-story`)
   - Then run `scripts/compose_daily_sheet.py` to slice, upscale (`LANCZOS` + gentle `UnsharpMask`) to `1376x768`, and composite razor-sharp `Noto Sans CJK JP` frosted glassmorphism overlays with zero garbled kanji and `infographic_status: "ai_sheet_composited"`.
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
- Have `fetched.valid == true` (if you want a candidate that wasn't in the initial 18, fetch its real page or verify body facts via web search first; if RSS collection fails in a restricted cloud VM, use web search + browse tools to verify real primary sources).

### Step 2: Write Articles (`reader_markdown`) & Structured `infographic_brief`
For each of the 5 selected news items (`YYYYMMDD-morning-1` .. `5`), write `reader_markdown` (800–1,400 Japanese chars) with these exact bold section headers:
- `**記事概要**`
- `**出典**` (`[媒体名（YYYY-MM-DD）](実記事URL)`)
- `**（仕組み・何が起きたかの具体的見出し）**`
- `**（比較・制約・トレードオフの見出し、必要に応じてMarkdown表）**`
- `**SI/AI業務との関わり**`（実務の判断基準2つ以上＋具体的設計アクション）
- `**出典**`

In each article's `infographic_brief`, provide crisp, accurate fields consumed by `scripts/compose_daily_sheet.py`:
- `headline`: action-oriented Japanese verb phrase explaining *what changes* (18–30 chars recommended)
- `sublabel`: status/certainty pill text + short date (e.g. `国内調査・権限統制 1/1`)
- `subject`: concise 1-line subheadline
- `takeaway`: crisp bottom-banner / card summary
- `key_numbers`: 3 concise `項目名：数値・要点` strings (verified facts only)
- `caveat` (optional): boundary/disclaimer text for `cinematic-lab`
- `archetype` (optional): `glass-infra` | `architectural-story` | `photo-overlay` | `cinematic-lab` | `glass-infra-warm` (defaults cycle across all 5 in order)

### Step 3: Generate ONE Zero-Text 2×3 AI Artwork Sheet (STRICTLY 1 `generate_image` Call)
Call `generate_image` **EXACTLY ONCE** for the entire day (`AspectRatio: "4:3"`), passing these 3 style references in `ImagePaths`:
- `.agents/skills/ai-morning-news/references/ref-1-3d-glass-infra.jpg`
- `.agents/skills/ai-morning-news/references/ref-3-cinematic-lab-3d.jpg`
- `.agents/skills/ai-morning-news/references/ref-4-3d-architectural-story.jpg`

*(Note: Never pass text-heavy prompts or ask the AI to draw Japanese text inside the grid — that guarantees 0% kanji garbling and 0 retries.)*

**Prompt Blueprint (adapt Panel 1–5 scenes to the 5 selected articles):**
```text
Create a strict 2 columns x 3 rows contact sheet grid (6 equal landscape panels) separated ONLY by thin crisp solid #000000 black horizontal and vertical divider lines (no outer margins, no rounded frames, no drop shadows). ABSOLUTELY ZERO TEXT, NO letters, NO numbers, NO Japanese characters, NO English words, NO labels, NO icons with text, NO watermarks, NO speech bubbles, NO UI text anywhere in any panel. Pure visual 3D/photorealistic editorial artwork matching the craft, lighting, and spatial depth of the reference images. Leave generous clean breathing room along the top 20% and bottom 18% of every panel for later typography overlay.
- Top-Left (Panel 1, glass-infra style): [Isometric 3D translucent frosted-glass hub, glowing cyan/emerald optical conduits in sunlit glass atrium, representing Article 1]
- Top-Right (Panel 2, architectural-story style): [Sunlit modern glass architectural interior, 3D robot/human metaphor and glowing translucent security gate, representing Article 2]
- Middle-Left (Panel 3, photo-overlay style): [Vivid full-bleed photorealistic real-world editorial scene with main subject framed on the left 40% and soft bokeh depth on the right 60%, representing Article 3]
- Middle-Right (Panel 4, cinematic-lab style): [Dramatic cinematic 3D research lab, luminous violet/indigo glowing hero centerpiece in left foreground, atmospheric lighting, representing Article 4]
- Bottom-Left (Panel 5, glass-infra-warm style): [Warm sunlit ivory, navy, and gold isometric 3D glass institutional/enterprise hub with glowing amber conduits, representing Article 5]
- Bottom-Right (Panel 6, unused filler): Clean solid matte dark navy #0b1424 gradient panel with nothing inside.
```

### Step 4: Slice, Composite (`0` Credits) & Visually Inspect All 5 WebP Images
1. Run the deterministic slicer + Chromium glassmorphism compositor (Windows: `py -3`, Linux/cloud: `python3`):
   ```bash
   python3 scripts/compose_daily_sheet.py --sheet <generated_sheet_path> --articles <draft_dir>/today_articles.json --site-dir site --grid 2x3 --version <YYYYMMDD> --update-articles-json
   ```
   *(If you later need to regenerate only 1–4 missing images on a single `2x2` sheet, pass `--grid 2x2 --article-ids id1,id2,id3 --version <YYYYMMDD>r2`.)*
2. Inspect all 5 generated `site/images/<article_id>.webp` images at high resolution with `view_file` / `read_file`:
   - Check that **zero black divider lines or neighbor-panel bleed** remain on any edge.
   - Check that the 3D/photorealistic artwork shines clearly through the frosted glassmorphism overlays with crisp contrast, readable at `390px` smartphone width.
   - Check Japanese wrapping, line breaks, and accuracy of every number/fact.
3. If ANY headline, number, card wording, or archetype choice needs refinement, edit `infographic_brief` in `<draft_dir>/today_articles.json` and re-run `scripts/compose_daily_sheet.py` (**0 extra AI credits!**).

### Step 5: Generate `quiz2`, `learning` & `Discussion 6` Opening Data
For all 5 new articles, keeping existing entries intact:
1. **`site/quiz-data.js`**: Add 2 questions per article (Q1 mechanism/causality, Q2 SI/AI practical judgment; 4 options each; all 4 `optionReasons`; varied `correct` index `0..3`; `revision` 16-hex hash; `article_sha256` matching `reader_markdown`). Use `"AIエージェント"` consistently.
2. **`site/learning-data.js`**: Classify each article into one of the 8 existing `topics` and valid `roles`, adding `short_title`, `stage`, `source_date`, `date_kind`, `event_key`, and `follows` (`[]` unless directly following an earlier reported event).
3. **`site/feeds/editorial-openings.json`**: Pre-generate 6 opening impressions per article in exact order (`synline`, `varen`, `reflow`, `sivarc`, `carvia`, `polara`) matching `site/editorial/VOICE_SPEC.md` (plain Japanese, Sivarc/Polara natural veteran speech, others soft polite speech, Reflow `🔎`/`📎` and Carvia `🌱`/`✨` never at start of sentence, `link` strictly from article source URLs or `null`).

### Step 6: Atomic Feed Update, Integrity Check & Git Push / PR
1. Write the 4 daily draft JSON files (`today_articles.json`, `quiz_entries.json`, `learning_entries.json`, `openings_entries.json`) into a scratch directory, ensure `compose_daily_sheet.py` already wrote all 5 `site/images/<id>.webp` with `infographic_status: "ai_sheet_composited"`, then run:
   - `python3 scripts/apply_daily_update.py --input-dir <draft_dir>`
   - *(On same-day image replacement, add `--cache-suffix r2` so `service-worker.js` `CACHE` bumps cleanly.)*
   - *(Do NOT pass `--generate-fallback-images` / `--allow-emergency-fallback` in normal runs — `apply_daily_update.py` enforces `>= 15KB` real AI-backed WebPs.)*
2. Run `python3 scripts/check_site.py` and verify exit code `0`.
3. Stage and commit `site/` as **separate single commands** (never chained):
   - `git add site/`
   - `git commit -m "chore: publish YYYY-MM-DD AI morning news"`
   - `git push origin main`
4. **Remote Agent `HTTP 403` Push Fallback & Autonomous PR Merge**: If direct `git push origin main` is blocked by sandbox policy (`HTTP 403`), do NOT ask the user to run `git push` on their local PC (the commit only exists inside the cloud VM). Instead run as separate commands:
   - `git checkout -b publish/YYYY-MM-DD`
   - `git push -u origin publish/YYYY-MM-DD`
   - `gh pr create --base main --head publish/YYYY-MM-DD --title "chore: publish YYYY-MM-DD AI morning news" --body "..."`
     *(If `gh pr create` returns `HTTP 403` due to read-only GraphQL egress, fall back to REST: `gh api -X POST repos/{owner}/{repo}/pulls -f title="..." -f body="..." -f head=publish/YYYY-MM-DD -f base=main --jq .html_url`.)*
   - Immediately merge the PR yourself:
     `gh pr merge <PR_NUMBER> --merge --delete-branch`
     *(If `gh pr merge` returns `HTTP 403` due to read-only GraphQL egress, fall back to REST: `gh api -X PUT repos/{owner}/{repo}/pulls/<PR_NUMBER>/merge -f merge_method=merge` and delete the temporary branch via `gh api -X DELETE repos/{owner}/{repo}/git/refs/heads/publish/YYYY-MM-DD`.)*
   - Verify the merge with `gh pr view <PR_NUMBER> --json state,mergedAt,url` and verify GitHub Pages deployment with `gh run list --workflow deploy-pages.yml --limit 1`.
   - ONLY if **both** `gh pr merge` and REST `PUT .../merge` are blocked by sandbox policy (`HTTP 403`), leave the PR open and surface the PR URL artifact for the user (never attempt to bypass the policy).
