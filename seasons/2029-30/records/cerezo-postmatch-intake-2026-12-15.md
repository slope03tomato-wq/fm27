# セレッソ大阪戦 試合後データ取り込み記録（2026-12-15 21:38 ユーザー指示）

## 最終状態（2026-12-15 22:15 更新）: **全42件の取得・登録完了**

- Captures 全42件（`.fmlens` 1件＋PNG 41件）はすべて完全な形で
  取得し、登録まで完了した。未取得は0件。
- 残っている手続きは2つだけ: ①GitHubプッシュ（接続リセットが
  続いており未完了。2026-12-15 22:15 に1回試行したが接続
  リセットで失敗。クローンは origin/main より3コミット先行
  （ea5b532、f404eeb、0a63d2d）でローカルコミットまで完了）
  ②OneDrive側の削除（プッシュ成功後に実施する取り決めのため
  未実施。全42件が削除可能側になった）。

## 状態（実施済み、2026-12-15 21:45〜21:52）

- OneDrive「動画/Captures」をフォルダごとダウンロードした ZIP 1本
  （約7.0MB、21:45着）を受け取り、後段の取り込みを実施した。
- **注意: この ZIP は不完全だった。** 終端の中央ディレクトリが欠落し、
  3件目のエントリの途中で切れていた。ローカルヘッダ走査で復旧を試み、
  3件中2件はデータディスクリプタのサイズ・CRC32 照合まで一致して
  完全復旧できた。残り1件（PNG）は IDAT の途中で切れており復旧不可。
  - 完全復旧: セレッソ戦 `.fmlens`（2,136,308 bytes、CRC照合OK）、
    順位表 PNG（2,853,281 bytes、CRC照合OK・IEND まで完結）
  - 復旧不可: `Football Manager 27 2026_12_15 21_31_59.png`
    （取得できたのは先頭 2,011,136 bytes のみで画像として成立しない。
    ローカル正本へは登録していない）
  - ZIP の切断位置より後ろに別のファイルが続いていた可能性は否定
    できない。再ダウンロード時は Captures フォルダ内の全件と突き
    合わせること。
- OneDrive側の削除は本作業では行っていない（下記「削除可否」）。

## 登録結果

### セレッソ大阪戦（2029-11-03、ホーム、ノジマ 2-0 セレッソ）

| ファイル | 登録先 | 処理 |
|---|---|---|
| セレッソ戦 `.fmlens` | `data/2029-30/fmlens/2029-11-03-ノジマステラ神奈川相模原-vs-セレッソ大阪ヤンマーレディース-2-0.fmlens` ＋ MANIFEST-fmlens.csv（12件目、2,136,308 bytes、SHA256 `383e91a771ea99eed958bcdd67fe6b987dc1adcabd38fcbb217c8c09a3f152c5`） | 登録済み |
| replay JSON | `data/2029-30/fmlens/replay-2029-11-03-cerezo.json`（10,264,144 bytes、23,159フレーム） | 変換済み（取り込み完了のルールどおり変換まで実施）。GitHubへは `replay-2029-11-03-cerezo.json.gz.b64`（gzip→base64）でバックアップする分を用意し、ローカルコミット（ea5b532）まで完了。プッシュは接続リセットで失敗し未完了（再試行待ち） |
| 試合後画面 1件 | `data/2029-30/images/2029-11-03-cerezo-postmatch/01-standings/01-we-league-table-2029-11-18.png` ＋フォルダ内 MANIFEST.csv | WEリーグ順位表（ゲーム内2029/11/18時点の画面。ノジマ4位・勝点18、セレッソ8位・勝点9）として分類・登録 |

- 試合結果の分析・検証は本作業に含めない（次工程）。

## 削除可否（OneDrive側）

- **削除可能（登録＋バックアップの照合が取れたもの）**: Captures 内の
  以下の2件。
  - `2029-11-03-ノジマステラ神奈川相模原-vs-セレッソ大阪ヤンマーレディース-2-0.fmlens`
  - `Football Manager 27 2026_12_15 21_31_00.png`
- **削除不可（残すもの）**: `Football Manager 27 2026_12_15 21_31_59.png`
  はローカルへ完全な形で取得できていないため、再取得が済むまで
  OneDrive側に残すこと。あわせて、ZIP 切断のため未取得のファイルが
  他にもある可能性が否定できないので、削除前に Captures フォルダの
  全件一覧と本記録を突き合わせること。

