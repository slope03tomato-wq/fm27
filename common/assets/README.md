# 要素ストック台帳（2026-12-08新設）

ユーザー決定（2026-12-08）: アニメーションは**全面ピッチ表示**とし、要素ストックを作る。
ピッチ・選手アイコン・ボールは今後ここを正とし、資料ごとに別実装で描き直さない。

## 共通部品（テキスト形式、GitHubミラー対象）

| 要素 | ファイル | 内容・使い方 |
|---|---|---|
| ピッチ定義 | `pitch-definition.json` | 105×68m、座標系（x: 左ゴールライン0→右105、y: 上タッチライン0→下68、単位m）、ライン実寸、配色、アイコン仕様の正 |
| ピッチ背景SVG | `pitch-full.svg` | メートル座標そのまま（viewBox `-4 -4 113 76`）。全面表示、ペナルティエリア16.5×40.32m、ゴールエリア5.5×18.32m、PKスポット11m、アーク半径9.15mはエリア外側のみ、ゴール幅7.32m、コーナーアーク1m、5レーン・3サードの薄い破線入り |
| 選手アイコンSVG | `player-icon.svg` | 半径11の雛形。番号と配色を差し替えて使う（ノジマ＝スチールブルー地・深紺縁／相手＝深紺地・金縁／相手GK＝金地） |
| ボールSVG | `ball.svg` | 黄色ボール＋影 |
| Canvas共通部品 | `pitch.js` | `makePitchTransform(ox, oy, pxPerMetre)` / `drawPitch` / `drawPlayer` / `drawBall`。座標はメートルで渡す |
| PIL共通部品 | `pitch.py` | `Transform(ox, oy, px_per_metre)` / `draw_pitch` / `draw_player` / `draw_ball`。mp4生成用 |

## 座標と表示の約束

- **全面ピッチが既定**。切り取り表示にする場合は表示範囲（メートル）を図と台本に明記し、切り取り端に偽のゴールラインやハーフウェイラインを描かない。
- x・yとも同じ px/m 縮尺を使う（距離感を歪めない）。ラインの太さだけは可読性のため誇張してよい。
- ノジマ攻撃→右の向きでは、画面上＝ノジマ左／浦和右、画面下＝ノジマ右／浦和左。向きを変える場合は座標変換（x反転・y反転）で対応し、寸法を描き直さない。
- 選手アイコンは小さく（1120px幅で半径11px目安）、名前ではなく背番号をアイコン内に表示する。実背番号が未確認の選手はポジション番号＋対応表とし、実番号を捏造しない。
- 条件ゾーン等の判定条件を描く場合は定義どおりのメートル範囲で描く（例: 深さ5m以内×中央から幅14–22m、右ワイド画面下なら x 100–105m・y 48–56m）。
- デザイン統一: 深紺 #0B2535／スチールブルー #8597B2／金 #C49363、赤 #D64541 は警告のみ。ピッチ色背景と黄色ボールは維持。

## fmlens再生との整合

- fmlens再生（別作業）もこのピッチ定義を使う。fmlens座標をメートルへ変換してから `pitch.js` / `pitch.py` / `pitch-full.svg` に重ねること。向きが違う場合は変換式を明記して反転し、ピッチ寸法を別に定義しない。
- 本作業では競合回避のため fmlens 再生側のファイルには触れていない。統合時にこの台帳を参照すること。

## 既存の画像ストック（バイナリ、ローカル保存が正、GitHubミラー対象外）

