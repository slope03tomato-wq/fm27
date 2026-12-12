# fm27

Football Manager 27でノジマステラ神奈川相模原（WEリーグ）を率いるための、分析と資料のリポジトリ。
正本はローカル（Muse のワークスペース）で、このGitHubは集約と閲覧用。

## まずここから読む

| 知りたいこと | 場所 |
|---|---|
| 今の課題一覧（未解決の項目） | [seasons/2029-30/unresolved-items-2026-12-09.md](seasons/2029-30/unresolved-items-2026-12-09.md)（表1つだけ） |
| 項目ごとの詳しい検証 | [seasons/2029-30/unresolved-reports-2026-12-10/](seasons/2029-30/unresolved-reports-2026-12-10/) |
| すぐ考察を出せるデータの索引 | [seasons/2029-30/analysis-data-index.md](seasons/2029-30/analysis-data-index.md) |
| 自チームと相手チームのシート | [seasons/2029-30/teams/](seasons/2029-30/teams/) |
| 試合ごとのシート | [seasons/2029-30/matches/](seasons/2029-30/matches/) |
| ルーティンと運用の決めごと | [common/ROUTINE.md](common/ROUTINE.md) |
| 集計の定義（FORMAT第9節） | [common/FORMAT.md](common/FORMAT.md) |

## フォルダ地図

| フォルダ | 中身 |
|---|---|
| [common/](common/) | シーズンが変わっても使う共通資料。ルーティン、FORMAT、テンプレート、サッカー技術マップ、共通アセット |
| [common/templates/](common/templates/) | **テンプレートはここ1か所だけ**（2026-12-12に一本化）。参謀編成表、共通サッカー言語と用語集、ゲームモデルの雛形、試合・チーム・プレゼン・レポートの各シート雛形 |
| [seasons/2029-30/](seasons/2029-30/) | 2029-30シーズンの分析・シート・データ。今季フォルダの歩き方は [seasons/2029-30/README.md](seasons/2029-30/README.md) |
| [archive/](archive/) | 削除したファイルの保管と、二重管理だった旧置き場。普段は読まなくてよい |
| （旧 outputs/） | 2026-12-12に重複台本を削除しフォルダごと消去済み。台本の正本は [seasons/2029-30/fm27-2d-analysis-presentation/](seasons/2029-30/fm27-2d-analysis-presentation/) |

## 決めごと（抜粋）

- テンプレート類は `common/templates/` の1か所にだけ置く。シーズン側に複製を作らない。
- ゲームモデル文書（game-model.md 等）はテンプレートではなく今季の文書で、
  当面 `seasons/2029-30/templates/` に残してある（索引で読み分ける）。
- 大きなJSONの明細は gzip＋base64 のテキストで置くことがある。戻し方は
  [seasons/2029-30/large-json-transfer-2026-12-12.md](seasons/2029-30/large-json-transfer-2026-12-12.md)。
- ファイル構成の棚卸しと見直しの記録は
  [seasons/2029-30/file-structure-inventory-2026-12-12.md](seasons/2029-30/file-structure-inventory-2026-12-12.md)。

## その他

- PC側でコピペして使うコマンド集: [commands.md](commands.md)
- Muse監督別キャリアの運用メモ: [common/ai-manager-operations.md](common/ai-manager-operations.md)
- 参謀チームの編成: [common/templates/agent-roster.md](common/templates/agent-roster.md)
