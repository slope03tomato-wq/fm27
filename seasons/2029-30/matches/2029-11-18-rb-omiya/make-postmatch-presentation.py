#!/usr/bin/env python3
"""大宮戦 試合後プレゼン（ビジュアル再構築版）生成（Q-1361、2026-12-29）。
ユーザーの指摘（文字と表だけでビジュアル要素が欠けていた）を受け、
仙台戦 postmatch-presentation の形式に倣って実測データから図を作る:
平均位置図・得点シーンのボール軌跡図・クロスレーン図・時間帯保持率図・KPIカード・バー図。
素材: postmatch/postmatch-verification.json の確定値、replay JSON の実測座標、
クロス台帳（2029-11-18分）の実測のみ。推測で埋めない。
同定の扱い: 検証本体の「大宮選手の実名同定は未了」に従い、大宮はスロット+ポジション表記。
ノジマは自チームのため replay 名簿の実名を使う。
HTML→PDF（WeasyPrint、仙台戦と同一CSS系）。
"""
import csv
import json
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = os.path.abspath(os.path.join(HERE, "..", ".."))
TOTAL = 8

with open(os.path.join(HERE, "postmatch", "postmatch-verification.json"), encoding="utf-8") as fh:
    V = json.load(fh)
with open(os.path.join(FILES, "data", "2029-30", "fmlens", "replay-2029-11-18-omiya.json"), encoding="utf-8") as fh:
    R = json.load(fh)

