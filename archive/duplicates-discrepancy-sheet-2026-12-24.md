# 重複58グループ 食い違いシート（Q-1318）

- 作成: 2026-12-24（Q-1318 実施時）
- 対象: fm27-clone 内の完全一致重複58グループ／116ファイル（MD5一致）
- 棚卸しの出典: `~/workspace/proactivity/token95-stream-duplicates-2026-12-22.md`（第1ラウンド）、`~/workspace/proactivity/token95-stream-r2-2026-12-22.md`（第2ラウンド分類下書き）
- 適用した判定ルール（2026-12-24 ユーザー決定）: 結論が同じものは統合する／結論が違うものは両方残す／食い違いはこのシートにまとめる
- 実施結果の要約: 同一内容55グループは archive 側コピーを削除して現行ツリー側へ統合（情報の喪失なし。全件で残す側のMD5不変を再確認済み）。保持1グループ（#40）、要判断2グループ（#35・#56）は両方残置し、理由を第2節に記録した。
- Q-1326 での決着（2026-12-24）: #40 は重複ルールの例外として確定（両方保持のまま）。#35 は正本を確定（正本＝goal files/ 直下の原本、clone 内の正式配置＝records/ 側。ファイル削除は未実施）。#56 は一本化を再実施し再発防止まで完了（正本＝cross-ledger 側の1ファイルのみ）。詳細は第2節の各「Q-1326」追記を参照。
- 削除したファイルは git の履歴に残るため、コミット後も復元可能。

## 第1節 統合を実施したグループ（同一内容55件）

全グループともMD5完全一致＝内容が同一であり、「同じ結論」として統合した。archive/README.md の定義（deleted-goal-files/ は「削除側にのみ残っていた、現行GitHubと内容が異なるテキスト資料」の保管場所）に照らしても、現行と完全一致するコピーは archive の収録対象の外にある（この定義と実態の食い違い自体が、今回の統合の根拠。詳細は第3節）。

