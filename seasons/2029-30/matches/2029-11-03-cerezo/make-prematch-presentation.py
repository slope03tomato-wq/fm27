#!/usr/bin/env python3
"""セレッソ戦（2029-11-03）試合前プレゼン生成。

正本は prematch-script.md（完成形、ノエルの部屋で準備）。構成は
templates/presentation-template.md の新型（総21枚＝17＋提案4）。
噛み合わせ図は files/assets/presentation.py の render_pitch_figure() で作り、
主要対面は金の破線で結ぶ。Ebertは本線（先発）で組み、前提崩れとして明記。
補足動画はクリップ未生成のため作らず、選定リストを留保として明記する。
HTMLを書き、WeasyPrintでPDF化する。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.abspath(os.path.join(HERE, "..", "..", "assets"))
sys.path.insert(0, ASSETS)
from presentation import render_pitch_figure  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

COVER = "media-generation-cover-illustration-cerezo-0-01c93a4a-efeb-4330-a745-0d6421b6e4b3.webp"
FIGDIR = os.path.join(HERE, "prematch-visuals")
os.makedirs(FIGDIR, exist_ok=True)
TOTAL = 21


def opp(name, n, x, y, **kw):
    return {"name": name, "number": n, "team": "opponent", "pos": (x, y), **kw}


def our(name, n, x, y, **kw):
    return {"name": name, "number": n, "team": "nojima", "pos": (x, y), **kw}


def gk(name, x, y, **kw):
    return {"name": name, "number": 1, "team": "gk", "pos": (x, y), **kw}


def link_lines(img, pairs):
    """render_pitch_figure(notes あり・full) の座標変換を再現し、対面を金の破線で結ぶ。"""
    W, H = img.size  # 1920x1080
    right = W - 620
    area = (72, 208, right, H - 118)
    s = min((area[2] - area[0]) / 105, (area[3] - area[1]) / 68)
    ox = area[0] + (area[2] - area[0] - 105 * s) / 2
    oy = area[1] + (area[3] - area[1] - 68 * s) / 2

    def pt(p):
        return (ox + s * p[0], oy + s * p[1])

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for a, b in pairs:
        x1, y1 = pt(a)
        x2, y2 = pt(b)
        import math
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist == 0:
            continue
        ux, uy = (x2 - x1) / dist, (y2 - y1) / dist
        t = 0.0
        while t < dist:
            t2 = min(t + 16, dist)
            d.line([x1 + ux * t, y1 + uy * t, x1 + ux * t2, y1 + uy * t2],
                   fill=(196, 147, 99, 165), width=4)
            t += 30
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def figures():
    # 図1（スライド5）: セレッソ保持 4-4-2 × ノジマ非保持（OtakeがAMに下がる4-3-3系）。
    # セレッソは左ゴールを攻める。画面上＝セレッソ右／ノジマ左、画面下＝セレッソ左／ノジマ右。
    cerezo1 = [
        gk("Kemelli", 100, 34),
        opp("Nakatani", 2, 84, 9), opp("Ebert", 3, 89, 26),
        opp("Yoneda", 4, 89, 42), opp("Hayashi", 5, 84, 59),
        opp("Ishitani", 6, 69, 26), opp("Wakisaka", 7, 69, 42),
        opp("Takawa", 8, 53, 9), opp("Hurtré", 9, 53, 59),
        opp("Ikeda", 10, 35, 26), opp("Fukuzawa", 11, 35, 42),
    ]
    nojima1 = [
        gk("Iwasaki", 4, 34),
        our("Nagao", 2, 17, 10), our("Tsutsui", 3, 12, 26),
        our("Sokolowska", 4, 12, 42), our("Shimabukuro", 5, 17, 58),
        our("Barreiros", 6, 29, 34),
        our("Hazekawa", 7, 43, 25), our("Sasai", 8, 43, 43),
        our("Viklund", 9, 59, 13), our("Otake", 10, 51, 34),
        our("Tomoe", 11, 59, 55),
    ]
    img = render_pitch_figure(
        title="セレッソは両ワイドから作り、中央の2STは性質が正反対である",
        kicker="05　局面1：保持（セレッソの攻撃）＋噛み合わせ図",
        view="full", players=cerezo1 + nojima1,
        zones=[(60, 24.8, 80, 43.2)],
        top_label="画面上＝セレッソ右／ノジマ左",
        bottom_label="画面下＝セレッソ左／ノジマ右",
        attack_label="セレッソ攻撃 ←",
        notes=[
            "対面（金の破線）：Ikeda／Fukuzawa ↔ Tsutsui／Sokolowska、Takawa ↔ Nagao、Hurtré ↔ Shimabukuro、2DM ↔ Barreiros／Hazekawa／Sasai、Hayashi ↔ Tomoe",
            "金の帯：ミドルサード中央。Sasaiのライン間受領の主戦場はWakisaka／Ishitaniの間",
            "CBの受け方の違い：Ikedaは速いが強靭さ4・ジャンプ力5。Fukuzawaは決定力15でエリア内の受けが要点",
            "セットプレー：Hurtréがキッカー（CK14・FK14）",
        ],
        footer="予想布陣（資料40）／番号は布陣順で実背番号ではない／Ebertは本線（先発前提。前提崩れは台本第1節）",
    )
    img = link_lines(img, [((35, 26), (12, 26)), ((35, 42), (12, 42)),
                           ((53, 9), (17, 10)), ((53, 59), (17, 58)),
                           ((69, 26), (43, 25)), ((69, 42), (43, 43)),
                           ((84, 59), (59, 55))])
    img.save(os.path.join(FIGDIR, "matchup-possession.png"))

    # 図2（スライド6）: ノジマ保持 × セレッソ 4-4-2ブロック。ノジマは右ゴールを攻める（図1と逆向き）。
    nojima2 = [
        gk("Iwasaki", 4, 34),
        our("Nagao", 2, 23, 8), our("Tsutsui", 3, 14, 26),
        our("Sokolowska", 4, 14, 42), our("Shimabukuro", 5, 21, 58),
        our("Barreiros", 6, 33, 34),
        our("Hazekawa", 7, 47, 24), our("Sasai", 8, 55, 46),
        our("Viklund", 9, 71, 17), our("Otake", 10, 77, 32),
        our("Tomoe", 11, 69, 57),
    ]
    cerezo2 = [
        gk("Kemelli", 101, 34),
        opp("Nakatani", 2, 86, 10), opp("Ebert", 3, 91, 26),
        opp("Yoneda", 4, 91, 42), opp("Hayashi", 5, 86, 58),
        opp("Ishitani", 6, 75, 26), opp("Wakisaka", 7, 75, 42),
        opp("Takawa", 8, 63, 9), opp("Hurtré", 9, 63, 59),
        opp("Ikeda", 10, 57, 28), opp("Fukuzawa", 11, 57, 40),
    ]
    img = render_pitch_figure(
        title="セレッソは寄せの圧力が強くなく、4-4-2のブロックで受ける",
        kicker="06　局面2：非保持（セレッソの守備）＋噛み合わせ図",
        view="full", players=nojima2 + cerezo2,
        zones=[(88.5, 43.2, 105, 59.0)],
        notes=[
            "対面（金の破線）：Otake ↔ Yoneda／Ebert、Viklund ↔ Nakatani、Tomoe ↔ Hayashi、Sasai ↔ Wakisaka（マーキング15）",
            "金の帯：ファイナルサード右ハーフスペース〜ファー側。Nakataniはヘディング4で、ファーへのクロス局面が論点",
            "左の斜め配球の受け手：Kitahara欠場（手首の骨折）のためNagao前提。T-12の観測を継続する",
            "前提：セレッソのOPPDAは長野戦21.71・ベレーザ戦19.77。寄せは弱くブロックで受ける。Ebert欠場時はCBがYoneda＋Shinjoに替わる",
        ],
        footer="予想布陣（資料40）／番号は布陣順で実背番号ではない／攻撃方向は図1と逆向き",
    )
    img = link_lines(img, [((77, 32), (91, 42)), ((67, 13), (86, 10)),
                           ((69, 57), (86, 58)), ((55, 46), (75, 42))])
    img.save(os.path.join(FIGDIR, "matchup-block.png"))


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
h1 { font-family:"Noto Serif CJK JP",serif; color:#0B2535; font-size:33px;
  margin:24px 44px 6px; line-height:1.3; }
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
.navy .big { font-size:23px; font-weight:bold; line-height:1.6; }
.gold { color:#C49363; } .warn { color:#D64541; font-weight:bold; }
table.fixed { table-layout:fixed; }
table { border-collapse:collapse; width:100%; font-size:16.5px; background:#fff; }
th { background:#0B2535; color:#EAF0F5; padding:9px 12px; text-align:left; font-size:15px; }
td { border-bottom:1px solid #C6CFDA; padding:10px 12px; line-height:1.5; vertical-align:top; }
table.mini { font-size:14.5px; }
table.mini td { padding:5px 10px; }
table.mini th { padding:6px 10px; font-size:14px; }
tr.hl td { background:#F3E9DA; font-weight:bold; }
tr.hl2 td { background:#E3EAF2; font-weight:bold; }
.barrow { margin:12px 0; font-size:16px; }
.barrow .lab { display:inline-block; width:150px; vertical-align:middle; }
.barrow .track { display:inline-block; width:220px; height:20px; background:#DCE3EA; vertical-align:middle; }
.barrow .fill { height:20px; background:#8597B2; }
.barrow .fill.g { background:#C49363; } .barrow .fill.d { background:#0B2535; }
.barrow .val { font-weight:bold; color:#0B2535; margin-left:12px; font-size:18px; }
.kpi { text-align:center; }
.kpi .v { font-size:40px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; }
.kpi .k { font-size:14.5px; color:#3D4F5E; line-height:1.45; }
.fig img { width:1280px; height:720px; }
.cover img.bg, .mot img.bg { position:absolute; left:0; top:0; width:1280px; height:720px; }
.shade { position:absolute; left:0; bottom:0; width:1280px; height:430px;
  background:linear-gradient(to top, rgba(11,37,53,0.96) 55%, rgba(11,37,53,0)); }
.cover .tx { position:absolute; left:60px; bottom:44px; width:1160px; color:#fff; }
.cover .kick { color:#C49363; letter-spacing:4px; font-size:16px; font-weight:bold; }
.cover h2 { font-family:"Noto Serif CJK JP",serif; font-size:42px; margin:10px 0 8px; line-height:1.32; }
.cover .sub { font-size:18.5px; color:#C9D4E0; line-height:1.6; }
.mot .tx { position:absolute; left:70px; bottom:56px; width:1080px; color:#fff; }
.mot h2 { font-family:"Noto Serif CJK JP",serif; font-size:40px; margin:8px 0 14px; line-height:1.35; }
.mot p { font-size:19.5px; line-height:1.75; color:#EAF0F5; }
.q { display:flex; margin-bottom:13px; }
.q .no { width:52px; height:52px; border-radius:26px; background:#0B2535; color:#C49363;
  font-size:22px; font-weight:bold; text-align:center; line-height:52px; flex:none; }
.q .tx2 { margin-left:16px; background:#fff; border:1.5px solid #8597B2; border-radius:12px;
  padding:12px 18px; flex:1; font-size:16px; line-height:1.55; }
.q b { color:#0B2535; }
.small td { padding:8px 12px; font-size:15.5px; }
.s3 .card { padding:10px 14px; }
.s3 td { padding:5px 10px; }
.s3 table.mini td { padding:3px 8px; font-size:13.5px; }
.s3 table.mini th { font-size:13px; padding:5px 8px; }
.s3 .barrow { margin:6px 0; }
.s3 .card p { font-size:14.5px; line-height:1.45; }
.s3 .card h3 { font-size:18px; margin-bottom:6px; }
.s3 td { font-size:15px; }
"""