## 追記（2026-12-15 21:52 着の第2便 ZIP、21:55 実施）

- OneDrive_1_2026-12-15.zip（8,374,484 bytes）も終端の中央ディレクトリ
  が欠落した不完全な ZIP だった。ローカルヘッダ走査＋データディス
  クリプタのサイズ・CRC32 照合で、3エントリ中2件を完全復旧した。
  3件目の `21_32_41.png` は IDAT の途中で切れており復旧不可
  （取得できたのは先頭 1,966,080 bytes のみ、未登録）。
  - 完全復旧・登録済み（いずれも PNG として IEND まで完結）:
    - `Football Manager 27 2026_12_15 21_31_59.png`（3,450,306 bytes）
      → `02-next-opponent-fixtures/01-rb-omiya-fixtures-2029-30.png`
      （RB大宮の試合日程・次戦プレビュー）として分類・登録。
      前便で復旧不可だったファイルがこれで取得済みになった。
    - `Football Manager 27 2026_12_15 21_32_19.png`（2,957,847 bytes）
      → `03-next-opponent-match/01-inac-vs-rb-omiya-cracie-cup-2029-10-07.png`
      （クラシエカップ INAC神戸 3-3P RB大宮の試合スタッツ画面）
      として分類・登録。
  - フォルダ内 MANIFEST.csv に No.2・No.3 として追記済み。
- **取得状況の累計**: Captures 全42件（`.fmlens` 1件＋PNG 41件）の
  うち取得・登録済みは4件（`.fmlens`、`21_31_00`、`21_31_59`、
  `21_32_19`）。**未取得は PNG 38件**（下記一覧）。
- 削除可否の更新: `21_31_59.png` は取得・登録が済んだため、上記の
  「削除不可」から外れる（削除の実行はプッシュ完了後、他の削除可能
  ファイルと同じ条件で）。`21_32_19.png` も同様に削除可能側。
  未取得の38件は OneDrive 側に残すこと。

### 未取得ファイル一覧（PNG 38件、OneDrive 側に残すもの）

- `Football Manager 27 2026_12_15 21_32_41.png`（第2便で途中まで取得・復旧不可）
- `Football Manager 27 2026_12_15 21_32_57.png`
- `Football Manager 27 2026_12_15 21_33_11.png`
- `Football Manager 27 2026_12_15 21_33_26.png`
- `Football Manager 27 2026_12_15 21_33_40.png`
- `Football Manager 27 2026_12_15 21_33_53.png`
- `Football Manager 27 2026_12_15 21_34_11.png`
- `Football Manager 27 2026_12_15 21_34_18.png`
- `Football Manager 27 2026_12_15 21_34_37.png`
- `Football Manager 27 2026_12_15 21_34_43.png`
- `Football Manager 27 2026_12_15 21_34_48.png`
- `Football Manager 27 2026_12_15 21_34_53.png`
- `Football Manager 27 2026_12_15 21_34_57.png`
- `Football Manager 27 2026_12_15 21_35_03.png`
- `Football Manager 27 2026_12_15 21_35_10.png`
- `Football Manager 27 2026_12_15 21_35_14.png`
- `Football Manager 27 2026_12_15 21_35_19.png`
- `Football Manager 27 2026_12_15 21_35_24.png`
- `Football Manager 27 2026_12_15 21_35_29.png`
- `Football Manager 27 2026_12_15 21_35_34.png`
- `Football Manager 27 2026_12_15 21_35_38.png`
- `Football Manager 27 2026_12_15 21_35_42.png`
- `Football Manager 27 2026_12_15 21_35_46.png`
- `Football Manager 27 2026_12_15 21_35_55.png`
- `Football Manager 27 2026_12_15 21_35_59.png`
- `Football Manager 27 2026_12_15 21_36_04.png`
- `Football Manager 27 2026_12_15 21_36_08.png`
- `Football Manager 27 2026_12_15 21_36_14.png`
- `Football Manager 27 2026_12_15 21_36_20.png`
- `Football Manager 27 2026_12_15 21_36_23.png`
- `Football Manager 27 2026_12_15 21_36_28.png`
- `Football Manager 27 2026_12_15 21_36_34.png`
- `Football Manager 27 2026_12_15 21_36_38.png`
- `Football Manager 27 2026_12_15 21_36_43.png`
- `Football Manager 27 2026_12_15 21_36_47.png`
- `Football Manager 27 2026_12_15 21_36_51.png`
- `Football Manager 27 2026_12_15 21_37_15.png`
- `Football Manager 27 2026_12_15 21_41_17.png`

