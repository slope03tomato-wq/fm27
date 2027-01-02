# INDEX — fm27 マスター索引（AIが最初に読む1枚）

最終更新: 2026-12-15（リポジトリ整理で新設）。機械可読版は [index.json](index.json)。
人間向けの入口は [README.md](README.md)。この INDEX は「全体の構造と正本の所在」を1枚で把握するための索引で、分析の中身そのものは書かない。

## このリポジトリは何か

Football Manager 27 でノジマステラ神奈川相模原（WEリーグ）を率いるための、分析・資料・データの集約先。正本はローカル（Muse のワークスペース `files/`）にあり、このGitHubは集約と閲覧用。数値や判定の正本は各資料側にあり、INDEXと食い違ったら資料側が勝つ。

## フォルダ構造と役割

| フォルダ | 役割 |
|---|---|
| `common/` | シーズンをまたぐ共通資料。運用ルール（ROUTINE、FORMAT）、テンプレート、技術マップ、ツール、運用台帳 |
| `common/templates/` | **テンプレートと参謀シートの唯一の置き場**。共通サッカー言語、ゲームモデルの雛形、各シート雛形、エージェント別やり方シート、ナレッジシート、読み込み分類表 |
| `common/tools/` | fmlens リプレイ等の共通ツール |
| `common/continuous-background/` | バックグラウンド運用の台帳と道具（キュー、大きなJSON復元） |
| `seasons/2029-30/` | 2029-30シーズンの全資料。直下は玄関の正本だけ（下記） |
| `seasons/2029-30/analysis/` | 項目・テーマ別の測定一式（同名の md／py／json／html／b64 のセット）と図フォルダ `*-visuals/` |
| `seasons/2029-30/records/` | ルーティンと運用の実施記録（`night-*`／`daytime-*`／`nightly-*`、承認束、実行記録、取り込み記録） |
| `seasons/2029-30/teams/` | WEリーグ12チームのシート（索引は同フォルダの INDEX.md） |
| `seasons/2029-30/matches/` | 試合ごとのフォルダ（試合シート、試合前・試合後の資料） |
| `seasons/2029-30/data/` | 元データ（CSV、画像、.fmlens のマニフェスト） |
| `seasons/2029-30/meetings/` | 参謀会議の議事録 |
| `seasons/2029-30/game-model/` | 今季のゲームモデル文書3件と、サッカー言語の移転案内スタブだけ（テンプレート本体は common 側） |
| `seasons/2029-30/unresolved-reports-2026-12-10/` | 未解決項目ごとの詳しい検証レポート |
| `seasons/2029-30/voronoi-all-matches/` | ボロノイ集計一式 |
| `seasons/2029-30/q147-logs/` | Q-147再実行ログ（検算証跡） |
| `archive/` | 削除・統合済みファイルの保管。普段は読まない |

## 正本ファイルの一覧（まず迷ったらここ）

| 知りたいこと | 正本 |
|---|---|
| 今の課題一覧 | `seasons/2029-30/records/2026-12/unresolved-items-2026-12-09.md`（表1つ） |
| 保留中の項目 | `seasons/2029-30/records/2026-12/on-hold-sheet-2026-12-12.md` |
| 項目ごとの詳しい検証 | `seasons/2029-30/unresolved-reports-2026-12-10/` の各レポート |
| 項目→明細データの索引 | `seasons/2029-30/analysis-data-index.md`（機械可読版 `.json`） |
| ゲームモデル | `seasons/2029-30/game-model/game-model.md`（＋game-model-analysis／game-model-verification） |
| 共通サッカー言語・用語 | `common/templates/football-language.md`、用語集 `common/templates/football-language-terms.md`（`.json` がAI正本） |
| サッカー技術マップ | `common/football-technique-map/` |
| 集計の定義・物差し | `common/FORMAT.md`（第9節）と `seasons/2029-30/fmlens_metrics.py`（共有実装） |
| 運用ルーティン | `common/ROUTINE.md` |
| 参謀編成とやり方シート | `common/templates/agent-roster.md`、各担当シート（noel／claude／miel／rutil／lili-sheet.md） |
| 経験値とスキル（ナレッジ） | `common/templates/knowledge-sheet.md`、機械可読版 `seasons/2029-30/experience-stock.json` |
| 読み込み分類（誰が何を読むか） | `common/templates/context-loading-map.md` |
| 作業の進め方（7段階ループ） | `common/templates/work-loop-7steps.md` |
| 推論の流れ（候補→本体→解決→保管→想起） | 推論ループパッケージ（fm27-inference-loop-package、半期ごとに作成）の docs/03-inference-loop.md・docs/06-transition-rules.md、候補の置き場 `seasons/2029-30/inference-candidates.md` |
| 推論の精度（判定表・支持度語彙・較正） | 推論ループパッケージ（fm27-inference-loop-package、半期ごとに作成）の docs/06-transition-rules.md、較正台帳 `seasons/2029-30/inference-calibration.md` |
| 成果物の成立条件（ゲート） | `common/templates/template-gates.md` |
| 戦術指示の候補 | `seasons/2029-30/tactical-instruction-candidates.md` |
| 定点観測の台帳 | `seasons/2029-30/records/2026-12/fixed-observation-backlog-2026-12-11.md` |
| スタッツの信頼できる時間 | `seasons/2029-30/stats-reliability-table-2026-12-11.md` |
| 大きなJSONの戻し方 | `seasons/2029-30/records/2026-12/large-json-transfer-2026-12-12.md` と `common/continuous-background/large-json-restore.py` |
| 配置規則（どこへ置くかの機械判定） | `common/REPO-RULES.md`（旧 push_plan.py は seasons/2029-30/records/2027-01/ へ記録として移行） |
| 作業キュー | `common/continuous-background/queue.json`（操作は queue.py） |

