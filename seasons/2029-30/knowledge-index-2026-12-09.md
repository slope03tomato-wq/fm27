# 知識索引・データ品質チェック 2026-12-09

作成: 2026-12-09（低優先度バックグラウンド作業、知識蓄積・データ品質）
対象: 正本 `files/`（95ファイル）と GitHubミラー `github-export/fm27/`（52ファイル）。
方法: 全ファイルのSHA256照合（パス対応は内容一致で判定）。削除・復元・上書き・プッシュは行っていない。
本ファイルのミラー先: `seasons/2029-30/knowledge-index-2026-12-09.md`（このファイルのみ反映、プッシュ未実施）。

## 1. 差分の要点（files ↔ ミラー）

### 一致しているもの
- files 95件中 **50件がミラーに同一内容（SHA256一致）で存在**。テキスト資料（シート・台帳・スクリプト・HTML）はほぼ全て反映済み。
- 対応の型: 共通文書→`common/`（FORMAT / ROUTINE / overnight-routine / small-tasks-procedures / work-time-estimates / football-analysis-perspectives、templates/football-language・game-model-template・postmatch-presentation-template）、シーズン文書→`seasons/2029-30/`（matches / meetings / teams / templates/game-model系 / 2d系 / data台帳）。

### 未反映（要判断は1件のみ）
| 件 | 内容 | 判定 |
|---|---|---|
| `matches/2029-10-27-sendai/prematch-script.md`（6,868B、2026-12-09 02:44更新） | 仙台戦試合前プレゼン台本（未提出・未承認と明記） | **唯一のテキスト未反映**。提出・承認のタイミングでミラー反映＋プッシュ判断 |
| PNG 38件（約44.6MB、`data/2029-30/images/2029-10-27-sendai/` 配下: 選手データ26・対戦記録4・直近試合4・チームスタッツ2・直近成績1・予想布陣1） | 仙台戦スカウティング画像。MANIFEST.csvのみミラー済み | バイナリはGitHub対象外＝意図通り。ローカルが正 |
| PDF 2件（浦和戦 postmatch-presentation.pdf / 同play-model版） | 生成物 | 対象外＝意図通り。生成スクリプト（make-postmatch-presentation-play-model.py）はミラー済み |
| `.fmlens` 1件（浦和戦） | 生データ | 対象外＝意図通り |
| Otter transcript JSON 2件（`data/2029-30/otter/` と `matches/2029-10-24-urawa/`、内容は同一） | 音声メモ書き起こし | ミラー未反映＋**files内で二重保管**。どちらを正にするか要判断（テキストなのでプッシュ自体は可能） |
| `__pycache__/build_cross_ledger.cpython-312.pyc` | Pythonキャッシュ | 対象外。files側に残す必要も薄い（削除は承認後） |

### ミラー側だけにあるもの・不一致
- `seasons/2029-30/templates/football-language.md`（291B）は移転案内スタブ（正本は `common/templates/football-language.md`）。意図通りで問題なし。
- `templates/game-model-template.md` がミラーに2か所（`common/templates/` と `seasons/2029-30/templates/`、内容同一）。FORMAT.mdの対応表は common のみ記載。**二重管理の芽**なので、どちらか一方に寄せるか要判断。
- パス対応の不統一: 仙台画像MANIFESTは `seasons/2029-30/data/2029-30/images/...`（シーズン名が二重）、クロス台帳・スタッツ台帳は `seasons/2029-30/data/cross-ledger/` 等（二重なし）。次回データ追加時にどちらへ寄せるか決めると探しやすい。
- 空フォルダ: `files/assets/`、`files/matches/2029-10-24-urawa/.src/`（中身はdeleted側のみ。下記参照）。

