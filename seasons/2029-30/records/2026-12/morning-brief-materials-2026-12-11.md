# 06時連絡の骨格材料（2026-12-11夜・機械集計）

集計時点: 2026-12-12 05:00 JST。生成は `morning-brief-materials-2026-12-11.py`（05:00凍結後に再実行すれば数字が更新される）。承認束自体は触っていない。**決定C維持**（戦術設定変更の試行・採用はどの件にも含めていない。記録と検証のみ）。

## 0. 05:00以降に埋める空欄（この材料では埋めない）

- [ ] プッシュ最終再集計（`push_plan.py` 最終実行1回の件数・容量・分割・未分類）
- [ ] 使用量1行（06:00の `queue.py check` 1回。開始21%・天井28%・当日累計目標31%との判定）
- [ ] キュー完了件数・優先順位別実績の最終値と予測との差（下表を再実行で置き換える）
- [ ] 変更ファイル一覧と議事録照合、`work-time-estimates.md` への今夜分の記録

## 1. 今夜の完了件数

- **今夜（2026-12-11 22:00 JST以降に完了記録）: 113件**（22:00前の完了5件は数えていない）。
- 限界: 継続件の巡回（データストック索引の第1〜6巡等）は release で戻るため完了件数に入らない。件数は「閉じたキュー件数」であって作業量そのものではない。1件の大きさも均一でない（生フレーム再抽出つきの集計と文面案1枚が同じ1件）。

| 優先順位 | 完了 | 件 |
|---|---|---|
| ①2D試合分析・新たな課題発見 | 7件 | Q-012・Q-027・Q-028・Q-034・Q-041・Q-051・Q-077 |
| ②資料準備・データストック | 29件 | Q-019・Q-020・Q-033・Q-030・Q-038・Q-045・Q-046・Q-053・Q-049・Q-055・Q-059・Q-066・Q-074・Q-078・Q-079・Q-080・Q-087・Q-091・Q-093・Q-098・Q-100・Q-102・Q-105・Q-109・Q-112・Q-114・Q-117・Q-119・Q-121 |
| ③自チームのパフォーマンス分析 | 51件 | Q-004・Q-005・Q-006・Q-021・Q-022・Q-007・Q-023・Q-008・Q-029・Q-035・Q-037・Q-039・Q-042・Q-047・Q-043・Q-048・Q-050・Q-058・Q-060・Q-057・Q-054・Q-063・Q-064・Q-065・Q-067・Q-068・Q-073・Q-072・Q-075・Q-076・Q-081・Q-085・Q-084・Q-086・Q-088・Q-092・Q-090・Q-095・Q-094・Q-097・Q-101・Q-099・Q-103・Q-104・Q-106・Q-108・Q-111・Q-113・Q-116・Q-115・Q-120 |
| ④同リーグ他チームのスカウティング | 12件 | Q-013・Q-031・Q-036・Q-044・Q-056・Q-061・Q-069・Q-082・Q-089・Q-096・Q-107・Q-122 |
| ⑤資料整合確認 | 9件 | Q-016・Q-015・Q-032・Q-052・Q-062・Q-071・Q-083・Q-110・Q-118 |
| ⑥補強分析 | 3件 | Q-017・Q-024・Q-070 |
| ⑦トレンド・議論収集 | 2件 | Q-014・Q-040 |

残り（月曜確認の件を除く）: blocked 1件、running 2件。

| 状態 | 件 | 題名 |
|---|---|---|
| blocked | Q-018 P1 | 仙台戦(2029-10-27)試合後: fmlens受領後に集計・検証判定・データストック |
| running | Q-026 P1 | 【夜ルーティン最優先・22時開始直後】承認束の残り17/23/24と明朝6時の一式承認束の準備 |
| running | Q-009 P2 | ノエルのデータストック: 索引の欠け埋め(明細なし項目から) |

## 2. データストック索引の増減

- 現在: 未解決17件、共通基盤62項（`analysis-data-index.json` の実数）。
- 今夜の巡回記録（audit）の件数記述をそのまま引く。数字の無い巡は推測で埋めない:

- `audit_2026_12_11_night_q009`: 前 {'dedicated_row_detail': 11, 'table_or_aggregate_only': 6}。行明細14件／表・集計のみ3件
- `audit_2026_12_11_night_q009_round2`: 前 {'dedicated_row_detail': 14, 'table_or_aggregate_only': 3}。行明細15件／表・集計のみ2件
- `audit_2026_12_11_night_q009_round3`: 前 {'dedicated_row_detail': 15, 'table_or_aggregate_only': 2}。行明細16件／表・集計のみ1件。追加11束/項
- `audit_2026_12_11_night_q009_round4`: 未解決17件の行明細16件／表・集計のみ1件（F-22）は第3巡から不変。今回の束は既存項の再検証・検算と共通基盤で、欠けの件数は動いていない。追加10束/項
- `audit_2026_12_11_night_q009_round5`: 未解決17件の行明細16件／表・集計のみ1件（F-22）は不変。項目別明細束77→78、共通基盤27→38項。追加12束/項
- `audit_2026_12_11_night_q009_round6`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤38→48項。追加10束/項
- `audit_2026_12_11_night_q091`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤48→53項。再生入口6本25場面。追加5束/項
- `audit_2026_12_11_night_q093`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤53→55項。追加2束/項
- `audit_2026_12_11_night_q100`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤55→57項。追加2束/項
- `audit_2026_12_11_night_q106`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤57→59項。追加2束/項
- `audit_2026_12_11_night_q113`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤59→61項。追加2束/項
- `audit_2026_12_11_night_q119`: 未解決17件の行明細16件／表・集計のみ1件（F-22）、項目別明細束78は不変。共通基盤61→62項。追加1束/項

