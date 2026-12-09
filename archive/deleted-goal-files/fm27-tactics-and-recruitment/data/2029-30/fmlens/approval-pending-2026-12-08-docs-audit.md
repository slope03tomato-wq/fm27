# GitHub承認準備（資料精査、2026-12-08）

成果を聞くタイミングでまとめて承認できるよう準備。プッシュは未実施。
既存の approval-pending-pdca.md / approval-pending-2026-12-08-pm.md は部分一覧のため、本書を全体の入口とする。

## 要点
- common移行後も seasons/2029-30/ROUTINE.md と templates/4件が丸ごと重複していた。ROUTINEはcommon側だけ1行新しい状態で、放置すると分岐する。案内用スタブへ置き換えた。
- 台帳の件数不整合を修正: fmlensは7試合表記だったが実体・MANIFEST-fmlens.csv・Captures台帳は8試合（大宮0-0含む）。MANIFEST.csv 51件（画像41・CSV10）とMANIFEST-fmlens.csv 8件はローカル実体とサイズ・SHA256全件一致を確認。
- 旧造語はミラー内17ファイルに残存（エリア内味方3人以上・高球クロス 50回、エリア内味方3人以上・中低球クロス 54回、クロスABC 14回ほか）。大半は2026-12-08の分析・議事録という履歴記録で、数値の定義と結び付いている。新規・現行のテンプレートからは除去済み。履歴分の一括書き換えは下記承認事項。
- 読み替え（common/templates/football-language.md準拠）: 高球（1.8m超）でエリア内味方3人以上のクロス／中低球（0.6〜1.8m）でエリア内味方3人以上のクロス／エリア内味方2人以下で上げたクロス／攻撃トランジション15秒以内の供給。位置は5レーン×3サード。

## 変更ファイル（ミラー反映済み、ローカル正本 files/ も同内容を反映）
- common/ROUTINE.md、common/templates/match-sheet-template.md、common/templates/team-sheet-template.md（参照先をcommon正本へ明記、旧造語除去、テンプレート内リンク切れ解消）
- seasons/2029-30/README.md（共通資料リンクをcommonへ、データ・議事録への案内追加）
- seasons/2029-30/ROUTINE.md、seasons/2029-30/templates/4件（重複本文を案内スタブへ）
- seasons/2029-30/data/README.md、seasons/2029-30/data/fmlens/README.md（7試合→8試合、大宮戦を行追加、未保管から大宮を削除）
- seasons/2029-30/matches/2029-10-24-urawa/match-sheet.md（テンプレートリンクをcommonへ）
- outputs/fm27-2d-analysis-script.md（元データ参照をseasons配下へ）、README.md（outputs/案内追加）
- 本書（新規）

## ユーザー承認事項（未実施）
1. seasons/2029-30/ROUTINE.md と templates/4件のスタブを削除してよいか（旧リンク互換を切る判断）。
2. 履歴記録（分析レポート・議事録・チームシート・試合シート・outputs台本）に残る旧造語を、定義を保ったまま一般用語＋数値条件へ一括書き換えてよいか。対象は上記17ファイル。書き換え時は数値を変えない。
3. ローカル正本にだけある files/teams/INDEX.md、files/mod-watch-2026-12-08.md、files/match-routine-template.md をミラーへ入れるか。match-routine-templateはcommonテンプレートと役割が重なるため、統合か廃止かも判断が必要。
4. files/own-team-sheet.md（192行）と teams/nojima-stella.md（552行、統合済み表記あり）、files/urawa-matchday-sheet-2026-12-08.md（49行）と試合シート（149行）の旧版を、ローカルでアーカイブ扱いにしてよいか。
5. fourphase-animation.html がローカルとミラーで異なる（559,441対559,277バイト）。どちらが正か未確認のため未同期。buildup-animation-nagano.html、defense-animation-jef.html はローカルのみ。
6. external-ai/ の元JSON2件は MANIFEST.csv（51件）の対象外で、external-ai/MANIFEST.sha256 で別管理。台帳を一本化するか現状維持か。
7. fmlens READMEの大宮戦フレーム数が未記入。抽出時に補う。
