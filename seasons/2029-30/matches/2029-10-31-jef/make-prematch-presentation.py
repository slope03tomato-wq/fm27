#!/usr/bin/env python3
"""千葉戦（2029-10-31）試合前プレゼン生成。

正本は prematch-script.md。構成は templates/presentation-template.md の新型
（相手中心・基本15枚、意気込みが最後の1枚。定量判定表は台本付録に置く）。
ピッチ図は files/assets/presentation.py の要素ストック（105x68m・実寸ライン）を
使い、ノジマ攻撃→右で統一（画面上＝ノジマ左／千葉右、画面下＝ノジマ右／千葉左）。
HTMLを書き、WeasyPrintでPDF化する。未確認の項目は推測で埋めず、未確認と書く。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.abspath(os.path.join(HERE, "..", "..", "assets"))
sys.path.insert(0, ASSETS)
from presentation import render_pitch_figure  # noqa: E402

COVER = "media-generation-cover-illustration-jef-0-3677d36b-c8c0-4909-b0d2-cf65ed56159c.webp"
FIGDIR = os.path.join(HERE, "prematch-visuals")
os.makedirs(FIGDIR, exist_ok=True)


def opp(name, n, x, y, **kw):
    return {"name": name, "number": n, "team": "opponent", "pos": (x, y), **kw}


def our(name, n, x, y, **kw):
    return {"name": name, "number": n, "team": "nojima", "pos": (x, y), **kw}


def gk(name, x, y, **kw):
    return {"name": name, "number": 1, "team": "gk", "pos": (x, y), **kw}


# 番号は布陣順のポジション番号（実背番号ではない）。
def figures():
    # 予想布陣：千葉は右ゴールを守る。千葉右＝画面上、千葉左＝画面下。
    jef = [
        gk("Shimizu", 101, 34, label_offset=(0, 72)),
        opp("Uno", 2, 84, 8), opp("Hasuwa", 3, 91, 24),
        opp("Onuma", 4, 91, 44), opp("Tsukiji", 5, 84, 60),
        opp("Ochiai", 6, 78, 26), opp("Murphy", 7, 78, 42),
        opp("Kojima", 8, 64, 10), opp("Ogawa", 9, 62, 34, label_offset=(30, -64)),
        opp("Lekven", 10, 64, 58), opp("Nielsen", 11, 56, 34),
    ]
    render_pitch_figure(
        title="千葉は4-2-3-1で後方からつなぎ、守るときは両ワイドが下がる",
        kicker="05　相手の形と4局面の骨格",
        view="full", players=jef,
        zones=[(72, 24.8, 96, 43.2)],
        notes=[
            "形：4-2-3-1。GK Shimizu／Uno・Hasuwa・Onuma・Tsukiji／Ochiai・Murphy／Kojima・Ogawa・Lekven／Nielsen。金の帯＝CBと2DMが重なる中央",
            "保持：保持56%（1位）・パス試行713本/試合（1位）・成功率92%（1位）。後方からつないで握る",
            "非保持：杯戦の設定記録では両ワイドがMR/MLへ下がる。89分に3CB化した記録も1試合だけある",
            "未確認：Murphy／Kojimaの選手画面は無い。Kimotsukiは故障表示。実際のスタメンは当日確認",
        ],
        footer="予想布陣（対戦相手指示画面）／番号は布陣順で実背番号ではない",
    ).save(os.path.join(FIGDIR, "formation.png"))

    # 非保持：千葉が左ゴールへ攻める場面。千葉左＝画面下、千葉右＝画面上。
    render_pitch_figure(
        title="ノジマはLekvenを大外で受けさせ、内側と中央を閉じる",
        kicker="08　マッチアップ局面1：非保持",
        view="defensive-third-exit",
        players=[
            gk("Iwasaki", 3, 34),
            opp("Kojima", 8, 24, 7), our("Kitahara", 3, 15, 13),
            our("Tsutsui", 4, 10, 25), opp("Nielsen", 11, 13, 31),
            opp("Ogawa", 9, 19, 40), our("Sokolowska", 5, 10, 44),
            our("Shimabukuro", 2, 16, 57), opp("Lekven", 10, 25, 62, label_offset=(46, 64)),
            our("Barreiros", 6, 27, 36),
        ],
        ball=(26, 63),
        zones=[(0, 24.8, 16.5, 43.2)],
        arrows=[((25, 62), (15, 50), "run"), ((24, 7), (10, 5), "cross")],
        notes=[
            "画面下：Lekven（速14/加14・ドリブル14・クロス7）対Shimabukuro（ヘディング14・運動量14）。内側へ入る経路を閉じられるかが論点",
            "画面上：Kojima（昨季8アシスト・クロス102本）対Kitahara。不在時はNagao（昨季DL437分・評価6.93）が入る",
            "中央：Nielsen（174cm・ヘディング14）がクロスの的。Ogawa（150cm）はCBの前で受ける形を見る",
            "原則：N-2 内側を守り外側は条件付きで譲る／N-3 逆足誘導",
        ],
        footer="模式図（実測ではない）／金の帯＝エリア内中央／番号は布陣順",
    ).save(os.path.join(FIGDIR, "matchup-defence.png"))

    # 保持：ノジマ右（画面下）のハーフスペースでSasaiが受ける場面。
    render_pitch_figure(
        title="Sasaiは千葉の2DMの間で受け、千葉は縦パスを狙って待つ",
        kicker="09　マッチアップ局面2：保持",
        view="final-third-entry",
        players=[
            gk("Shimizu", 102, 34, label_offset=(10, -48)),
            opp("Uno", 2, 95, 14), opp("Hasuwa", 3, 96, 27),
            opp("Onuma", 4, 96, 42), opp("Tsukiji", 5, 95, 56),
            opp("Ochiai", 6, 84, 24), opp("Murphy", 7, 84, 43),
            our("Tomoe", 7, 93, 64), our("Sasai", 10, 80, 49),
            our("Otake", 9, 91, 34), our("Barreiros", 6, 68, 30),
        ],
        ball=(94, 65),
        zones=[(70, 43.2, 105, 54.2)],
        arrows=[((93, 64), (82, 51), "pass"), ((80, 49), (89, 40), "run")],
        notes=[
            "金の帯：ファイナルサード右ハーフスペース。Sasaiの第一の受け場所はここに固定",
            "Murphy：昨季10アシスト・xA5.03の供給源。能力値と今季内訳は未確認",
            "Ochiai：登録はDRでリーグは控え中心。Nedu（タックル14）が出る形もありうる",
            "千葉の狙い：インターセプト27.00/試合（2位）で、縦パスを狙って待つ形がある",
        ],
        footer="模式図（実測ではない）／Murphy・Kojimaの数値は昨季分／番号は布陣順",
    ).save(os.path.join(FIGDIR, "matchup-attack.png"))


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
table.fixed { table-layout:fixed; }
table { border-collapse:collapse; width:100%; font-size:17px; background:#fff; }
th { background:#0B2535; color:#EAF0F5; padding:10px 14px; text-align:left; font-size:15.5px; }
td { border-bottom:1px solid #C6CFDA; padding:11px 14px; line-height:1.5; vertical-align:top; }
.barrow { margin:13px 0; font-size:16px; }
.barrow .lab { display:inline-block; width:168px; vertical-align:middle; }
.barrow .track { display:inline-block; width:235px; height:20px; background:#DCE3EA; vertical-align:middle; }
.barrow .fill { height:20px; background:#8597B2; }
.barrow .fill.g { background:#C49363; } .barrow .fill.d { background:#0B2535; }
.barrow .val { font-weight:bold; color:#0B2535; margin-left:12px; font-size:18px; }
.kpi { text-align:center; }
.kpi .v { font-size:44px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; }
.kpi .k { font-size:14.5px; color:#3D4F5E; line-height:1.45; }
.fig img { width:1280px; height:720px; }
ul.big li { font-size:19px; line-height:1.65; margin-bottom:12px; }
.cover img.bg, .mot img.bg { position:absolute; left:0; top:0; width:1280px; height:720px; }
.shade { position:absolute; left:0; bottom:0; width:1280px; height:400px;
  background:linear-gradient(to top, rgba(11,37,53,0.96) 55%, rgba(11,37,53,0)); }
.cover .tx { position:absolute; left:60px; bottom:44px; width:1160px; color:#fff; }
.cover .kick { color:#C49363; letter-spacing:4px; font-size:16px; font-weight:bold; }
.cover h2 { font-family:"Noto Serif CJK JP",serif; font-size:44px; margin:10px 0 8px; line-height:1.3; }
.cover .sub { font-size:19px; color:#C9D4E0; line-height:1.6; }
.mot .tx { position:absolute; left:70px; bottom:60px; width:1080px; color:#fff; }
.mot h2 { font-family:"Noto Serif CJK JP",serif; font-size:42px; margin:8px 0 14px; line-height:1.35; }
.mot p { font-size:20px; line-height:1.75; color:#EAF0F5; }
.q { display:flex; margin-bottom:14px; }
.q .no { width:56px; height:56px; border-radius:28px; background:#0B2535; color:#C49363;
  font-size:26px; font-weight:bold; text-align:center; line-height:56px; flex:none; }
.q .tx2 { margin-left:18px; background:#fff; border:1.5px solid #8597B2; border-radius:12px;
  padding:13px 20px; flex:1; font-size:17px; line-height:1.58; }
.q b { color:#0B2535; }
.s3 .card { padding:12px 16px; }
.s3 td { padding:8px 12px; }
.s3 .card p { font-size:15.5px; line-height:1.5; }
.s3 .barrow { margin:9px 0; }
.s3 .cup p { font-size:15px; line-height:1.5; }
"""


