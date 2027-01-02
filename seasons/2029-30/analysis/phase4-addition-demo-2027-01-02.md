# 次の追加手順 実演（Phase4完了条件3、2027-01-02）

新しい分析ファイル1件を新ルール（common/REPO-RULES.md）どおりに追加する実演。

## 手順（次回もこの順で）
1. 置き場判定: シーズン固有の分析は `seasons/2029-30/analysis/` 配下。シーズン直下には置かない（直下は恒常カテゴリ＋付表A現行版のみ）。
2. 命名: テーマ名＋日付（`phase4-addition-demo-2027-01-02.md`）。同名セット（md/py/json）は同一テーマフォルダにまとめる。
3. 入口参照: 恒常入口に載せる場合のみ INDEX.md/README.md を更新（本実演は載せない）。
4. 索引再生成: `python3 common/tools/build-index.py .` で index.json の生成部分を更新し、`--check` でずれなしを確認。
5. 判定: `python3 common/tools/repo-check.py . --strict` で block 0件を確認してからコミット（1コミット1テーマ）。
6. プッシュは統括担当（お兄ちゃん決定 2027-01-02）。こちらは bundle＋報告で渡す。

## 実演結果
- 本ファイルを上記手順で追加し、index.json 件数を再生成した。
- repo-check --strict / build-index --check の実行結果は最終報告（workstream1/phase4-final-report.md）に記録。フルツリーでの最終確認は統括検収時。
