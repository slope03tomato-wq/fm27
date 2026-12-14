# ファイル構成の棚卸しと見直し（2026-12-12）

> ユーザー指示（2026-12-12）: 「バックグラウンド作業の優先順位5の整理は、
> ファイル構成の見直しも行ってほしい。今色んなファイルがごちゃごちゃで、
> 自分がgithubいっても読みにくい。outputsのフォルダ内のテンプレートは
> 他のテンプレートのフォルダにまとめたりしてほしい。そして、フォルダの
> インデックス（トップページ）を更新しておいて」
>
> 優先順位5（各資料の整合確認）にファイル構成の見直しを含めることは、
> ROUTINE.md（優先順位の正本、2か所）、overnight-routine.md、
> continuous-background/routine-template.md（再生成して昼夜cron本文へ反映済み）、
> continuous-background/README.md へ反映済み。以後の続きはキュー Q-123。

## 1. 棚卸し（実測、2026-12-12）

### GitHub（slope03tomato-wq/fm27、main）のトップレベル

| フォルダ | 中身 | 件数（ミラー実測） |
|---|---|---|
| `common/` | シーズン不変の共通資料（ルーティン、FORMAT、テンプレート、技術マップ、共通アセット） | 65件 |
| `seasons/2029-30/` | 今季の分析・シート・データ。**直下に523件が平置き**で全体837件 | 837件 |
| `archive/` | 削除済みファイルの保管、二重管理の旧置き場 | 87件 |
| `outputs/` | `fm27-2d-analysis-script.md` 1件だけ（§3） | 1件 |
| ルート直下 | `README.md`（トップページ）、`commands.md` | 2件 |

### ローカル正本（files/）

- 直下にファイル638件・フォルダ34件（約409MB、バイナリ含む）。Markdownだけでも直下225件。
- 日付つき分析が「1集計=1束（.md/.py/.json/.png）」で増える構造なので、
  増えること自体は正常。読みにくさの主因は (a) テンプレートの二重配置、
  (b) 単独フォルダ `outputs/`、(c) トップページが実態に追いついていない、
  (d) シーズン直下の平置き523件に案内が無い、の4点。

## 2. テンプレートの実態と一本化

ローカル正本 `files/templates/` は15件で1か所に揃っている。GitHub側だけが
旧い分割配置のまま2か所に割れていた（内容は同一ファイルを機械照合済み）。

| 置き場所 | 件数 | 中身 |
|---|---|---|
| `common/templates/`（一本化先・正本） | 12件（リモート実測） | football-language一式5件、game-model-template、postmatch-presentation-template、agent-roster、match-sheet／presentation／report／team-sheet の各template |
| `seasons/2029-30/templates/` | 9件 | 上と同一内容の重複5件（agent-roster、match-sheet／presentation／report／team-sheet template）、移転案内スタブ1件（football-language.md 291B）、テンプレートでない今季のゲームモデル文書3件（game-model.md、game-model-analysis.md、game-model-verification.md） |

**決めた形（2026-12-12）**: テンプレート類は全て `common/templates/` に一本化する。
- 配置規則の正本 `continuous-background/push_plan.py` の規則5を一本化へ書き換え済み。
  次回プッシュで common 側に揃い、seasons側の重複5件は削除計画に載った
  （完全一致の機械確認つき。削除の実行は承認後）。
- ゲームモデル文書3件はテンプレートではないので一本化の対象外。
  参照が多数あるため当面は現位置に残し、置き場所の移動は承認束で扱う（§5）。

## 3. outputs/ の実態

- 中身は `fm27-2d-analysis-script.md` 1件だけ。
- 同じ台本は既に `seasons/2029-30/fm27-2d-analysis-presentation/fm27-2d-analysis-script.md`
  にあり、差分は冒頭の元データ参照の書き方1行だけ（GitHub表記かローカル表記か）。
  つまり outputs/ は単独フォルダ＋重複1件。
- フォルダを消すには重複ファイルの削除が要るため、削除承認の束に入れた（§5）。
  承認されれば outputs/ は消え、台本はプレゼンのフォルダに一本化される。

## 4. インデックス（トップページ）の更新

- リポジトリのトップページ `README.md` を全面更新した（2026-12-12、GitHubへ反映済み）。
  「まずここから読む」導線、フォルダ地図（common／seasons／archive、outputs は整理中と明記）、
  テンプレートは common/templates/ の1か所だけ、という案内にした。
  索引類（README）はもともとGitHub側が正本で、今回もGitHub側で直接更新した。
- `seasons/2029-30/README.md` は無かったので新規に作った（2026-12-12、GitHubへ反映済み）。
  今季フォルダ直下の平置き523件を、目的別（未解決・項目別レポート、データ索引、
  チーム・試合・データ・議事録、名前の頭文字での探し方）に引ける案内にした。

## 5. 承認が要る分（削除・移動）— 17:00の承認束へ

| # | 内容 | 推奨案 | 後回し |
|---|---|---|---|
| F-1 | GitHub `seasons/2029-30/templates/` の重複5件（agent-roster、match-sheet／presentation／report／team-sheet template）を削除する。common側が正本で内容は完全一致を機械確認済み | 削除する | 可 |
| F-2 | GitHub `outputs/fm27-2d-analysis-script.md` を削除し、outputs/ フォルダを消す。台本は seasons 側のプレゼンフォルダに同一物がある | 削除する | 可 |
| F-3 | GitHub `seasons/2029-30/templates/football-language.md`（291Bの移転案内スタブ）を削除するか残すか | 残す（旧リンクの受け皿として小さく無害） | 可 |
| F-4 | ゲームモデル文書3件（game-model.md 等）を seasons/2029-30/templates/ から seasons/2029-30/analysis/ 直下等へ移すか | 今回は移さない（参照の書き換え範囲が大きく、効果が小さい。索引で「テンプレートではない今季のモデル文書」と明記して読み分ける） | 可 |
| F-5 | 今回の変更一式（ROUTINE等の文言、push_plan規則、棚卸し資料）のGitHubプッシュ。README 2件は索引の更新として先に反映済み | 次回プッシュに含める（push_plan再集計: 21件・約14.6MB、うち統合HTML 14.06MB は従来どおり再生成運用で除外が前提） | 可 |

## 6. 残りの宿題（キュー Q-123、優先順位5）

- 削除承認（F-1／F-2）の実行と、実行後の参照照合（README・シーズン索引・資料内リンク）。
- シーズン直下の平置き523件は、当面は「動かさず索引で引く」形。サブフォルダへの
  大移動は参照の波及が大きいので、やるなら分析の種類ごとに段階的に、承認を取ってから。
- トップページとシーズン索引は、フォルダ構成が変わるたびに同じ作業で更新する。
