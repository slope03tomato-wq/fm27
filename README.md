# fm27

Football Manager 27でノジマステラ神奈川相模原（WEリーグ）を率いるための、分析と資料のリポジトリ。
正本はローカル（Muse のワークスペース）で、このGitHubは集約と閲覧用。

**全体の構造と正本の所在は [INDEX.md](INDEX.md) がマスター索引**（機械可読版は [index.json](index.json)）。迷ったらまずINDEXを見る。

## まずここから読む

| 知りたいこと | 場所 |
|---|---|
| 全体の構造・正本の所在 | [INDEX.md](INDEX.md) |
| 今の課題一覧（未解決の項目） | [seasons/2029-30/records/2026-12/unresolved-items-2026-12-09.md](seasons/2029-30/records/2026-12/unresolved-items-2026-12-09.md)（表1つだけ） |
| 項目ごとの詳しい検証 | [seasons/2029-30/unresolved-reports-2026-12-10/](seasons/2029-30/unresolved-reports-2026-12-10/) |
| すぐ考察を出せるデータの索引 | [seasons/2029-30/analysis-data-index.md](seasons/2029-30/analysis-data-index.md) |
| 自チームと相手チームのシート | [seasons/2029-30/teams/](seasons/2029-30/teams/) |
| 試合ごとのシート | [seasons/2029-30/matches/](seasons/2029-30/matches/) |
| ルーティンと運用の決めごと | [common/ROUTINE.md](common/ROUTINE.md) |
| 集計の定義（FORMAT第9節） | [common/FORMAT.md](common/FORMAT.md) |

## フォルダ地図

| フォルダ | 中身 |
|---|---|
| [common/](common/) | シーズンが変わっても使う共通資料。ルーティン、FORMAT、テンプレート、サッカー技術マップ、共通アセット、運用台帳。歩き方は [common/README.md](common/README.md) |
| [common/templates/](common/templates/) | **テンプレートはここ1か所だけ**（2026-12-12に一本化）。参謀編成表、共通サッカー言語と用語集、ゲームモデルの雛形、試合・チーム・プレゼン・レポートの各シート雛形、参謀のやり方シート、ナレッジシート |
| [seasons/2029-30/](seasons/2029-30/) | 2029-30シーズンの資料。今季フォルダの歩き方は [seasons/2029-30/README.md](seasons/2029-30/README.md) |
| [seasons/2029-30/analysis/](seasons/2029-30/analysis/) | 項目・テーマ別の測定一式（報告・集計・明細のセット）と図フォルダ（2026-12-15の整理で新設） |
| [seasons/2029-30/records/](seasons/2029-30/records/) | ルーティンと運用の実施記録（夜・昼の記録、承認束、実行記録）（2026-12-15の整理で新設） |
| [archive/](archive/) | 削除・統合済みファイルの保管と、二重管理だった旧置き場。普段は読まなくてよい |
| （旧 outputs/） | 2026-12-12に重複台本を削除しフォルダごと消去済み。台本の正本は [seasons/2029-30/fm27-2d-analysis-presentation/](seasons/2029-30/fm27-2d-analysis-presentation/) |

## 決めごと（抜粋）

- テンプレート類は `common/templates/` の1か所にだけ置く。シーズン側に複製を作らない。
- ゲームモデル文書（game-model.md 等）はテンプレートではなく今季の文書で、
  `seasons/2029-30/game-model/` に置いてある（索引で読み分ける）。
- 大きなJSONの明細は gzip＋base64 のテキストで置くことがある。戻し方は
  [seasons/2029-30/records/2026-12/large-json-transfer-2026-12-12.md](seasons/2029-30/records/2026-12/large-json-transfer-2026-12-12.md)。
- ファイルの置き場は [INDEX.md](INDEX.md) の配置規則と、`common/REPO-RULES.md` と `common/tools/repo-check.py` の機械判定が正本。
- ファイル構成の棚卸しと見直しの記録は
  [seasons/2029-30/records/2026-12/file-structure-inventory-2026-12-12.md](seasons/2029-30/records/2026-12/file-structure-inventory-2026-12-12.md)、
  2026-12-15の整理の報告は [common/repo-reorganization-2026-12-15/report.md](common/repo-reorganization-2026-12-15/report.md)。

## その他

- PC側でコピペして使うコマンド集: [commands.md](commands.md)
- Muse監督別キャリアの運用メモ: [common/ai-manager-operations.md](common/ai-manager-operations.md)
- 参謀チームの編成: [common/templates/agent-roster.md](common/templates/agent-roster.md)