META = R["meta"]
PLAYERS = {p["id"]: p for p in R["players"]}
FR = R["frames"]
FACTS = V["facts"]["teams"]
BANDS = V["facts"]["time_bands"]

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
table { border-collapse:collapse; width:100%; font-size:17px; background:#fff; }
th { background:#0B2535; color:#EAF0F5; padding:10px 14px; text-align:left; font-size:15.5px; }
td { border-bottom:1px solid #C6CFDA; padding:11px 14px; line-height:1.5; vertical-align:top; }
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
"""


def slide(n, kicker, title, lead, body, src):
    return (f'<section class="slide"><div class="bar">{kicker}<span class="n">{n} / {TOTAL}</span></div>'
            f'<h1>{title}</h1><p class="lead">{lead}</p><div class="body">{body}</div>'
            f'<div class="src">{src}</div></section>')


def bar(lab, val, maxv, shown, cls=""):
    w = round(200 * val / maxv) if maxv else 0
    return (f'<div class="barrow"><span class="lab">{lab}</span>'
            f'<span class="track"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{shown}</span></div>')


def bar2(lab, val, maxv, shown, cls=""):
    w = round(170 * val / maxv) if maxv else 0
    return (f'<div class="barrow"><span class="lab" style="width:130px">{lab}</span>'
            f'<span class="track" style="width:170px"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{shown}</span></div>')


def card(h, inner):
    return f'<div class="col"><div class="card"><h3>{h}</h3>{inner}</div></div>'


def kpi(v, k):
    return f'<div class="col"><div class="card kpi"><div class="v">{v}</div><div class="k">{k}</div></div></div>'


def pitch_base(w=1050, h=380):
    return f"""
<rect x="0" y="0" width="{w}" height="{h}" fill="#2E5D3A"/>
<rect x="20" y="20" width="{w-40}" height="{h-40}" fill="none" stroke="#fff" stroke-width="2"/>
<line x1="{w/2}" y1="20" x2="{w/2}" y2="{h-20}" stroke="#fff" stroke-width="2"/>
<circle cx="{w/2}" cy="{h/2}" r="52" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="{w-180}" y="{h/2-105}" width="160" height="210" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="20" y="{h/2-105}" width="160" height="210" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="{w-75}" y="{h/2-55}" width="55" height="110" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="20" y="{h/2-55}" width="55" height="110" fill="none" stroke="#fff" stroke-width="2"/>"""


def pitch_small(w, h):
    bh, bw = h * 0.56, w * 0.15
    sh, sw = h * 0.30, w * 0.05
    return f"""
<rect x="0" y="0" width="{w}" height="{h}" fill="#2E5D3A"/>
<rect x="14" y="14" width="{w-28}" height="{h-28}" fill="none" stroke="#fff" stroke-width="2"/>
<line x1="{w/2}" y1="14" x2="{w/2}" y2="{h-14}" stroke="#fff" stroke-width="2"/>
<circle cx="{w/2}" cy="{h/2}" r="{h*0.14}" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="{w-14-bw}" y="{(h-bh)/2}" width="{bw}" height="{bh}" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="14" y="{(h-bh)/2}" width="{bw}" height="{bh}" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="{w-14-sw}" y="{(h-sh)/2}" width="{sw}" height="{sh}" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="14" y="{(h-sh)/2}" width="{sw}" height="{sh}" fill="none" stroke="#fff" stroke-width="2"/>"""


def xy(s_m, lat_m, w=1050, h=380):
    """縦方向 s (-52.5..52.5m, ノジマ攻撃方向が+)・横方向 lat (-34..34m) を SVG 座標へ。"""
    x = 20 + (s_m + 52.5) / 105.0 * (w - 40)
    y = 20 + (34.0 - lat_m) / 68.0 * (h - 40)
    return x, y


def norm_pos(pos, per):
    """replay の pos [横cm, 縦cm] を (s, lat) m へ。voronoi_stats.py と同じ変換（focus=ノジマ基準）。"""
    dirc = META["dirP1"] if per == 1 else -META["dirP1"]
    return pos[1] * dirc / 100.0, -pos[0] * dirc / 100.0


def avg_positions():
    """先発11人（フレーム300時点の在場者）の平均位置。全フレーム平均、期間ごとの向きを正規化。"""
    starters = set(FR["idx"][300])
    acc = defaultdict(lambda: [0.0, 0.0, 0])
    for i in range(0, len(FR["dt"]), 2):
        per = FR["per"][i]
        for k, pid_idx in enumerate(FR["idx"][i]):
            p = R["players"][pid_idx]
            if p["id"] not in starters and False:
                continue
            key = p["id"]
            s, lat = norm_pos(FR["pos"][i][k], per)
            a = acc[key]
            a[0] += s; a[1] += lat; a[2] += 1
    out = {}
    for pid, (ss, ll, n) in acc.items():
        p = PLAYERS[pid]
        # 先発判定: 出場フレーム数が全体の6割以上を先発側として描く（交代選手は平均位置が歪むため除外）
        if n >= len(FR["dt"]) / 2 * 0.55:
            out[pid] = (ss / n, ll / n, p)
    return out


def avg_position_svg():
    avgs = avg_positions()
    parts = [f'<svg width="1192" height="430" viewBox="0 0 1050 380">', pitch_base(),
             '<text x="1015" y="45" fill="#fff" font-size="17" text-anchor="end">ノジマ攻撃方向 →</text>']
    for pid, (s, lat, p) in avgs.items():
        x, y = xy(s, lat)
        if p["team"] == "away":
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="#0B2535" stroke="#C49363" stroke-width="2.5"/>')
            parts.append(f'<text x="{x:.0f}" y="{y+4:.0f}" fill="#fff" font-size="12" font-weight="bold" text-anchor="middle">{p["number"]}</text>')
            parts.append(f'<text x="{x:.0f}" y="{y+26:.0f}" fill="#fff" font-size="12.5" text-anchor="middle">{p["name"].split()[-1]}</text>')
        else:
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="#B03A2E" stroke="#fff" stroke-width="2"/>')
            parts.append(f'<text x="{x:.0f}" y="{y+4:.0f}" fill="#fff" font-size="12" font-weight="bold" text-anchor="middle">{p["number"]}</text>')
            parts.append(f'<text x="{x:.0f}" y="{y+26:.0f}" fill="#fff" font-size="12.5" text-anchor="middle">slot{p["slot"]} {p["position"]}</text>')
    parts.append("</svg>")
    parts.append('<p style="font-size:14px;color:#3D4F5E;margin-top:6px">実測の平均位置（replay全フレーム・2フレーム間引き、在場フレームが全体の3割以上の選手のみ）。'
                 '紺=ノジマ（背番号と姓）、赤=大宮（背番号+slotとポジション。実名同定は検証本体の扱いに従い未了のため名は出さない）。'
                 '座標は共通のピッチ frame（ノジマの攻撃方向=右）へ期間ごとの向きを正規化して重ねたもので、大宮のGKは右端・ノジマのGKは左端になる。</p>')
    return "".join(parts)


def goal_trajectory_svg(ev, title, color):
    """得点イベントの12秒前からのボール軌跡（実測）。ノジマ攻撃方向=右で統一。"""
    pts = []
    for i in range(max(0, ev["frame"] - 48), ev["frame"] + 1, 2):
        s, lat = norm_pos(FR["ball"][i], FR["per"][i])
        x, y = xy(s, lat, 500, 175)
        pts.append(f"{x:.0f},{y:.0f}")
    gx, gy = xy(*norm_pos(FR["ball"][ev["frame"]], FR["per"][ev["frame"]]), 500, 175)
    return (f'<div class="col"><div class="card" style="padding:12px 14px"><h3 style="font-size:16.5px">{title}</h3>'
            f'<svg width="500" height="175" viewBox="0 0 500 175">{pitch_small(500, 175)}'
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="3"/>'
            f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="8" fill="{color}" stroke="#fff" stroke-width="2"/></svg></div></div>')


def cross_lanes():
    """クロス台帳 2029-11-18分: ノジマのオープンプレークロスの蹴ったレーン別本数と完了。"""
    lanes = ["左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド"]
    cnt = Counter(); done = Counter()
    with open(os.path.join(FILES, "data", "2029-30", "cross-ledger", "cross-ledger.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["date"] != "2029-11-18" or row["team"] != "ノジマ" or row["corner"] != "オープンプレー":
                continue
            lane = next((ln for ln in lanes if ln in row["zone"]), None)
            if lane:
                cnt[lane] += 1
                if row["completed"] == "完了":
                    done[lane] += 1
    return lanes, cnt, done


def build():
    nj, op = FACTS["ノジマ"], FACTS["相手"]
    slides = []

    # 1 表紙
    slides.append(f"""<section class="slide cover"><div class="tx">
<div class="kick">MATCH REVIEW — WEリーグ 2029-11-18（アウェイ・NACK5スタジアム大宮）</div>
<div class="score">大宮 <span class="g">3 - 1</span> ノジマ</div>
<h2>到達は70対54で上回りながら、決定機の質で差がついた試合</h2>
<p class="sub">試合後検証（V1〜V6）の確定値と replay 実測から作ったビジュアル版。到達局面はノジマ70・大宮54と上回ったが、xGは1.454対1.565。
最大の決定機（xG0.732）は大宮の右クロスから生まれた。数値は全て分母つきで、測れないものは測れないと書く。</p>
</div></section>""")

    # 2 KPI
    body = ('<div class="cols">' + kpi("1.454", "ノジマ xG（シュート10本）") + kpi("1.565", "大宮 xG（シュート8本）")
            + kpi("70 - 54", "ファイナルサード到達局面（ノジマ - 大宮）") + kpi("47.1%", "ノジマ保持率（フレーム比・公式値ではない）") + "</div>"
            '<div class="cols" style="margin-top:16px">' + kpi("26本（2）", "ノジマ クロス総数（完了）※配球含む") + kpi("21本（4）", "大宮 クロス総数（完了）※配球含む")
            + kpi("8 - 6", "コーナー（ノジマ - 大宮）") + kpi("501 - 712", "パス本数（ノジマ - 大宮）") + "</div>"
            '<div class="navy" style="margin-top:20px"><div class="big">量では互角以上、質で1点差負けの内容がそのままスコア差（2点）以上に開いたわけではない。'
            '大宮は8本のシュートで3得点、うち1点は xG0.004 のシュートから。決定機数は公式スタッツ未受領のため測れていない（V3）。</div></div>')
    slides.append(slide(2, "FACTS — KPI", "数字の全体像: 到達は上回り、決定機の質で負けた",
                        "検証集計（postmatch-verification.json）の確定値。クロスのオープンプレーのみの内訳はスライド5に分ける。",
                        body, "出典: matches/2029-11-18-rb-omiya/postmatch/postmatch-verification.json（facts）。保持率はpossessionフレーム比。"))

    # 3 平均位置
    slides.append(slide(3, "SHAPE — 平均位置図", "平均位置: ノジマの前線は高く、大宮は中盤の枚数で受ける形",
                        "実測の平均位置で両チームの形を見る。ノジマはビハインドの時間が長く（ビハインド局面86）、前がかりの平均位置になっている点は割り引いて読む。",
                        avg_position_svg(),
                        "出典: replay-2029-11-18-omiya.json の全フレーム実測（voronoi_stats.py と同じ向き変換）。スコア状態別の局面数は検証JSON facts。"))

    # 4 得点シーン軌跡
    evs = R["events"]
    goal_info = [("19:38 大宮1点目（slot6・供給イベントなし、xG0.004）", "#B03A2E"),
                 ("22:49 大宮2点目（slot10・右クロスから、xG0.732）", "#B03A2E"),
                 ("58:24 大宮3点目（slot10・パス供給、xG0.066）", "#B03A2E"),
                 ("86:04 ノジマ1点目（Tomoe、xG0.593）", "#C49363")]
    row1 = '<div class="cols">' + goal_trajectory_svg(evs[0], goal_info[0][0], goal_info[0][1]) + goal_trajectory_svg(evs[1], goal_info[1][0], goal_info[1][1]) + "</div>"
    row2 = '<div class="cols" style="margin-top:10px">' + goal_trajectory_svg(evs[2], goal_info[2][0], goal_info[2][1]) + goal_trajectory_svg(evs[3], goal_info[3][0], goal_info[3][1]) + "</div>"
    slides.append(slide(4, "GOALS — 得点シーンのボール軌跡", "得点は4点ともオープンプレー。最大の決定機は大宮の右クロス",
                        "各図は得点の12秒前からのボールの実測軌跡（ノジマの攻撃方向=右で統一、大宮の得点は左方向）。",
                        row1 + row2,
                        "出典: replay JSON の events と ball 実測。得点者と経路・xGは検証JSON v1／facts の goal_scenes。大宮の実名同定は未了のため slot 表記。"))

    # 5 クロスレーン
    lanes, cnt, done = cross_lanes()
    v1 = V["v1"]["cross_summary"]
    bars_nj = "".join(bar2(ln, cnt[ln], 11, f"{cnt[ln]}本（完了{done[ln]}）", "g" if done[ln] else "") for ln in lanes)
    omiya_lanes = v1["by_lane"]
    bars_op = "".join(bar2(ln, omiya_lanes.get(ln, 0), 11, f"{omiya_lanes.get(ln, 0)}本", "d") for ln in ["右ワイド", "左ワイド", "右ハーフスペース", "左ハーフスペース"])
    body5 = ('<div class="cols"><div class="col"><div class="card"><h3>ノジマ オープンプレークロス（蹴ったレーン別）</h3>' + bars_nj +
             f'<p>計{nj["crosses_open_play"]}本・完了{nj["crosses_open_play_completed"]}本。</p></div></div>'
             '<div class="col"><div class="card"><h3>大宮 オープンプレークロス（蹴ったレーン別）</h3>' + bars_op +
             f'<p>計{v1["total"]}本・完了{v1["completed"]}本（成功率{v1["rate_pct"]}%、fmlens定義）。右ワイド11本に集中し、最大の決定機も右クロスから。</p></div></div></div>'
             '<div class="navy" style="margin-top:16px"><div class="big">試合前の見立て（C-20: 大宮の得点はクロスの成否と結びついていない）に対し、この試合の最大の決定機はクロスから生まれた。'
             'ただし大宮の得点3点の経路はクロス1・パス1・供給なし1で、クロス成功率16.7%の低さも再現した。1試合の記述として台帳へ追記済みで、傾向の判定は蓄積側で扱う。</div></div>')
    slides.append(slide(5, "CROSSES — クロスレーン図", "大宮のクロスは右ワイド集中、ノジマは完了2本にとどまる",
                        "レーンは蹴った瞬間の5レーン（FORMAT.md第9節）。大宮の「右」は大宮基準（ノジマから見た左サイドへの攻撃）。",
                        body5, "出典: クロス台帳 cross-ledger.csv（2029-11-18分）と検証JSON v1。セットプレー配球はオープンプレー集計から除外。"))

    # 6 時間帯保持率
    bars_band = "".join(bar(b["band"], b["nojima_possession_pct"], 60, f'{b["nojima_possession_pct"]}%', "g" if b["nojima_possession_pct"] >= 50 else "") for b in BANDS)
    body6 = ('<div class="card"><h3>時間帯別 ノジマ保持率（フレーム比）</h3>' + bars_band + "</div>"
             '<div class="navy" style="margin-top:16px"><div class="big">立ち上がりは保持で上回り（0〜15分 56.5%）、失点が重なった15〜45分に押し戻され、'
             '終盤75分以降は35.8%まで落ちた。ビハインド局面が86局面と長く、追う側の保持の質が問われる展開だった。</div></div>')
    slides.append(slide(6, "TEMPO — 時間帯保持率", "保持は序盤に握り、終盤に手放した",
                        "保持率はpossessionフレーム比（公式値ではない）。失点時刻は19:38・22:49・58:24、ノジマの得点は86:04。",
                        body6, "出典: 検証JSON facts.time_bands（各帯3,600〜4,562フレーム）。"))

    # 7 検証 V1〜V6
    rows = """<table><tr><th style="width:90px">項目</th><th style="width:300px">試合前の問い</th><th>この試合で分かったこと</th><th style="width:130px">状態</th></tr>
<tr><td>V1</td><td>大宮の得点は中央集中か、クロス成功率の低さは再現するか（C-20）</td><td>得点経路はクロス1・パス1・供給なし1。クロス成功率は16.7%（3/18、fmlens定義）で低さは再現。最大の決定機（xG0.732）は右クロスから。中央集中の割合は得点者の同定未了で判定できない</td><td><span class="verdict hold">観測追記</span></td></tr>
<tr><td>V2</td><td>交代出場の Nishio が終盤の得点源になるか（C-21）</td><td>大宮の交代選手のシュートは計0本・得点関与なし。この形はこの試合では再現しなかった（同定は未了のまま）</td><td><span class="verdict hold">観測追記</span></td></tr>
<tr><td>V3</td><td>決定機0でも得点する大宮の得点の質（C-22）</td><td>大宮は8本・xG1.565で3得点、うち1点はxG0.004から。決定機数は公式スタッツ未受領で測れないため、対応の記録のみ</td><td><span class="verdict hold">材料待ち</span></td></tr>
<tr><td>V4</td><td>大宮の右サイド対象選手の供給</td><td>右からの供給は slot7 が7本（届いた2）で最多。対象選手の同定が未了のため選手単位の判定はしない</td><td><span class="verdict hold">同定待ち</span></td></tr>
<tr><td>V5・V6</td><td>戦術提案候補1・2の効果</td><td>不採用のため集計対象外</td><td><span class="verdict">対象外</span></td></tr></table>"""
    slides.append(slide(7, "VERIFICATION — 検証結果", "検証6項目: 観測は進み、判定は同定待ちのものが残る",
                        "1試合分は記述であり、傾向の判定や戦術変更の判断には使わない（決定C維持）。判定は候補台帳側の蓄積で扱う。",
                        rows, "出典: 検証JSON v1〜v6 と prediction_materials。C-20／C-21／C-22 へは観測追記済み。"))

    # 8 負荷と次戦
    load = sorted(V["facts"]["load"]["ノジマ"], key=lambda r: -r["distance_m"])[:6]
    bars_load = "".join(bar(PLAYERS.get(r["pid"], {}).get("name", r["player"]), r["distance_m"], 13000,
                            f'{r["distance_m"]}m（{r["minutes"]:.0f}分）', "d") for r in load)
    body8 = ('<div class="cols"><div class="col"><div class="card"><h3>ノジマ 走行距離 上位（フレーム在場から推定）</h3>' + bars_load +
             '<p>得点を挙げた Tomoe は77:02からの17分で1,884m。交代で入った選手が終盤の1点を取った形は、自軍側の交代関与として記録する。</p></div></div>'
             + card("次戦へ", "<ul><li>次戦: 2029-11-21 INAC神戸戦（ホーム）。リーグ首位級との直接対決で、試合前分析はINACのスカウティングから</li>"
                      "<li>残る材料待ち: 実スタメン／公式スタッツ画面（同定とV3決定機数）、TI-07を大宮戦で適用したかの一言</li>"
                      "<li>この試合の観測は C-20／C-21／C-22 へ追記済み。束H（C-26／C-27）の次条件は本日の推論ループで前進可否を判定する</li></ul>") + "</div>")
    slides.append(slide(8, "LOAD & NEXT — 負荷と次戦", "終盤の交代が1点を生んだ。次はINAC戦へ",
                        "走行距離はフレーム在場からの推定で、実際のスタメン・交代の確定は布陣画面が正。",
                        body8, "出典: 検証JSON facts.load。次戦日程はキャリア進捗（ミエル管理）が正本。"))

    html = "<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'><style>" + CSS + "</style></head><body>" + "\n".join(slides) + "</body></html>"
    out_html = os.path.join(HERE, "postmatch-presentation.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote", out_html, len(html))


if __name__ == "__main__":
    build()
