# fmlens再生（リリのアニメーションと同じフォーマット）

fmlensの実測座標を、リリのアニメーションと同じフォーマットで再生する仕組み。

- 全22選手が動く、小さいアイコン（半径11px）、アイコン内は背番号
  （fmlensメタデータの実背番号。確認できない選手だけポジション番号＋対応表に明記）
- ピッチ色背景、黄色ボール、フレーム間は線形補間。**再生は既定リアルタイム（x1.0、試合時計の進み＝再生秒数）**で、静止区間スキップは既定OFF（明示的にONにしたときだけ実時間より短くなる）
- デザイン統一: 深紺 #0B2535／スチールブルー #8597B2／金 #C49363、赤は警告のみ
- ノジマはスチールブルー、相手は深紺・金縁、GKは金、白い破線リングがボール保持者
- 前後半ともノジマが画面右へ攻撃する向きに正規化（画面上＝ノジマ左／相手右、
  画面下＝ノジマ右／相手左）。ノジマ不在の試合はホームが画面右へ攻撃する

## ピッチ描画（正確な比率）

ピッチ実寸は fmlens の `halfPitchLength`／`halfPitchWidth` から取る
（例: 100.7m × 68.6m）。長さと幅は同じ px/m スケールで描く（縦横比を歪めない）。
ラインは実寸: ペナルティエリア深さ16.5m×幅40.32m、ゴールエリア深さ5.5m×幅18.32m、
ペナルティマーク11m、センターサークルとペナルティアーク半径9.15m、
コーナーアーク半径1m、ゴール幅7.32m（ライン外へ2m）。
模式図アニメーション側の旧ピッチ（横長すぎる比率・エリア寸法が実寸でない）は
この描画に合わせること。

## 使い方

前提: `tools/fmlens/vendor/`（FMMatchLens公式、MIT）のパーサーを使うため、
実行は vendor ディレクトリから行う。

### HTML再生（単体ファイル、ブラウザで開くだけ）

```sh
cd ~/workspace/goals/fm27-tactics-and-recruitment/tools/fmlens/vendor
npx -y tsx ../make-replay.mjs <file.fmlens> [out.html] [--json out.json]
```

- データは gzip+base64 でHTMLに埋め込み済み（1試合 約2.5MB）。単体で再生できる
- 操作: 再生/一時停止（Space）、±10秒（←/→キー）、速度 0.5〜60倍（既定1倍速＝リアルタイム）、
  静止区間スキップ ON/OFF（既定OFF）、シークバー、ゴールボタン（ゴールの10秒前へ）
- `replay-player.html` 単体を開くと、再生データJSONを選んで再生もできる

### 再生データJSONだけ書き出す

```sh
cd ~/workspace/goals/fm27-tactics-and-recruitment/tools/fmlens/vendor
npx -y tsx ../replay-export.mjs <file.fmlens> [out.json]
```

形式は `replay-export.mjs` 冒頭のコメント参照。試合時計は displayTick
（4tick=1秒、前半アディショナルタイムは除去済みで後半は45:00から表示）。

### mp4化（場面の切り取り）

```sh
cd ~/workspace/goals/fm27-tactics-and-recruitment/tools/fmlens
python3 make_replay_mp4.py replay.json out.mp4 --start 50:55 --end 51:18
# 既定はリアルタイムx1.0・静止スキップなし。速く見たいときだけ --speed 2 等を明示
```

- `--start`/`--end` は試合時計 MM:SS、`--seconds` は開始からの試合時間
- 再生時間 = 試合時間 / `--speed`。既定 `--speed 1.0` では再生時間＝試合時間（リアルタイム）。静止スキップは `--still-skip` 明示時のみで、その分さらに短い。画面上部に再生倍率を表示する
- 1120×940、20fps、H.264。mp4本体はGitHubに置けないためローカル保存が正で、
  生成スクリプトと再生データの作り方をGitHubにストックする

## サンプル（2026-12-08生成、ローカル）

- `files/data/2029-30/fmlens/replay-2029-08-26-nagano.html`
  長野戦3-0の全編再生（23,130フレーム）
- `files/data/2029-30/fmlens/replay-2029-08-26-nagano-goal1-realtime.mp4`
  先制点場面 50:55–51:18 をリアルタイムx1.0・静止スキップなしで23.0秒
  （旧 `-goal1.mp4` は50:45–51:30の3倍速15秒、`-goal1-stock.mp4` は同場面23秒だが
  静止スキップ有効で生成したため、既定をリアルタイムに固定して作り直した）

## 注意

- 背番号は fmlens メタデータの `shirtNumber`。長野戦・ベレーザ戦では
  出場全選手の実背番号が確認できた（例: Iwasaki 1、Kitahara 3、Sasai 12、
  Hazekawa 15、Barreiros 16、Shimabukuro 17、Tomoe 32）。
  模式図アニメーションのポジション番号とは別物なので混同しない
- GK判定はメタデータのポジションではなく、前半序盤の平均位置が
  自ゴールに最も近い選手（メタデータのポジションは本職で、OtakeがGK表記など
  試合中の配置と一致しないことがある）
- 試合終了後の静止フレーム（period 3）は再生から除く
- 生成HTML（約2.5MB）とmp4はローカル保存が正。GitHubミラーには
  スクリプトとこのREADMEだけを置く（テキストのみ、プッシュは承認後）