### deleted側にのみ存在するもの（復元未決定・今回は触れていない）
`your_files/deleted-goal-files/fm27-tactics-and-recruitment/` に291件・約94.5MB。内訳: 2D分析プレゼン一式111件、data 98件、assets 33件、teams 13件、matches 11件、templates 6件、meetings 6件、team-icons 6件、単独7件。
現行filesから見た影響が大きいもの:
- **12チームシート＋INDEX**（`teams/` 13件。現行filesは `teams/mynavi-sendai.md` のみ。しかもdeleted側の仙台シートは旧版11,391B、現行は16,812Bで別物）。自チームシート `own-team-sheet.md`（24,374B、ノジマシート83,143Bもdeleted側）もここにのみ存在。
- **FORMAT.md等が参照するが現行filesに無い文書10リンク**: `templates/agent-roster.md` / `presentation-template.md` / `report-template.md` / `match-sheet-template.md` / `team-sheet-template.md` / `match-routine-template.md` / `assets/README.md` / `assets/animation-format.md`（FORMAT・overnight-routine・small-tasks-proceduresから参照）。**現行の正本インデックスから辿れない状態**。
- 選手能力値CSV 10件（`data/2029-30/csv/`）、fmlens過去8試合分＋集計シート群（deep2d / fourphase / pdca / wide2d 等）、MANIFEST.csv類、mod-watch、会議録6件（12-08の昼・試行・シーズン等）。
- これらは「消えた」のではなくdeleted側に保全されている。復元するか、参照リンク側を直すかは未決定のまま（勝手に復元しない方針を維持）。

## 2. 直近追加資料の索引（どこに何があるか・次に使う場面）

### 原則・定義の正本（まずここ）
| 資料 | 場所 | 何があるか | 次に使う場面 |
|---|---|---|---|
| ゲームモデル（プレーモデル、仮バージョン） | `files/templates/game-model.md` | 選手判断の原則のみ。アイデンティティ「賢い規律で、個人はさらに輝く」、4局面の原則。分析・判定は書かない | 戦術提案・試合前作戦の根拠。原則改訂候補が出たとき |
| サッカー言語（定義の正） | `files/templates/football-language.md` → ミラー `common/templates/` | 一般用語＋数値条件の辞書。造語禁止、高さ・パス距離の境界、5レーン等 | 新語・定義の確認。資料作成時の用語チェック |
| ゲームモデル分析シート | `files/templates/game-model-analysis.md` | 分析の観点・運用・対抗仮説の正本（原則・定義・判定は再掲しない） | 分析を始める前の参照順序確認 |
| ゲームモデル検証シート | `files/templates/game-model-verification.md` | 原則IDごとの検証数値・主/悪化指標・判定（支持/保留/格下げ/棄却） | 試合後の判定、原則の状態更新 |
| ゲームモデル・テンプレート | `files/templates/game-model-template.md` | 記入骨格＋作成ルール | シーズン更新・作り直し時 |
| 統合フォーマット（入口） | `files/FORMAT.md` | 正本インデックス＋精査記録。ただし参照先の一部はdeleted側のみ（上記） | 資料の置き場所・担当・構成に迷ったとき |
| サッカー分析の観点 | `files/football-analysis-perspectives.md` | 4局面の見方、考察の順番（第6節が正本） | 2D分析・仮説立案の手順確認 |
| 小さな作業の手順書 | `files/small-tasks-procedures.md` | 取得→分類→保管→削除、GitHubまとめプッシュ、承認の束ね方 | OneDrive取り込み・プッシュ等の定型作業 |
| 試合後プレゼン・テンプレート | `files/templates/postmatch-presentation-template.md` | 目的4つ（現象／予想との整合／検証成果／仮説） | 試合後資料の作成時 |
| 作業時間の目安 | `files/work-time-estimates.md` | 実測ベースの所要時間 | 依頼時に目安を先に示すとき |
| ルーティン類 | `files/ROUTINE.md` / `files/overnight-routine.md` | 1試合の回し方、夜間ミーティング運用 | 日次・夜間の進行確認 |

### 台帳（数値の正）
| 資料 | 場所 | 何があるか | 次に使う場面 |
|---|---|---|---|
| クロス判定台帳 | `files/data/2029-30/cross-ledger/`（summary.md / cross-ledger.csv 407本・9試合 / ambiguous 46本 / labels.csv は空 / build_cross_ledger.py） | 上げる瞬間の状況で判定、コーナー別集計、FM実数430本との照合（94.7%明細化） | クロス検証、仙台戦の相手クロス対策、質の低いクロスの切り分け。labels.csvに確認待ち46本の判定を入れるのが次作業 |
| 試合スタッツ台帳 | `files/data/2029-30/match-stats-ledger/`（README / match-stats.csv 11試合） | 試合1行の合計。確認済み1・部分確認1・詳細未確認9 | 試合追加時に1行追加。未確認9試合の照合が残作業 |
| 仙台画像MANIFEST | `files/data/2029-30/images/2029-10-27-sendai/MANIFEST.csv` | 画像38枚の目録（画像本体はローカルのみ） | 仙台シート更新・再スカウティング時 |

