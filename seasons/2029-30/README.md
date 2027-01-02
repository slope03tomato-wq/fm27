# 2029-30シーズン（ノジマステラ）

今季の分析・シート・データの置き場。リポジトリ全体の地図は [../../README.md](../../README.md)、
構造と正本の所在のマスター索引は [../../INDEX.md](../../INDEX.md)。

2026-12-15の整理で、直下に平置きされていた測定・記録を `analysis/` と `records/` へ分けた。
直下に残るのは玄関の正本と共有部品だけ。

## まず見るもの

| もの | ファイル |
|---|---|
| 未解決の課題一覧（表1つ） | [unresolved-items-2026-12-09.md](unresolved-items-2026-12-09.md) |
| 保留中の項目 | [on-hold-sheet-2026-12-12.md](on-hold-sheet-2026-12-12.md) |
| 項目ごとの詳しい検証レポート | [unresolved-reports-2026-12-10/](unresolved-reports-2026-12-10/) |
| データの索引（すぐ考察を出せる置き場） | [analysis-data-index.md](analysis-data-index.md) |
| 定点観測と測定の順番 | [fixed-observation-backlog-2026-12-11.md](fixed-observation-backlog-2026-12-11.md) |
| 戦術指示の候補 | [tactical-instruction-candidates.md](tactical-instruction-candidates.md) |
| スタッツの信頼できる時間の表 | [stats-reliability-table-2026-12-11.md](stats-reliability-table-2026-12-11.md) |
| 経験値とスキルの蓄積 | [../../common/templates/knowledge-sheet.md](../../common/templates/knowledge-sheet.md)（機械可読版は直下の experience-stock.json） |

## フォルダ

| フォルダ | 中身 |
|---|---|
| [analysis/](analysis/) | 項目・テーマ別の測定一式。同名の md（報告）／py（集計）／json（明細）／html がセット。図は同名の `*-visuals/` フォルダ（同じ analysis/ の中） |
| [records/](records/) | ルーティンと運用の実施記録。`night-`＝夜、`daytime-`＝昼、`nightly-`＝夜の再検証。承認束・実行記録・取り込み記録もここ |
| [teams/](teams/) | WEリーグ12チームのシート（自チーム含む）。索引は [teams/INDEX.md](teams/INDEX.md) |
| [matches/](matches/) | 試合ごとのフォルダ（試合シート、試合前プレゼン、試合後集計） |
| [data/](data/) | 元データ（CSV、画像、マニフェスト） |
| [meetings/](meetings/) | 参謀会議の議事録 |
| [templates/](templates/) | 今季のゲームモデル文書3件（game-model.md、game-model-analysis.md、game-model-verification.md）と、サッカー言語の移転案内スタブ。**テンプレートそのものは [../../common/templates/](../../common/templates/) に一本化済み**で、ここには置かない |
| [unresolved-reports-2026-12-10/](unresolved-reports-2026-12-10/) | 未解決項目ごとの検証レポート（正本は各レポート。図は同フォルダの visuals/） |
| [voronoi-all-matches/](voronoi-all-matches/) | ボロノイ図の全試合集計（集計スクリプト、試合別の明細フォルダ stats／deep／third、台帳 plan-and-ledger-2026-12-13.md） |
| [q147-logs/](q147-logs/) | Q-147再実行ログ12件（検算証跡） |
| [fm27-2d-analysis-presentation/](fm27-2d-analysis-presentation/) | 2D分析プレゼンの台本と生成物 |
| `team-icons/` | チームアイコンの生成記録の置き場（画像本体はローカル正本で、GitHubには載せていない） |

## 直下に残るもの（玄関の正本と共有部品）

- 未解決シート／保留シート／analysis-data-index（項目→明細の索引）
- fixed-observation-backlog（定点観測の台帳）、tactical-instruction-candidates（戦術候補）
- stats-reliability-table 一式（表と生成物）、experience-stock 一式（経験値の機械可読版と生成・検索スクリプト）
- fmlens_metrics.py／fmlens_metadata.py（集計の共有ライブラリ。集計スクリプトが参照する物差し）
- match-routine-template.md、knowledge-index-2026-12-09.md、unresolved-priority-order-2026-12-12.md、large-json-transfer-2026-12-12.md

## analysis/ の中での探し方（名前の頭で引く）

| 頭文字・名前 | テーマ |
|---|---|
| `t12-` | T-12 GKの配球（距離帯、受け手、50m以上の中央、成功と失敗の理由） |
| `t20-` | T-20 エリアへの入り方（手前線とサイド線、走って前向き、起点側の分母） |
| `t04-`、`t07-`、`t10-` など | T番号の項目の測定（他のT番号もこの形で引く） |
| `f05-`、`f13-`、`f14-` など | F番号の項目の測定 |
| `phenomenon-` | 未解決項目の旧称で作られた集計・図。現行の F／T 番号との対応は [unresolved-reports-2026-12-10/](unresolved-reports-2026-12-10/) と未解決一覧から引く |
| `cross-`、`completed-cross-` | クロス（蹴ったレーン別、完了の条件） |
| `recheck-`、`press-`、`gk-` など | テーマ別の再検証・集計（頭の英語がテーマそのもの） |
| `*-visuals/` | 集計・分析の図の置き場。親の集計ファイルと頭の名前が同じフォルダを探す（例: `analysis/long-possession-visuals/`、`analysis/phenomenon-02-visuals/`） |
| `angle-recheck-2026-12-10/` | 角度・左右の再検証（2026-12-10、F-05／T-06の角度集計スクリプトと明細）の記録 |

迷ったら [analysis-data-index.md](analysis-data-index.md) が項目番号から明細へ引ける正本の索引。
置き場の規則は [../../common/REPO-RULES.md](../../common/REPO-RULES.md)、機械判定は `common/tools/repo-check.py` が正本（旧 push_plan.py は records/2027-01/ に記録として保存）。