## 追記（2026-12-15 21:56〜22:03 着の第3便、22:05 実施）

- 届いたもの: 個別 PNG 2件（`21_32_41.png`、`21_32_57.png`）と
  ZIP 2件（OneDrive_3_2026-12-15.zip 10,971,347 bytes、
  OneDrive_1_2026-12-15.zip 9,204,701 bytes）。
- 個別 PNG 2件はいずれも全チャンク CRC 照合 OK・IEND まで完結を
  確認した。
- ZIP 2件はいずれも終端の中央ディレクトリが欠落した不完全な ZIP
  だった（エントリは stored 形式＋データディスクリプタ）。次ヘッダ
  位置で区切り、データディスクリプタのサイズ・CRC32 照合で完全な
  エントリだけを復旧した。
  - OneDrive_3: 完全復旧4エントリ中3件（`21_31_59`、`21_32_19`、
    `21_32_41`）。`21_32_57` は途中で切断（先頭 1,605,632 bytes
    のみ、この便では復旧不可。ただし個別 DL で完全取得済み）。
  - OneDrive_1: 完全復旧4エントリ中3件（`21_32_57`、`21_32_41`、
    `21_33_11`）。`21_33_26` は途中で切断（先頭 348,160 bytes
    のみ、復旧不可・未取得のまま）。
  - ZIP から復旧した `21_32_41`・`21_32_57` は個別 DL 分と
    SHA256 が完全一致した。
- **今回の新規登録は3件**（いずれも `03-next-opponent-match` へ
  分類、フォルダ内 MANIFEST.csv に No.4〜6 として追記済み）:
  - `Football Manager 27 2026_12_15 21_32_41.png`（2,957,222 bytes）
    → `02-albirex-niigata-vs-rb-omiya-cracie-cup-2029-10-13.png`
    （クラシエカップ 新潟L 0-3 RB大宮の試合スタッツ画面）
  - `Football Manager 27 2026_12_15 21_32_57.png`（2,943,100 bytes）
    → `03-rb-omiya-vs-cerezo-we-league-2029-10-24.png`
    （WEリーグ RB大宮 3-0 セレッソの試合スタッツ画面）
  - `Football Manager 27 2026_12_15 21_33_11.png`（2,955,879 bytes、
    ZIP OneDrive_1 から復旧）
    → `04-beleza-vs-rb-omiya-we-league-2029-10-28.png`
    （WEリーグ ベレーザ 3-3 RB大宮の試合スタッツ画面）
- **取得状況の累計**: Captures 全42件（`.fmlens` 1件＋PNG 41件）の
  うち取得・登録済みは7件（`.fmlens`、`21_31_00`、`21_31_59`、
  `21_32_19`、`21_32_41`、`21_32_57`、`21_33_11`）。
  **未取得は PNG 35件**（下記一覧が最新）。
- 削除可否の更新: 今回取得した3件（`21_32_41`、`21_32_57`、
  `21_33_11`）も削除可能側へ移る（削除の実行条件は従来どおり、
  プッシュ完了後・他の削除可能ファイルと同じ条件）。未取得の
  35件は OneDrive 側に残すこと。

### 未取得ファイル一覧（PNG 35件、2026-12-15 22:05 時点・最新）