| 要素 | 場所 |
|---|---|
| 浦和戦表紙イラスト | `files/matches/2029-10-24-urawa/media-generation-cover-illustration-0-fb0e0cde-6cfe-4416-9304-a0e5081048eb.webp` |
| チームアイコン／集合写真 | `files/team-icons/`（アイコン集合1点、集合写真2点。5人分が1枚にまとまった画像で、個別切り分けは未実施） |
| 浦和戦アニメーションmp4 | `files/matches/2029-10-24-urawa/lili-animation.mp4`（生成スクリプト `.src/make_lili_mp4.py` が正、再生成可能） |
| 2D分析プレゼン図版 | `files/fm27-2d-analysis-presentation/.src/media/`（完成図。素のピッチ背景としては使わない） |
| スクリーンショット素材 | `files/data/2029-30/images/`（分析用、描画素材ではない） |

## 旧実装の扱い

- 浦和戦アニメーション（HTML／mp4）は2026-12-08に全面ピッチ・実寸比率へ再生成済み。HTMLは送付用に自己完結（定義を埋め込み）、mp4生成スクリプトは `files/assets/pitch.py` を読み込む。
- プレゼン静止画は `presentation.py` 経由でこのストックを使う（下節）。既存の浦和戦プレゼンと2D分析図版は旧実装のままで修正せず、次回生成分から適用する（提出タイミングはユーザー指示）。

## ストック拡充（2026-12-08、選手・ボール・切り取りピッチ等）

ユーザー要望「選手とかボールとか、ファイナルサード（崩し）を再生したいとき用のピッチとか、いくつかストックを作って置いて」に対応。切り取りピッチはすべてメートル座標のまま（`pitch-full.svg` と同じ定義）で、**金の破線＝切り取り端**（ピッチラインではない）、表示範囲を図の上部に明記し、偽のゴールライン／ハーフウェイラインは描かない。アニメーションの既定は引き続き全面ピッチで、切り取りは崩し・前進・守備など局面再生と静止図用。

### ピッチ（表示範囲 x、y は常に0–68m）

| ファイル | 表示範囲 | 用途 |
|---|---|---|
| `pitch-full.svg` | 0–105m | 全面（既定、アニメーション・fmlens再生） |
| `pitch-final-third.svg` | 70–105m | ファイナルサードの崩し再生・静止図（攻撃→右） |
| `pitch-final-third-entry.svg` | 60–105m | 崩し＋進入10m。サード境界ガイド x=70m 入り |
| `pitch-middle-third.svg` | 35–70m | ミドルサード前進の再生・静止図 |
| `pitch-defensive-third.svg` | 0–35m | 自陣サード守備（自ゴール左） |
| `pitch-defensive-third-exit.svg` | 0–45m | 自陣サード＋出口10m。境界ガイド x=35m 入り |
| `pitch-half-attacking.svg` | 52.5–105m | 攻撃側ハーフ。左端のハーフウェイラインは実線 |
| `pitch-half-defensive.svg` | 0–52.5m | 守備側ハーフ。右端のハーフウェイラインは実線 |

向きを逆にする場合は座標変換（x反転・y反転）で対応し、寸法を描き直さない。選手座標は全面と同じメートル座標で重ねられる（切り取りSVGの viewBox がそのままメートル）。

### 選手・ボール・注釈部品（SVG）

| ファイル | 内容・使い方 |
|---|---|
| `player-icon.svg` | 選手雛形（半径11）。番号・配色を差し替え |
| `player-nojima.svg` | ノジマ用（スチールブルー地・深紺縁） |
| `player-opponent.svg` | 相手用（深紺地・金縁） |
| `player-gk.svg` | GK用（金地、番号1） |
| `ball.svg` | 黄色ボール＋影（地面） |
| `ball-air.svg` | 空中ボール（影は地面に残す。クロス／ロングボール用） |
| `zone-conditional.svg` | 条件ゾーン例 5×8m（金ハッチ）。定義どおりの実寸にリサイズ |
| `zone-lane.svg` | レーン強調 35×13.6m（5レーンの1本。ハーフスペースは y 13.6–27.2／40.8–54.4） |
| `sector.svg` | 扇形（プレス／カバーシャドウ）。頂点＝選手位置、+x向き、回転・半径はメートルで |
| `arrow-pass.svg` | パス矢印（スチールブルー破線） |
| `arrow-run.svg` | ラン矢印（金実線） |
| `arrow-cross.svg` | クロス矢印（金曲線） |
| `highlight-ring.svg` | 注目リング（金破線円） |
| `label-pill.svg` | ラベル（深紺地・金枠。文字を差し替え） |