## 索引どうしの役割分担

- **INDEX（このファイル／index.json）**: リポジトリ全体の入口。構造と正本の所在だけ。
- **analysis-data-index**: 未解決項目の番号から、明細データ（集計ファイル）へ引く索引。
- **knowledge-sheet**: 経験値（未検証の記憶）と再利用できるスキルの蓄積。ルールではない。
- **context-loading-map**: 作業ごとに誰がどの文書を読むかの分類（A／B／C／D）。
- **各フォルダの README／INDEX**: そのフォルダの中だけの歩き方（ルートREADME、seasons README、teams/INDEX 等）。

## 命名規則（要点）

- 測定・記録のファイルは `テーマ-YYYY-MM-DD.拡張子` が基本。同名で md（報告）／py（集計）／json（明細）／html（閲覧用）がセットになる。
- 未解決項目の番号は F＝サッカー一般、T＝ノジマ固有。旧U番号は併記する。
- ルーティンの実施記録は接頭辞で分かる: `night-`（夜）／`daytime-`（昼）／`nightly-`（夜の再検証）。
- 日付は作成・実施の日。90分表記など表記の決めごとは `common/FORMAT.md` とサッカー言語シートが正本。

## 配置規則（どこに何を置くか）

機械判定の正本は `common/REPO-RULES.md`＋`common/tools/repo-check.py`（旧 push_plan.py は記録として seasons/2029-30/records/2027-01/ に保存）。要点だけ書くと:

- テンプレート類は `common/templates/` のみ。シーズン側に複製を作らない。
- シーズンの新しい測定一式は `seasons/<シーズン>/analysis/` へ、実施記録は `records/` へ。
- 玄関の正本（未解決シート等の据え置きリスト）は REPO-RULES.md 付表Aが正本。据え置き以外を直下に増やさない。
- 大きな明細JSONは gzip→base64 の `.json.gz.b64` で収載し、原典はローカル正本。画像・PDF・mp4・.fmlens 等のバイナリもローカル正本（GitHubには載せない）。
- 統合済み・旧版の文書は消さずに `archive/` へ移す。削除は「他と完全一致の重複」など理由が1件ずつ書ける場合だけ。

## 索引の更新手順

1. 新しいファイルを作ったら、まず REPO-RULES.md の分類で置き場が決まる（迷ったら未分類として承認束で決める。推測で置かない）。
2. 玄関の正本・フォルダ構成・命名規則に触る変更をしたら、この INDEX.md と index.json も同じ変更で更新する。
3. 項目の明細が増えたら analysis-data-index へ登録する（INDEX には登録しない。役割分担どおり）。
4. 整理や移動をしたら、リンクの機械修正と検証（リンク切れ・件数・ハッシュ照合）を必ずセットで行い、記録を残す。

## 容量の目安（2026-12-15実測）

- この INDEX.md は約6KB、index.json は約10KB。毎回最初にこの2枚（約16KB）を読むだけで、構造と正本の所在が把握できる。
- 従来は README 2枚＋各索引をその都度探して読む形で、全体像の把握に複数ファイルの行き来が必要だった。用語集（約400KB）や analysis-data-index 本体（約172KB）は「最初に読むもの」ではなく、必要な項目だけ引くものとして役割を分けた。

配置規則の正本: [common/REPO-RULES.md](common/REPO-RULES.md)
