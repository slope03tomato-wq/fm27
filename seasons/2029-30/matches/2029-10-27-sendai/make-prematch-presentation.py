#!/usr/bin/env python3
"""仙台戦（2029-10-27）試合前プレゼン生成。

正本は prematch-script.md（2026-12-11訂正版：仙台リーグ4試合2勝2分0敗・
7得点5失点・5位・勝点8、定性検証4つ本案、ST Tsujisawa、Sasaiに当たるDM Briede）。
構成は templates/presentation-template.md の新型（相手中心・基本15枚＋定量付録1枚＝16枚。
定量付録は末尾の意気込みより前に置き、意気込みを最後の1枚にする）。
ピッチ図は files/assets/presentation.py の要素ストック（105x68m・実寸ライン）を使い、
ノジマ攻撃→右で統一（画面上＝ノジマ左／仙台右、画面下＝ノジマ右／仙台左）。
レーン境界は FORMAT.md 第9節（中央 |lx|<=9.16m、ハーフスペース <=20.16m）。
HTMLを書き、WeasyPrintでPDF化する。未集計・不明の項目は資料に載せない。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.abspath(os.path.join(HERE, "..", "..", "assets"))
sys.path.insert(0, ASSETS)
from presentation import render_pitch_figure  # noqa: E402

COVER = "media-generation-cover-illustration-sendai-0-23c3182d-5630-4fff-8f62-ec23ea3d0389.webp"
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
    # 予想布陣：仙台は右ゴールを守る。仙台右＝画面上、仙台左＝画面下。
    sendai = [
        gk("Yokobori", 101, 34, label_offset=(0, 72)),
        opp("Kashimura", 2, 84, 7), opp("Osajima", 3, 91, 21),
        opp("Henschen", 4, 93, 34), opp("Veefkind", 5, 91, 47),
        opp("Sato", 6, 84, 61),
        opp("Imai", 7, 79, 26), opp("Briede", 8, 79, 42),
        opp("Salvador", 9, 66, 9), opp("Endo", 10, 66, 59),
        opp("Tsujisawa", 11, 59, 34),
    ]
    render_pitch_figure(
        title="仙台は3CB＋2DMで中央を厚くし、両AMをサイドに置く",
        kicker="05　相手の形と4局面の骨格",
        view="full", players=sendai,
        zones=[(74, 24.8, 96, 43.2)],
        notes=[
            "形：3CB＋両WB＋2DMの上にSalvador（右）・Endo（左）、中央にTsujisawa。金の帯＝3CBと2DMが重なる中央",
            "非保持：低い位置で守り、手前側の線の前が最も厚い。被シュート12.25/試合、OPPPDA26.43（12位）",
            "保持：サイドから運ぶ。クロス20.50/試合・成功12%",
            "欠場：Hirano（鼠径部肉離れ）。Amanoは発疹で可否微妙。DMはImai／Briede",
        ],
        footer="予想布陣（試合前データ38枚）／番号は布陣順で実背番号ではない",
    ).save(os.path.join(FIGDIR, "formation.png"))

    # 非保持：仙台が左ゴールへ攻める場面の模式図（両AMの対面を1枚に示す）
    render_pitch_figure(
        title="ノジマは両AMを大外へ追いやり、中央で打たせない",
        kicker="08　マッチアップ局面1：非保持",
        view="defensive-third-exit",
        players=[
            gk("Iwasaki", 3, 34),
            opp("Salvador", 9, 23, 6), our("Kitahara", 3, 15, 13),
            our("Tsutsui", 4, 10, 25), opp("Tsujisawa", 11, 13, 34),
            our("Sokolowska", 5, 10, 42),
            our("Shimabukuro", 2, 16, 58), opp("Endo", 10, 25, 62, label_offset=(46, 64)),
            our("Barreiros", 6, 26, 34),
        ],
        ball=(24, 5),
        zones=[(0, 24.8, 16.5, 43.2)],
        arrows=[((23, 6), (9, 4), "run"), ((25, 62), (15, 49), "run")],
        notes=[
            "画面上：Salvador対Kitahara。縦を切ってクロス成功10.1%の形へ追いやるのは守備成功",
            "画面下：Endo対Shimabukuro。内側へ入り、右ハーフスペースで前を向く形を許すかが論点",
            "中央：Tsujisawaは156cm・ジャンプ力4・ヘディング15。高さより前に入っての合わせとこぼれ球を見る",
            "原則：N-2 内側を守り外側は条件付きで譲る／N-3 逆足誘導",
        ],
        footer="模式図（実測ではない）／金の帯＝エリア内中央／番号は布陣順",
    ).save(os.path.join(FIGDIR, "matchup-defence.png"))

    # 保持：ノジマ右（画面下）の大外から内側へ
    render_pitch_figure(
        title="Sasaiの正面はBriedeで、2DMの圧力は一様ではない",
        kicker="09　マッチアップ局面2：保持",
        view="final-third-entry",
        players=[
            gk("Yokobori", 102, 34, label_offset=(10, -48)),
            opp("Osajima", 3, 95, 21), opp("Henschen", 4, 97, 34, label_offset=(0, 72)),
            opp("Veefkind", 5, 95, 47), opp("Sato", 6, 90, 61),
            opp("Imai", 7, 83, 26), opp("Briede", 8, 85, 41),
            our("Tomoe", 7, 93, 64), our("Sasai", 10, 81, 48),
            our("Otake", 9, 92, 34), our("Hazekawa", 8, 73, 32),
        ],
        ball=(94, 65),
        zones=[(70, 43.2, 105, 54.2)],
        arrows=[((93, 64), (83, 50), "pass"), ((81, 48), (90, 40), "run")],
        notes=[
            "金の帯：ファイナルサード右ハーフスペース。Sasaiの第一の受け場所はここに固定",
            "Briede：昨季プレス試行7.22/90・インターセプト5.01/90・抜かれ0.34/90。寄せの量で当たる",
            "Imai：予測力16・判断力15・タックル15・スタミナ9。反対側で読みでコースを消す型",
            "見る所：大外で持った瞬間に内側で前を向く受け手がいるか。原則は受け手選択とH-2／H-3（崩し）",
        ],
        footer="模式図（実測ではない）／昨季数値、Imaiは昨季セレッソ在籍／番号は布陣順",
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
"""


