# リポジトリ整理 計画（2026-12-15、ユーザー指示書＋追加指示に基づく）

## 1. 全体調査の結果（実測、2026-12-15）

- GitHub（クローン、main=5994ad5）: 追跡ファイル1,282件。内訳 common 91／seasons 1,104／archive 87／ルート2（README.md、commands.md）。
- 最大の問題: `seasons/2029-30/` 直下に **654件が平置き**（md 302／py 165／json 145／html 31／b64 11）。テーマ別フォルダ（teams／matches／data／meetings／unresolved-reports-2026-12-10／voronoi-all-matches／q147-logs／*-visuals 21件）は既に整っている。
- 平置きmd内の相対リンク509件中、裸の同階層リンクが322件（移動時の修正対象。機械的に旧→新パスの対応表で一括修正する）。
- 重複: `seasons/2029-30/work-queue.md` が `common/work-queue.md` とバイト完全一致（md5一致）。正本は common 側1件のみとし、seasons側は削除する。
- 統合済み旧版: `own-team-sheet.md` は本ファイル自身の冒頭記録どおり内容が `teams/nojima-stella.md` 第9節へ統合済み（2026-12-12照合済み）で新規追記停止中。削除ではなく archive へ移す。
- 集計スクリプト（.py）は `BASE=自ファイルの親`＋ローカル正本（files/）側の `data/2029-30/...` を前提に書かれており、GitHub側は従来から参照用コピー。GitHub内の移動はローカル実行に影響しない。同じ階層の `fmlens_metrics.py` を import する形は、集計一式を同じフォルダへ一緒に移すことで保つ。
- 索引の現状: 人間向けREADME（ルート／seasons）が構造説明を兼ね、`analysis-data-index`（項目→明細の索引）、`knowledge-index-2026-12-09`、`context-loading-map`（読み込み分類）が分散。Claudeが最初に1枚読めば全体像と正本所在が分かる「AI向けマスター索引」は無い（←追加指示で新設する）。

## 2. 整理方針

### 2-1. seasons/2029-30/ の再編（移動の中心）
直下654件を、次の3層に分ける。

| 置き場 | 役割 | 該当 |
|---|---|---|
| 直下（据え置き） | 玄関の正本と共有部品だけ: 未解決シート／保留シート／項目別レポート置き場への入口／索引／定点観測台帳／戦術候補／スタッツ信頼度表一式／経験値ストック一式／共有ライブラリ（fmlens_metrics.py、fmlens_metadata.py）／match-routine-template／優先順位ルール文書 | 明示リスト（分類スクリプトの KEEP_ROOT） |
| `analysis/`（新設） | 項目・テーマ別の測定一式（md＋py＋json＋html＋b64 のセット）と、その図フォルダ `*-visuals/`、angle-recheck-2026-12-10/ | 上記と records 以外の全て |
| `records/`（新設） | ルーティンと運用の実施記録: `night-*`／`daytime-*`／`nightly-*`／承認束・実行記録・取り込み記録・棚卸し記録などの明示リスト | 接頭辞＋明示リスト |

判断理由:
- 玄関の正本（未解決シート、ゲームモデル文書のある templates/、teams/、matches/ 等）は参照が多く、動かす利益が小さいため据え置く（指示書の「波及コストと比較」に基づく）。
- 測定一式はセット（同名の md/py/json）で一緒に動くため、内部の相対参照の大半が保たれる。跨ぎリンクは対応表で機械修正する。
- 将来の拡張: 新しい測定は `analysis/` へ、新しい実施記録は `records/` へ、という置き場が名前で決まる。シーズンが増えたら `seasons/<新シーズン>/` に同じ3層を複製できる。

### 2-2. AI向けマスター索引の新設（追加指示）
- ルートに `INDEX.md`（人間も読める簡潔なマスター索引）と `index.json`（機械可読）を置く。
- 内容: リポジトリの目的、フォルダ構造と役割、正本ファイルの一覧と場所、命名規則、配置規則（どこに何を置くか）、索引の更新手順（新規ファイルは push_plan の分類に従い、玄関・正本に触る変更は INDEX も更新する）、既存索引との役割分担（analysis-data-index=項目→明細、knowledge-sheet=経験値・スキル、context-loading-map=読み込み範囲、INDEX=全体の入口）。
- 読み込み分類: context-loading-map の A1（全員・全文）に INDEX.md を「最初に読む1枚」として追加し、ROUTINE.md と claude-sheet.md の参照を追随させる。

### 2-3. READMEの改善
- ルートREADME: フォルダ地図を新構成へ更新し、INDEX.md への導線を先頭に置く。
- seasons/2029-30/README: 3層構造（直下／analysis／records）の歩き方に書き換える。
- common/README.md を新設（common の中身と役割）。

### 2-4. 削除・archive
- 削除は1件のみ: `seasons/2029-30/work-queue.md`（common/work-queue.md と完全一致の重複。内容確認済み）。
- archive移動1件: `own-team-sheet.md` → `archive/own-team-sheet.md`（統合済み旧版。冒頭の扱い記録もそのまま残る）。
- それ以外の削除はしない。大規模削除に当たるものは無かった。

### 2-5. 配置規則（push_plan.py）の追随
- 規則7（直下のその他テキスト→seasons直下）を、分類関数（KEEP_ROOT／records判定／既定analysis）へ置き換える。*-visuals/ と angle-recheck は analysis/ 配下へ。own-team-sheet.md は archive/ 固定、work-queue.md は common/ のみ、という個別規則を足す。本フォルダ（repo-reorganization-2026-12-15/）は common/ 配下へ置く規則を足す。
- これは整理に伴う配置マッピングの追随であり、集計等のロジック変更ではない。

## 3. 実施手順
1. 移動前スナップショット（追跡ファイル一覧＋ハッシュ）を保存。
2. 分類スクリプトで git mv を実行（履歴を保つ）。
3. 全mdの相対リンクを旧→新対応表で機械修正（README類は別途手で書き換え）。
4. INDEX.md／index.json、README類を作成・更新。context-loading-map／ROUTINE／claude-sheet の参照追随（ローカル正本側も同じ変更）。
5. push_plan.py の配置規則を追随させ、実行して未分類0・差分が想定どおりか確認。
6. 検証: リンク切れ走査／移動前後の件数・ハッシュ照合／重複ハッシュ走査／README整合（記載パスが実在するか）。
7. テーマ別コミットでプッシュし、blob SHA照合。
8. 作業報告（report.md）作成、作業時間記録。
