# 明細JSON 6件の転送方式テスト（2026-12-12）

ユーザー指示「次の17時には承認できるように、やり方を試してみてね」を受けて、
GitHubプッシュで HTTP 413 になった明細JSON 6件について、圧縮・分割・Git LFSを
実測で比較した。**明細は正本として欠損なし**が条件。全方式で復元後の
SHA-256 が原典と完全一致することを確認済み。

## 対象6件と原典SHA-256

| 略称 | ファイル | 原典バイト | SHA-256 |
|---|---|---:|---|
| press-asymmetry-time | press-asymmetry-time-2026-12-11.json | 10,069,224 | 758e9584dc03… |
| night-phenomena-scan | night-phenomena-scan-2026-12-11.json | 8,438,241 | 27d4c65f3e06… |
| night-zone-scan | night-zone-scan-2026-12-11.json | 8,253,649 | d1c89dae7433… |
| recheck-t02 | recheck-2026-12-11-night-t02.json | 7,281,422 | 766c8f8ea747… |
| oi-effect-pilot | oi-effect-pilot-2026-12-11.json | 5,066,526 | 0a6ff049ab99… |
| right-sb-downstream | right-sb-downstream-2026-12-11.json | 5,017,721 | 7a35a4c83f81… |

合計 44,126,783 バイト。失敗の境界は実績から 4.56MB成功／5.01MB失敗で、
1回の push_files 呼び出しの実効上限は約5MB級（明細JSONは引用符等の
エスケープでリクエスト側がさらに膨らむ）。

## 実測結果

| 方式 | 6件合計 | 最大の1件 | 復元検証 | 判定 |
|---|---:|---:|---|---|
| **B. gzip→base64テキスト** | **2,969,083 バイト** | 623,137（press） | ローカル復号＋**GitHub読み戻しまで完全一致** | **推奨** |
| A. 行境界バイト分割（≤3.0MB） | 17チャンク（原典と同量） | チャンク最大 3,000,000 | 連結でSHA完全一致・各チャンクUTF-8妥当 | 代替可 |
| C. minify単独 | 約80%にしか減らない | press 8,165,850 | JSON等価は確認 | 不可（4/6件が上限超のまま） |
| D. gzipバイナリのまま | 1,996,569 バイト | 461,282 | — | 不可（push_filesはUTF-8テキストのみ、二進は検証で弾かれる） |
| E. Git LFS | — | — | — | 不可（現行コネクタはgitプロトコル/LFS転送に非対応。ポインタだけ置いても実体が上がらない） |

### 方式Bの内訳（gzip圧縮率 4.0〜5.9%）

| 略称 | gzip | gzip+base64 |
|---|---:|---:|
| press-asymmetry-time | 461,282 | 623,137 |
| night-phenomena-scan | 436,187 | 589,237 |
| night-zone-scan | 446,919 | 603,733 |
| recheck-t02 | 432,240 | 583,904 |
| oi-effect-pilot | 201,574 | 272,305 |
| right-sb-downstream | 219,682 | 296,767 |

6件全部を足しても約2.97MBで、既存の「1コミット3.4MB以下」目安の
**1コミットに収まる**。

### 検証プッシュ（実施済み）

最小の right-sb-downstream の .json.gz.b64（296,767文字）を実際に
GitHubへ1件だけ先行収載した: コミット `e3e41d79`、
パス `seasons/2029-30/analysis/right-sb-downstream-2026-12-11.json.gz.b64`。
その後 `get_file_contents` で読み戻し → base64復号 → gzip展開した結果、
**5,017,721バイト・SHA-256 が原典と完全一致**。方式Bの往復を実地で証明済み。
ローカルミラーにも同一ファイルを置いてある（ミラー≠リモートの解消分）。
残り5件は未収載で、承認後に同じ形で収載する。

### 方式A（分割）の内訳

行境界（改行）で貪欲に詰め、各チャンク ≤3,000,000 バイト・妥当なUTF-8。
press 4／phenomena 3／zone 3／t02 3／oi 2／right-sb 2 ＝ 計17チャンク。
連結すれば原典とSHA完全一致。利点はテキストのまま一部が目視できること、
欠点はファイル数が17増えることと、元の .json パス自体は依然GitHubに無いこと。