def slide(n, kicker, title, lead, body, src):
    return (f'<section class="slide"><div class="bar">{kicker}<span class="n">{n} / 15</span></div>'
            f'<h1>{title}</h1><p class="lead">{lead}</p><div class="body">{body}</div>'
            f'<div class="src">{src}</div></section>')


def bar(lab, val, maxv, shown, cls=""):
    w = round(235 * val / maxv)
    return (f'<div class="barrow"><span class="lab">{lab}</span>'
            f'<span class="track"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{shown}</span></div>')


def card(h, inner):
    return f'<div class="col"><div class="card"><h3>{h}</h3>{inner}</div></div>'


def kpi(v, k):
    return f'<div class="col"><div class="card kpi"><div class="v">{v}</div><div class="k">{k}</div></div></div>'


def build():
    s = []
    s.append(f"""<section class="slide cover"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick">WE LEAGUE 2029-30　試合前スカウティング</div>
<h2>千葉はボールを握って失点をしない。<br>ノジマは先に取り、握り返す時間を短くする。</h2>
<div class="sub">ジェフユナイテッド市原・千葉レディース戦　2029-10-31　ホーム（リーグ）<br>
結論：勝敗は、ノジマのハイプレスが千葉の後方供給を止められるかと、先行した後に千葉の保持へ押し込まれ続けないかで決まる。</div>
</div></section>""")

    s.append(slide("02", "結論", "千葉は握って守る相手で、勝敗は先行と供給の停止で決まる",
        "千葉はボールを握る力と失点の少なさがリーグの頭一つ上にある。一方で、攻撃量は中位にとどまる。",
        """<div class="navy"><div class="big">1．千葉は保持56%・パス成功率92%で握り、失点0.60／試合はリーグ最少。千葉の試合はロースコアの我慢比べになる。<br>
2．ノジマはハイプレスで千葉の後方供給（Shimizu・CB・2DM）を止める。千葉の攻撃量はシュート9.20／試合・xG0.95／試合と中位で、供給を止めれば機会は細る。<br>
3．ノジマは現行の形のまま戦う。先に1点を取る重みが大きく、先行後は千葉の保持へ押し込まれる時間を短くする。</div></div>
<div class="cols">""" +
        kpi("4位・勝点10", "千葉リーグ5試合<br>3勝1分1敗・5得点3失点") +
        kpi("56%／92%", "千葉の保持率とパス成功率<br>どちらもリーグ1位") +
        kpi("0.60", "千葉の失点／試合<br>リーグ最少") +
        kpi("0.95", "千葉のxG／試合（6位）<br>攻撃量は中位") + "</div>",
        "出典：戦績は順位表（登録画像No.20、2029-10-31時点）を正とする。チームスタッツはWEリーグ5試合分母。台本§2・§3。予想スコアは仮説判定に使わない。"))

    s.append(slide("03", "相手の直近成績", "千葉は5試合で3失点しかしていないが、機会そのものは作られている",
        "千葉はリーグ5試合3勝1分1敗・5得点3失点。失点期待値は1.13／試合で、失点0.60との差には相手の決定力不足も含まれる。",
        '<div class="s3"><div class="cols"><div class="col" style="flex:1.15"><div class="card"><h3>リーグ5試合（千葉視点）</h3>'
        """<table class="fixed"><tr><th style="width:24%">試合</th><th style="width:16%">結果</th><th style="width:60%">内容</th></tr>
<tr><td>8/26 INAC H</td><td><b>1-0 勝</b></td><td>開幕戦を無失点で取る</td></tr>
<tr><td>9/1 大宮 A</td><td><b>2-2 分</b></td><td>今季リーグで唯一の複数得点・複数失点</td></tr>
<tr><td>9/9 ちふれ H</td><td><b>1-0 勝</b></td><td>無失点で1点を守る</td></tr>
<tr><td>10/24 新潟 A</td><td><b>1-0 勝</b></td><td>Nielsenの得点で取る</td></tr>
<tr><td>10/27 広島 A</td><td><b>0-1 敗</b></td><td>シュート12本・枠内2。xG 0.52-0.94で追いつけず</td></tr></table>
<p>結果の並びでは、千葉の勝利3試合はすべて1-0で、先行した側が逃げ切っている。敗戦は広島戦の0-1だけ（内容は直近1試合分の材料で、傾向の断定には使わない）。</p></div></div>"""
        '<div class="col"><div class="card"><h3>1試合あたり（WEリーグ5試合）</h3>' +
        bar("得点", 1.00, 2, "1.00", "g") + bar("xG", 0.95, 2, "0.95", "d") +
        bar("失点", 0.60, 2, "0.60") + bar("失点期待値", 1.13, 2, "1.13", "d") +
        """<p>シュート9.20／試合、被シュート9.00／試合、クロス22.00／試合・成功率23%（2位）、
インターセプト27.00／試合（2位）。守備の固さは本物だが、エリア内まで届かせれば機会は作れる。</p></div>"""
        '<div class="card cup" style="margin-top:12px"><h3>クラシエカップ（今季・大会別）</h3>'
        """<p>千葉の<b>順位・立ち位置は未確認</b>（順位表スクショ未受領）。判明範囲では保持59%（1位）・パス成功率92%（1位）で握り、シュート7.50／試合（10位）と量は少ないが決定率16%（2位）・xG／シュート0.16（2位）と質寄り、失点は1.00／試合。直接対戦は10/13に1-1（4枚目）。分母（試合数）は未確認で、リーグ分と合算しない。</p></div></div></div></div>""",
        "出典：戦績は順位表（登録画像No.20、2029-10-31時点）を正とし、日程・直近試合詳細と照合。チームスタッツはWEリーグ5試合分母、カップ分は大会別値（登録画像No.31）で分母未確認。カップ順位表は未受領のため千葉のカップ順位は未確認。台本§3。"))

    s.append(slide("04", "前回対戦のまとめ", "ノジマはカップで千葉と1-1だったが、千葉の得点源は不在だった",
        "2029-10-13のクラシエカップはホーム1-1。千葉の保持とつなぎは本物だったが、先発の多くは若手で、リーグの千葉とは分けて読む。",
        """<table><tr><th>項目</th><th>ノジマ</th><th>千葉</th><th>読み</th></tr>
<tr><td>結果（2029-10-13 カップ）</td><td colspan="2"><b>1-1</b>（先制38.6分ノジマ、同点83.7分Terakado）</td><td>終盤の交代選手に追いつかれた</td></tr>
<tr><td>xG</td><td><b>1.87</b></td><td>1.05</td><td>内容はノジマが上回った</td></tr>
<tr><td>保持／パス成功</td><td>480/529本</td><td>保持54.3%・613/667本</td><td>千葉は若手編成でも後方からつないだ</td></tr>
<tr><td>ファイナルサードパス</td><td><b>118</b></td><td>71</td><td>千葉の攻撃量の少なさは前線が若手だった分を含む</td></tr>
<tr><td>コーナー</td><td>2</td><td>6</td><td>千葉のキッカーはOchiai（リーグでは未確認）</td></tr></table>
<div style="height:16px"></div><div class="cols">""" +
        card("割り引く点", "<p>Ogawa／Nielsen／Murphy／Onuma／Tsukijiは杯戦不在。得点源と両SB・AMC・STの形は持ち越さない。</p>") +
        card("持ち越す点", "<p>Hasuwa／Shiragaki／Nedu／Lekvenはリーグ主力。守備の骨格と後方からつなぐ形は本物として扱う。</p>") + "</div>",
        "出典：2029-10-13 .fmlens 実測と相手シート§5。台本§3。"))

    s.append('<section class="slide fig"><img src="prematch-visuals/formation.png"></section>')

    s.append(slide("06", "キープレイヤー1", "Nielsenは千葉の得点を一人で背負う的になる",
        "Nielsen（ST、30歳、右足、174cm）は今季リーグ5試合3得点で、千葉の全大会最多得点者である。エリア内での合わせと高さが脅威になる。",
        '<div class="cols"><div class="col"><div class="card"><h3>能力値（選手画面、範囲表示）</h3>' +
        bar("決定力", 14, 20, "14", "g") + bar("ヘディング", 14, 20, "14", "g") +
        bar("スピード", 13, 20, "13") + bar("運動量", 13, 20, "13") +
        """<p>加速は11で裏への一歩は突出しない。脅威の中心はエリア内での位置取りと合わせである。</p></div></div>"""
        '<div class="col"><div class="card"><h3>スタッツ</h3><ul>'
        """<li>今季リーグ：5試合<b>3得点</b>・xG 2.27・平均評価7.04</li>
<li>今季カップ：5試合2得点。全大会の最多得点者（5得点）</li>
<li>昨季：12得点・xG 9.32と裏付けのある得点源</li></ul>
<p><b>対処の含意：</b>CB2枚の間に入らせない。クロスを上げる前に供給側を止めることが先になる。</p>
</div></div></div>""",
        "出典：選手画面（2029-10-31）と昨季CSV。能力値はスカウト範囲表示のため範囲表示のまま。台本§4。"))

    s.append(slide("07", "キープレイヤー2", "Ogawaは千葉の中央で受ける量そのものが脅威になる",
        "Ogawa（AMC、24歳、右足、150cm）は昨季14得点の得点源である。今季リーグは静かだが、中央で前を向いて受ける量を許すと千葉の攻撃が前に進む。",
        '<div class="cols"><div class="col"><div class="card"><h3>能力値（選手画面、範囲表示）</h3>' +
        bar("テクニック", 16, 20, "16", "g") + bar("パス", 14, 20, "14") +
        bar("ドリブル", 14, 20, "14") + bar("決定力", 13, 20, "13") +
        """<p>150cmで高さの競り合いには入らない。CBの前で受ける動きと、エリア内へ入る量を見る。</p></div></div>"""
        '<div class="col"><div class="card"><h3>スタッツ</h3><ul>'
        """<li>昨季：<b>14得点</b>5アシスト（エリア内9・エリア外5）。xG 6.31への上振れ込み</li>
<li>今季リーグ：5試合0得点1アシスト・xG 0.82・平均6.88</li>
<li>今季カップ：5試合2得点1アシスト・平均7.50。予想XIではAMCで評価7.19表示</li></ul>
<p><b>対処の含意：</b>エリア外シュートの再現性は前提にしない。CBの前で前を向いて受けさせないことが先になる。</p>
</div></div></div>""",
        "出典：選手画面（2029-10-31）と昨季CSV。今季リーグは5試合の小サンプル。台本§4。"))

    s.append('<section class="slide fig"><img src="prematch-visuals/matchup-defence.png"></section>')
    s.append('<section class="slide fig"><img src="prematch-visuals/matchup-attack.png"></section>')

    s.append(slide("10", "相手まとめ", "千葉の勝ちは全部1-0で、負けは広島戦の0-1だけ",
        "順位表の結果が示す千葉の形は、先に取って守り切るか、取れずに終わるか。交代では速さと質を持つ選手が控えに残る。",
        '<div class="cols">' +
        card("千葉の勝ち筋", """<ul><li>保持56%・パス成功率92%で試合を握り、相手を走らせる</li>
<li>中央守備が固い。Hasuwa（評価7.09・インターセプト4.93/90）とOnuma（ヘディング勝率75.4%）</li>
<li>Murphyの後方供給（昨季10アシスト・xA5.03）からNielsen／Ogawaへ届ける</li></ul>""") +
        card("千葉の負け筋", """<ul><li>攻撃量が中位（シュート9.20・xG0.95／試合）。供給を止めれば機会は細る</li>
<li>唯一の敗戦は広島戦の0-1。先行されて追いつけなかった（シュート12本・枠内2本は直近試合詳細1試合分）</li>
<li>失点期待値1.13／試合に対して失点0.60。届かせれば機会は作れる</li></ul>""") +
        card("交代と時間帯", """<ul><li><b>Kokubo</b>（AMR）：途中出場53分でxA0.85・クロス9本。短時間の供給量が目立つ</li>
<li><b>Terakado</b>（AML）：スピード15・加速16。杯戦では交代出場で同点弾</li>
<li><b>Kubota</b>（ST）：決定力16・スピード14。ただし今季は両大会とも出場記録なし</li>
<li>ベンチ・欠場者の確定画面は無く、未確認のまま扱う</li></ul>""") +
        """</div><div style="height:14px"></div><div class="navy"><div class="big">
ノジマが警戒するのは、終盤の交代直後の最初の侵入と、千葉が形を変えた直後のエリア内の人数である。</div></div>""",
        "出典：相手シート§2・§3・§5、チームスタッツ。Murphyの数値は昨季分。台本§3・§4・§5。"))

    s.append(slide("11", "戦術設定", "ノジマは今回、設定を変えずに観察へ変換する",
        "現行維持が決定済みの試合である（決定C）。提案は「変えるならこれ」の形で置き、今回は観察項目に変換してある。",
        """<table class="fixed"><tr><th style="width:15%">設定項目</th><th style="width:23%">現行＝今回</th><th style="width:39%">変えずに見ること／変えるなら</th><th style="width:23%">代償・リスク</th></tr>
<tr><td><b>戦術全体</b></td><td>現行維持。45分変更はしない</td><td>千葉の保持に対して、現行のハイプレス＋低い守備ラインで供給を止められるか</td><td>合わなかった場合の切り替えが遅れる</td></tr>
<tr><td><b>相手指示</b></td><td>現行のまま（逆足誘導・中央の厳しいマーク・サイドと前線のプレス）</td><td>変えるなら候補はMurphyへの常時プレスの追加。今回はMurphyの前向き受領を観察項目にする</td><td>1人へ寄せ続けると中盤の疲労が増える</td></tr>
<tr><td><b>左サイド</b></td><td>Kitahara先発が基本形（出場可否は未確認）</td><td>不在時はNagao先発。GKから左SBへの斜めの配球が、受け手が変わっても届くかを見る</td><td>Nagaoは能力値CSV未掲載で、対Kojimaの裏付けは昨季437分まで</td></tr>
<tr><td><b>GK配球</b></td><td>現行のまま（TI-07は候補のまま）</td><td>50m以上の本数とフリーで受けた割合を記録し続ける</td><td>指示を変えると比較の土台が動く</td></tr></table>""",
        "決定：決定C（記録と検証のみ）。TI-04／TI-07は戦術指示候補として未試行。台本§5・§7。"))

    s.append(slide("12", "ルチルの事前の失敗要因検討", "ノジマは押し込まれ続ける時間と、先行された後の1点で失敗する",
        "悪魔担当ルチルが、試合前に失敗の連鎖を先に書く。反証条件は各行の右側に置いた。",
        """<table><tr><th style="width:52%">失敗の連鎖</th><th>そうならなかったと言える場面</th></tr>
<tr><td>千葉の保持に押し込まれ、ハイプレスの空転で中盤が疲弊し、終盤に崩れる</td>
<td>プレスが届いて千葉がロングボールを増やす場面が、早い時間帯から見える</td></tr>
<tr><td>先行されて千葉がブロックを固め、失点最少の相手を崩せずに終わる</td>
<td>先行される前に、ライン間で受け直せる形が作れている</td></tr>
<tr><td>Murphyの供給を止められず、Nielsenにエリア内で先行される</td>
<td>Murphyの前向き受領を、横パス・戻しに変えられる</td></tr>
<tr><td>Kitahara不在時に、左サイドからKojimaの供給が増える</td>
<td>Nagao起用時も左の被クロスが増えない</td></tr>
<tr><td>終盤の3CB化と交代選手の速さで1点を失う（杯戦83.7分の形の再現）</td>
<td>75分以降もエリア内の人数合わせが保たれる</td></tr></table>""",
        "出典：台本§7・付録C。先制を許した場合は現行維持で90分通し、交代は疲労ベース（仙台戦の決定と同じ）。"))

    qs = [
        ("1", "<b>非保持：</b>ノジマのハイプレスが千葉の後方（Shimizu・CB・2DM）に届き、千葉がロングボールか横パスへ追いやられたか。Murphyが前を向いて受けた場面では、誰が寄せて、次の一本がどこへ出たか。"),
        ("2", "<b>保持：</b>Sasaiが千葉の2DMの間で前を向いて受けられたか。受けられなかった場面は、受け手がいなかったのか、いたが選ばなかったのか。経路を閉じられたら中央へ移れたか。"),
        ("3", "<b>非保持（サイドの1対1）：</b>Lekvenが大外で受けた後、内側へ入る経路をShimabukuroと誰が閉じたか。左サイドではKojimaのクロスを、Kitahara（不在時はNagao）が上げさせる前に寄せられたか。"),
        ("4", "<b>攻撃トランジション＋終盤：</b>奪った直後の1本目が前向きの受け手へ繋がったか。75分以降に千葉が形を変えたとき、エリア内の人数合わせと、交代直後の最初の侵入を見逃さなかったか。"),
    ]
    s.append(slide("13", "検証ポイント（定性4つ）", "監督は2Dで、この4つだけを見る",
        "数える定量項目は入れない。定量の判定表は台本付録に分け、試合後に同じ物差しで並べる。",
        "".join(f'<div class="q"><div class="no">{n}</div><div class="tx2">{t}</div></div>' for n, t in qs),
        "参照原則：1＝N-1／N-3、2＝受け手選択の原則とH-2／H-3、3＝N-2／N-3、4＝A-1／D-1／B-1。台本§8。"))

    s.append(slide("14", "結論の再提示", "ノジマは供給を止めて先に取り、握り返す時間を短くする",
        "結論3行をもう一度置く。試合後はスコアではなく、台本の定性4つと定量付録で判定する。",
        """<div class="navy"><div class="big">1．千葉は保持56%・パス成功率92%で握り、失点0.60／試合はリーグ最少。千葉の試合はロースコアの我慢比べになる。<br>
2．ノジマはハイプレスで千葉の後方供給（Shimizu・CB・2DM）を止める。千葉の攻撃量は中位で、供給を止めれば機会は細る。<br>
3．ノジマは現行の形のまま戦う。先に1点を取る重みが大きく、先行後は千葉の保持へ押し込まれる時間を短くする。</div></div>
<div class="cols">""" +
        card("試合後の判定", "<p>台本を正として、定性4つの場面と定量付録（付録B）で判定する。予想スコアは仮説判定に使わない。</p>") +
        card("前提が崩れたら", "<p>先発が予想布陣から大きく外れた場合（Kitaharaの可否を含む）は、関係する項目の判定を保留して観察記録へ回す。</p>") +
        card("3連戦の締め", "<p>浦和（10-24）→仙台（10-27）→千葉（10-31）の3試合目で、首位のままホームで迎える。</p>") + "</div>",
        "台本§2・§7・§8。"))

    s.append(f"""<section class="slide mot"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick" style="color:#C49363;letter-spacing:4px;font-weight:bold">意気込み</div>
<h2>ぼくたちは、リーグでいちばん失点しない相手を、ホームで崩しにいく。</h2>
<p>千葉はボールを握り、簡単には崩れない。だからこそ、最初の1点の重みが違う。
プレスで供給を止め、取ったボールを前へ繋ぎ、首位のホームで自分たちの試合にする。
現行の形のまま、90分取りにいく。</p>
</div></section>""")

    return ("<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
            f"<title>千葉戦 試合前レポート 2029-10-31</title><style>{CSS}</style>"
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