読み方: 行明細の欠けは今夜の早い巡でほぼ閉じ、残りは約束で出さない1件のみ。後半の増分は項目の欠け埋めでなく共通基盤（後方・クリア・クロス分母等の新規束）。索引が増えたことは判定が進んだことを意味しない。

## 3. 未検証項目の考察更新一覧（番号で機械的に束ねたもの）

判定・支持度が動いたかどうかはここでは決めない。各測定文書と承認束が正で、未承認の候補・提案を確定と読まない。1件が複数番号に触れる場合は両方に出る。

| 番号 | 触れた完了件 | 件名（短縮） |
|---|---|---|
| F-13 | 1件 | Q-037 既存項目の再検証: 今夜触っていない項目から測定の古い2件 |
| T-10 | 1件 | Q-007 測定バックログ5: T-10 上流条件 |
| T-11 | 1件 | Q-004 測定バックログ2: T-11 基準線測定 |
| T-12 | 1件 | Q-005 測定バックログ3: T-12 残り(相手層/セカンドボール保持/頻度差の配置vs選択) |
| T-17 | 1件 | Q-006 測定バックログ4: T-17+T-19 一緒に |
| T-19 | 1件 | Q-006 測定バックログ4: T-17+T-19 一緒に |
| T-20 | 1件 | Q-008 T-20 残り: ワイド受領でクロスが実った10局面の違い |
| T-21 | 1件 | Q-039 トランジションで打たせなかった率の基礎率と母数の試し集計 |
| TI-01 | 1件 | Q-023 FMPortugal追試3: TI-01「エリア内に運ぶ」の機序検証を過程指標で先に設計 |

番号に触れない完了件は105件（基盤・再生・整合・材料・手順等）。番号表に無いことは無関係を意味しない（後方の量と変換の連なりは番号の外で育った）。

キューの短い結果文字列だけでは番号表が薄くなるため、索引側で「2026-12-11夜」の記述が入った未解決項目も機械的に並べる（状態文は索引が正。ここは冒頭だけ）:

| 番号 | 重要度 | 索引の状態（冒頭） |
|---|---|---|
| T-02 | A | 区間明細あり（2026-12-11夜Q-009。機能別の旧集計は試合単位のまま） |
| T-09 | B | 現行定義で本単位明細あり（第9節16の列を2026-12-11夜に追加） |
| T-10 | B | 現行・上流条件列つき明細あり＋相手SB能力値の結合済み（2026-12-11夜Q-007／Q-054。内側進入はSonoda・Briggsの欠けで未判定、支持度の変更は提案） |
| T-11 | B | 本単位明細＋基準線あり（2026-12-11夜Q-004。判定・支持度は提案、判定自体は母数待ち） |
| T-12 | A | 現行定義で明細が最も厚い部類（相手対照つき。相手層・セカンドボール・配置vs選択は2026-12-11夜Q-005） |
| F-13 | B | 現行定義で局面明細＋交代明細あり |
| F-14 | C | セットプレー除外後・時間帯併記の表＋本項目名義の行明細あり（2026-12-11夜Q-009第2巡。「前に出たか」は未承認の定義案列で判定には使っていない） |
| T-16 | B | 現行定義で局面明細あり（交代選手IDを2026-12-11夜に結合） |
| T-17 | A | 区間明細＋内訳測定あり（2026-12-11夜Q-009／Q-006。判定は不在300区間未達のまま、判定条件の追加は承認候補） |
| T-19 | B | 区間明細＋同時出場の切り分けあり（2026-12-11夜Q-009／Q-006。受領97回そのもののイベント行は無い） |
| T-20 | A | 現行定義で明細が最も厚い（分母を戻した版まで複数） |
| T-21 | B | 行明細あり（2026-12-11夜Q-012 transitions 1,685行。判定列の一部と中央試行の分母は無し、判定は母数待ちのまま） |

今夜の記述が入った項目: 12/17件（T-02・T-09・T-10・T-11・T-12・F-13・F-14・T-16・T-17・T-19・T-20・T-21）。入っていない項目が「触っていない」証明ではない（共通基盤側の束で材料が増えた項目がある）。

## 4. 成果品リンク一覧（完了件の結果文字列から抽出・実在確認済み）

提出でまず開くもの: [一枚図](../night-summary-2026-12-11.png) ／ [場面再生の入口](night-scenes-2026-12-11.html) ／ [データストック索引](../analysis-data-index.md)（実在は下の機械確認に含む）。

