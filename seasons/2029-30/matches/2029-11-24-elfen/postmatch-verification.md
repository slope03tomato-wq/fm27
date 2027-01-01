# 試合後検証集計 2029-11-24 ちふれASエルフェン埼玉（ノジマ=away）

シートへ流し込むのは下の7マーカー区間だけ（--sheet 指定時）。末尾の予想整合材料と再確認リストは、シートの該当欄へ人が転記・判定する材料で、スクリプトはシートのその欄に触らない。

<!-- POSTMATCH-VERIFICATION:START facts -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

**事実表**（90分制。保持率はpossessionフレーム比、公式値ではない）
|  | 得点 | xG | シュート | パス | ファイナルサード到達局面 | クロス（完了） | コーナー | 保持率% |
|---|---|---|---|---|---|---|---|---|
| ノジマ | 3 | 1.921 | 15 | 497 | 79 | 34（5） | 9 | 55.1 |
| 相手 | 0 | 0.626 | 7 | 556 | 60 | 13（2） | 5 | 44.9 |
クロス欄はセットプレー配球を含む全試行（基本量の照合用）。オープンプレーのみの本数・完了はJSONの crosses_open_play／crosses_open_play_completed（V1の分母はこちら）。
- ノジマの得点: 17:43 slot?/pid2000499814（xG0.0347）、73:44 slot?/pid2000232058（xG0.8451）、89:44 slot?/pid2000489017（xG0.0394）。シュート種別別 4 2、5 5、2 4、1 3、3 1（種別1＝得点）。スコア状態別の局面 同点 15、リード 90／シュート 同点 4、リード 11
- 相手の得点: なし。シュート種別別 2 3、5 2、4 2（種別1＝得点）。スコア状態別の局面 同点 14、ビハインド 85／シュート 同点 1、ビハインド 6

時間帯別（ノジマ保持率%）: 0〜15分 46.6、15〜30分 58.7、30〜45分 55.8、45〜60分 55.3、60〜75分 54.9、75〜90分（延長分含む） 58.6

**出場と負荷（ノジマ、フレーム在場からの推定）**
（該当なし。分母は上の数値を参照）

測れない分（0で埋めない）:
- 決定機数: 測れない。公式スタッツ画面の表示が正で、.fmlensだけでは数えない（V3。--clear-chances で公式値を渡した場合だけ記録する）
- 枠内シュート: 測れない。シュート種別2〜5の内訳定義が正本（FORMAT.md／fmlens_metrics.py）に無いため、種別別の本数だけ出す
- 終了時コンディション: 測れない。パーサーが読むフレームに無い（選手スタッツ画面が別途必要）
- 実際のスタメン・控え・交代の確定: フレーム在場からの推定まで。控えで出なかった選手は.fmlensに出ない（布陣画面が必要）
- 選手位置データ: この .fmlens には選手位置が記録されていない（全フレーム0人）。位置依存の指標（出場・負荷表、エリア内人数、受領位置）は測れない。イベント・ボール由来の基本量のみ集計した

記録の状態: フレーム23589、期間 1: 0:00〜48:00、2: 48:00〜94:56。0.5秒超のフレーム欠け0区間、22人未満のフレーム23589、フレーム欠けイベント0/1767件。欠けは未記録として扱い推測で埋めていない。
<!-- POSTMATCH-VERIFICATION:END facts -->

<!-- POSTMATCH-VERIFICATION:START v1 -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

**大宮の得点0点**（経路の内訳: なし）。得点者の内訳: なし。中央集中の再現は「得点に占める中央3人の割合」で見るが、同定できない得点は分母の扱いを分けて読む（1試合分は記述。C-20の判定は候補台帳側の蓄積で扱う）。

（該当なし。分母は上の数値を参照）

**大宮のクロス成功率（fmlens定義）**: 2/6（33.3%）。分母＝大宮のクロス試行6本（オープンプレー。セットプレー配球はオープンプレー集計から除外する全体ルールで除く。配球を含む全クロス試行は13本で、factsの基本量はこちらで照合する）、分子＝受け手に届いた本数。蹴ったレーン別 右ワイド 4、左ワイド 2。明細はJSONの v1.crosses。
- 定義差の明記: 材料側の「クロス成功率18%以下が5試合」は画面スタッツ（公式集計）の数え方であり、上のfmlens定義（受け手の有無）と一致するかは未確認。一致しない可能性があるため両定義を併記し、混ぜない。
<!-- POSTMATCH-VERIFICATION:END v1 -->

<!-- POSTMATCH-VERIFICATION:START v2 -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

**Nishio: 同定未了**（--roster に Nishio の pid が無い）。大宮の全選手をスロット別に出す。名前は推測しない。実スタメン画面と突き合わせて名簿を作り再実行する。

（該当なし。分母は上の数値を参照）
<!-- POSTMATCH-VERIFICATION:END v2 -->

<!-- POSTMATCH-VERIFICATION:START v3 -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

**大宮の得点0点／ノジマの得点3点**（対応の記録のみ。決定力の評価には使わない）。

