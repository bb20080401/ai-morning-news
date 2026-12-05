# AI Morning News (Gemini + GitHub Pages PWA)

ChatGPT 版から移行した、完全クラウド自動実行・定額/無料枠ベースの AI朝ニュース PWA です。

## 仕組み

1. **毎朝 06:15 JST（GitHub Actions: `.github/workflows/daily-ai-news.yml`）**
   - `scripts/collect_candidates.py` で Google News RSS から最大100件を収集（LLM不使用）
   - `scripts/generate_daily_news.py` が **Gemini API 無料枠** で：
     - 軽量モデル（`gemini-2.5-flash-lite` / `gemini-2.5-flash`）で既報除外＋候補選定
     - Google Search Grounding 付きで一次情報確認・記事執筆（`site/feeds/latest.json` 更新）
     - `scripts/render_fallback_infographic.py` で 1280×720 の日本語構造図 WebP を生成
   - GitHub Pages へ自動デプロイし、iPhone PWA に反映（PCが閉じていても動作）

2. **PC起動時の高品質画像差し替え（任意・Antigravity 定額枠）**
   - `python scripts/upgrade_images_helper.py` で `fallback_diagram` 状態の記事一覧と `infographic_brief` を取得し、Antigravity の `image-generator` で 11/20 型一体型インフォグラフィックを生成して差し替え・push できます。

## セットアップ（初回のみ）

1. Google AI Studio で `GEMINI_API_KEY`（無料枠）を取得
2. GitHub リポジトリ `bb20080401/ai-morning-news` の **Settings → Secrets and variables → Actions** に `GEMINI_API_KEY` を登録
3. 公開 URL（GitHub Pages）：`https://bb20080401.github.io/ai-morning-news/` を iPhone Safari で開き「ホーム画面に追加」
