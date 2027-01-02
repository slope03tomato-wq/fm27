# 千葉戦 再修正3 検証ログ（2027-01-02）

対象外: ロゴ画像、選手写真、締めの生成画（依頼どおり。締め生成画は既存ファイルを同梱のみ）。

## 文字数比較
- プレゼン: 修正前 27327B・12581字 → 修正後 29772B・13948字
- 台本: 修正前 40041B・17826字 → 修正後 46784B・20628字
- 台本3層: 必須19件／余裕20件／根拠19件（修正前 必須19／余裕20／根拠19）

## ファイル一覧（サイズ・sha256先頭12桁）
- jef-2029-12-15-presentation.md: 29772B sha256 374458f8a4ab
- jef-2029-12-15-script.md: 46784B sha256 3dd016273360
- jef-rework3-audit-2027-01-02.md: 11074B sha256 ef50bcd0250d
- jef-data-ledger.md: 6667B sha256 38479ec4be26
- jef-claim-ledger.md: 4252B sha256 64ca443ac59d
- jef-asset-ledger.md: 4052B sha256 8adf41cae781
- jef-bench-sheet.md: 3741B sha256 d4dac51ebc15
- prematch-presentation-format.md: 17758B sha256 7acd0ae19980
- prematch-script-format.md: 6453B sha256 43de7415ac1f
- prematch-presentation-checklist.md: 6337B sha256 7b5fc26670bd
- prematch-script-checklist.md: 4277B sha256 4da81ac0da39
- rework3_apply.py: 76204B sha256 0f1d409a42a9
- verify_prematch.py: 6230B sha256 1be729886cec
- jef-verification-gate-result.md: 1995B sha256 8b714e97ec07
- avg-positions-2029-10-31.svg: 5905B sha256 e1d670ac1d84
- jef-goal-scenes.svg: 2004B sha256 69fc8b7afc51
- jef-pitch-1-nojima-possession.svg: 3262B sha256 60f8fb7cbd88
- jef-pitch-2-chiba-possession.svg: 3352B sha256 cef5da06df99
- jef-predicted-formation.svg: 3048B sha256 fddb3079f7b5
- jef-matchup1-closeup.svg: 2405B sha256 b25e83d06b08
- jef-matchup2-closeup.svg: 2417B sha256 44b9ae1edc6a
- jef-ability-nielsen.svg: 2519B sha256 adeb602b8d36
- jef-ability-ogawa.svg: 2516B sha256 ae3c69e6628b
- jef-ability-murphy.svg: 2516B sha256 497d8d1a7275
- jef-negtrans-chart.svg: 3946B sha256 560f3d0df323
- jef-postrans-chart.svg: 3940B sha256 51f775abf8e0
- jef-closing-generated.webp: 436716B sha256 e232dac4cb8f

## 禁止語・管理情報検索（プレゼン）
- 主張C: 0件
- 監査表: 0件
- current-tactics-settings: 0件
- 原データで確認: 0件
- 定義変更: 0件
- 分母は: 0件
- 補足：: 0件
- 画面で確認: 0件
- 補足実測: 0件
- 定型図表: 0件
- 別分母: 0件
- セーブ抽出: 0件
- fmlens: 0件
- 測定なし: 0件
- 未確定: 0件
- 同定未了: 0件

- 主張ID表記（C+2桁）: 0件
- スライド数: 19

## 数値突き合わせ
- 陣形候補: 75+10+15=100%
- 千葉得点 15/11=1.3636→1.36、失点 8/11=0.7272→0.73。ノジマ得点 19/11=1.7272→1.73、失点 11/11=1.00
- ノジマ直近5試合リーグ: 千葉1-2敗、セレッソ2-0勝、大宮1-3敗、INAC0-1敗、エルフェン3-0勝＝2勝3敗・7得点6失点
- クロス種類別: 低＋カットバック完了5/試行17=29.4%、高完了0/試行17=0.0%、全クロス34本
- 再奪取: 千葉33/193=17.1%・59/193=30.6%、ノジマ21/195=10.8%・39/195=20.0%
- 到達率: 千葉37/165=22.4%、ノジマ68/168=40.5%
- 検証ゾーン中心値: 千葉プログレッシブパス52.6/試合の15分換算8.77本を様子見帯の中心に置いた
- 自チーム先発実績・PK能力・コーナー/フリーキック/ヘディング能力は抽出CSVと照合

## 図の目視確認
- ネガトラ図表: grouped barとプレス成功率パネル、リーグ平均22.54の基準線を描画確認
- ポジトラ図表: 到達率の両チーム比較、ドリブル13.0対平均10.04・決定機2.0対平均2.34の基準線を描画確認
- 平均位置図: 両チーム別パネル化し、選手名の重なりが無いことを描画確認（座標は実測のまま）
- 失点の仕組み図・マッチアップ図: 矢印がラベルを潰していないこと、SasaiがAMC位置、中央ゾーンのクローズアップを描画確認
- 能力値バー: 各6項目、軸上限20表示を描画確認
- 描画方法: SVGを画像化して目視。スライド全体の描画PDF目視は未実施（描画手段なし、統括側）

## 検証ゲート
- verify_prematch.py 実行結果は jef-verification-gate-result.md（40/40合格）

## 残る部分合格
- 描画での配置・空白確認とPDF作成（統括側）
- 戦術指示の正式表示「低く速いクロス」「ミドルブロック」と現在値のゲーム画面照合（統括側。現在値出典は2029-10-24記録、以降の変更記録は受領資料に無し）
