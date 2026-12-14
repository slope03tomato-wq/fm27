# ファイル構成見直しと重複削除の記録（2026-12-10、ユーザー指示）

## 決めた構成（再発防止）

- **正本は1か所だけ**: `goals/fm27-tactics-and-recruitment/files/` を唯一の正本置き場とする。
- `your_files/deleted-goal-files/` は保管場所として使わない（今回で空にし、フォルダ自体を閉じた）。削除済み扱いの置き場に正本を置かない。
- GitHubミラーは `github-export/` のみ（ミラーは複製ではなく同期先として扱い、正本と混同しない）。
- 新しい資料は正本へ直接置く。旧版を残す場合は版を名前に含め、正本と同パスに旧版を並べない。
- `__pycache__` などの生成物は正本に残さない（再生成できるため）。

## 調査結果（deleted側291件の内訳）

- 内容が現行files側と完全一致する複製: **0件**。
- 現行files側と同パスで内容が違う旧版: **6件** → 現行を正本とし、deleted側を削除。
- deleted側内部の完全一致: **3組**（VNC画像3枚が同一内容、プレゼンPDFが成果物と `.src` に二重）→ 正本1件を残し削除。
- 生成物 `__pycache__`: deleted側3件 → 削除。
- 残り **279件は唯一の正本**（12チームシート、`.fmlens` 8件、テンプレート、試合・会議資料、素材一式）→ 削除せず、正本置き場へ**移動**（コピーではない）して一本化した。

## 実施内容

### 移動（deleted側 → 正本 files側、同相対パス、衝突0件）: 279件

- teams/ 12件（INDEX＋11チーム。仙台は現行版が正本のため旧版は削除側）
- data/ 90件超（`.fmlens` 8件、CSV、画像、外部AI記録ほか）
- fm27-2d-analysis-presentation/ 一式、assets/、team-icons/、meetings/、matches/、templates/、ルート直下のシート類
- 移動後の確認: 正本の `.fmlens` は9件（従来の浦和分＋8件）、teams/ は13件（INDEX＋12チーム）。

### 削除（すべて復元可能なゴミ箱経由、保持期限は2027-01-09）

| 対象 | 理由 | trash_id |
|---|---|---|
| deleted側 FORMAT.md | 現行版が正本、同パスの旧版 | 20261210-085540-0860d8fdc7fc478c8d15149c5b3e71b7 |
| deleted側 ROUTINE.md | 同上 | 20261210-085540-8d0432418fcd41ab9d0f9ec129be8142 |
| deleted側 overnight-routine.md | 同上 | 20261210-085540-ef4d0c39e286433db7f46ad512f7de0d |
| deleted側 matches/2029-10-24-urawa/match-sheet.md | 同上 | 20261210-085540-891643fc8d2444b0a327ac2af903a060 |
| deleted側 teams/mynavi-sendai.md | 同上 | 20261210-085540-638d8113ac134f1697f4c664e3457b15 |
| deleted側 templates/football-language.md | 同上 | 20261210-085540-496a6ed7c4cd4b3db012f945be8fab51 |
| deleted側 data/2029-30/fmlens/vnc-message.png | vnc-stuck.png と同一内容 | 20261210-085543-801b23b451e94ff7baada7871205ffcc |
| deleted側 data/2029-30/fmlens/vnc-stuck-2026-12-08-1805.png | 同上 | 20261210-085543-0fab8450e44947659f3cb27bed208166 |
| deleted側 fm27-2d-analysis-presentation/.src/ 内の同名PDF | 成果物PDFと同一内容の二重保管 | 20261210-085543-5320ef79ee9847a388ca3c59ac93206f |
| deleted側 __pycache__ 2か所（.pyc 3件） | 再生成できる生成物 | 20261210-085543-86a01781f81f4cdeb7b998beec3ea3b8 / 20261210-085543-c0dd893e5ded40f69d788dbdda17182f |
| 正本側 matches/2029-10-24-urawa/otter-transcript.json | `data/2029-30/otter/` の正本と同一内容の二重保管。正本は台帳・運用手順が指す data 側に確定し、台本側の参照表記も正本1件へ修正 | 20261210-085609-114026ece1fd4cdbb541cf13a6dd39a8 |
| 正本側 __pycache__ 3か所（.pyc 8件） | 再生成できる生成物 | 20261210-085616-3dc555cad9494a16b8797b479e7a3cb2 / 20261210-085616-d5a242b4024543daa726402b110f4668 / 20261210-085616-629fe73145c14aa18d25af492eefd298 |

## 残した例外（削除しなかった重複）

- `phenomenon-03-visuals/make_html.py` と `phenomenon-04-visuals/make_html.py` は内容が同一だが、各項目フォルダの再生成の入口として個別に必要なため、両方を正本として残した（片方を消すとその項目の再生成ができなくなる）。

## 検証

- 正本 files/ の全件ハッシュ走査: 完全一致の重複は上記の例外1組のみ。
- deleted側は0件になり、フォルダを閉じた。
- 分析が依存する `.fmlens` 正本9件はすべて正本側に揃った。

## GitHub反映（2026-12-10、ユーザー承認により実施）

- 移動した279件のうちテキスト資料は、対応するGitHubの場所（`seasons/2029-30/` 配下、`assets/` は `common/assets/`）へ同期してプッシュした。
- バイナリ（PNG・PDF・PPTX・MP4・WebP・`.fmlens`）は従来どおりGitHubへ直接プッシュできず、ローカルの正本が正。所在とSHA256は `archive/binary-manifest.csv` に記録済み。
- 削除反映: ローカルで削除した試合フォルダ側の `otter-transcript.json`（二重保管）のリモート側コピーを削除した（生成物 `__pycache__` はリモートに存在せず、ローカルミラー側の残りだけを除去）。旧版6件はリモートの `archive/` に却下・旧版として保管されたものであり、削除対象ではない。