背番号は実番号が確認できた選手のみ実番号、未確認はポジション番号＋対応表（捏造禁止）。赤は警告のみ。

### コード部品の追加

- `pitch.js`: `drawZone(ctx,T,{x0,y0,x1,y1})` / `drawSector(ctx,T,posM,directionRad,radiusM,opening)` / `drawArrow(ctx,T,fromM,toM,kind)`（kind: pass/run/cross）。すべてメートル座標。
- `pitch.py`: `draw_zone` / `draw_sector` / `draw_arrow`（同仕様。半透明はオーバーレイ合成）。
- `pitch-definition.json` に `views`（各SVGの表示範囲）と `parts` 一覧を追加。

## 分析プレゼンでの使い方（2026-12-08追加）

プレゼンのピッチ図は `presentation.py` の `render_pitch_figure()` で生成する。
内部で `pitch.py`（105×68m・実寸ライン・メートル座標）を再利用し、深紺
#0B2535／スチールブルー #8597B2／金 #C49363（赤 #D64541 は警告のみ）、
セリフ見出し、攻撃方向矢印、画面上／下のサイド表示、表示範囲フッターを
自動で付ける。資料ごとにピッチを描き直さない。

```python
import sys; sys.path.insert(0, "files/assets")
from presentation import render_pitch_figure
img = render_pitch_figure(
    title="ノジマ右ワイドは条件ゾーンへ入ってから上げる",  # 主語＋述語
    view="final-third-entry",          # 下表。既定は "full"
    players=[{"name": "Tomoe", "number": 7, "team": "nojima",
              "pos": (96, 58)}],       # pos はメートル座標
    ball=(97, 59),
    zones=[(100, 48, 105, 56)],        # 条件ゾーンを実寸で
    arrows=[((96, 58), (102, 52), "cross")],   # run / pass / cross
    notes=["条件ゾーン：深さ5m以内×中央から14–22m"],  # 切り取り時の右パネル
    footer="模式図（実測ではない）",
)
img.save("figure.png")                 # 1920×1080
```

| view | 表示範囲 | 対応SVG | 用途 |
|---|---|---|---|
| `full`（既定） | x 0–105m | `pitch-full.svg` | 全面。距離感・両チームの形 |
| `final-third` | x 70–105m | `pitch-final-third.svg` | ファイナルサードの崩し |
| `final-third-entry` | x 60–105m | `pitch-final-third-entry.svg` | 崩しの入口から |
| `middle-third` | x 35–70m | `pitch-middle-third.svg` | 前進・中盤 |
| `defensive-third` | x 0–35m | `pitch-defensive-third.svg` | 自陣守備 |
| `defensive-third-exit` | x 0–45m | `pitch-defensive-third-exit.svg` | 守備から出口まで |
| `half-attacking` / `half-defensive` | x 52.5–105 / 0–52.5m | `pitch-half-*.svg` | ハーフ単位 |

- 静止画は選手名ラベル必須（番号のみはアニメーションの例外）。混雑時は
  `label_offset=(dx, dy)` でラベルだけずらす。実背番号未確認はポジション番号。
- 切り取り端は金の破線で示し、偽のゴール／ハーフウェイラインは描かない。
  切り取り表示では `notes` に凡例・定義を置き、余白を伸ばして埋めない。
- SVG部品（選手・ボール・ゾーン・矢印等）を直接使う場合も同じ配色・
  メートル座標で重ねる。座標系と寸法の正は `pitch-definition.json`。
