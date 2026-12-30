#!/usr/bin/env python3
"""INAC戦 試合後プレゼン v2 のビルダー。
デザインシステムは大宮戦 postmatch-presentation.html を踏襲。
図解の座標は presentation-data-pack.json の実測値から生成する。"""
import json, pathlib

BASE = pathlib.Path(__file__).parent
pack = json.loads((BASE / 'presentation-data-pack.json').read_text(encoding='utf-8'))
avg = {int(k): v for k, v in pack['avg_positions'].items()}
snap = pack['shot_snapshot']
chain = pack['goal_chain']

CSS = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; }
body { margin:0; font-family:"Noto Sans CJK JP",sans-serif; color:#16232C; }
.slide { width:1280px; height:720px; page-break-after:always; position:relative;
  background:#F4F1EA; overflow:hidden; }
.slide:last-child { page-break-after:auto; }
.bar { background:#0B2535; color:#8597B2; padding:14px 44px 12px; font-size:15px;
  letter-spacing:2px; border-bottom:5px solid #C49363; }
.bar .n { float:right; color:#C49363; font-weight:bold; }
h1 { font-family:"Noto Serif CJK JP",serif; color:#0B2535; font-size:34px;
  margin:26px 44px 6px; line-height:1.3; }
.lead { margin:4px 44px 14px; font-size:18px; color:#3D4F5E; line-height:1.55; }
.body { padding:6px 44px; }
.src { position:absolute; bottom:18px; left:44px; right:44px; font-size:13px; color:#6B7C8C; }
.cols { display:flex; }
.col { flex:1; }
.card { background:#fff; border:1.5px solid #8597B2; border-radius:12px;
  padding:18px 20px; margin:0 8px; }
.card h3 { margin:0 0 8px; color:#0B2535; font-size:20px; font-family:"Noto Serif CJK JP",serif; }
.card p, .card li { font-size:16.5px; line-height:1.6; }
.card ul { margin:0; padding-left:20px; }
.navy { background:#0B2535; color:#EAF0F5; border-radius:12px; padding:22px 28px; margin:0 8px 16px; }
.navy .big { font-size:24px; font-weight:bold; line-height:1.55; }
.gold { color:#C49363; } .warn { color:#D64541; font-weight:bold; }
table { border-collapse:collapse; width:100%; font-size:16px; background:#fff; }
th { background:#0B2535; color:#EAF0F5; padding:10px 14px; text-align:left; font-size:15.5px; }
td { border-bottom:1px solid #C6CFDA; padding:8px 14px; line-height:1.45; vertical-align:top; }
.barrow { margin:9px 0; font-size:16px; }
.barrow .lab { display:inline-block; width:252px; vertical-align:middle; white-space:nowrap; }
.barrow .track { display:inline-block; width:200px; height:20px; background:#DCE3EA; vertical-align:middle; }
.barrow .fill { height:20px; background:#8597B2; }
.barrow .fill.g { background:#C49363; } .barrow .fill.d { background:#0B2535; }
.barrow .val { font-weight:bold; color:#0B2535; margin-left:12px; font-size:18px; white-space:nowrap; }
.kpi { text-align:center; }
.kpi .v { font-size:44px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; }
.kpi .k { font-size:14.5px; color:#3D4F5E; line-height:1.45; }
.cover { background:#0B2535; color:#fff; }
.cover .tx { position:absolute; left:60px; bottom:60px; width:1160px; }
.cover .kick { color:#C49363; letter-spacing:4px; font-size:16px; font-weight:bold; }
.cover h2 { font-family:"Noto Serif CJK JP",serif; font-size:46px; margin:10px 0 8px; line-height:1.3; }
.cover .sub { font-size:19px; color:#C9D4E0; line-height:1.6; }
.cover .score { font-size:110px; font-weight:bold; font-family:"Noto Serif CJK JP",serif; color:#fff; margin-top:40px; }
.cover .score .g { color:#C49363; }
.verdict { display:inline-block; padding:4px 16px; border-radius:20px; font-weight:bold; font-size:18px;
  background:#0B2535; color:#C49363; }
.verdict.warn { background:#D64541; color:#fff; }
.verdict.hold { background:#8597B2; color:#fff; }
.mini td { padding:4px 10px; font-size:14.5px; }
.mini th { padding:6px 10px; font-size:14px; }
.ask { background:#C49363; color:#0B2535; border-radius:12px; padding:16px 24px; margin:18px 8px 0; font-size:20px; font-weight:bold; line-height:1.5; }
"""

def pitch_svg(w=1192, h=430, vb_w=1050, vb_h=380):
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {vb_w} {vb_h}">'
            f'<rect x="0" y="0" width="{vb_w}" height="{vb_h}" fill="#2E5D3A"/>'
            f'<rect x="20" y="20" width="{vb_w-40}" height="{vb_h-40}" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<line x1="{vb_w/2}" y1="20" x2="{vb_w/2}" y2="{vb_h-20}" stroke="#fff" stroke-width="2"/>'
            f'<circle cx="{vb_w/2}" cy="{vb_h/2}" r="52" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<rect x="{vb_w-180}" y="{vb_h/2-105}" width="160" height="210" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<rect x="20" y="{vb_h/2-105}" width="160" height="210" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<rect x="{vb_w-75}" y="{vb_h/2-55}" width="55" height="110" fill="none" stroke="#fff" stroke-width="2"/>'
            f'<rect x="20" y="{vb_h/2-55}" width="55" height="110" fill="none" stroke="#fff" stroke-width="2"/>')

def to_xy_avg(x_m, y_m):
    """avg_positions: x=横(-35.5..35.5), y=縦(-53..53, ノジマは+Yへ攻撃) → SVG(右がノジマ攻撃方向)"""
    sx = 20 + (y_m + 53) / 106 * 1010
    sy = 20 + (x_m + 35.5) / 71 * 340
    return sx, sy

# --- slide 3: average positions ---
NOJIMA_XI = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
INAC_XI = [16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]
NUM = {0: 1, 1: 2, 2: 5, 3: 4, 4: 3, 5: 8, 6: 6, 7: 16, 8: 9, 9: 7, 10: 10,
       16: 1, 17: 2, 18: 3, 19: 5, 20: 4, 21: 6, 22: 8, 23: 10, 24: 7, 25: 11, 26: 9}
svg3 = pitch_svg()
svg3 += '<text x="1015" y="45" fill="#fff" font-size="17" text-anchor="end">ノジマ攻撃方向 →</text>'
for idx in INAC_XI:  # away: 赤, INACは左向きに攻撃（正規化後はノジマ視点で反転表示）
    v = avg[idx]
    sx, sy = to_xy_avg(-v['x'], -v['y'])
    name = v['name'].split()[-1]
    svg3 += (f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="13" fill="#B03A2E" stroke="#fff" stroke-width="2"/>'
             f'<text x="{sx:.0f}" y="{sy+4:.0f}" fill="#fff" font-size="12" font-weight="bold" text-anchor="middle">{NUM[idx]}</text>'
             f'<text x="{sx:.0f}" y="{sy+26:.0f}" fill="#fff" font-size="12.5" text-anchor="middle">{name}</text>')
for idx in NOJIMA_XI:
    v = avg[idx]
    sx, sy = to_xy_avg(v['x'], v['y'])
    name = v['name'].split()[-1]
    svg3 += (f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="13" fill="#0B2535" stroke="#C49363" stroke-width="2.5"/>'
             f'<text x="{sx:.0f}" y="{sy+4:.0f}" fill="#fff" font-size="12" font-weight="bold" text-anchor="middle">{NUM[idx]}</text>'
             f'<text x="{sx:.0f}" y="{sy+26:.0f}" fill="#fff" font-size="12.5" text-anchor="middle">{name}</text>')
svg3 += '</svg>'

# --- slide 4: goal mechanism ---
# raw coords: x=横, y=縦 (INACは -Y へ攻撃, ノジマゴールは y=-53)
def to_xy_goal(x_m, y_m, x0=20, y0=20, w=1010, h=340):
    sx = x0 + (y_m + 53) / 106 * w   # 左端=ノジマゴール
    sy = y0 + (x_m + 35.5) / 71 * h
    return sx, sy

pts = []
seen = []
for c in chain:
    if c['team'] == 'away' and c['holder'] not in seen:
        seen.append(c['holder'])
        pts.append(c)
ball_path = []
for c in chain:
    if c['ball']:
        ball_path.append(to_xy_goal(c['ball'][0], c['ball'][1]))
path_str = ' '.join(f'{x:.0f},{y:.0f}' for x, y in ball_path)
svg4 = pitch_svg()
svg4 += '<text x="35" y="368" fill="#fff" font-size="15">左端 = ノジマ ゴール</text>'
svg4 += f'<polyline points="{path_str}" fill="none" stroke="#FFD98A" stroke-width="3" stroke-dasharray="7 5" opacity="0.85"/>'
stages = [
    ('1', 'Hazekawa', '喪失'),
    ('2', 'Kimura', '回収→前進'),
    ('3', 'Mizuno', '縦の供給先'),
    ('4', 'Taranto', '右HSへ展開'),
    ('5', 'Ueno', 'フィニッシュ'),
]
key_names = ['Kimura', 'Mizuno', 'Taranto', 'Ueno']
key_pts = {}
for c in chain:
    ln = c['holder'].split()[-1]
    if ln in key_names and ln not in key_pts:
        key_pts[ln] = c
labels = {'Kimura': ('2 Kimura 回収', 44, -24), 'Mizuno': ('3 Mizuno', 0, -24), 'Taranto': ('4 Taranto', 0, 32), 'Ueno': ('5 Ueno 得点', 52, 6)}
for ln, c in key_pts.items():
    sx, sy = to_xy_goal(c['pos'][0], c['pos'][1])
    txt, dx, dy = labels[ln]
    svg4 += (f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="14" fill="#B03A2E" stroke="#fff" stroke-width="2.5"/>'
             f'<text x="{sx+dx:.0f}" y="{sy+dy:.0f}" fill="#fff" font-size="13.5" font-weight="bold" text-anchor="middle">{txt}</text>')
hx, hy = to_xy_goal(-29.6, -52.1)
svg4 += (f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="14" fill="#0B2535" stroke="#C49363" stroke-width="2.5"/>'
         f'<text x="{hx+78:.0f}" y="{hy+4:.0f}" fill="#fff" font-size="13.5" font-weight="bold" text-anchor="middle">1 Hazekawa 喪失</text>')
svg4 += '</svg>'

# final-third zoom at shot moment (y in [-53,-12], x in [-35.5,35.5])
def to_xy_zoom(x_m, y_m):
    sx = 20 + (y_m + 53) / 41 * 560
    sy = 15 + (x_m + 35.5) / 71 * 300
    return sx, sy
svg4b = '<svg width="600" height="330" viewBox="0 0 600 330"><rect x="0" y="0" width="600" height="330" fill="#2E5D3A"/>'
svg4b += '<rect x="20" y="15" width="560" height="300" fill="none" stroke="#fff" stroke-width="2"/>'
svg4b += '<rect x="20" y="60" width="150" height="210" fill="none" stroke="#fff" stroke-width="2"/>'
svg4b += '<text x="30" y="40" fill="#fff" font-size="14">シュート時点（30.5分）: ノジマ守備側の配置</text>'
ZOOM_LABELS = {'Ueno', 'Taranto', 'Kimura', 'Iwasaki', 'Sokołowska', 'Ohashi', 'Nagao', 'Kiryu', 'Hazekawa', 'Barreiros', 'Tomoe'}
for name, v in snap.items():
    if v['y'] < -18:
        sx, sy = to_xy_zoom(v['x'], v['y'])
        ln = name.split()[-1]
        fill = '#B03A2E' if v['team'] == 'away' else '#0B2535'
        stroke = '#fff' if v['team'] == 'away' else '#C49363'
        svg4b += f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
        if ln in ZOOM_LABELS:
            lx = min(max(sx, 34), 566)
            svg4b += f'<text x="{lx:.0f}" y="{sy+22:.0f}" fill="#fff" font-size="11" text-anchor="middle">{ln}</text>'
svg4b += '</svg>'

def bar(lab, val, maxv, cls='', disp=None, labw=252, trackw=200):
    w = int(trackw * val / maxv) if maxv else 0
    return (f'<div class="barrow"><span class="lab" style="width:{labw}px">{lab}</span>'
            f'<span class="track" style="width:{trackw}px"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{disp if disp is not None else val}</span></div>')

def kpi(v, k):
    return f'<div class="col"><div class="card kpi"><div class="v">{v}</div><div class="k">{k}</div></div></div>'

slides = []

# 1 cover
slides.append(f"""<section class="slide cover"><div class="tx">
<div class="kick">MATCH REVIEW — WEリーグ 2029-11-21（ホーム） INAC神戸レオネッサ戦</div>
<div class="score">ノジマ <span class="g">0 - 1</span> INAC</div>
<h2>保持とプレスで互角に戦いながら、Kimuraの前進を止め切れず、その連鎖で失点した試合</h2>
<p class="sub">失点は30.5分、Ueno（供給 Taranto）。xGは0.582対1.423と差がついたが、保持時間は41.5%対58.5%、プレスは試行80・成功15とINAC（37・5）を上回った。
検証5件の判定は V1=判定不能／V2=中間／V3=支持／V4=反証（留保つき）／V5=反証。数値は全て分母つきで、測れないものは測れないと書く。</p>
<div class="ask">決めてほしいこと: V2の物差し（Kimura型の前進を測る定義）を、次戦からFM公式に固定するか</div>
</div></section>""")

# 2 facts
slides.append(f"""<section class="slide"><div class="bar">FACTS — KPI<span class="n">2 / 10</span></div>
<h1>数字の全体像: 決定力で差がつき、内容は互角に近かった</h1>
<p class="lead">検証集計（postmatch-verification）の確定値。シュート単位のxG内訳は材料に無いため、ここでは合計値だけを使う。</p>
<div class="body">
<div class="cols">{kpi('0.582', 'ノジマ xG（シュート7本）')}{kpi('1.423', 'INAC xG（シュート12本）')}{kpi('41.5%', 'ノジマ保持時間（5171秒 / 全体12453秒）')}{kpi('54件', 'INAC ファイナルサード進入（左起点44.4%）')}</div>
<div class="cols" style="margin-top:16px">{kpi('80 / 15', 'ノジマ プレス試行 / 成功')}{kpi('37 / 5', 'INAC プレス試行 / 成功')}{kpi('4 / 20', 'ノジマ クロス到達（オープンプレー導出）')}{kpi('9.05', 'Kimura プログレッシブパス/90（FM公式）')}</div>
<div class="navy" style="margin-top:20px"><div class="big">プレスと保持では押し返せていた一方、ファイナルサードでの質とクロスの到達で差がついた。INACの進入54件は左起点が24件（44.4%）と太く、失点もKimuraの前進の連鎖から生まれた。</div></div>
</div><div class="src">出典: matches/2029-11-21-inac/postmatch-verification.md と match-sheet.md の確定値。</div></section>""")

# 3 shape
slides.append(f"""<section class="slide"><div class="bar">SHAPE — 平均位置図<span class="n">3 / 10</span></div>
<h1>平均位置: INACの重心はノジマより約5.7m高く、前から圧をかけ続けた</h1>
<p class="lead">replay全フレームの実測平均位置（先発11人同士）。紺=ノジマ、赤=INAC。両軍とも攻撃方向を右にそろえて重ねた。</p>
<div class="body">{svg3}
<p style="font-size:14px;color:#3D4F5E;margin-top:6px">重心（GK除く全選手の平均）はノジマ y=-5.0 に対し INAC y=+0.7（ノジマの攻撃方向を+とした座標）。INACは Kimura（6）が中盤の底で高く構え、Yumura（11）と Ueno（9）の2トップがノジマの最終ラインに圧をかけた。ノジマは Barreiros（16）がアンカー、Hazekawa（8）と Sasai（6）がその前で受けた形。</p></div>
<div class="src">出典: replay-2029-11-21-inac.json の全23,967フレーム実測（presentation-data-pack.json）。背番号はセーブ登録値。</div></section>""")

# 4 goal
slides.append(f"""<section class="slide"><div class="bar">GOAL — 失点の仕組み<span class="n">4 / 10</span></div>
<h1>失点: 自陣深部の喪失を Kimura が回収し、縦→右への展開で崩された</h1>
<p class="lead">30.5分の失点を保持者の推移で追った実測図（破線はボールの移動経路）。左の拡大図はシュート時点の両軍配置。</p>
<div class="body"><div class="cols"><div class="col" style="flex:1.9"><div class="card" style="padding:10px 12px">{svg4.replace('width="1192" height="430"', 'width="700" height="253"')}</div>
<p style="font-size:14.5px;line-height:1.55;margin:8px 4px">①自陣深部（自ゴール前）で Hazekawa の保持を <b>Kimura が回収</b>（30:16）→ ②Yumura を経て Kimura が縦に前進し <b>Mizuno</b> へ（30:26）→ ③右ハーフスペースの <b>Taranto</b> へ展開（30:28）→ ④<b>Ueno</b> がボックス内でフィニッシュ（30:30）。喪失から得点まで約14秒。</p></div>
<div class="col" style="flex:1.1"><div class="card" style="padding:10px 12px">{svg4b}</div>
<p style="font-size:14.5px;line-height:1.55;margin:8px 4px">シュート時点でノジマの守備はボックス内に人数を残していたが、Ueno の位置取りに付き切れなかった。局面の人数配置・対面人数の精密な測定は未実施（未測定として扱う）。</p></div></div></div>
<div class="src">出典: replay の holder 推移と ball 実測（presentation-data-pack.json の goal_chain / shot_snapshot）。</div></section>""")

# 5 verdicts
rows = [
    ('V1', 'Aikawa の個人突破は脅威になるか', '対象選手がベンチ外で欠場。代役 Trøan はドリブル6・キーパス2', '判定不能', 'hold'),
    ('V2', 'Kimura の前進を抑えられるか', 'FM公式9.05/90は基準9.24とほぼ同水準。3定義とも支持閾値6.47を上回る', '中間', ''),
    ('V3', 'INACの終盤の交代策は脅威になるか', '75分以降のINACシュートは Kitamura の1件（xG 0.008）のみ。交代出場5人は全員シュート0', '支持', ''),
    ('V4', 'ノジマのクロスは味方に届くか', '到達4/20（20.0%）、ハイクロス0/11、クロス→シュート接続0', '反証（留保つき）', 'warn'),
    ('V5', 'INACの進入は左に偏らないか', '左起点24/54件=44.4%で、予測（30%未満）と逆に左が太かった', '反証', 'warn'),
    ('連鎖1', 'Kimura の前進→失点の連鎖', '30分時点で前進ペースが閾値に到達し、その連鎖のまま失点した', '入った', 'warn'),
    ('連鎖2', 'もう1本の想定連鎖', 'この形は発生しなかった', '入らなかった', 'hold'),
    ('連鎖3', 'Kuwahara 起点の連鎖', '対象選手がベンチ外で前提が成立しなかった', '前提不成立', 'hold'),
]
trs = ''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td><td><span class="verdict {e}">{d}</span></td></tr>' for a, b, c, d, e in rows)
slides.append(f"""<section class="slide"><div class="bar">VERIFICATION — 検証判定<span class="n">5 / 10</span></div>
<h1>検証5件と連鎖3件: 判定は支持1・反証2・中間1・判定不能1</h1>
<p class="lead">判定は試合前に固定した判定表に基づく。V2とV4は独立判定（ルチル）を経た最終ラベル。</p>
<div class="body"><table><tr><th style="width:80px">項目</th><th style="width:330px">試合前の問い</th><th>この試合で分かったこと</th><th style="width:170px">判定</th></tr>{trs}</table></div>
<div class="src">出典: postmatch-verification.md（2026-12-30確定版）。V4の留保条件はスライド7に明記。</div></section>""")

# 6 V2
slides.append(f"""<section class="slide"><div class="bar">V2 — Kimura の前進<span class="n">6 / 10</span></div>
<h1>V2: 物差しで姿は変わるが、「抑えた」と言える定義は1つもなかった</h1>
<p class="lead">Kimura のプログレッシブパス/90。基準は今季これまでの 9.24、支持（抑えたと言える）閾値はその7割の 6.47。</p>
<div class="body"><div class="cols"><div class="col"><div class="card"><h3>定義別の実測（/90）</h3>
{bar('FM公式', 9.05, 12, 'd', '9.05')}
{bar('主定義（Wyscout式・導出）', 11.76, 12, 'g', '11.76')}
{bar('FM近似（感度）', 7.24, 12, '', '7.24')}
<p>基準 9.24 ／ 支持閾値 6.47。3定義とも閾値を上回るため支持は不成立。一方、反証の条件（関与の条項）も満たさず、判定は <b>中間</b>。実質は「ほぼ今季水準どおりに前進された」という反証寄りの内容。</p></div></div>
<div class="col"><div class="card"><h3>Kimura の公式スタッツ</h3>
{bar('パス成功', 87, 93, 'd', '87 / 93（93.5%）')}
{bar('キーパス', 2, 12, 'g', '2本')}
{bar('シュート', 2, 12, '', '2本（xG 0.224）')}
<p>評価 6.76、出場 99.5分（フル出場）。失点の場面では回収と前進の起点になり、アシストの2つ前のパスを供給した。</p></div></div></div>
<div class="navy" style="margin-top:16px"><div class="big">宿題: 物差しを試合前に固定しないと、同じ試合でも結論が定義で揺れる。次戦からFM公式に固定するかを決めてほしい（表紙の「決めてほしいこと」）。</div></div></div>
<div class="src">出典: postmatch-verification.md の V2 節と独立判定（ルチル）。</div></section>""")

# 7 V4
slides.append(f"""<section class="slide"><div class="bar">V4 — クロスの到達<span class="n">7 / 10</span></div>
<h1>V4: 高いボールは11本すべて届かず、狙いと結果が逆になっていた</h1>
<p class="lead">ノジマのオープンプレークロス（導出20本）。到達は味方が最初に触れたもの。</p>
<div class="body"><div class="cols"><div class="col"><div class="card"><h3>高さ別の本数と到達</h3>
{bar('ハイ（11本）', 0, 11, 'd', '到達 0 / 11')}
{bar('ミドル（5本）', 5, 11, 'g', '到達はミドル・ローで計4本')}
{bar('ロー（4本）', 4, 11, '', '到達率 合計 4 / 20 = 20.0%')}
<p>クロスからシュートに繋がった場面は0件。GKのミスを突いた2次攻撃も0件。FM公式の数え方でも 3/18=16.7% で、結論は定義に依らず同じ。</p></div></div>
<div class="col"><div class="card"><h3>相手との対比と留保</h3>
{bar('INAC クロス到達', 6, 25, 'd', '6 / 25')}
{bar('ノジマ クロス到達', 4, 25, 'g', '4 / 20')}
<p><span class="warn">留保:</span> Otake のシュート（xG 0.155）の発生局面が未同定。これがハイ／ミドルのクロス由来だった場合は、判定が支持へ反転する条件つき。再判定の条件は「帰属の確定」。</p></div></div></div>
<div class="navy" style="margin-top:16px"><div class="big">高いボールを増やす前に、届く高さ（ミドル・ロー）での供給と、ボックス内の入り方を先に整えるべき試合だった。</div></div></div>
<div class="src">出典: postmatch-verification.md の V4 節と独立判定（ルチル）。</div></section>""")

# 8 V5/V3/V1
slides.append(f"""<section class="slide"><div class="bar">V5・V3・V1 — 進入と終盤と欠場<span class="n">8 / 10</span></div>
<h1>V5は予測と逆、V3は想定どおり、V1は対象不在だった</h1>
<p class="lead">INACのファイナルサード進入54件の起点内訳と、終盤・欠場まわりの確定事項。</p>
<div class="body"><div class="cols"><div class="col"><div class="card"><h3>進入の起点（INAC 54件）</h3>
{bar('左', 24, 54, 'd', '24件（44.4%）')}
{bar('中央', 16, 54, '', '16件')}
{bar('右', 14, 54, 'g', '14件')}
<p>主な供給は Yumura 7件・Kitamura 5件。左の先発は Yumura で、序盤30分でも左の割合は41.2%あった。予測（左は30%未満）は外れた。</p></div></div>
<div class="col"><div class="card"><h3>V3 終盤（75分以降）</h3><p>INACのシュートは Kitamura の1件（xG 0.008）のみで、供給は先発の Mizuno。交代出場5人は全員シュート0。終盤の交代策は脅威にならなかった（支持）。</p>
<h3>V1 欠場</h3><p>Aikawa はベンチ外。Kuwahara・Kingetsu も不在で、試合前の想定（Aikawa へのマーク計画）は前提から崩れた。代役 Trøan の参考値はドリブル6・キーパス2。</p></div></div></div></div>
<div class="src">出典: postmatch-verification.md の V5・V3・V1 節。</div></section>""")

# 9 predictions
slides.append(f"""<section class="slide"><div class="bar">PREDICTIONS — 展開予想との照合<span class="n">9 / 10</span></div>
<h1>予想との照合: 当たったのは終盤の読み、外れたのは左サイドの想定</h1>
<p class="lead">試合前資料（スカウティング台本）の想定と、実際の食い違いを分けて記録する。</p>
<div class="body"><table>
<tr><th style="width:300px">試合前の想定</th><th style="width:150px">結果</th><th>実際</th></tr>
<tr><td>Aikawa が左で脅威になり、専用のマーク対応が要る</td><td><span class="verdict hold">前提崩壊</span></td><td>本人がベンチ外。対策の対象自体が不在で、左は代役と Yumura の形になった</td></tr>
<tr><td>INACの左起点は抑え気味（30%未満）になる</td><td><span class="verdict warn">外れた</span></td><td>左起点は44.4%。Yumura の先発起用で左が最も太い供給路になった</td></tr>
<tr><td>Kimura の前進が失点の連鎖になり得る</td><td><span class="verdict warn">的中（悪い形で）</span></td><td>回収→前進→供給の起点になり、その連鎖で失点した</td></tr>
<tr><td>終盤の交代策で INAC の圧は強まる</td><td><span class="verdict">外れた（良い形で）</span></td><td>75分以降のシュートは1件のみ。交代出場の関与は0</td></tr>
<tr><td>ノジマのクロスが得点の供給路になる</td><td><span class="verdict warn">外れた</span></td><td>到達4/20、シュート接続0。供給路として機能しなかった</td></tr>
</table></div>
<div class="src">出典: scouting-script.md の検証項目と postmatch-verification.md の判定。</div></section>""")

# 10 next
standings = [
    ('1', 'ベレーザ', '24'), ('2', 'INAC', '24'), ('3', '千葉', '22'), ('4', 'ノジマ', '18'),
    ('5', '大宮', '15'), ('6', '仙台', '15'), ('7', '広島', '11'), ('8', 'セレッソ', '10'),
    ('9', 'エルフェン', '9'), ('10', '長野', '8'), ('11', '浦和', '6'), ('12', '新潟', '5'),
]
srows = ''.join(f'<tr><td>{r}</td><td>{t}</td><td>{p}</td></tr>' for r, t, p in standings)
srows_top = ''.join(f'<tr><td>{r}</td><td>{t}</td><td>{p}</td></tr>' for r, t, p in standings[:6])
srows_bot = ''.join(f'<tr><td>{r}</td><td>{t}</td><td>{p}</td></tr>' for r, t, p in standings[6:])
slides.append(f"""<section class="slide"><div class="bar">NEXT — 論点・未検証・次戦・順位<span class="n">10 / 10</span></div>
<h1>次戦はエルフェン（アウェイ）。論点は物差しの固定とクロスの高さ</h1>
<div class="body"><div class="cols"><div class="col"><div class="card"><h3>自チームの論点（直近3試合の調子から）</h3><ul>
<li>評価が上昇したのは Tsutsui・Barreiros・Nakao の3人だけ。Otake は評価低下も xG/90 は上昇</li>
<li>Hazekawa の直近 PP/90 は 10.37 で対象選手中最高。クロスは「届く高さ」への寄せ直しが論点（V4）</li></ul>
<h3>未検証・不足データ</h3><ul>
<li>シュート単位xGが無いため決定機の形と時間帯別被xGは未測定。失点局面の人数配置も未測定</li>
<li>Otake のシュート（xG 0.155）の発生局面が未同定（V4の留保）</li></ul>
<h3>次戦</h3><ul>
<li>2029-11-24 エルフェン埼玉戦（アウェイ）、次は 12-15 千葉戦（アウェイ）。11-23 の同カード記録はリザーブ同士の試合</li></ul></div></div>
<div class="col"><div class="card"><h3>WEリーグ順位（第10節終了・セーブ実測）</h3>
<table class="mini"><tr><th>順位</th><th>チーム</th><th>勝点</th></tr>{srows}</table>
<p>ノジマは4位（6勝0分4敗、16得点11失点）。首位ベレーザ・INACとは6点差。</p></div></div></div></div>
<div class="src">出典: 調子は player-form-trajectory-2026-12-30.md、順位と日程はセーブデータ（2029-11-24時点）の実測。本資料はCanvaクレジット上限のためHTML→PDFで代替制作。</div></section>""")

html = f"""<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(slides)}</body></html>"""
out = BASE / 'postmatch-presentation.html'
out.write_text(html, encoding='utf-8')
print('written', out, len(html), 'bytes, slides:', len(slides))