| 件 | 題名 | 成果品 |
|---|---|---|
| Q-012 | 2D新規現象スキャン(観点ローテーション) | [night-phenomena-scan-2026-12-11.json](night-phenomena-scan-2026-12-11.json) [night-phenomena-scan-2026-12-11.md](night-phenomena-scan-2026-12-11.md) [night-phenomena-scan-2026-12-11.png](../night-phenomena-scan-2026-12-11.png) [night-phenomena-scan-2026-12-11.py](night-phenomena-scan-2026-12-11.py) |
| Q-019 | トークルームの議論を予測して資料を準備する | [talk-prep-2026-12-11-night.md](talk-prep-2026-12-11-night.md) |
| Q-020 | fmlens属性デコーダ復旧(名前・能力値レコードの読み取り) | [fmlens_metadata.py](../fmlens_metadata.py) |
| Q-004 | 測定バックログ2: T-11 基準線測定 | [t11-baseline-2026-12-11.json](../analysis/t11-baseline-2026-12-11.json) [t11-baseline-2026-12-11.md](../analysis/t11-baseline-2026-12-11.md) [t11-baseline-2026-12-11.py](../analysis/t11-baseline-2026-12-11.py) |
| Q-005 | 測定バックログ3: T-12 残り(相手層/セカンドボール保持/頻度差の配置vs選択) | [t12-remaining-2026-12-11.json](../analysis/t12-remaining-2026-12-11.json) [t12-remaining-2026-12-11.md](../analysis/t12-remaining-2026-12-11.md) [t12-remaining-2026-12-11.py](../analysis/t12-remaining-2026-12-11.py) |
| Q-006 | 測定バックログ4: T-17+T-19 一緒に | [t17-t19-breakdown-2026-12-11.json](../analysis/t17-t19-breakdown-2026-12-11.json) [t17-t19-breakdown-2026-12-11.md](../analysis/t17-t19-breakdown-2026-12-11.md) [t17-t19-breakdown-2026-12-11.png](../t17-t19-breakdown-2026-12-11.png) [t17-t19-breakdown-2026-12-11.py](../analysis/t17-t19-breakdown-2026-12-11.py) |
| Q-021 | FMPortugal追試1: うちの戦術のエンジン値監査 | [tactic-engine-audit-2026-12-11.md](../analysis/tactic-engine-audit-2026-12-11.md) |
| Q-022 | FMPortugal追試2: 自チーム適性監査表 | [squad-suitability-audit-2026-12-11.md](../analysis/squad-suitability-audit-2026-12-11.md) |
| Q-007 | 測定バックログ5: T-10 上流条件 | [t10-upstream-2026-12-11.json](../analysis/t10-upstream-2026-12-11.json) [t10-upstream-2026-12-11.md](../analysis/t10-upstream-2026-12-11.md) [t10-upstream-2026-12-11.py](../analysis/t10-upstream-2026-12-11.py) |
| Q-023 | FMPortugal追試3: TI-01「エリア内に運ぶ」の機序検証を過程指標で先に設計 | [ti01-process-design-2026-12-11.md](../analysis/ti01-process-design-2026-12-11.md) |
| Q-013 | スカウティング: 次戦相手を先頭に、同リーグ他チーム全ての鮮度点検と次の一手 | [scouting-freshness-2026-12-11.md](scouting-freshness-2026-12-11.md) |
| Q-016 | サッカー分析の観点シート(football-analysis-perspectives)の定期更新 | [football-analysis-perspectives.md](../../../common/football-analysis-perspectives.md) |
| Q-015 | 知識蓄積: GitHub資料の矛盾・古い前提の洗い出し | [consistency-audit-2026-12-11-night.md](consistency-audit-2026-12-11-night.md) |
| Q-017 | 移籍台帳の維持(期間外は軽く) | [recruitment-ledger-maintenance-2026-12-11.md](recruitment-ledger-maintenance-2026-12-11.md) |
| Q-008 | T-20 残り: ワイド受領でクロスが実った10局面の違い | [t20-wide-cross-10-2026-12-11.md](../analysis/t20-wide-cross-10-2026-12-11.md) |
| Q-027 | 2D新規現象スキャン次の観点: ゾーン別(15ゾーン×局面、選手別と重ならない物差し) | [night-zone-scan-2026-12-11.md](night-zone-scan-2026-12-11.md) |
| Q-028 | 生フレーム短場面の再生と目視検証: 右SBミドルサード受領の代表シーン | [right-sb-scenes-2026-12-11.html](../analysis/right-sb-scenes-2026-12-11.html) [right-sb-scenes-2026-12-11.md](../analysis/right-sb-scenes-2026-12-11.md) [right-sb-scenes-2026-12-11.py](../analysis/right-sb-scenes-2026-12-11.py) |
| Q-033 | トーク議論の次の予測: 仙台試合後の聞かれ方と固定観測の仕込み | [postmatch-fixed-observation-2026-12-11.md](../analysis/postmatch-fixed-observation-2026-12-11.md) |
| Q-030 | fmlensシーズンスタッツ枠の検算 | [fmlens-season-stats-check-2026-12-11.md](../analysis/fmlens-season-stats-check-2026-12-11.md) |
| Q-031 | レオネッサ・広島の欠け一覧と取得設計(机上) | [leonessa-hiroshima-gaps-2026-12-11.md](leonessa-hiroshima-gaps-2026-12-11.md) |
| Q-032 | 整合確認の残り範囲: 試合シート・チームシートの古い前提 | [consistency-audit-sheets-2026-12-11.md](consistency-audit-sheets-2026-12-11.md) |
| Q-029 | ルチル精査: 今夜の承認束に載る数字の独立検算 | [night-scrutiny-rutil-2026-12-11.md](night-scrutiny-rutil-2026-12-11.md) [night-scrutiny-rutil-2026-12-11.py](night-scrutiny-rutil-2026-12-11.py) |
| Q-038 | 定点観測11行の現行値表と仙台戦後の読み方 | [fixed-observation-current-2026-12-11.md](../analysis/fixed-observation-current-2026-12-11.md) |
| Q-035 | 天使精査: 今夜の結論の再現性と現行戦術の擁護材料の整理 | [night-scrutiny-miel-2026-12-11.md](night-scrutiny-miel-2026-12-11.md) |
| Q-034 | 生フレーム短場面の再生と目視検証2: GK長い配球とセカンドボールの代表シーン | [gk-distribution-scenes-2026-12-11.html](../analysis/gk-distribution-scenes-2026-12-11.html) [gk-distribution-scenes-2026-12-11.md](../analysis/gk-distribution-scenes-2026-12-11.md) [gk-distribution-scenes-2026-12-11.py](../analysis/gk-distribution-scenes-2026-12-11.py) |
| Q-024 | FMPortugal追試4: ユース練習の現状確認と自選手の価値・役割・出場率の1回記録 | [youth-and-squad-record-2026-12-11.md](../analysis/youth-and-squad-record-2026-12-11.md) |
| Q-014 | 議論の材料の先回り: トレンド・fm27議論1件を資料とストックへ | [trend-discussion-2026-12-11-night.md](trend-discussion-2026-12-11-night.md) |
| Q-037 | 既存項目の再検証: 今夜触っていない項目から測定の古い2件 | （結果文字列にパスなし） |
| Q-039 | トランジションで打たせなかった率の基礎率と母数の試し集計 | [no-shot-rate-pilot-2026-12-11.md](../analysis/no-shot-rate-pilot-2026-12-11.md) |
| Q-045 | 2D分析PDCA横断精査: 今夜の結論同士の整合 | [night-cross-check-2026-12-11.md](night-cross-check-2026-12-11.md) |
| Q-036 | セットプレーキッカー同定: 対戦済み8チーム分(デコーダ+fmlens) | [setpiece-kickers-2026-12-11.md](../analysis/setpiece-kickers-2026-12-11.md) |
| Q-046 | talk-prepのQ-005後への差し替え(トーク資料の古い読みの訂正) | （結果文字列にパスなし） |
| Q-041 | 生フレーム短場面の再生3: 75〜84分の被シュート場面 | [late-shots-scenes-2026-12-11.html](../analysis/late-shots-scenes-2026-12-11.html) [late-shots-scenes-2026-12-11.md](../analysis/late-shots-scenes-2026-12-11.md) [late-shots-scenes-2026-12-11.py](../analysis/late-shots-scenes-2026-12-11.py) |
| Q-042 | 右SB発見標本181回の下流記述(新規分との比較用に先に固定) | [right-sb-downstream-2026-12-11.md](../analysis/right-sb-downstream-2026-12-11.md) |
| Q-047 | 75〜84分に後方の非対称は弱っているか(プレス指標の時間帯層) | [press-asymmetry-time-2026-12-11.md](../analysis/press-asymmetry-time-2026-12-11.md) |
| Q-043 | 相手指示(OI)の効きの自前測定の設計と基礎率 | [oi-effect-pilot-2026-12-11.md](../analysis/oi-effect-pilot-2026-12-11.md) |
| Q-048 | 速いクロス26本の幾何・弾道・集中度の記述(TI-01ゲート前) | [fast-cross-26-2026-12-11.md](../analysis/fast-cross-26-2026-12-11.md) |
| Q-044 | 浦和・ノジマシート試合後更新の材料一式(C-27/C-28) | [sheet-update-materials-2026-12-11.md](sheet-update-materials-2026-12-11.md) |
| Q-053 | 試合後提出の雛形と台本の仕込み(仙台戦後を一回で) | [postmatch-script-template.md](../matches/2029-10-27-sendai/postmatch-script-template.md) |
| Q-050 | 同点の終盤の母数と次に溜まる見込み(固定観測の宿題整理) | [sample-map-2026-12-11.md](../analysis/sample-map-2026-12-11.md) |
| Q-052 | 辞書・FORMATの訂正文面案(B-12/B-15の実行準備) | [dictionary-format-fix-drafts-2026-12-11.md](dictionary-format-fix-drafts-2026-12-11.md) |
| Q-051 | 生フレーム短場面の再生4: プレスが効いた場面と効かなかった場面 | [press-scenes-2026-12-11-check.png](../press-scenes-2026-12-11-check.png) [press-scenes-2026-12-11.html](../analysis/press-scenes-2026-12-11.html) [press-scenes-2026-12-11.md](../analysis/press-scenes-2026-12-11.md) [press-scenes-2026-12-11.py](../analysis/press-scenes-2026-12-11.py) |
| Q-049 | 布陣枠の同定: DM/MCの枚数をフレーム平均位置から | [formation-identification-2026-12-11.json](../analysis/formation-identification-2026-12-11.json) [formation-identification-2026-12-11.md](../analysis/formation-identification-2026-12-11.md) [formation-identification-2026-12-11.png](../formation-identification-2026-12-11.png) [formation-identification-2026-12-11.py](../analysis/formation-identification-2026-12-11.py) |
| Q-055 | 今夜の場面再生4本の索引と提出用まとめ(リリ補足の束) | [night-scenes-2026-12-11.html](night-scenes-2026-12-11.html) [night-scenes-2026-12-11.md](night-scenes-2026-12-11.md) |
| Q-058 | 後方喪失の終わり方内訳: クリア/奪取/未完了パス別 | [loss-endings-2026-12-11.json](../analysis/loss-endings-2026-12-11.json) [loss-endings-2026-12-11.md](../analysis/loss-endings-2026-12-11.md) [loss-endings-2026-12-11.png](../loss-endings-2026-12-11.png) [loss-endings-2026-12-11.py](../analysis/loss-endings-2026-12-11.py) |
| Q-059 | fmlens戦術バイト列の読み取り試行 | [tactic-bytes-2026-12-11.json](../analysis/tactic-bytes-2026-12-11.json) [tactic-bytes-2026-12-11.md](../analysis/tactic-bytes-2026-12-11.md) [tactic-bytes-2026-12-11.py](../analysis/tactic-bytes-2026-12-11.py) |
| Q-060 | 保持表示の遅れと10秒窓境界の感度 | [window-boundary-sensitivity-2026-12-11.json](../analysis/window-boundary-sensitivity-2026-12-11.json) [window-boundary-sensitivity-2026-12-11.md](../analysis/window-boundary-sensitivity-2026-12-11.md) [window-boundary-sensitivity-2026-12-11.png](../window-boundary-sensitivity-2026-12-11.png) [window-boundary-sensitivity-2026-12-11.py](../analysis/window-boundary-sensitivity-2026-12-11.py) |
| Q-057 | 選手別フィジカルと疲労の記録: 走行距離と終盤の量 | [physical-load-2026-12-11.json](../analysis/physical-load-2026-12-11.json) [physical-load-2026-12-11.md](../analysis/physical-load-2026-12-11.md) [physical-load-2026-12-11.png](../physical-load-2026-12-11.png) [physical-load-2026-12-11.py](../analysis/physical-load-2026-12-11.py) |
| Q-054 | T-10の相手SB能力値の結合(デコーダで律速を解く) | [t10-opponent-sb-2026-12-11.json](../analysis/t10-opponent-sb-2026-12-11.json) [t10-opponent-sb-2026-12-11.md](../analysis/t10-opponent-sb-2026-12-11.md) [t10-opponent-sb-2026-12-11.png](../t10-opponent-sb-2026-12-11.png) [t10-opponent-sb-2026-12-11.py](../analysis/t10-opponent-sb-2026-12-11.py) |
| Q-062 | 今夜成果物の索引欠け最終照合 | （結果文字列にパスなし） |
| Q-056 | ジェフ戦(2029-10-31)準備の材料更新: デコーダとキッカーとスタッツ | [jef-prep-materials-2026-12-11.md](jef-prep-materials-2026-12-11.md) [jef-prep-materials-2026-12-11.png](../jef-prep-materials-2026-12-11.png) |
| Q-063 | 917回のQ-059設定枠での再振り分け | [oi-frame-reassignment-2026-12-11.json](../analysis/oi-frame-reassignment-2026-12-11.json) [oi-frame-reassignment-2026-12-11.md](../analysis/oi-frame-reassignment-2026-12-11.md) [oi-frame-reassignment-2026-12-11.png](../oi-frame-reassignment-2026-12-11.png) [oi-frame-reassignment-2026-12-11.py](../analysis/oi-frame-reassignment-2026-12-11.py) |
| Q-066 | 保持表示遅れの分布: 全局面 | [possession-display-lag-2026-12-11.json](../analysis/possession-display-lag-2026-12-11.json) [possession-display-lag-2026-12-11.md](../analysis/possession-display-lag-2026-12-11.md) [possession-display-lag-2026-12-11.png](../possession-display-lag-2026-12-11.png) [possession-display-lag-2026-12-11.py](../analysis/possession-display-lag-2026-12-11.py) |
| Q-061 | 布陣同定のシート材料: 対戦済み8チーム | [formation-sheet-materials-2026-12-11.md](formation-sheet-materials-2026-12-11.md) |
| Q-064 | クリア等の落下点と回収率 | [clearance-recovery-2026-12-11.json](../analysis/clearance-recovery-2026-12-11.json) [clearance-recovery-2026-12-11.md](../analysis/clearance-recovery-2026-12-11.md) [clearance-recovery-2026-12-11.png](../clearance-recovery-2026-12-11.png) [clearance-recovery-2026-12-11.py](../analysis/clearance-recovery-2026-12-11.py) |
| Q-065 | 選手別ボールロストと時間帯 | [player-ball-loss-2026-12-11.json](../analysis/player-ball-loss-2026-12-11.json) [player-ball-loss-2026-12-11.md](../analysis/player-ball-loss-2026-12-11.md) [player-ball-loss-2026-12-11.png](../player-ball-loss-2026-12-11.png) [player-ball-loss-2026-12-11.py](../analysis/player-ball-loss-2026-12-11.py) |
| Q-069 | 対戦済み相手のキッカーと布陣の横断表 | [opponent-cross-table-2026-12-11.md](../analysis/opponent-cross-table-2026-12-11.md) |
| Q-071 | 今夜後半の言い方整合: 終盤ほぼ0等 | [night-wording-consistency-2026-12-11.md](night-wording-consistency-2026-12-11.md) |
| Q-067 | 未完了パスの行き先と回収 | [incomplete-pass-destination-2026-12-11.json](../analysis/incomplete-pass-destination-2026-12-11.json) [incomplete-pass-destination-2026-12-11.md](../analysis/incomplete-pass-destination-2026-12-11.md) [incomplete-pass-destination-2026-12-11.png](../incomplete-pass-destination-2026-12-11.png) [incomplete-pass-destination-2026-12-11.py](../analysis/incomplete-pass-destination-2026-12-11.py) |
| Q-068 | CB回収101本の局面単位の行方 | [cb-recovery-possessions-2026-12-11.json](../analysis/cb-recovery-possessions-2026-12-11.json) [cb-recovery-possessions-2026-12-11.md](../analysis/cb-recovery-possessions-2026-12-11.md) [cb-recovery-possessions-2026-12-11.png](../cb-recovery-possessions-2026-12-11.png) [cb-recovery-possessions-2026-12-11.py](../analysis/cb-recovery-possessions-2026-12-11.py) |
| Q-070 | 自選手記録の更新材料: 走行とロスト | [player-record-materials-2026-12-11.md](player-record-materials-2026-12-11.md) |
| Q-074 | 試合後固定観測への追加候補整理 | [fixed-observation-candidates-2026-12-11.md](../fixed-observation-candidates-2026-12-11.md) |
| Q-073 | 浅いクリア56本の記録母数と条件 | [shallow-clearances-2026-12-11.json](../analysis/shallow-clearances-2026-12-11.json) [shallow-clearances-2026-12-11.md](../analysis/shallow-clearances-2026-12-11.md) [shallow-clearances-2026-12-11.png](../shallow-clearances-2026-12-11.png) [shallow-clearances-2026-12-11.py](../analysis/shallow-clearances-2026-12-11.py) |
| Q-072 | ミドル落下回収でファイナルまで届いた43本の最後の球 | [cb-recovery-last-ball-2026-12-11.json](../analysis/cb-recovery-last-ball-2026-12-11.json) [cb-recovery-last-ball-2026-12-11.md](../analysis/cb-recovery-last-ball-2026-12-11.md) [cb-recovery-last-ball-2026-12-11.png](../cb-recovery-last-ball-2026-12-11.png) [cb-recovery-last-ball-2026-12-11.py](../analysis/cb-recovery-last-ball-2026-12-11.py) |
| Q-078 | 横断精査2: 後半含む今夜全体 | [night-cross-check-2-2026-12-11.md](night-cross-check-2-2026-12-11.md) |
| Q-075 | ルチル検算2: 今夜後半の数字 | [night-scrutiny-rutil-2-2026-12-11.md](night-scrutiny-rutil-2-2026-12-11.md) [night-scrutiny-rutil-2-2026-12-11.py](night-scrutiny-rutil-2-2026-12-11.py) |
| Q-077 | 生フレーム再生5: クリア回収の浅い/ミドル場面 | [clearance-scenes-2026-12-11-check.png](../clearance-scenes-2026-12-11-check.png) [clearance-scenes-2026-12-11.html](../analysis/clearance-scenes-2026-12-11.html) [clearance-scenes-2026-12-11.md](../analysis/clearance-scenes-2026-12-11.md) [clearance-scenes-2026-12-11.py](../analysis/clearance-scenes-2026-12-11.py) |
| Q-076 | クリア等の直前イベント別分離 | [clearance-origin-2026-12-11.json](../analysis/clearance-origin-2026-12-11.json) [clearance-origin-2026-12-11.md](../analysis/clearance-origin-2026-12-11.md) [clearance-origin-2026-12-11.png](../clearance-origin-2026-12-11.png) [clearance-origin-2026-12-11.py](../analysis/clearance-origin-2026-12-11.py) |
| Q-079 | 再生入口へ5本目追加と最終化 | [night-scenes-2026-12-11.html](night-scenes-2026-12-11.html) [night-scenes-2026-12-11.md](night-scenes-2026-12-11.md) |
| Q-080 | talk-prep後半成果の反映 | [talk-prep-2026-12-11-night.md](talk-prep-2026-12-11-night.md) |
| Q-082 | 仙台戦後JEF取得手順書 | [jef-acquisition-procedure-2026-12-11.md](jef-acquisition-procedure-2026-12-11.md) |
| Q-081 | こぼれのオープンプレー版記録母数 | [open-play-second-balls-2026-12-11.json](../analysis/open-play-second-balls-2026-12-11.json) [open-play-second-balls-2026-12-11.md](../analysis/open-play-second-balls-2026-12-11.md) [open-play-second-balls-2026-12-11.png](../open-play-second-balls-2026-12-11.png) [open-play-second-balls-2026-12-11.py](../analysis/open-play-second-balls-2026-12-11.py) |
| Q-083 | 凍結assert棚卸し後半スクリプト | [assert-inventory-2026-12-11.md](assert-inventory-2026-12-11.md) |
| Q-085 | シュート全件の直後分母 | [shot-aftermath-census-2026-12-11.json](../analysis/shot-aftermath-census-2026-12-11.json) [shot-aftermath-census-2026-12-11.md](../analysis/shot-aftermath-census-2026-12-11.md) [shot-aftermath-census-2026-12-11.png](../shot-aftermath-census-2026-12-11.png) [shot-aftermath-census-2026-12-11.py](../analysis/shot-aftermath-census-2026-12-11.py) |
| Q-084 | クロス全件の行き先分母拡張 | [cross-destination-census-2026-12-11.json](../analysis/cross-destination-census-2026-12-11.json) [cross-destination-census-2026-12-11.md](../analysis/cross-destination-census-2026-12-11.md) [cross-destination-census-2026-12-11.png](../cross-destination-census-2026-12-11.png) [cross-destination-census-2026-12-11.py](../analysis/cross-destination-census-2026-12-11.py) |
| Q-086 | 完了クロスの条件とT-20結合 | [completed-cross-conditions-2026-12-11.json](../analysis/completed-cross-conditions-2026-12-11.json) [completed-cross-conditions-2026-12-11.md](../analysis/completed-cross-conditions-2026-12-11.md) [completed-cross-conditions-2026-12-11.png](../completed-cross-conditions-2026-12-11.png) [completed-cross-conditions-2026-12-11.py](../analysis/completed-cross-conditions-2026-12-11.py) |
| Q-087 | 今夜成果の一枚図: 量と変換の連なり | [night-summary-2026-12-11.md](night-summary-2026-12-11.md) [night-summary-2026-12-11.png](../night-summary-2026-12-11.png) [night-summary-2026-12-11.py](night-summary-2026-12-11.py) |
| Q-089 | 相手布陣とキッカーの仙台後足し方 | [sendai-postmatch-addition-template-2026-12-11.md](sendai-postmatch-addition-template-2026-12-11.md) |
| Q-040 | トレンド・議論の次テーマ: 女子トップのゴールキック開始保持の到達率 | [trend-goalkick-reach-2026-12-11-night.md](../analysis/trend-goalkick-reach-2026-12-11-night.md) |
| Q-088 | GKと外に寄るクロスの場面記録 | [cross-gk-out-scenes-2026-12-11-check.png](../cross-gk-out-scenes-2026-12-11-check.png) [cross-gk-out-scenes-2026-12-11.html](../analysis/cross-gk-out-scenes-2026-12-11.html) [cross-gk-out-scenes-2026-12-11.md](../analysis/cross-gk-out-scenes-2026-12-11.md) [cross-gk-out-scenes-2026-12-11.py](../analysis/cross-gk-out-scenes-2026-12-11.py) |
| Q-091 | 再生入口6本目と索引最終追い | （結果文字列にパスなし） |
| Q-092 | クロス完了の相手構成分離 | [cross-composition-2026-12-11.json](../analysis/cross-composition-2026-12-11.json) [cross-composition-2026-12-11.md](../analysis/cross-composition-2026-12-11.md) [cross-composition-2026-12-11.png](../cross-composition-2026-12-11.png) [cross-composition-2026-12-11.py](../analysis/cross-composition-2026-12-11.py) |
| Q-090 | 短く出して結局長く蹴る形の測定 | [gk-short-then-long-2026-12-11.json](../analysis/gk-short-then-long-2026-12-11.json) [gk-short-then-long-2026-12-11.md](../analysis/gk-short-then-long-2026-12-11.md) [gk-short-then-long-2026-12-11.png](../gk-short-then-long-2026-12-11.png) [gk-short-then-long-2026-12-11.py](../analysis/gk-short-then-long-2026-12-11.py) |
| Q-093 | 索引最終巡と束への小吸収材料 | （結果文字列にパスなし） |
| Q-095 | GK初球と蹴り直しの固定観測案 | [gk-fixed-observation-2026-12-11.md](../analysis/gk-fixed-observation-2026-12-11.md) |
| Q-094 | 深いクロス6m以内の守備記録 | [deep-cross-defense-2026-12-11.json](../analysis/deep-cross-defense-2026-12-11.json) [deep-cross-defense-2026-12-11.md](../analysis/deep-cross-defense-2026-12-11.md) [deep-cross-defense-2026-12-11.png](../deep-cross-defense-2026-12-11.png) [deep-cross-defense-2026-12-11.py](../analysis/deep-cross-defense-2026-12-11.py) |
| Q-096 | ベレーザ対照の横断整理 | [belleza-sensitivity-2026-12-11.md](../analysis/belleza-sensitivity-2026-12-11.md) |
| Q-098 | 06時連絡の骨格材料 | [morning-brief-materials-2026-12-11.md](morning-brief-materials-2026-12-11.md) [morning-brief-materials-2026-12-11.py](morning-brief-materials-2026-12-11.py) |
| Q-097 | 深いクロス145本の人数弾道GK距離 | [deep-cross-frames-2026-12-11.json](../analysis/deep-cross-frames-2026-12-11.json) [deep-cross-frames-2026-12-11.md](../analysis/deep-cross-frames-2026-12-11.md) [deep-cross-frames-2026-12-11.png](../deep-cross-frames-2026-12-11.png) [deep-cross-frames-2026-12-11.py](../analysis/deep-cross-frames-2026-12-11.py) |
| Q-100 | 索引追いQ-094-097と束1行材料 | （結果文字列にパスなし） |
| Q-101 | GK前進の全クロス記録 | [gk-cross-movement-2026-12-11.json](../analysis/gk-cross-movement-2026-12-11.json) [gk-cross-movement-2026-12-11.md](../analysis/gk-cross-movement-2026-12-11.md) [gk-cross-movement-2026-12-11.png](../gk-cross-movement-2026-12-11.png) [gk-cross-movement-2026-12-11.py](../analysis/gk-cross-movement-2026-12-11.py) |
| Q-099 | エリア内人数とクロス量の横断 | [cross-box-numbers-2026-12-11.json](../analysis/cross-box-numbers-2026-12-11.json) [cross-box-numbers-2026-12-11.md](../analysis/cross-box-numbers-2026-12-11.md) [cross-box-numbers-2026-12-11.png](../cross-box-numbers-2026-12-11.png) [cross-box-numbers-2026-12-11.py](../analysis/cross-box-numbers-2026-12-11.py) |
| Q-103 | 天使精査2: 後半含む擁護 | [night-scrutiny-miel-2-2026-12-11.md](night-scrutiny-miel-2-2026-12-11.md) |
| Q-104 | ルチル事前検死: 仙台戦後の失敗理由 | [sendai-postmatch-premortem-2026-12-11.md](sendai-postmatch-premortem-2026-12-11.md) |
| Q-102 | 夜レポートPDF: 芯と図と再生入口 | [night-report-2026-12-11.html](night-report-2026-12-11.html) [night-report-2026-12-11.pdf](../night-report-2026-12-11.pdf) [night-report-2026-12-11.py](night-report-2026-12-11.py) |
| Q-106 | 索引追いQ-099-101 | （結果文字列にパスなし） |
| Q-105 | 仙台チェック1枚と印字仕込み設計 | [sendai-postmatch-checklist-2026-12-11.md](sendai-postmatch-checklist-2026-12-11.md) |
| Q-107 | 同リーグ鮮度表の更新材料 | [league-freshness-2026-12-11.md](league-freshness-2026-12-11.md) |
| Q-110 | 束最終小吸収の材料一覧 | [bundle-late-absorption-2026-12-11.md](bundle-late-absorption-2026-12-11.md) |
| Q-109 | 次ルーティン宿題の優先順位案 | [next-routine-homework-2026-12-11.md](next-routine-homework-2026-12-11.md) |
| Q-108 | 未解決12件の考察更新要約 | [unresolved-night-update-2026-12-11.md](unresolved-night-update-2026-12-11.md) |
| Q-112 | 議事録後半材料 | [meeting-late-materials-2026-12-11.md](meeting-late-materials-2026-12-11.md) |
| Q-111 | 既存項目再検証2: 今夜触れていない5件から2件 | [recheck-2-2026-12-11-night.json](../analysis/recheck-2-2026-12-11-night.json) [recheck-2-2026-12-11-night.md](../analysis/recheck-2-2026-12-11-night.md) [recheck-2-2026-12-11-night.png](../recheck-2-2026-12-11-night.png) [recheck-2-2026-12-11-night.py](../analysis/recheck-2-2026-12-11-night.py) |
| Q-114 | 作業時間記録の材料集計 | [work-time-materials-2026-12-11.md](work-time-materials-2026-12-11.md) [work-time-materials-2026-12-11.py](work-time-materials-2026-12-11.py) |
| Q-113 | F-05再検証と索引追い | [recheck-f05-2026-12-11-night.json](../analysis/recheck-f05-2026-12-11-night.json) [recheck-f05-2026-12-11-night.md](../analysis/recheck-f05-2026-12-11-night.md) [recheck-f05-2026-12-11-night.png](../recheck-f05-2026-12-11-night.png) [recheck-f05-2026-12-11-night.py](../analysis/recheck-f05-2026-12-11-night.py) |
| Q-117 | 06時提出品の最終点検 | （結果文字列にパスなし） |
| Q-116 | 固定窓と局面全体の横断点検 | [fixed-window-audit-2026-12-11.md](../analysis/fixed-window-audit-2026-12-11.md) |
| Q-115 | 待ち時間の横断点検 | [wait-time-audit-2026-12-11.json](../analysis/wait-time-audit-2026-12-11.json) [wait-time-audit-2026-12-11.md](../analysis/wait-time-audit-2026-12-11.md) [wait-time-audit-2026-12-11.py](../analysis/wait-time-audit-2026-12-11.py) |
| Q-119 | 索引追い監査2件 | （結果文字列にパスなし） |
| Q-118 | FORMAT点検手順への追記案 | [format-window-rules-draft-2026-12-11.md](format-window-rules-draft-2026-12-11.md) |
| Q-122 | 仙台戦後の相手材料の空欄表 | [sendai-postmatch-blanks-2026-12-11.md](sendai-postmatch-blanks-2026-12-11.md) |
| Q-121 | 05時まとめの段取り確認 | [closing-procedure-2026-12-11.md](closing-procedure-2026-12-11.md) |
| Q-120 | 今夜数字の最終検算3 | [night-scrutiny-rutil-3-2026-12-11.md](night-scrutiny-rutil-3-2026-12-11.md) [night-scrutiny-rutil-3-2026-12-11.py](night-scrutiny-rutil-3-2026-12-11.py) |

