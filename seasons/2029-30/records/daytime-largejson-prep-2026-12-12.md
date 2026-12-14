# 明細JSON残り5件の .json.gz.b64 作成と復元検証（Q-126、2026-12-12）

承認待ち D-1 の準備作業。413で弾かれた明細JSON 6件のうち、先行収載済み1件
（right-sb-downstream）を除く残り5件について、方式B（gzip圧縮→base64テキスト化）の
`.json.gz.b64` を作成し、既存の復元スクリプトで復元→SHA-256照合まで検証した。
**GitHubへのプッシュ・収載はしていない**（D-1承認後の作業）。原典JSONは変更していない。

- 方式: `large-json-transfer-2026-12-12.md` の方式Bどおり。gzip level 9 →
  base64（76桁折返し、`base64.encodebytes` 相当）。テストスクリプト
  `continuous-background/large-json-transfer-test-2026-12-12.py` と同じ生成方法。
- 復元検証: `continuous-background/large-json-restore.py <file.json.gz.b64> -o <復元先> --sha <原典SHA-256完全値>`
  を5件全てに実行（復元先は `/tmp/q126-restore/`、原典を上書きしないため）。
  あわせて復元ファイルと原典のバイト同一を `cmp` でも確認した。
- 原典SHA-256台帳: `large-json-transfer-2026-12-12.md` の表（接頭辞表記）。
  本作業では原典から完全値（64桁）を実測し、接頭辞が台帳と一致することを確認したうえで
  完全値を照合に使った。

## 結果（5件／対象5件）

| 略称 | 原典ファイル | 原典サイズ（バイト） | .b64ファイル | .b64サイズ（バイト） | 原典SHA-256（完全値） | SHA照合 | 復元検証 |
|---|---|---:|---|---:|---|---|---|
| press-asymmetry-time | press-asymmetry-time-2026-12-11.json | 10,069,224 | press-asymmetry-time-2026-12-11.json.gz.b64 | 623,137 | 758e9584dc03f2c45f9aea4325be3b5a69adaf62006febe6d14534a3b1ed260a | 一致（1/1） | 復元 10,069,224バイト・終了コード0・cmpバイト同一 |
| night-phenomena-scan | night-phenomena-scan-2026-12-11.json | 8,438,241 | night-phenomena-scan-2026-12-11.json.gz.b64 | 589,237 | 27d4c65f3e06b166b4f3dcba07541cc44ec58277c8c27ed6cdc6644c1af62abe | 一致（1/1） | 復元 8,438,241バイト・終了コード0・cmpバイト同一 |
| night-zone-scan | night-zone-scan-2026-12-11.json | 8,253,649 | night-zone-scan-2026-12-11.json.gz.b64 | 603,733 | d1c89dae74333de7f51937191c0b3850d0ce35a53b58a7be9810e293d36c2eb7 | 一致（1/1） | 復元 8,253,649バイト・終了コード0・cmpバイト同一 |
| recheck-t02 | recheck-2026-12-11-night-t02.json | 7,281,422 | recheck-2026-12-11-night-t02.json.gz.b64 | 583,904 | 766c8f8ea747a084454a559852f0a329c4e2aa7359d973faf49b21b85befe787 | 一致（1/1） | 復元 7,281,422バイト・終了コード0・cmpバイト同一 |
| oi-effect-pilot | oi-effect-pilot-2026-12-11.json | 5,066,526 | oi-effect-pilot-2026-12-11.json.gz.b64 | 272,305 | 0a6ff049ab991de4daee258228f2c2cddea485eb2425025fff56853b9c065c95 | 一致（1/1） | 復元 5,066,526バイト・終了コード0・cmpバイト同一 |

- 合計: 原典 39,109,062バイト（5件）→ .b64 2,672,316バイト（5件）。
  先行収載済み right-sb-downstream の .b64（296,767バイト）と合わせると
  6件で 2,969,083バイト。
- 判定（分母つき）: .b64作成 5/5件、復元スクリプト終了コード0が 5/5件、
  SHA-256完全一致 5/5件、cmpバイト同一 5/5件、失敗 0/5件。
- .b64サイズ5件全てが `large-json-transfer-2026-12-12.md` の方式B内訳表の値と
  バイト単位で完全一致した（生成方法の再現確認 5/5件）。
- 原典の不変確認: 作業後に原典5件を再ハッシュし、作業前の値と 5/5件一致
  （原典JSONは変更なし）。
- 置き場所: 5件とも原典と同じ `files/` 直下に置いた
  （例: `files/press-asymmetry-time-2026-12-11.json.gz.b64`）。

## 気づき（2点、判断は統括へ）

1. 先行収載済み right-sb-downstream のローカル .b64 の実在場所は `files/` 直下ではなく
   `github-export/fm27/seasons/2029-30/analysis/right-sb-downstream-2026-12-11.json.gz.b64`
   （296,767バイト、復号すると原典とSHA完全一致を確認済み）だった。
   本作業は指示文の「元ファイルと同じディレクトリ（files/ 直下）」を正として
   5件を `files/` 直下に置いた。収載時に置き場所をどちらへ揃えるかは D-1 の承認時に確認されたい。
2. `large-json-transfer-2026-12-12.md` の「6件合計 2,969,105バイト」は、同書の内訳表の
   6値の合計（実測とも一致する 2,969,083バイト）と22バイト食い違う。件別の値は全て実測と
   一致しているため合計行だけの計算違いとみられる。本書では訂正していない（報告のみ）。

## 次の手（承認後）

- D-1承認後に、5件の .b64（合計 2,672,316バイト）を `seasons/2029-30/` へ収載する。
  本作業ではプッシュ・収載は一切していない。

作業時間の目安: 約5分（原典・台帳・復元スクリプトの確認約2分、.b64生成は実測約2秒、復元検証5件の実行と照合約1分、記録作成約2分）。