def slide(n, kicker, title, lead, body, src):
    return (f'<section class="slide"><div class="bar">{kicker}<span class="n">{n} / 16</span></div>'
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
<h2>仙台はサイドの1対1で攻める。<br>ノジマはそれを中央のシュートにさせない。</h2>
<div class="sub">マイナビ仙台レディース戦　2029-10-27　アウェイ（リーグ）<br>
結論：勝敗は両AMの内側侵入を閉じられるかと、大外で持った瞬間に内側で前を向いて受け直せる形が用意されているかで決まる。</div>
</div></section>""")

    s.append(slide("02", "結論", "仙台は浦和と逆の相手で、勝敗はサイドの先で決まる",
        "中央への侵入を防ぐ形の再現ではなく、サイドで起きたことを中央へ持ち込ませない試合になる。",
        """<div class="navy"><div class="big">1．仙台は低い位置で守ってサイドから運ぶ。両AMの1対1を中央のシュートに変えさせなければ、仙台の得点手段は細る。<br>
2．ノジマは保持とファイナルサード到達自体は作れる。差が出るのは、大外で持った瞬間に内側の前向きの受け手が用意されているか。<br>
3．ノジマは現行の形のまま戦う。45分変更はせず、定性4つを見て、数える仕事はツールに回す。</div></div>
<div class="cols">""" +
        kpi("2勝2分0敗", "仙台リーグ4試合<br>7得点5失点・5位・勝点8") +
        kpi("0.80", "仙台xG／試合<br>決定率18%（2位）は上振れ含み") +
        kpi("12.25", "仙台の被シュート／試合<br>リーグ2位の少なさ") +
        kpi("26.43", "仙台OPPPDA（12位）<br>プレスは弱い") + "</div>",
        "出典：試合前データ38枚（チームスタッツはリーグ4試合）。台本§2。予想スコアは仮説判定に使わない。"))

    s.append(slide("03", "相手の直近成績", "仙台は無敗だが、内容より勝ち点が先行している",
        "仙台はリーグ4試合2勝2分0敗・7得点5失点・勝点8。ただしxG劣勢の試合が多く、決定率の上振れを含んでいる。",
        '<div class="cols"><div class="col" style="flex:1.15"><div class="card"><h3>リーグ4試合（仙台視点）</h3>'
        """<table class="fixed"><tr><th style="width:27%">試合</th><th style="width:17%">結果</th><th style="width:56%">内容</th></tr>
<tr><td>開幕戦</td><td><b>2-2 分</b></td><td>—</td></tr>
<tr><td>9/2 セレッソ A</td><td><b>1-0 勝</b></td><td>—</td></tr>
<tr><td>9/8 大宮 H</td><td><b>2-1 勝</b></td><td>xG 0.73-1.38、内容劣勢の勝利</td></tr>
<tr><td>10/24 長野 A</td><td><b>2-2 分</b></td><td>保持47%・シュート12・xG1.06。34分Hiyoshi、81分Egashira</td></tr></table>
<p>10/14長野A 1-0勝はクラシエカップで、リーグではない。</p></div></div>"""
        '<div class="col"><div class="card"><h3>1試合あたり（リーグ4試合）</h3>' +
        bar("得点", 1.75, 2, "1.75", "g") + bar("xG", 0.80, 2, "0.80", "d") +
        bar("失点", 1.25, 2, "1.25") + bar("失点期待値", 1.21, 2, "1.21", "d") +
        """<p>シュート9.50／試合、保持50%、クロス20.50／試合・成功12%（11位）、タックル成功82%（2位）。
守備の数字は実力どおりで、攻撃の得点だけがxGを上回っている。</p></div></div></div>""",
        "出典：試合前データ38枚の直近成績・直近詳細・チームスタッツ。4試合の小サンプル。台本§3。"))

    s.append(slide("04", "前回対戦のまとめ", "ノジマは今季カップで仙台を抑えたが、再現は保留する",
        "2029-09-30のカップ戦は仙台0-2ノジマで、仙台のシュートは1本・xG0.01だった。同じ抑え方がリーグ戦で再現するかは、この試合で確かめる。",
        """<table><tr><th>日付</th><th>大会</th><th>結果</th><th>xG（ノジマ-仙台）</th><th>読み</th></tr>
<tr><td>2028-08-27</td><td>リーグ</td><td><b>0-0</b></td><td>0.86 - 0.25</td><td>ノジマが内容で上回り、決め切れなかった</td></tr>
<tr><td>2029-02-10</td><td>リーグ</td><td><b>仙台 1-0</b></td><td>0.36 - 0.46</td><td>互角の内容で1点を失った</td></tr>
<tr><td>2029-03-04</td><td>カップ</td><td><b>ノジマ 1-0</b></td><td>0.58 - 0.48</td><td>互角の内容で1点を取った</td></tr>
<tr><td>2029-09-30</td><td>カップ</td><td><b>仙台 0-2 ノジマ</b></td><td>0.76 - 0.01</td><td>仙台シュート1本・保持46%。攻撃をほぼ抑えた</td></tr></table>
<div style="height:16px"></div><div class="cols">""" +
        card("割り引く点", "<p>今季の仙台はリーグ4試合7得点で、カップ戦の0得点とは得点の出方が違う。カップ戦の再現を前提にしない。</p>") +
        card("持ち越す点", "<p>4試合とも仙台のxGは0.48以下だった。ノジマは仙台の中央の機会を細く保ててきた相手である。</p>") + "</div>",
        "出典：試合前データ38枚の対戦記録4枚。台本§3。"))

    s.append('<section class="slide fig"><img src="prematch-visuals/formation.png"></section>')

    s.append(slide("06", "キープレイヤー1", "Endoは仙台の供給の中心で、内側へ入ると脅威になる",
        "Endo（左AM、右足）は昨季9アシストを出した供給役である。ノジマ右のShimabukuroとの対面で、内側へ入る動きを閉じられるかが論点になる。",
        '<div class="cols"><div class="col"><div class="card"><h3>能力値（20点満点）</h3>' +
        bar("テクニック", 16, 20, "16", "g") + bar("ドリブル", 14, 20, "14") +
        bar("直観力", 14, 20, "14") +
        """<p>左AMに右足で入るため、内側へ切り込む形が自然に生まれる。</p></div></div>"""
        '<div class="col"><div class="card"><h3>スタッツ</h3><ul>'
        """<li>昨季：2得点<b>9アシスト</b>、xA 6.54</li>
<li>昨季：キーパス <b>1.94／90</b>、ドリブル 4.62／90</li>
<li>今季リーグ：3試合2得点。ただしxG 0.05で、決定力は上振れの留保つき</li></ul>
<p><b>対処の含意：</b>Endo本人に決めさせるより、Endoから中央へ通る1本を消すことが先になる。</p>
</div></div></div>""",
        "出典：選手画面と昨季CSV。今季は3試合の小サンプル。台本§4。"))

    s.append(slide("07", "キープレイヤー2", "Salvadorは運べるが、最後のクロスは通っていない",
        "Salvador（右AM、右足）はドリブル6.71／90でリーグ1位である。一方でクロス成功は10.1%にとどまるため、大外へ追いやれた場面は守備成功として数える。",
        '<div class="cols"><div class="col"><div class="card"><h3>能力値（20点満点）</h3>' +
        bar("俊敏", 15, 20, "15", "g") + bar("加速", 14, 20, "14") +
        bar("パス", 14, 20, "14") + bar("テクニック", 14, 20, "14") +
        """<p>左足が苦手で、内切りが読みやすい。</p></div></div>"""
        '<div class="col"><div class="card"><h3>運ぶ量と最後の質（昨季）</h3>' +
        bar("ドリブル／90（1位）", 6.71, 8, "6.71", "g") +
        bar("クロス／90", 7.61, 8, "7.61") +
        bar("クロス成功率", 10.1, 100, "10.1%", "d") +
        """<p><b>対処の含意：</b>Kitaharaは縦を切って大外へ誘導する。クロス本数が多い試合を、そのまま守備失敗と読まない。</p>
</div></div></div>""",
        "出典：選手画面と昨季CSV。クロス試行はセットプレー込みの合算とみられる。台本§4・§6。"))

    s.append('<section class="slide fig"><img src="prematch-visuals/matchup-defence.png"></section>')
    s.append('<section class="slide fig"><img src="prematch-visuals/matchup-attack.png"></section>')

    s.append(slide("10", "相手まとめ", "仙台の得点は終盤の交代選手から出ている",
        "仙台は先発の形で殴り合うチームではなく、低い位置で耐えて終盤に交代選手で取る形が直近の主な得点手段になっている。",
        '<div class="cols">' +
        card("仙台の勝ち筋", """<ul><li>3CB＋2DMで手前側の線の前を厚くし、被シュート12.25／試合に抑える</li>
<li>Endo／Salvadorの1対1からサイドを進める</li>
<li>終盤の交代選手（Egashira／Hiyoshi／Sumiya）が決める。長野戦は81分Egashiraで追いついた</li></ul>""") +
        card("仙台の負け筋", """<ul><li>プレスが弱く（OPPPDA 26.43、12位）、相手にファイナルサード到達を許す</li>
<li>クロス成功12%（11位）で、大外で終わると機会が細る</li>
<li>xG 0.80／試合に対して決定率18%。決まらなければ勝ち点が落ちる</li></ul>""") +
        card("中央とゴール前", """<ul><li><b>Tsujisawa</b>（STC）：決定力13・ヘディング15・バランス16。156cm・ジャンプ力4で、今季リーグ4試合0得点・xG0.11</li>
<li><b>Yokobori</b>（GK）：183cm、空中戦15・反射13。今季リーグ4試合1無失点5失点・平均6.62</li></ul>""") +
        """</div><div style="height:14px"></div><div class="navy"><div class="big">
ノジマが警戒するのは交代直後の失点である。終盤に入った選手の最初の内側侵入を見逃さない。</div></div>""",
        "出典：試合前データ38枚（直近詳細・チームスタッツ・選手画面）。台本§3・§4。"))

    s.append(slide("11", "戦術設定", "ノジマは今回、設定を変えずに観察へ変換する",
        "現行維持が決定済みの試合である。提案は「変えるならこれ」ではなく、変えずに何を見るかへ置き換えてある。",
        """<table class="fixed"><tr><th style="width:15%">設定項目</th><th style="width:23%">現行＝今回</th><th style="width:39%">変えずに見ること</th><th style="width:23%">代償・リスク</th></tr>
<tr><td><b>戦術全体</b></td><td>現行維持。45分変更はしない</td><td>3CB＋2DMの厚い中央に対して、現行の形で内側の受け手が用意されるか</td><td>合わなかった場合の切り替えが遅れる</td></tr>
<tr><td><b>Sasaiの受け場所</b></td><td>ファイナルサード右ハーフスペース固定。出場上限なし</td><td>Briedeに経路を閉じられた場面で、Sasaiの受領が次のプレーへどう繋がるか</td><td>浦和戦94分・終了時コンディション67（チーム最低）の負荷</td></tr>
<tr><td><b>非保持</b></td><td>ハイプレス＋低い守備ラインのまま</td><td>Veefkind（パス試行73.03／90）へかける寄せと、2DMが前を向いて受ける形を防ぐ分の中盤の疲労</td><td>中盤の疲労増とセットで測る</td></tr>
<tr><td><b>相手指示</b></td><td>現行のまま</td><td>Salvadorを大外へ、Endoの内側経路を誰が閉じるか</td><td>両AMを同時に消しにいくと中央が薄くなる</td></tr></table>""",
        "決定：2026-12-09朝（45分変更なし、Sasai主戦場固定・出場上限なし）。台本§6・§7。"))

    s.append(slide("12", "ルチルの事前の失敗要因検討", "ノジマは大外で止まり、終盤に1点を失うと失敗する",
        "悪魔担当ルチルが、試合前に失敗の連鎖を先に書く。反証条件は各行の右側に置いた。",
        """<table><tr><th style="width:52%">失敗の連鎖</th><th>そうならなかったと言える場面</th></tr>
<tr><td>3CB＋2DMに大外へ追いやられ、戻し先を閉じられる。時間をかけて戻すだけでは守備が整った低価値の進入に移る</td>
<td>大外で持った瞬間に内側の前向きの受け手がいて、守備が整う前に手前側の線を越えられる</td></tr>
<tr><td>Salvadorのクロス本数の多さを守備失敗と読み、サイドへ人を寄せて中央を空ける</td>
<td>本数と中央侵入を分けて見て、大外で終わった場面を成功として数えられる</td></tr>
<tr><td>終盤の交代選手（Egashira／Hiyoshi／Sumiya）の最初の侵入で失点する</td>
<td>交代直後も中央のTsujisawaとファー側の人数が保たれる</td></tr>
<tr><td>先制を許した場合、追う展開自体は未検証である。スコアを理由に、観察の物差しまで試合中に変えてしまうと検証が崩れる</td>
<td><b>決定済み（2026-12-11）：先制を許しても現行維持で90分通す。</b>45分変更はせず、交代は疲労ベース。先制後の局面は試合後にスコア状態の層として記録し、試合中の変更の根拠にはしない</td></tr></table>""",
        "出典：台本§7、試合シート「事前の失敗要因（ルチル）」「ユーザー決定（2026-12-11）」。"))

    qs = [
        ("1", "<b>保持：</b>大外でボールを持った瞬間、内側（ハーフスペース／中央）に前を向いて受けられる味方がいたか。そのまま入れた場面は「戻し先がなかった」のか「あったが選ばなかった」のか。戻した場面は、守備が整う前に手前側の線を越えられたか。<br><b>進入後の続きも同じ項目で見る：</b>ノジマがペナルティエリアへ入れた場面で、進入した選手本人が入ってすぐシュート動作へ入ったか、持ち直し・向き直してクロスへ回したか（打つ角度が無かったか含む）。秒は測らず目視で「すぐ本人／クロスへ／その他」に分け、気づいた場面だけ時刻（90分制）・選手名・区分・入り方一言を残す。進入から2秒以内かは試合後にfmlensで確認し、2秒は集計の区切りで試合中の期限ではなく、早く打たせる根拠にもしない。"),
        ("2", "<b>非保持：</b>Endo／Salvadorがワイドで受けた後、内側へ入る経路を誰が閉じ、エリア内中央のTsujisawaとファー側に何人残るか。大外へ追いやれた場面は守備成功として数える。"),
        ("3", "<b>攻撃トランジション：</b>奪った直後の1本目でセーフティの受け手へ繋げたか、その先で走って前向きの受け手がエリアへ入る形が生まれたか。Sasaiのファイナルサード右ハーフスペース受領が次のプレーへどう繋がったか。"),
        ("4", "<b>守備トランジション＋セットプレー：</b>ファイナルサードで失った後15秒、中央を閉じて遅らせられたか（特に内側へ戻そうとして失った場面）。コーナー／フリーキックのこぼれ球を誰が拾うか。"),
    ]
    s.append(slide("13", "検証ポイント（定性4つ）", "監督は2Dで、この4つだけを見る",
        "2026-12-11承認の本案である。数える定量項目は入れず、クロスを直接扱う項目は1番の1つだけに収めた。",
        "".join(f'<div class="q"><div class="no">{n}</div><div class="tx2">{t}</div></div>' for n, t in qs),
        "参照原則：1＝受け手選択の原則とH-2／H-3、2＝N-2／N-3、3＝A-1と受け手側のセーフティ、4＝D-1とB-1。台本§8。"))

    s.append(slide("14", "付録：定量はツール側", "ツールは大外の起点を分母にして、終わり方を全部数える",
        "試合中に数えない分を、試合後に同じ物差しで並べる。記録のみで目標化しない。",
        '<div class="cols">' +
        card("主指標：大外の起点", """<ul><li>ファイナルサードのワイドで保持した最初の時点を1局面1起点とする</li>
<li>起点時の内側の前向き受け手の有無（身体の向きはfmlensのangleで機械集計し、近似にしない）</li>
<li>内側への移行と5秒以内移行、競合する終わり方の全部</li>
<li>起点1回あたりxGと、喪失後15秒の被xG</li></ul>""") +
        card("従指標とその他", """<ul><li>入口レーン別のシュート割合はT-07卒業後の従指標としてだけ残す</li>
<li>Sasai受領ゾーンと次のプレー、受領時の向き</li>
<li>左ワイド被クロス時のエリア内人数と被シュート</li>
<li>クロスは蹴ったレーン別に、弾道・開始位置・エリア内人数・完了有無で記録する</li></ul>""") +
        """</div><div style="height:14px"></div><div class="navy"><div class="big">
xGはシュート単位で帰属させる。5秒は集計の区切りであって、試合中の期限ではない。</div></div>""",
        "出典：試合シート定量付録、FORMAT.md 第9節（2D集計の物差し）。台本§8。"))

    s.append(slide("15", "結論の再提示", "ノジマはサイドで終わらせ、大外の前に内側を用意する",
        "結論3行をもう一度置く。試合後はスコアではなく、台本の定性4つと定量付録で判定する。",
        """<div class="navy"><div class="big">1．仙台は低い位置で守ってサイドから運ぶ。両AMの1対1を中央のシュートに変えさせなければ、仙台の得点手段は細る。<br>
2．ノジマは保持とファイナルサード到達自体は作れる。差が出るのは、大外で持った瞬間に内側の前向きの受け手が用意されているか。<br>
3．ノジマは現行の形のまま戦う。45分変更はせず、定性4つを見て、数える仕事はツールに回す。</div></div>
<div class="cols">""" +
        card("試合後の判定", "<p>台本を正として、定性4つの場面と定量付録の起点分母で判定する。予想スコアは仮説判定に使わない。</p>") +
        card("前提が崩れたら", "<p>先発が予想布陣から大きく外れた場合は、判定を保留して観察記録へ回す。</p>") +
        card("3連戦の位置", "<p>浦和（10-24）→仙台（10-27）→ジェフ（10-31）の真ん中。Sasaiの負荷は観察項目として記録する。</p>") + "</div>",
        "台本§2・§7・§8。判定基準の詳細は試合シートが正。"))

    s.append(f"""<section class="slide mot"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick" style="color:#C49363;letter-spacing:4px;font-weight:bold">意気込み</div>
<h2>ぼくたちは、現行の形のまま取りにいく。</h2>
<p>浦和戦1-0の次は、逆の相手・仙台。サイドの1対1を中央のシュートにさせず、
大外で持つ前に内側の受け直しを用意して、到達をシュートに変える。
3連戦の真ん中を、現行の形のまま取りにいく。</p>
</div></section>""")

    return ("<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
            f"<title>仙台戦 試合前レポート 2029-10-27</title><style>{CSS}</style>"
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