- `Football Manager 27 2026_12_15 21_33_26.png`（第3便で途中まで取得・復旧不可）
- `Football Manager 27 2026_12_15 21_33_40.png`
- `Football Manager 27 2026_12_15 21_33_53.png`
- `Football Manager 27 2026_12_15 21_34_11.png`
- `Football Manager 27 2026_12_15 21_34_18.png`
- `Football Manager 27 2026_12_15 21_34_37.png`
- `Football Manager 27 2026_12_15 21_34_43.png`
- `Football Manager 27 2026_12_15 21_34_48.png`
- `Football Manager 27 2026_12_15 21_34_53.png`
- `Football Manager 27 2026_12_15 21_34_57.png`
- `Football Manager 27 2026_12_15 21_35_03.png`
- `Football Manager 27 2026_12_15 21_35_10.png`
- `Football Manager 27 2026_12_15 21_35_14.png`
- `Football Manager 27 2026_12_15 21_35_19.png`
- `Football Manager 27 2026_12_15 21_35_24.png`
- `Football Manager 27 2026_12_15 21_35_29.png`
- `Football Manager 27 2026_12_15 21_35_34.png`
- `Football Manager 27 2026_12_15 21_35_38.png`
- `Football Manager 27 2026_12_15 21_35_42.png`
- `Football Manager 27 2026_12_15 21_35_46.png`
- `Football Manager 27 2026_12_15 21_35_55.png`
- `Football Manager 27 2026_12_15 21_35_59.png`
- `Football Manager 27 2026_12_15 21_36_04.png`
- `Football Manager 27 2026_12_15 21_36_08.png`
- `Football Manager 27 2026_12_15 21_36_14.png`
- `Football Manager 27 2026_12_15 21_36_20.png`
- `Football Manager 27 2026_12_15 21_36_23.png`
- `Football Manager 27 2026_12_15 21_36_28.png`
- `Football Manager 27 2026_12_15 21_36_34.png`
- `Football Manager 27 2026_12_15 21_36_38.png`
- `Football Manager 27 2026_12_15 21_36_43.png`
- `Football Manager 27 2026_12_15 21_36_47.png`
- `Football Manager 27 2026_12_15 21_36_51.png`
- `Football Manager 27 2026_12_15 21_37_15.png`
- `Football Manager 27 2026_12_15 21_41_17.png`

## 追記（最終便・個別ダウンロード38件、2026-12-15 22:15 実施）: 全42件そろった

- ZIP方式が繰り返し途中で切れたため、残りの PNG 38件
  （`21_32_41`〜`21_41_17`）は個別ダウンロードで全件そろった。
- **完全性の確認**: 38件すべてについて PNG として完結
  （IEND まで到達）し、全チャンクの CRC 照合も OK。サイズも
  OneDrive 表示と一致する範囲だった。
- **重複の照合**: 38件のうち登録済みだった3件
  （`21_32_41`、`21_32_57`、`21_33_11`）は SHA256 が既登録分と
  完全一致したため、二重登録はしていない。
- **今回の新規登録は35件**。フォルダ内 MANIFEST.csv に
  No.7〜41 として追記済み（登録後の検証で41行すべて
  バイト数・SHA256 一致を確認）:
  - `03-next-opponent-match` へ3件（No.7〜9）: RB大宮の直近
    3試合のスタッツ画面（2029/10/31 浦和戦 2-0、2029/11/10
    新潟L戦 1-1、2029/11/14 INAC神戸戦 0-1）。
  - `04-next-opponent-players`（新設）へ30件（No.10〜11、
    12〜39）: RB大宮トップチーム選手一覧2件と、選手プロ
    フィール・能力値画面28件（Craig、Čule、Edri、Hasuwa、
    Ima、Ito、Iwatani、Kadowaki、Makino、Medić、Mizumura、
    Moriguchi、Moteki、Nishio、Norimatsu、Oga、Ogikubo、
    Onozuka、Osawa、Oshima、Pizarro、Sampei、Sato、
    Shirasaki、Takahashi、Uzawa、Yamanochi、Chinen）。
    注目点: キャプテン Oshima はハムストリングの張りで
    故障中（復帰まで2-9日）、Uzawa は足首の捻挫（1-3日）、
    Sato はイエロー累積3/4。いずれも 2029/11/18 ノジマ戦の
    対戦可否に関わるため次工程のスカウティングで要確認。
  - `06-own-team`（新設）へ1件（No.40）: 自チーム
    Nonoka Nagao のプロフィール画面。
  - `05-next-opponent-lineup`（新設）へ1件（No.41）:
    RB大宮の予想ラインナップ（4-2-3-1）と対戦相手指示画面。
- **取得状況の累計（最終）**: Captures 全42件（`.fmlens` 1件
  ＋PNG 41件）のすべてが取得・登録済み。**未取得は0件**。
- 削除可否の更新: 全42件が登録＋照合済みのため、全件が
  削除可能側になった。ただし削除の実行は従来どおり
  GitHubプッシュ成功後（本記録の時点ではプッシュ未完了の
  ため OneDrive 側は全件残したまま）。
