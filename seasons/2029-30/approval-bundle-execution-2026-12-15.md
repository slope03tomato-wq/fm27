# 承認束の実行記録（2026-12-15 04:05 ユーザー「推奨案で全部承認」）

対象: 統括が提示した統合束（2026-12-13夜分＋2026-12-14昼分＋2026-12-14夜分＋ECC導入分）。後回し可の3件（ファイル移動M-2、q147-logs配置、千葉戦の次の相手確認用スクショ依頼）は実行していない（q147-logs 12件はこのため未分類・未プッシュのまま残置）。

## 1. GitHubプッシュ

- 未プッシュ分を全てテーマ別コミットに分けて反映した（詳細は本書末尾の実行ログにコミット一覧を追記）。
- 配置は push_plan.py の規則に従い、新規テンプレート3件（template-gates／unresolved-item-template／work-loop-7steps）は common/templates/ へ配置する規則を push_plan.py へ追加した。未分類は q147-logs 12件（後回し可の対象）のみ。
- PNG画像63件は従来規則（ローカル正本＋ミラーのみ）でGitHubへ載せていない。

## 2. 大きな単体ファイルの扱い

- 上限超過の明細JSON 6件（night-phenomena-scan／minute-bins-canonical／f14-rows-forwardness／sequence-start-and-duration／t20-opponent-contrast／fixedobs-sendai-bundle）は、原典をローカル正本のまま、圧縮版（gzip→base64）のみをGitHubへ載せる扱いを継続・確定した。圧縮版を新規作成／現行化し、全件で復元→SHA-256完全一致を確認した。台帳は `large-json-transfer-2026-12-12.md` の「追加・更新収載（2026-12-15）」節。
- 仙台戦リプレイJSON（10,653,007バイト）等のリプレイJSONは規則12どおりGitHubへ載せない。

## 3. F-14公式表への反映

- 仙台分（13局面・被シュート2本・xG 0.1331）を同定義で公式表へ反映した。生成スクリプト `data-stock-maintenance-2026-12-11.py` の f14 の土台を f14-rows-forwardness 明細（全10試合）へ切り替えて再生成し、合算値が Q-189 の検算値と完全一致（ビハインド99局面・被シュート10本・xG1.2218）。
- 反映先: `f14-score-state-table-2026-12-11.md`／`.json`、`unresolved-reports-2026-12-10/U-14.md`（§1・§2・§5、卒業進捗99/200局面を明記）と `pdf/U-14.pdf`（再生成）、未解決シートのF-14セル。あわせて `f14-rows-forwardness-2026-12-11.json` の definitions／reproduction 文面を現行化した。判定・支持度・卒業条件は不変。

## 4. 候補N-1の統合

- 推奨案 (a) のとおり新規項目にせず、F-13への傍証統合＋新規試合での定点観測とした。
- 統合先: `unresolved-reports-2026-12-10/U-13.md` §2に「傍証レイヤー（ボロノイ）」節を追加（`pdf/U-13.pdf` 再生成）、`fixed-observation-backlog-2026-12-11.md` に定点観測16行目として登録、`voronoi-all-matches/plan-and-ledger-2026-12-13.md` に定点観測の節を追加、`night-q170-candidate-n1-draft-2026-12-13.md` の冒頭に確定記録を追記。F-13の判定・支持度・重要度は動かしていない。

## 5. mod採用の保留

- 顔mod v2.3／Real Name Fix V9は、ゲーム内ビルド番号（27.2.0+2531741か）の確認が取れるまで保留を確定した。何も導入していない。記録先: `night-mod-check-2026-12-14.md` 末尾「保留の確定（2026-12-15）」。

## 6. 補強範囲（WEリーグ優先）

- 来夏フリー獲得の母集団はまずWEリーグ内（2030-06-30満了82人）を優先する決定を、`teams/nojima-stella.md` の補強台帳（正本）「補強の物差し」へ追記し、「次の一手」節の未決定表記を決定済みに更新した。他リーグ・無所属への拡大は画面依頼1束と合わせて改めて判断する。

## 7. 千葉戦プレゼンのスタンバイ維持

- 提出せずスタンバイ維持を再確認した。記録先: `matches/2029-10-31-jef/match-sheet.md` の状態欄。