def slide(n, kicker, title, lead, body, src):
    return (f'<section class="slide"><div class="bar">{kicker}<span class="n">{n} / {TOTAL}</span></div>'
            f'<h1>{title}</h1><p class="lead">{lead}</p><div class="body">{body}</div>'
            f'<div class="src">{src}</div></section>')


def bar(lab, val, maxv, shown, cls=""):
    w = round(220 * val / maxv)
    return (f'<div class="barrow"><span class="lab">{lab}</span>'
            f'<span class="track"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{shown}</span></div>')


def card(h, inner):
    return f'<div class="col"><div class="card"><h3>{h}</h3>{inner}</div></div>'


def kpi(v, k):
    return f'<div class="col"><div class="card kpi"><div class="v">{v}</div><div class="k">{k}</div></div></div>'


def build():
    s = []
    # 1 表紙
    s.append(f"""<section class="slide cover"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick">WE LEAGUE 2029-30　試合前スカウティング</div>
<h2>セレッソは高い位置で奪ったときだけ深くなる。<br>ノジマは両ワイドを消し、奪った直後に前へ出る。</h2>
<div class="sub">セレッソ大阪ヤンマーレディース戦　2029-11-03　ホーム（リーグ）<br>
結論：セレッソの得点源は右のTakawaと左のHurtréの両ワイドに寄る。ノジマは対面を個別に消し、ファイナルサードで安く失わない。</div>
</div></section>""")

    # 2 結論3行
    s.append(slide("02", "結論", "セレッソは高い位置の奪取でだけ深くなり、得点源は両ワイドに寄る",
        "結論は3行に絞る。数値はすべて台本にあるものだけを使い、予想スコアでは判定しない。",
        """<div class="navy"><div class="big">1．セレッソは高い位置で奪ったときだけ一気に深くなる。ノジマはファイナルサードで安く失わず、低い位置の奪回は恐れずに済む。<br>
2．セレッソの得点源は右のTakawa（今季3得点3アシスト）と左のHurtré（クロス15）の両ワイドに寄る。ノジマは両ワイドの対面を個別に消しにいく設計が立つ。<br>
3．セレッソは失った後に即時奪回へ来ない。ノジマは奪った直後に前へ出る判断を優先してよい。</div></div>
<div class="cols">""" +
        kpi("8位・勝点6", "セレッソのリーグ順位<br>6試合2勝0分4敗・4得点8失点") +
        kpi("2位・勝点15", "ノジマのリーグ順位<br>7試合5勝0分2敗・13得点7失点") +
        kpi("4-1", "前回対戦（今季カップ）<br>ノジマの勝ち・xG 3.15-1.28") +
        kpi("9/72件", "セレッソの即時奪回<br>前回対戦の守備トランジション") + "</div>",
        "出典：順位は順位表（試合後取り込み画像、ゲーム内2029-11-03時点）を正とする。トランジション数値は前回対戦1試合の局面分割が母数で、傾向として断定しない。台本§0・§2・§3。"))

    # 3 直近成績
    league_rows = [
        ("1", "ベレーザ", "7", "5-2-0", "15-6", "17"), ("2", "ノジマ", "7", "5-0-2", "13-7", "15"),
        ("3", "INAC神戸", "7", "5-0-2", "13-8", "15"), ("4", "千葉", "6", "4-1-1", "7-4", "13"),
        ("5", "大宮", "6", "3-2-1", "13-8", "11"), ("6", "仙台", "6", "2-2-2", "9-9", "8"),
        ("7", "ちふれ", "6", "2-1-3", "5-6", "7"), ("8", "セレッソ", "6", "2-0-4", "4-8", "6"),
        ("9", "広島", "6", "2-0-4", "5-12", "6"), ("10", "長野", "7", "1-1-5", "7-12", "4"),
        ("11", "浦和", "6", "1-1-4", "3-8", "4"), ("12", "新潟", "6", "0-2-4", "3-9", "2"),
    ]
    def rows_html_for(rows):
        out = ""
        for r in rows:
            cls = ' class="hl"' if r[1] == "セレッソ" else (' class="hl2"' if r[1] == "ノジマ" else "")
            out += (f'<tr{cls}><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td>'
                    f'<td>{r[3]}</td><td>{r[4]}</td><td><b>{r[5]}</b></td></tr>')
        return out

    tbl_head = '<tr><th>位</th><th>チーム</th><th>試</th><th>勝分負</th><th>得失</th><th>点</th></tr>'
    rows_html = (f'<div style="display:flex;gap:12px"><div style="flex:1"><table class="mini">{tbl_head}'
                 f'{rows_html_for(league_rows[:6])}</table></div>'
                 f'<div style="flex:1"><table class="mini">{tbl_head}'
                 f'{rows_html_for(league_rows[6:])}</table></div></div>')
    s.append(slide("03", "相手の直近成績", "セレッソはリーグ8位に後退したが、内容は順位ほど弱くない",
        "セレッソは直近リーグ3試合で1勝2敗である。大宮戦はxGが互角（1.37-1.35）で、順位だけで軽く見ない。",
        '<div class="s3"><div class="cols"><div class="col" style="flex:1.12"><div class="card"><h3>直近の試合（セレッソ視点）</h3>'
        """<table class="fixed small"><tr><th style="width:26%">試合</th><th style="width:20%">結果</th><th>内容</th></tr>
<tr><td>10/24 大宮（リーグ）</td><td><b>0-3 敗</b></td><td>xG 1.35-1.37と互角。Ebertが53分に退場</td></tr>
<tr><td>10/27 長野（リーグ）</td><td><b>1-0 勝</b></td><td>xG 0.99-0.71。競った試合を取り切る</td></tr>
<tr><td>10/31 ベレーザ（リーグ）</td><td><b>1-2 敗</b></td><td>xG 0.22-0.83。内容でも押された</td></tr>
</table>
<h3 style="margin-top:14px">チームスタッツ（リーグ6試合）</h3>""" +
        bar("支配率", 40, 60, "40%（12位）") + bar("xG／試合", 0.75, 2, "0.75", "d") +
        """<p>シュート10.17／試合・得点0.67／試合・失点1.33／試合。終わりの量は多くない。</p></div></div>"""
        '<div class="col"><div class="card"><h3>WEリーグ順位表（正本）</h3>'
        f'{rows_html}'
        """<h3 style="margin-top:14px">クラシエカップ（リーグフェーズ）</h3>
<p>セレッソは<b>8位・勝点6</b>（6試合 1勝0PK勝3PK負2敗、7得点10失点）。ノジマは<b>2位・勝点14</b>（無敗）。カップのスタッツ（支配率44%・xG 1.13／試合）はリーグ分と合算しない。<br>
<span class="warn">前提崩れ：</span>Ebertの出場可否は資料では確定できない（退場後の2試合は欠場しCBはYoneda＋Shinjo）。本プレゼンはEbert先発を本線とする。</p></div></div></div></div>""",
        "出典：順位表（WEリーグ／クラシエカップとも試合後取り込み画像、ゲーム内2029-11-03時点）を正とする。試合内容は直近試合詳細6件の材料。台本§1・§15。"))

    # 4 前回対戦
    s.append(slide("04", "前回対戦のまとめ", "前回対戦はノジマが4-1で勝ったが、セレッソの得点源の顔ぶれは変わった",
        "2029-09-26の今季カップはセレッソ 1-4 ノジマ（xG 1.28-3.15）で、ノジマが内容でも上回った。ただし当時の止め方をそのまま持ち越さない。",
        """<table><tr><th>項目</th><th>セレッソ</th><th>ノジマ</th><th>読み</th></tr>
<tr><td>結果（2029-09-26 カップ）</td><td>1</td><td><b>4</b></td><td>ノジマが内容でも上回った</td></tr>
<tr><td>xG</td><td>1.28</td><td><b>3.15</b></td><td>決定機の量に差があった</td></tr>
<tr><td>布陣の骨格</td><td colspan="2">4-4-2系で当時と変わらない</td><td>トランジションの構造は基準値に使う</td></tr>
<tr><td>得点源</td><td colspan="2">昨季16得点のAdemiluyiは今季トップチーム28名に不在</td><td>空中戦の軸への対処は割り引く</td></tr></table>
<div style="height:16px"></div><div class="cols">""" +
        card("割り引く点", "<p>Ademiluyi前提の止め方は持ち越さない。今季の得点源はTakawa（3得点3アシスト）とHurtréの供給に移っている。</p>") +
        card("持ち越す点", "<p>4-4-2の骨格から出たトランジションの数値（スライド7・8）は、1試合の母数と明記したうえで基準値に使う。</p>") + "</div>",
        "出典：2029-09-26 .fmlens 実測と相手シート。Ademiluyiの不在は2029-11-03資料の選手一覧28名で確定。台本§2。"))

    # 5・6 噛み合わせ図
    s.append('<section class="slide fig"><img src="prematch-visuals/matchup-possession.png"></section>')
    s.append('<section class="slide fig"><img src="prematch-visuals/matchup-block.png"></section>')

    # 7 攻撃トランジション
    s.append(slide("07", "局面3：攻撃トランジション", "セレッソは高い位置で奪ったときだけ一気に深くなる",
        "起点と進み方：攻撃トランジション76件の起点は、ファイナルサード21件／ミドルサード31件／ディフェンシブサード24件に分かれる。",
        """<div class="cols">""" +
        kpi("17/21件", "ファイナルサード起点が<br>ボックス到達まで進んだ割合") +
        kpi("0件", "ディフェンシブサード起点の<br>ボックス到達（24件中）") +
        kpi("45件", "終わり方：保持へ移行<br>（セットプレー19件・ロスト11件）") + "</div>"
        """<div style="height:16px"></div><div class="cols">""" +
        card("ノジマへの含意", "<p>脅威は起点の高さで決まる。ノジマはファイナルサードでの失い方（中央で孤立した受け手への縦パス等）を管理し、低い位置の奪回は恐れなくてよい。</p>") +
        card("代表場面", "<p>後半16:04-16:12（ファイナルサード起点→ボックス到達→保持。セレッソの得点を含む）。先行例は後半02:33-02:39。</p>") + "</div>",
        "出典：前回対戦2029-09-26のreplay JSON局面分割（セレッソ基準・391セグメント、トランジションは保持切替から7秒）。前回対戦1試合のみの母数で、傾向として断定しない。台本§3-攻T。"))

    # 8 守備トランジション
    s.append(slide("08", "局面4：守備トランジション", "セレッソは失うと奪い返しに行かず、守備を整える",
        "起点と進み方：守備トランジション72件の喪失地点は、ファイナルサード28件／ミドルサード23件／ディフェンシブサード21件である。",
        """<div class="cols">""" +
        kpi("9件", "即時奪回（72件中）<br>奪い返しには来ない") +
        kpi("46件", "終わり方：非保持へ移行<br>（セットプレー15件・奪回9件）") +
        kpi("20/28件", "ファイナルサードで失った場面で<br>ノジマにボックス到達まで進まれた") + "</div>"
        """<div style="height:16px"></div><div class="cols">""" +
        card("ノジマへの含意", "<p>ノジマが自陣で奪った直後は、セレッソが整う前にミドルサードを越えることが要点になる。セレッソがファイナルサードで失った場面では、奪い返しに来る人数より先に前へ出る判断が効く。</p>") +
        card("代表場面", "<p>即時奪回例：前半28:05-28:11、08:21-08:28。対照（ミドルサード喪失→非保持移行）：前半02:04-02:11。</p>") + "</div>",
        "出典：前回対戦2029-09-26のreplay JSON局面分割（母数はスライド7と同じ）。台本§3-守T。"))

    # 9 キープレイヤー1 Takawa
    s.append(slide("09", "キープレイヤー1", "Takawaは右で受けて左足で内側へ切り、ノジマの左を脅かす",
        "Takawa（右MF、27歳、158cm、左足：非常に得意）は今季チーム最多の3得点3アシストを記録する。Nagaoと対面する。",
        '<div class="cols"><div class="col"><div class="card"><h3>能力値（選手画面）</h3>' +
        bar("俊敏性", 15, 20, "15", "g") + bar("ドリブル", 13, 20, "13") +
        bar("テクニック", 13, 20, "13") + bar("オフザボール", 13, 20, "13") +
        bar("クロス", 12, 20, "12") + bar("マーキング", 5, 20, "5（穴）", "d") +
        """<p>右で受けて左足で内側へ切る形が本人の主戦場である。</p></div></div>"""
        '<div class="col"><div class="card"><h3>スタッツ</h3><ul>'
        """<li>今季：チーム最多の<b>3得点3アシスト</b></li>
<li>昨季：4得点7アシスト・xA 5.89・キーパス2.10/90・クロス177本</li>
<li>ジェフ戦（カップ）では85分に得点している</li></ul>
<p><b>穴：</b>マーキング5。守備の戻りと対面の守備は弱く、ノジマ保持時にNagao側の前進で引き出す材料になる。</p>
<p><b>対処の含意：</b>内側を消して外へ追う設計が立つ（提案1）。</p>
</div></div></div>""",
        "出典：選手画面（資料09）と昨季CSV、今季スタッツはチームシート§3。台本§4。"))

    # 10 キープレイヤー2 Hurtré
    s.append(slide("10", "キープレイヤー2", "Hurtréは左からのクロスとセットプレーでセレッソの供給を担う",
        "Hurtré（左MF、25歳、167cm、左足：非常に得意）は昨季9アシストの供給源である。Shimabukuroと対面し、セットプレーのキッカーも兼ねる。",
        '<div class="cols"><div class="col"><div class="card"><h3>能力値（選手画面、一部範囲表示）</h3>' +
        bar("クロス", 15, 20, "15", "g") + bar("オフザボール", 15, 20, "15", "g") +
        bar("運動量", 15, 20, "15") + bar("ドリブル", 14, 20, "14") +
        bar("CK／FK", 14, 20, "14／14") + bar("タックル", 8, 20, "7-9（穴）", "d") +
        """<p>前回対戦ではコーナー5本を蹴った。エリア内の標的の中心はFukuzawaである。</p></div></div>"""
        '<div class="col"><div class="card"><h3>スタッツ</h3><ul>'
        """<li>今季：アシスト2</li>
<li>昨季：4得点<b>9アシスト</b>・xA 6.21・キーパス2.06/90・クロス169本</li>
<li>今季リーグ序盤3試合：270分・1アシスト・xA 0.60</li></ul>
<p><b>穴：</b>守備側の能力は低め（マーキング8-11、タックル7-9の範囲表示）。上がった背後はHayashiとの兼ね合いで論点になる。</p>
<p><b>対処の含意：</b>クロスは入口で寄せて量と質を落とす（提案2）。</p>
</div></div></div>""",
        "出典：選手画面（資料22、一部範囲表示は範囲のまま）と昨季CSV、セットプレーキッカー記録。台本§4。"))


    # 11 マッチアップ1
    s.append(slide("11", "マッチアップ局面1", "Takawa対Nagaoは、内側を消せるかどうかで優劣が決まる",
        "攻撃側のTakawaが能力値では優位である。ただし内側への切り込みは、現行の相手指示（MFRは逆足へ誘導が設定済み）と組み合わせれば外へ追う設計にできる。",
        """<table class="fixed"><tr><th style="width:24%">対面の材料</th><th style="width:38%">Takawa（右MF・左足）</th><th>Nagao（左SB）</th></tr>
<tr><td>1対1の能力</td><td>ドリブル13・俊敏性15・テクニック13・スピード13</td><td>能力値CSVは未掲載。昨季DLで437分・平均評価6.93</td></tr>
<tr><td>昨季の守備スタッツ</td><td>―</td><td>タックル勝利2.47/90・勝率70.6%、パス成功88.6%</td></tr>
<tr><td>形の前提</td><td>右で受けて左足で内側へ切るのが主戦場</td><td>Kitahara欠場（手首の骨折）のため左SBはNagaoが前提</td></tr>
<tr><td>決定的な差</td><td colspan="2"><b>内側を消せるか</b>に絞られる。外へ追えればTakawaの左足の角度は細り、内側を許せばBarreirosの寄せで中央が空く（検証V1）</td></tr></table>""",
        "出典：選手画面（資料09）、Nagaoは昨季スタッツ（分母437分で方向の参考）。台本§5・§9 V1。"))

    # 12 マッチアップ2
    s.append(slide("12", "マッチアップ局面2", "Hurtré対Shimabukuroは、入口の寄せとHayashiの上がりのトレードオフである",
        "Hurtréのクロス15が対面の主題だが、供給は「入口で寄せられるか」で量が変わる。Shimabukuroが付くほど、背後のHayashiの上がりが空く。",
        '<div class="cols"><div class="col"><div class="card"><h3>Hurtréの供給 vs Shimabukuro</h3>' +
        bar("Hurtré クロス", 15, 20, "15", "g") + bar("Hurtré ドリブル", 14, 20, "14") +
        bar("Shimabukuro ヘディング", 14, 20, "14", "d") + bar("Shimabukuro 運動量", 14, 20, "14", "d") +
        """<p>Shimabukuroは昨季2,737分・3得点3アシストの両面の選手。寄せの距離がクロスの質を決める。</p></div></div>"""
        '<div class="col"><div class="card"><h3>背後のHayashi（左SB）</h3>' +
        bar("クロス", 15, 20, "15", "g") + bar("タックル", 16, 20, "16", "g") +
        bar("スピード／俊敏性", 15, 20, "15／16") + bar("強靭さ／ジャンプ力", 6, 20, "6／7（弱み）", "d") +
        """<p>Hayashiは攻守両面が高い。弱みは強靭さ6・ジャンプ力7で、競り合いと空中戦では突ける。</p></div></div></div>""",
        "出典：選手画面（資料22・Hayashi）と自チームシート。台本§5・§9 V2。"))

    # 13 相手まとめ
    s.append(slide("13", "相手まとめ", "セレッソの勝ち筋は両ワイドから2STへ届ける形に限られる",
        "セレッソは保持が長く続かずブロックで受ける時間が長い。出口の細さは両ワイドの守備とGKの配球にある。",
        '<div class="cols">' +
        card("セレッソの勝ち筋", """<ul><li>両ワイド（Takawa／Hurtré）から、性質の違う2ST（Ikedaの速さ／Fukuzawaの決定力15）のどちらかに合う形を作る</li>
<li>高い位置での奪取から速く到達する（前回対戦でファイナルサード起点21件中17件がボックス到達）</li></ul>""") +
        card("セレッソの負け筋", """<ul><li>支配率40%（リーグ12位）で保持は長く続かず、ブロックで受ける時間が長い</li>
<li>両ワイドの守備が弱い（Takawa マーキング5、Hurtré守備側は低め）</li>
<li>GK Kemelliの配球は昨季パス成功69.5%と出口が細い</li></ul>""") +
        card("交代と時間帯", """<ul><li>チーム内ではKumazakiの2得点もあり、得点源は先発だけに限らない</li>
<li>ベンチ・交代候補の個別情報は資料の範囲で<b>未確認</b>。試合当日の確認束に残す</li></ul>""") +
        "</div>",
        "出典：チームスタッツ（リーグ6試合）と選手画面、相手シート。台本§6。"))

    # 14-17 提案
    def proposal(n, kick, title, lead, item, cur, prop, effect, cost, cond, extra):
        body = (f"""<table class="fixed"><tr><th style="width:16%">設定項目</th><th style="width:17%">現行</th><th style="width:12%">提案</th><th style="width:21%">期待効果</th><th style="width:18%">代償・リスク</th><th>採用条件</th></tr>
<tr><td><b>{item}</b></td><td>{cur}</td><td><b>{prop}</b></td><td>{effect}</td><td>{cost}</td><td>{cond}</td></tr></table>
<div style="height:14px"></div><div class="card" style="margin:0"><p>{extra}</p></div>""")
        return slide(n, kick, title, lead, body,
                     "出典：現行値と項目名は current-tactics-settings.md（現行戦術設定の正本）が根拠。そこに無い項目は使っていない。台本§7。同時に複数項目を変えず、1試合1項目を原則とする。")

    s.append(proposal("14", "提案1", "Takawaの内側を消す",
        "相手指示でTakawaのポジション（MFR）へのマークを厳しくし、左足の内側への切り込みを入口で消す。",
        "相手指示・MFR：マークを厳しく", "未設定", "常に",
        "左足の内側への切り込みをNagaoが身体を当てて受けられる。検証V1の支持条件に直結する",
        "Nagao側が引き出され、Ikeda（ドリブル16・加速力15）に裏を使われる",
        "Takawaが予想どおり右MFで先発すること",
        "<b>発動条件：</b>試合開始から（提案2とは別試合で検証する原則。今回は本提案を先行候補とする）。<b>検証指標：</b>V1（スライド19）で判定する。"))

    s.append(proposal("15", "提案2", "Hurtréのクロスを入口で止める",
        "相手指示でHurtréのポジション（MFL）へのマークを厳しくし、Shimabukuroが離れずに寄せてクロスの量と質を入口で落とす。",
        "相手指示・MFL：マークを厳しく", "未設定（プレスは「常に」設定済み）", "常に",
        "Shimabukuroが離れずに寄せ、クロスの量と質を入口で落とす。検証V2に直結する",
        "Shimabukuroの裏が空き、Hayashi（クロス15）の上がり・オーバーラップを招く",
        "Hurtréが左MFで先発すること",
        "<b>発動条件：</b>試合開始から。<b>検証指標：</b>V2（スライド19）で判定する。提案1と同時採用する場合は「1試合1項目」の原則を超えるため、監督の判断で優先順位を付ける。"))

    s.append(proposal("16", "提案3", "Kemelliへのプレスで配球を詰まらせる",
        "相手指示でGKへのプレスを常に入れ、Kemelliの配球を急がせてロングボールを増やす。",
        "相手指示・GK：プレス", "未設定（チーム指示「GKからの短い配球＝はい」は設定済み）", "常に",
        "Kemelliの配球（昨季パス成功69.5%）を急がせ、ロングボールを増やす。受け手のIkedaは強靭さ4・ジャンプ力5で競り合いに弱い",
        "Otake／Viklundのプレス走行が増える。Fukuzawa（170cm・ジャンプ力13）へのロングボールではCBの競りが増える",
        "先行されている時間帯には使わない（守備ブロックの安定を優先）",
        "<b>発動条件：</b>セレッソがGKから短く繋ぐ場面が続いたとき（試合中の切替条件）。<b>検証：</b>試合後にKemelliのロング配球割合と回収先を定量判定表（台本付録C）へ記録する。"))

    s.append(proposal("17", "提案4", "左SBは守備の形から入る",
        "Nagao先発時は、DF (L) の保持時の役割をウィングバックからサイドバックへ落とし、Takawa対面の守備位置を安定させる。",
        "個人指示・DF (L) 保持時：アクティブな役割", "ウィングバック", "サイドバック",
        "Takawa対面の守備位置が安定し、左の守備トランジションの戻りが速くなる。GKの斜め配球の受け手としての位置はSBでも保てる（T-12の観測対象）",
        "左サイドの前進と幅が減り、Viklundが孤立しやすくなる",
        "Kitahara欠場が続く間だけの暫定設定。Kitahara復帰時は現行（ウィングバック）へ戻す",
        "<b>発動条件：</b>Nagaoが左SBで先発する試合の開始から。<b>検証指標：</b>V1の反証条件（Nagao側の裏の使用頻度）と合わせて判定する。"))

    # 18 失敗要因
    s.append(slide("18", "ルチルの事前の失敗要因検討", "ノジマは3つの連鎖で失敗する。反証条件は各行に置いた",
        "悪魔担当の視点で、試合前に失敗の連鎖を先に書く。本節はノエルが用意した下書きであり、ルチルの正式な独立検討は未実施（留保）として残す。",
        """<table><tr><th style="width:55%">失敗の連鎖</th><th>反証条件（そうならなかったと言える材料）</th></tr>
<tr><td>1. Nagao側でTakawaに内側を許す → Barreirosが寄せて中央が空く → Ikedaがライン間で受けてCBと駆け引きする</td>
<td>Takawaの内側進行が前半のうちに繰り返し成立しないこと（V1の反証条件と連動）</td></tr>
<tr><td>2. ShimabukuroがHurtréに引き出される → Hayashiが大外を上がる → 自陣右の背後を取られる</td>
<td>Hayashiのファイナルサード到達が右サイド経由で増えないこと</td></tr>
<tr><td>3. ノジマがファイナルサードで中央に固まって失う → セレッソの攻撃トランジションが最も深くなる形を自ら作る</td>
<td>V3の反証条件が成立しないこと（ボックス到達率が下がること）</td></tr></table>""",
        "出典：台本§8（下書き）。正式な独立検討は未実施で、思考過程として残す。"))

    # 19 検証ポイント
    vs = [
        ("V1", "<b>Takawaの内側侵入を消せたか：</b>右ワイド／右ハーフスペース受領局面を分母に、内側進行の割合とボックス到達を前回対戦の基準値と比べる。支持＝割合が10ポイント以上低下しボックス到達2件以下／反証＝割合が基準値以上、または到達4件以上。鏡像あり（Hurtré側でも集計）。集計＝ノエル、独立判定＝ルチル。"),
        ("V2", "<b>Hurtréのクロス供給を入口で落とせたか：</b>ファイナルサード左ワイド保持局面を分母に、クロス試行とエリア内到達を見る（セットプレー除外）。支持＝クロス3本以下かつ到達1件以下／反証＝クロス6本以上、または到達3件以上。集計＝ノエル、再現性点検＝ミエル。"),
        ("V3", "<b>セレッソの攻撃トランジションは起点の高さで変わるか：</b>ファイナルサード起点の到達率を前回対戦の17/21件（81%）と比べる。支持＝50%以下／反証＝70%以上。鏡像あり（ノジマ側でも算出）。集計＝ノエル、独立判定＝ルチル。"),
        ("V4", "<b>ノジマは奪った直後にミドルサードを越えられたか：</b>ノジマの攻撃トランジション全件を分母にする。支持＝ミドルサード到達以上が60%以上かつ7秒以内の再喪失が20%以下／反証＝非保持へ戻された割合が50%以上。集計＝ノエル。"),
    ]
    s.append(slide("19", "検証ポイント（内部検証設計）", "検証は試合後にエージェントが読み込む設計で、基準は試合前に固定した",
        "ユーザーの観戦目線の項目は入れない。基準は試合後に動かさず、支持・反証を同じ分母から拾う。",
        "".join(f'<div class="q"><div class="no">{n}</div><div class="tx2">{t}</div></div>' for n, t in vs) +
        """<div class="card" style="margin:0"><p><b>補足動画の留保：</b>台本第12節の選定リスト（母集団はシーズン内全試合）は用意したが、クリップが未生成のため動画は添付しない。生成済み分が揃った時点で連結する。</p></div>""",
        "出典：台本§9・§12。判定不能条件（出場60分未満・母数不足等）は台本に固定済み。"))

    # 20 結論の再提示
    s.append(slide("20", "結論の再提示", "ノジマは両ワイドを消し、奪った直後に前へ出て勝ちにいく",
        "結論3行をもう一度置く。試合後はスコアではなく、検証V1〜V4の支持／反証条件で判定する。",
        """<div class="navy"><div class="big">1．セレッソは高い位置で奪ったときだけ一気に深くなる。ノジマはファイナルサードで安く失わない。<br>
2．セレッソの得点源は両ワイドに寄る。ノジマは対面を個別に消しにいく。<br>
3．セレッソは即時奪回へ来ない。ノジマは奪った直後に前へ出る判断を優先する。</div></div>
<div class="cols">""" +
        card("試合後の判定基準", "<p>検証V1〜V4の支持／反証条件で判定する。予想スコアでは判定しない。</p>") +
        card("前提が崩れたら", "<p>Ebert欠場、または先発が予想から2人以上外れた場合は、該当するマッチアップ判定を保留し観察記録へ回す。</p>") + "</div>",
        "台本§0・§13。"))

    # 21 意気込み（台本§14と完全一致）
    s.append(f"""<section class="slide mot"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick" style="color:#C49363;letter-spacing:4px;font-weight:bold">意気込み</div>
<h2>ノジマは今日、両ワイドを消して、自分たちの奪い方で勝つ。</h2>
<p>ぼくたちは、相手の得点源がどこかをもう知っている。右のTakawa、左のHurtré。そこを消す準備はできている。あとはピッチで、対面の1対1を一つずつ勝つだけだ。</p>
<p>高い位置で奪われたときだけ深く刺されることも、データで見た。だからこそ、失い方に責任を持つ。前で失うなら、奪い返せる形で失う。</p>
<p>セレッソは順位こそ8位だが、内容は互角の試合をしてきた相手だ。敬意は持つ。でも、ホームで迎えるこの試合を取りにいくのは、ぼくたちの方だ。</p>
<p><b>消して、奪って、前へ。今日のノジマは、自分たちの形で勝ちにいく。</b></p>
</div></section>""")

    return ("<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
            f"<title>セレッソ戦 試合前レポート 2029-11-03</title><style>{CSS}</style>"
            "</head><body>" + "\n".join(s) + "</body></html>")


if __name__ == "__main__":
    figures()
    html = build()
    hp = os.path.join(HERE, "prematch-presentation.html")
    with open(hp, "w", encoding="utf-8") as f:
        f.write(html)
    print("html:", hp, len(html))
    from weasyprint import HTML
    out = os.path.join(HERE, "prematch-presentation.pdf")
    HTML(string=html, base_url=HERE).write_pdf(out)
    print("pdf:", out, os.path.getsize(out))