| # | 削除した archive 側 | 残した現行ツリー側（正本） |
|---|---|---|
| 1 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/index.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/index.html` |
| 2 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/replay-2029-08-26-nagano.html` | `seasons/2029-30/data/fmlens/replay-2029-08-26-nagano.html` |
| 3 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/external-ai/87569eee-ad6d-48b0-9fd2-9485edb9c6be_4_wzpb.json` | `seasons/2029-30/data/external-ai/87569eee-ad6d-48b0-9fd2-9485edb9c6be_4_wzpb.json` |
| 4 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/external-ai/3c3c19a6-53d0-439f-8d9a-12fb0f9650be_3_oqq5.json` | `seasons/2029-30/data/external-ai/3c3c19a6-53d0-439f-8d9a-12fb0f9650be_3_oqq5.json` |
| 5 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/defense.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/defense.html` |
| 6 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/transition.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/transition.html` |
| 7 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/possession.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/possession.html` |
| 8 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/fourphase-animation.html` | `seasons/2029-30/data/fmlens/fourphase-animation.html` |
| 9 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/cover.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/cover.html` |
| 10 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/buildup-animation-nagano.html` | `seasons/2029-30/data/fmlens/buildup-animation-nagano.html` |
| 11 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/defense-animation-jef.html` | `seasons/2029-30/data/fmlens/defense-animation-jef.html` |
| 12 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/deck.css` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/deck.css` |
| 13 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/left-leak.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/left-leak.html` |
| 14 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/midfield-load.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/midfield-load.html` |
| 15 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/buildup-routes.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/buildup-routes.html` |
| 16 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/cross-bands.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/cross-bands.html` |
| 17 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/winger-value.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/winger-value.html` |
| 18 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/crossing.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/crossing.html` |
| 19 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/line-gaps.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/line-gaps.html` |
| 20 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/defense-transition.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/defense-transition.html` |
| 21 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/press-leftwide-data.json` | `seasons/2029-30/data/fmlens/press-leftwide-data.json` |
| 22 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/press-distance.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/press-distance.html` |
| 23 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/sasai-connection.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/sasai-connection.html` |
| 24 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/attack-transition.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/attack-transition.html` |
| 25 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/zone-map.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/zone-map.html` |
| 26 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/season-overview.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/season-overview.html` |
| 27 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/build_slides.py` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/build_slides.py` |
| 28 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/pdca-2029-30.md` | `seasons/2029-30/data/fmlens/pdca-2029-30.md` |
| 29 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/fourphase-2029-30.md` | `seasons/2029-30/data/fmlens/fourphase-2029-30.md` |
| 30 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/pdca-press-leftwide-2026-12-08.md` | `seasons/2029-30/data/fmlens/pdca-press-leftwide-2026-12-08.md` |
| 31 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/fm27-2d-analysis-script.md` | `seasons/2029-30/fm27-2d-analysis-presentation/fm27-2d-analysis-script.md` |
| 32 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/deep2d-2029-30.md` | `seasons/2029-30/data/fmlens/deep2d-2029-30.md` |
| 33 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/external-ai-discussions.md` | `seasons/2029-30/data/external-ai-discussions.md` |
| 34 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/background-2026-12-08.md` | `seasons/2029-30/data/fmlens/background-2026-12-08.md` |
| 36 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/make_charts.py` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/make_charts.py` |
| 37 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/deck.json` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/deck.json` |
| 38 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/urawa-matchday-sheet-2026-12-08.md` | `seasons/2029-30/analysis/urawa-matchday-sheet-2026-12-08.md` |
| 39 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/approval-pending-2026-12-08-docs-audit.md` | `seasons/2029-30/data/fmlens/approval-pending-2026-12-08-docs-audit.md` |
| 41 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/render_report.json` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/render_report.json` |
| 42 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/style_plan.json` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/style_plan.json` |
| 43 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/approval-pending-2026-12-08-background.md` | `seasons/2029-30/data/fmlens/approval-pending-2026-12-08-background.md` |
| 44 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/approval-pending-2026-12-08-pm.md` | `seasons/2029-30/data/fmlens/approval-pending-2026-12-08-pm.md` |
| 45 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/deck_plan.md` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/deck_plan.md` |
| 46 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/verdict-map.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/verdict-map.html` |
| 47 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/cross-abc.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/cross-abc.html` |
| 48 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/hypotheses.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/hypotheses.html` |
| 49 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/next-match.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/next-match.html` |
| 50 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/rejected-lessons.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/rejected-lessons.html` |
| 51 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/pending-tests.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/pending-tests.html` |
| 52 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/fmlens/approval-pending-pdca.md` | `seasons/2029-30/data/fmlens/approval-pending-pdca.md` |
| 53 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/slides/setpiece-defense.html` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/slides/setpiece-defense.html` |
| 54 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/style-plan-input.json` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/style-plan-input.json` |
| 55 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/meta.json` | `seasons/2029-30/fm27-2d-analysis-presentation/meta.json` |
| 57 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/data/2029-30/external-ai/MANIFEST.sha256` | `seasons/2029-30/data/external-ai/MANIFEST.sha256` |
| 58 | `archive/deleted-goal-files/fm27-tactics-and-recruitment/fm27-2d-analysis-presentation/.src/url_baseline.json` | `seasons/2029-30/fm27-2d-analysis-presentation/.src/url_baseline.json` |

- #57（MANIFEST.sha256）は #3・#4 の external-ai JSON 2件のSHA-256目録であり、#3・#4 の archive 側削除と連動させて archive 側を削除した。検証目録としての内容は、現行側に残る同一内容の MANIFEST.sha256 で完全に保持される（情報の喪失なし）。第2ラウンド下書きでは「方針判断と一体のため単独では決めない」とされていたが、今回のユーザー決定（同一内容は統合）がその方針に当たるため、連動実施としてここに明記する。

## 第2節 食い違い・保持・要判断（統合しなかった3件）

### #40 make_html.py（保持・意図的配置）

- 対象: `seasons/2029-30/analysis/phenomenon-03-visuals/make_html.py` と `seasons/2029-30/analysis/phenomenon-04-visuals/make_html.py`（MD5完全一致、3,304バイト）
- 食い違いの内容: 見かけは「同一ファイルの重複」だが、実態は「各フォルダに置く前提の共通スクリプト」で、重複という判定と設計意図が食い違う。
- 論点: スクリプト冒頭の NAME 辞書が両フォルダ名をキーに持ち、自分の置かれたフォルダ名（OUT.name）で出力ファイル名を切り替える。片方を削除すると、そのフォルダ側のHTML生成が止まる。
- 出典: make_html.py 5〜6行目の NAME 辞書。2026-12-18 の Q-331（ユーザー承認済みの重複5組整理）でも「自己位置依存設計のため据え置き」と判断された前例がある。
- 扱い: 両方保持（統合しない）。
- **Q-1326 での確定（2026-12-24）**: 本件を「ユーザーの重複ルール（同一内容は統合する）の例外」として正式に確定する。理由: (1) スクリプト冒頭（5〜6行目）の NAME 辞書が両フォルダ名をキーに持ち、`OUT.name`（自分の置かれたフォルダ名）で読み込むMDと出力HTMLのファイル名を切り替える自己位置依存設計であり、片方を削除すると削除した側フォルダのHTML生成が止まる。(2) Q-331（ユーザー承認済み）でも同じ理由で据え置きと判断された前例がある。Q-1326 実施時に両ファイルの現存とMD5一致（cbd82760630eedb1f200588acc23b768）を再確認した。ファイルの削除・変更は一切行っていない。今後の重複棚卸しでは、本件を「重複」として再び挙げないこと。

### #35 bundle-late-absorption-2026-12-11.md（要判断・両方残置）

- 対象: `seasons/2029-30/bundle-late-absorption-2026-12-11.md` と `seasons/2029-30/records/bundle-late-absorption-2026-12-11.md`（MD5完全一致、9,017バイト）
- 食い違いの内容: 内容は同一だが、どちらを正本とするかの参照が分裂しており、正本を一意に決められない。
- 論点: (1) records/morning-brief-materials-2026-12-11.md の相対リンクは records/ 側を指す（解決可能な唯一のリンク）。(2) records/closing-procedure-2026-12-11.md の `files/bundle-late-absorption-2026-12-11.md` という表記は、clone 内のどちらのコピーでもなく、clone 外の goal files/ 直下にある同名・同サイズの原本（`~/workspace/goals/fm27-tactics-and-recruitment/files/bundle-late-absorption-2026-12-11.md`）を指すとみられる。(3) seasons 直下側コピーへの参照は、今回の全件 grep では確認できなかった（「無い」とは断定しない）。正本を records/ 側に寄せる根拠は相対リンクのみで、seasons 直下側が置かれた経緯が不明なため、機械的には決め切れない。
- 出典: records/morning-brief-materials-2026-12-11.md 196行目、records/closing-procedure-2026-12-11.md 35行目、common/continuous-background/push_plan.py 204行目（basename のみの列挙で場所を特定できない）。
- 扱い: 両方残置し、正本の決定を統括・ユーザーの判断に残す。
- **Q-1326 での正本確定（2026-12-24、git履歴の実証による）**: Q-1318 時点では「機械的には決め切れない」としたが、git 履歴を精査した結果、正本を次のとおり確定できる。
  - **正本は goal files/ 直下の原本**（`~/workspace/goals/fm27-tactics-and-recruitment/files/bundle-late-absorption-2026-12-11.md`）。根拠: 作業記録（queue.json の Q-110 結果、records/closing-procedure-2026-12-11.md 35行目）が成果物の所在として `files/bundle-late-absorption-2026-12-11.md` を指している。3コピーとも MD5 完全一致（51742420b4ecc9f396f1d87c8ddad3c8）を Q-1326 で再確認した。
  - **clone 内の正式配置は records/ 側**。根拠: コミット 534a283（2026-12-14「リポジトリ整理: seasons/2029-30 直下の平置き654件を analysis/ と records/ へ再編」）で seasons 直下から records/ へ R100 リネーム（移設）されており、移設後の唯一の解決可能な相対リンク（morning-brief-materials-2026-12-11.md 196行目）も records/ 側を指す。
  - **seasons 直下の clone コピーは同期で復活した複製**。根拠: コミット b19ae7d（2026-12-19、2026-12-18夜ルーティン同期）で status A（再追加）として現れた。これは #56 の angle-ledger 側ファイルが同じコミットで復活したのと同一の経緯で、files/ 側の平置き配置が同期でそのまま写ったものであり、意図的な再配置ではない（初出はコミット 669ce53、2026-12-12 の承認束プッシュ）。
  - 実施範囲: Q-1326 では確定と記録までとし、ファイルの削除は行っていない。整理を進める場合は「records/ 側を残し seasons 直下コピーを削除」が上記の確定と整合する（統括の最終チェックでの判断材料として残す）。

### #56 cross-ledger-matches.json（要判断・両方残置）

- 対象: `seasons/2029-30/data/angle-ledger/cross-ledger-matches.json` と `seasons/2029-30/data/cross-ledger/cross-ledger-matches.json`（MD5完全一致、333バイト）
- 食い違いの内容: 「一本化済み」という記録と、「2ファイル登録が現行手順」という現行文書が食い違う。過去に統合を実施したのに、現在は重複状態に戻っている。
- 論点: (1) 2026-12-18 の Q-331（ユーザー承認済み）で cross-ledger 側へ一本化し angle-ledger 側を削除、スクリプトの読み先も付け替え、ROUTINE の手順も1か所へ追随した（コミット 4329072、議事録 meetings/2026-12-18-day.md 151行目）。(2) しかし同日夜のルーティン同期（コミット b19ae7d）で angle-ledger 側ファイルが再び追加され、(3) 現行の common/ROUTINE.md 497行目は再び「試合メタ登録ファイル2つ（angle-ledger 側と cross-ledger 側）へ明示登録する（2026-12-12承認 A-6(2)）」と定めている。つまり一本化の決定と、再生成・同期で戻った手順文が矛盾したまま併存している。今回ここで再び片方を消しても、手順の正本（routine-template 側）を直さない限り再発する。
- 出典: common/continuous-background/queue.json の Q-331 記録、seasons/2029-30/meetings/2026-12-18-day.md、git コミット 4329072（削除）と b19ae7d（再追加）、common/ROUTINE.md 497行目、angle-ledger/build_cross_ledger.py 271行目（読み先は cross-ledger 側を指す）。
- 扱い: 両方残置し、「一本化を再実施して手順文も直すか、2ファイル登録を正式な現行手順として認めるか」の決定を統括・ユーザーに残す。
- **Q-1326 での解決（2026-12-24）**: Q-331 の決定（一本化）を正とし、再実施＋再発防止まで完了した。
  - **正本の確定: 正本は cross-ledger 側の1ファイルのみ**（`seasons/2029-30/data/cross-ledger/cross-ledger-matches.json`、files/ 側は `files/data/2029-30/cross-ledger/cross-ledger-matches.json`）。根拠: (1) Q-331（2026-12-18、ユーザー承認済み）が cross-ledger 側を正本と決定済み。(2) 実働スクリプトの読み先は全て cross-ledger 側のみ（clone の angle-ledger/build_cross_ledger.py 271行目は cross-ledger 側を指し、cross-ledger/build_cross_ledger.py 277行目は自フォルダの正本を指す。angle-ledger 側コピーを読むスクリプトは存在しない)。(3) Q-1311（2026-12-24）のクロス台帳数え直しでも cross-ledger 側が正本として使われた。
  - **復活の仕組み（今回特定）**: Q-331 の変更（angle 側スクリプトの読み先付け替え＋angle 側ファイル削除）は clone 内でだけ実施され、同期元である goal files/ 側には適用されていなかった。files/ 側の angle-ledger/build_cross_ledger.py は旧読み先（自フォルダの `cross-ledger-matches.json`）のままで、angle 側ファイルも残っていたため、2026-12-18夜の同期（b19ae7d）が旧状態を clone へ写し戻した。clone 側だけ直しても再発する構造だった。
  - **実施した再発防止（同期元まで一体で修正）**:
    1. files/ 側 angle-ledger/build_cross_ledger.py 271行目を clone 側と同一文へ付け替え（diff がこの1行のみだったことを確認し、修正後に files/ 側と clone 側のスクリプトが完全一致）。
    2. angle-ledger 側の `cross-ledger-matches.json` を files/ 側・clone 側の両方から削除（内容は正本と MD5 完全一致だったため情報の喪失なし。clone 側は git 履歴から復元可能）。
    3. 手順文の修正: 「試合メタ登録ファイル2つ」の文面は routine-template.md には存在せず（テンプレート52行目は当該手順の正本を ROUTINE.md「分析データのストック」節と明示している）、実体は ROUTINE.md 本体にあった。files/ROUTINE.md 498行目と clone common/ROUTINE.md 497行目の当該節を「登録ファイルは cross-ledger 側の1つだけ（Q-331 で一本化済み）」へ書き換えた（両ファイルで同一の置換を実施し、他の差分には触れていない）。あわせて build_routines.py を実行し、テンプレート・昼・夜本文に当該文面が無いことと、再生成で昼・夜本文が変わらないことを確認した。
    4. 残る「2つ」記述は seasons/2029-30/analysis/postmatch-fixed-observation-2026-12-11.md（A-6(2) の決定当時の記録文書）内のもののみで、これは当時の決定の記録として改変しない。現行手順は ROUTINE.md が正本であり、Q-331 が A-6(2) の2ファイル登録を上書き済みという関係をここに明記する。
  - 検証: 両ツリーの build_cross_ledger.py（計4ファイル）が py_compile を通過。正本ファイルは両ツリーに現存し MD5 不変（7fa5542bc6f2d54aeb1a48ad9cb9f73b）。github-export/fm27/common/ROUTINE.md はスナップショット同期側のコピーのため本作業では触れていない（次回スナップショット同期で追随する想定。統括確認事項として実施レポートに記載）。

## 第3節 解消した食い違い（archive の定義と実態）

- archive/README.md は deleted-goal-files/ を「削除側にのみ残っていた、現行GitHubと内容が異なるテキスト資料85点」の保管場所と定義している。しかし実態として、現行ツリーと完全一致するコピーが55件混在していた（定義と実態の食い違い）。
- 今回の統合で archive 側の完全一致コピー55件を削除し、archive の中身を自身の定義（現行と異なる資料のみ）に一致させた。残る archive 内ファイルは33件（二重管理だった旧置き場の記録・バイナリ目録・現行と異なる旧版資料）。
- なお、push_plan.py に記載のある media-generation-*.json の archive 側12件は「削除済みファイルの保管という場所の性格上、残置」と明示された別件であり、今回の58グループには含まれず、手を付けていない。