実在確認できた成果品パス: 225件。結果文字列にパスが無い完了件: 9件（束・手順・材料が別文書へ統合された件を含む。無いことと成果が無いことは別）。

実在しなかった表記（略記・統合先の可能性。05:00照合で確認）:

- Q-037: `files/recheck-2026-12-11-night-t02.md/f13.md`

## 5. 連絡の芯（数字は各文書が正。ここは並びだけ）

- 手前で量と陣地を稼ぐ形は本物だが、稼ぎの大半は通常の作り直しに溶ける。変換は薄いが相手より薄くない。
- 後方の非対称は全時間帯合算では固く、終盤はほぼ0の近辺（符号に意味を置かない）。中身は奪取でなく未完了パスとクリア等の量。
- 浅いクリアの価値はプレスの成果でなくクロスが届いた後のこぼれ。クロス全体の分母ではシュートはほぼ完了クロスから。
- 布陣は設定記録そのものが取れ、律速はOI当て先1点。指示の中身とコンディション値は未読でユーザー判断。
- 仙台1試合で再判定に届く項目は0件。介入の見返りを測った項目は無く、現行が最適という証明でもない（決定Cの根拠はここ）。

言ってはいけない言い方は `night-wording-consistency-2026-12-11.md` と `night-cross-check-2-2026-12-11.md` を正とする（この材料に写して二重化しない）。
