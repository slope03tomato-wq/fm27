# 2029-30シーズン（ノジマステラ）

今季の分析・シート・データの置き場。直下に分析ファイルが日付つきで平置きされているので、
この索引から目的別に引く。リポジトリ全体の地図は [../../README.md](../../README.md)。

## まず見るもの

| もの | ファイル |
|---|---|
| 未解決の課題一覧（表1つ） | [unresolved-items-2026-12-09.md](unresolved-items-2026-12-09.md) |
| 項目ごとの詳しい検証レポート | [unresolved-reports-2026-12-10/](unresolved-reports-2026-12-10/) |
| データの索引（すぐ考察を出せる置き場） | [analysis-data-index.md](analysis-data-index.md) |
| 定点観測と測定の順番 | [fixed-observation-backlog-2026-12-11.md](fixed-observation-backlog-2026-12-11.md) |
| 戦術指示の候補 | [tactical-instruction-candidates.md](tactical-instruction-candidates.md) |
| スタッツの信頼できる時間の表 | [stats-reliability-table-2026-12-11.md](stats-reliability-table-2026-12-11.md) |

## フォルダ

| フォルダ | 中身 |
|---|---|
| [teams/](teams/) | WEリーグ12チームのシート（自チーム含む） |
| [matches/](matches/) | 試合ごとのフォルダ（試合シート、試合前プレゼン、試合後集計） |
| [data/](data/) | 元データ（CSV、画像、マニフェスト） |
| [meetings/](meetings/) | 参謀会議の議事録 |
| [templates/](templates/) | 今季のゲームモデル文書3件（game-model.md、game-model-analysis.md、game-model-verification.md）。**テンプレートそのものは [../../common/templates/](../../common/templates/) に一本化済み**で、ここには置かない |
| [fm27-2d-analysis-presentation/](fm27-2d-analysis-presentation/) | 2D分析プレゼンの台本と生成物 |
| `*-visuals/`（各集計と同名） | 集計・分析の図の置き場。親の集計ファイルと頭の名前が同じフォルダを探す（例: `long-possession-visuals/`、`press-and-corner-visuals/`、`phenomenon-02-visuals/`〜`phenomenon-10-visuals/`） |
| [voronoi-all-matches/](voronoi-all-matches/) | ボロノイ図の全試合集計（集計スクリプト、試合別の明細フォルダ stats／deep／third、台帳 plan-and-ledger-2026-12-13.md） |
| [angle-recheck-2026-12-10/](angle-recheck-2026-12-10/) | 角度・左右の再検証（2026-12-10、F-05／T-06の角度集計スクリプトと明細）の記録 |
| `team-icons/` | チームアイコンの生成記録の置き場（画像本体はローカル正本で、GitHubには載せていない） |

## 直下の分析ファイルの探し方（名前の頭で引く）

| 頭文字・名前 | テーマ |
|---|---|
| `t12-` | T-12 GKの配球（距離帯、受け手、50m以上の中央、成功と失敗の理由） |
| `t20-` | T-20 エリアへの入り方（手前線とサイド線、走って前向き、起点側の分母） |
| `t04-`、`t07-`、`t10-` など | T番号の項目の測定（`t12-`、`t20-` 以外の T番号もこの形で引く） |
| `phenomenon-` | 未解決項目の旧称で作られた集計・図。現行の F／T 番号との対応と項目の現行状態は [unresolved-reports-2026-12-10/](unresolved-reports-2026-12-10/) と未解決一覧から引く |
| `cross-`、`completed-cross-` | クロス（蹴ったレーン別、完了の条件） |
| `f05-`、`f13-`、`f14-` など | F番号の項目の測定 |
| `night-` | 夜ルーティンの実施記録と横断スキャン |
| `daytime-` | 昼ルーティンの実施記録と横断スキャン |
| `recheck-`、`press-`、`gk-` など | テーマ別の再検証・集計（頭の英語がテーマそのもの） |
| `approval-bundle-` | 承認束（朝・夕の報告と承認の一式） |
| `large-json-transfer-` | 大きなJSON明細の置き方（gzip＋base64）と戻し方。同名の `.json` と `.json.gz.b64` が並んでいるものは転送用の複製で、明細は1つとして数える（二重に数えない） |
| `file-structure-inventory-` | ファイル構成の棚卸しと見直しの記録 |

迷ったら [analysis-data-index.md](analysis-data-index.md) が項目番号から明細へ引ける正本の索引。