## 推奨案

**方式B（gzip→base64）を正方式にする。**

- 残り5件の .json.gz.b64 を作り、既収載の1件と合わせて6件を
  `seasons/2029-30/` へ収載する（追加分は合計約2.67MB、1コミットで可）。
- 復元は `continuous-background/large-json-restore.py`（base64復号→
  gzip展開→SHA照合）を使う。原典SHA-256は本書の表が台帳。
- 元の .json そのものはローカル正本のまま（従来どおり）。
  GitHub側の .json.gz.b64 は「正本の完全な写し（圧縮形）」と位置づけ、
  analysis-data-index へ6件の収載形を追記する。
- 今後も5MB級を超える明細JSONが出たら同じ方式で収載する、を
  push_plan.py の規則へ1行足す。
- 方式Aは、Bが何らかの理由で塞がれた場合の代替として記録のみ残す。

## 留保

- .json.gz.b64 はGitHub上でそのままでは読めない（復元手順が1手増える）。
  ただし明細JSONは元々スクリプト経由で読むものなので実害は小さい。
- push_files の実効上限（約5MB）は公式値でなく今朝までの実績からの推定。
  方式Bは最大でも0.62MB/件なので、推定が外れても十分に下回る。
- 検証プッシュで先行収載した1件は、方式Bが不採用になった場合は
  削除1件で戻せる。

## 再現

- テスト: `continuous-background/large-json-transfer-test-2026-12-12.py`
  （分割・gzip+base64・minifyの実測と復元assert。原典は変更しない）
- 復元: `continuous-background/large-json-restore.py`

## 追加収載（2026-12-12、承認束D-8）

| 略称 | ファイル | 原典バイト | SHA-256 | gzip | gzip+base64 |
|---|---|---:|---|---:|---:|
| minute-bins-canonical | minute-bins-canonical-2026-12-11.json | 3,800,422 | 1cd548adc98f4944e69e484efbaee24bdce664e775597dd459413923744eb7a0 | 107,317 | 144,975 |

Q-141で62列に再生成された共通基盤の明細JSON。単体でコミット分割目安（3.4MB）を超過するため、D-8の推奨どおり規則10（gzip→base64）で `minute-bins-canonical-2026-12-11.json.gz.b64` として収載する。作成時に復元→SHA-256完全一致を確認済み。原典 .json はローカル正本のまま。

## 追加・更新収載（2026-12-15、承認束の実行・大きな単体ファイルの扱い）

2026-12-15の承認（推奨案）で、上限超過の明細JSONは原典をローカル正本のまま、圧縮版（gzip→base64）のみをGitHubへ載せる扱いを継続・確定した。対象6件の圧縮版を新規作成／現行化し、いずれも復元→SHA-256完全一致を確認済み。仙台戦リプレイJSON（10,653,007バイト）等のリプレイJSONは規則12どおりGitHubへ載せない（ローカル正本のみ）。

| ファイル | 原典バイト | SHA-256 | gzip+base64 |
|---|---:|---|---:|
| night-phenomena-scan-2026-12-11.json | 9,332,272 | f0cede12262107ee82b5a415845092367d280e73ee331e1a564b0b7261fa4d12 | 651,185 |
| minute-bins-canonical-2026-12-11.json | 4,226,813 | 6a4f77af945c69aa39d76fda148507ab7f9d2c05683bc7331ebf533c07aa09c5 | 160,781 |
| f14-rows-forwardness-2026-12-11.json | 5,099,645 | 91e84218c7aeb444774e751c86a9a2ca5b3bf61264a7fe2ea24de1739f487f2e | 462,612 |
| sequence-start-and-duration-2026-12-11.json | 3,841,178 | 84d87d060657218cea04c10c6d0b17a3557184a843612cb5af58986a32a89576 | 309,042 |
| t20-opponent-contrast-2026-12-11.json | 3,503,672 | 6d0bb7177c398cccfb8e5e3b3350a5c5eea8b00f64f76ea612920bdde69bb02b | 302,910 |
| fixedobs-sendai-bundle-2026-12-13.json | 3,523,554 | 53d78c2cc8efeaaadc6f242593ed4c6e966d2e13f221e0e64aef232eea6e506a | 260,025 |