**決定機数: 測れない**。決定機の定義は公式スタッツ画面の表示が正で、.fmlensだけでは数えない。公式スタッツ画像が届けば --clear-chances で公式値を記録する。得点経路の内訳（セットプレー・こぼれ球等）を分ける材料が無い限り、決定力の評価には使わない（観察の登録に留める）。

大宮の得点シーン: なし
<!-- POSTMATCH-VERIFICATION:END v3 -->

<!-- POSTMATCH-VERIFICATION:START v4 -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

「右」は大宮基準の右（ノジマから見た左）。座標は大宮の View で変換済み（lx+＝大宮の左、右からの供給は lx<0）。キーパス＝同じ局面で次の自軍ボールイベントがシュートになったパス/クロス（操作化）。

**対象選手: 同定未了**（対象名 未指定。先発発表で固定した名前を --v4-target か roster の _v4_target で渡し、pid を名簿へ入れる）。大宮の右（ファイナルサード）からの供給を全選手・スロット別に出す。名前は推測しない。

| 選手（スロット） | 供給本数 | 届いた本数 | クロス | キーパス |
|---|---|---|---|---|
| slot?/pid2000371211 | 3 | 3 | 0 | 3 |
| slot?/pid2000387727 | 3 | 2 | 2 | 1 |
| slot?/pid2000498896 | 1 | 1 | 1 | 0 |
| slot?/pid2000230779 | 1 | 1 | 0 | 1 |
| slot?/pid2000454785 | 1 | 0 | 1 | 0 |
<!-- POSTMATCH-VERIFICATION:END v4 -->

<!-- POSTMATCH-VERIFICATION:START v5 -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

**不採用のため集計対象外**（戦術提案候補1: MFRのマークを常に。採用した場合のみ --adopted-candidate1 で集計する）。
<!-- POSTMATCH-VERIFICATION:END v5 -->

<!-- POSTMATCH-VERIFICATION:START v6 -->
定義の版: FORMAT.md第9節（xGシュート単位帰属・セットプレー除外区間方式・レーン境界9.16/20.16m・lx+＝そのチームの左）＋fmlens_metrics.py（2026-12-11固定）。身体の向きはfmlensのangleで機械集計、番兵値361は全選手フレーム0件中0件を除外。局面単位の明細JSON: `/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30/matches/2029-11-24-elfen/verify-work/postmatch-verification.json`。記録のみで目標化しない、定性の最終判断はここでは出さない。

**不採用のため集計対象外**（戦術提案候補2: GKのプレスを常に。採用した場合のみ --adopted-candidate2 で集計する）。
<!-- POSTMATCH-VERIFICATION:END v6 -->

## 事前予想との整合材料（判定はしない）

```json
{
 "source": "match-sheet.md 検証1〜6（Q-250棚卸しの文言どおり）",
 "v1_material": "直近7試合で15得点、中央3人で11/15。クロス成功率は18%以下が5試合（画面スタッツの数え方）",
 "v1_this_match": {
  "goals": 0,
  "central3_goals": 0,
  "cross_rate_fmlens_pct": 33.3,
  "cross_completed": 2,
  "cross_total": 6
 },
 "v2_material": "Nishioは先発0回・交代出場14回で今季3得点、直近7試合でも交代出場から2得点（90分・90+2分）",
 "v2_this_match": {
  "status": "同定未了"
 },
 "v3_material": "直近リーグ5試合のうち決定機0が3試合、その3試合で計5得点",
 "v3_this_match": {
  "clear_chances": null,
  "omiya_goals": 0
 },
 "v4_material": "Oshima不在／Uzawa未確定。対象選手は先発発表で固定する",
 "v4_this_match": {
  "status": "同定未了",
  "target_name": null
 },
 "v5_v6": "戦術提案候補1・2は採用した場合のみ集計（不採用なら対象外）",
 "note": "1試合分は記述。群間差や設定変更の判定には使わない（決定C）"
}
```

## 未検証・未記録の再確認リスト

- 同定未了: Nishio／Kadowaki／Čule／Hasuwa。実スタメン画面と.fmlensのスロット/並びを突き合わせて --roster（pid推奨）を作り再実行する
- V4の対象選手が未指定。先発発表で右サイドの実配置を確定させ、--v4-target か roster の _v4_target で固定してから再実行する
- V3の決定機数は公式スタッツ画像が届けば --clear-chances で公式値を記録する（.fmlensでは数えない）
- V5・V6は戦術提案候補1・2を採用したかどうかの一言が前提。採用した場合は--adopted-candidate1／--adopted-candidate2 を付けて再実行する
- V1のクロス成功率は材料側（画面スタッツ）とfmlens定義の一致を流し込み前に確認する。一致しなければ両定義を併記し混ぜない
- 実際のスタメン＋控え・交代（時刻・選手）は布陣／選手スタッツ画面が正。フレーム在場は推定まで
- 空中戦・枠内シュート・終了時コンディションは.fmlensで測れない（factsの測れない分）。スタッツ画面で補うか欄を落とす