- 確認用サンプル: `examples/make_sample.py` →
  `examples/sample-final-third.png`／`sample-full-pitch.png`
  （PNGはバイナリのためローカル保存が正、生成スクリプトが再現手段）。
- 既存の浦和戦プレゼンは修正せず、次回生成分からこの仕組みを使う。

## アニメーション／再生フォーマット（2026-12-08確定）

リリのアニメーション（模式図）と fmlens 実測再生の共通標準は
[`animation-format.md`](animation-format.md) を正とする。要点:
全面ピッチ要素ストック・実寸・左右表示／全22人・小アイコン・実背番号
（不明はポジション番号＋対応表）／黄色ボール・補間・リアルタイム既定・
静止スキップは明示時のみ・倍率表示／時間表示は90分制で前半・後半を
表現しない／パス後の加速など動きの現実感／デザイン統一／
プレゼンの補足資料としての位置づけ。提出前チェックリストも同文書にある。

## fmlens座標と左右の共通変換（2026-12-11、FORMAT.md第9節18項）

鏡像図の再発防止として、座標変換は `pitch.py`／`pitch.js` の共通関数だけを
使い、使う側で手で反転しない。約束の正本は FORMAT.md 第9節18項
（生座標は中央原点・x＝幅・y＝長さ、halfW 34.3125m・halfL 50.325m、
ホーム基準 `lx=-s*x、ay=s*y`、相手基準へは180度回転、**lx+＝そのチームの
左、ay+＝攻撃方向**）。検算は `pitch_coords_check.py`（監査JSONの試合×
ハーフ18単位の s と名指し選手189単位の変換・逆変換・回転、Kitahara lx>0
18/18・Shimabukuro lx<0 18/18、描画5変換の向き、pitch.js との完全一致まで
不一致0件。関数を触ったら必ず再実行する）。

| 用途 | pitch.py | pitch.js |
|---|---|---|
| 攻撃方向 s（試合・ハーフごとにホームGK生y平均から。ピリオド番号で決め打ちしない） | `attack_sign_home(mean_y)` | `attackSignHome` |
| 生座標（m。フレームcmは /100）→ チーム基準 (lx, ay) | `raw_to_team(x, y, s, team)` | `rawToTeam` |
| 逆変換／相手基準へ（180度回転。片軸反転は鏡像） | `team_to_raw` / `flip_team_basis` | `teamToRaw` / `flipTeamBasis` |
| 左右ラベル（必ず lx の符号から） | `left_right(lx)` | `leftRight` |
| 攻撃↑縦・攻撃→横・深さ図（y上向き。深さ図はゴールが上） | `to_matplotlib_vertical/horizontal/depth` | `toPlotVertical/Horizontal/Depth` |
| 攻撃↑縦・攻撃→横（PIL/HTML/canvas、y下向きピクセル） | `to_screen_vertical/horizontal(lx, ay, 中央x, 中央y, px/m)` | `toScreenVertical/Horizontal` |
| ストックのメートル座標（攻撃→、左が画面上。既定はfmlens実寸、105×68へは length/width 明示で伸縮） | `to_pitch_m(lx, ay)` | `toPitchM` |
| 実座標図の機械検算（既定 Kitahara lx>0／Shimabukuro lx<0。不一致一覧、空なら合格） | `check_known_sides(lx_by_name)` | `checkKnownSides` |

- **描画は lx をそのまま画面の横軸に置かない**。攻撃↑なら左を画面左へ、
  攻撃→なら左を画面上へ（右サイドの形は攻撃↑で画面右・攻撃→で画面下）。
  上の変換を通せば自動でそうなる。模式図も同じ向きに統一する。
- ピッチ図には攻撃方向と左右表示を入れ、実座標図は生成時に
  `check_known_sides()` か対象点の符号で検算してから出す。
- 既存スクリプトの手変換は履歴として残し一括では直さない（引用時点で
  図を作り直す、という左右監査の結論どおり）。新規・作り直しは共通関数で。