### 直近の分析（2026-12-08夜〜12-09）
| 資料 | 場所 | 何があるか | 次に使う場面 |
|---|---|---|---|
| 2D白紙分析 | `files/2d-fresh-eyes-2026-12-09.md` | 過去結論を読まず8試合生データから3担当独立分析。統括ピックアップ仮説10件（煮込み型保持、Kitahara側、左からファーポスト等） | 次の検証テーマ選定。既存結論との突き合わせ |
| バックグラウンド2D分析 | `files/2d-background-analysis-2026-12-09.md` | 既存18課題を原則IDへ再配置、優先解決策3件（試すのは1試合1つ） | 仙台戦の相手指示・検証ポイント決定 |
| 2D課題→検証→解決策 | `files/2d-issues-verification-solutions-2029-30.md` | 課題18件の蓄積台帳 | 課題の追加・状態更新 |
| 浦和戦 fmlens未集計集計 | `files/matches/2029-10-24-urawa/fmlens-unaggregated-analysis.md`（+.py / .json） | 全フレーム復元、新レーン境界での到達・喪失等。既存解析との一致検証済み | 他試合へ同じ集計を広げる雛形。定義の参照 |
| 浦和戦 試合後台本（プレーモデル版） | `files/matches/2029-10-24-urawa/postmatch-script-play-model.md`（生成スクリプト・PDF付き） | ゲームモデル→戦略→検証の順の新型台本 | 次の試合後資料の型 |
| 浦和戦 その他 | `files/matches/2029-10-24-urawa/`（match-sheet / hypothesis-bank / verification-framework / voice-memos / fmlens-analysis / cross-bias-and-european-trends / play-model-reanalysis / data-ledger / lili-goal-animation.html） | 仮説・検証枠組み・音声メモ・クロス偏重と欧州トレンド | 仮説の再利用、検証設計 |
| 仙台戦 試合シート＋提案 | `files/matches/2029-10-27-sendai/`（match-sheet / proposal-reasoning-and-animation / proposal-animations*.html / generator.py） | 提案候補3案のアニメーション付き | 仙台戦の作戦決定 |
| 仙台戦 試合前台本 | `files/matches/2029-10-27-sendai/prematch-script.md` | 未提出・未承認。ミラー未反映（上記） | 提出タイミングでプレゼン化 |
| 仙台チームシート | `files/teams/mynavi-sendai.md` | 相手知識の正本（現行唯一のチームシート） | 対戦時・シーズン節目の更新 |
| 会議・決定記録 | `files/meetings/2026-12-08.md` / `2026-12-09-morning-decisions.md` | 夜間議事録と朝の決定 | 決定経緯の確認 |

## 3. 承認事項（判断が必要なもの）
1. **プッシュ**: 本索引ファイル（ミラー反映済み・未プッシュ）と、提出が決まれば仙台戦 `prematch-script.md` を、次回まとめプッシュに含めるか。
2. **deleted側の扱い**: 12チームシート・自チームシート・能力値CSV・fmlens集計群・テンプレート6件・assets一式（291件）を (a) 現行filesへ復元、(b) 一部だけ復元、(c) deleted側保全のまま参照リンクを直す、のどれにするか。特にFORMAT.mdの参照切れ10リンクは (a)/(b) か (c) のどちらかで解消したい。
3. **二重保管の整理**: Otter transcript JSON（files内2か所・ミラー未反映）の正をどちらにするか。game-model-template のミラー2か所をどちらに寄せるか。
4. **パス対応の統一**: ミラー内 `data/2029-30/` 二重表記（MANIFEST）と二重なし（台帳類）のどちらへ寄せるか（既存分を動かす場合はプッシュ時の削除・移動承認とセット）。
5. **掃除**: `__pycache__` と空フォルダ2件の削除可否（低優先、まとめてでよい）。
