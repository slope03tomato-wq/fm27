#!/usr/bin/env python3
"""仙台戦 試合後プレゼン生成（ノエル作成、2026-12-13）。
素材: match-sheet.md 試合後節と postmatch/postmatch-verification.json の確定値のみ。
目的（テンプレ）: 現象まとめ／事前予想との整合／検証成果／仮説立案。末尾は意気込み1枚。
HTML→PDF（WeasyPrint、試合前プレゼンと同一CSS系）。あわせて台本 postmatch-script.md を出す。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
COVER = "media-generation-cover-illustration-sendai-0-23c3182d-5630-4fff-8f62-ec23ea3d0389.webp"
TOTAL = 14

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
.barrow .lab { display:inline-block; width:252px; vertical-align:middle; white-space:nowrap; }
.barrow .track { display:inline-block; width:200px; height:20px; background:#DCE3EA; vertical-align:middle; }
.barrow .fill { height:20px; background:#8597B2; }
.barrow .fill.g { background:#C49363; } .barrow .fill.d { background:#0B2535; }
.barrow .val { font-weight:bold; color:#0B2535; margin-left:12px; font-size:18px; white-space:nowrap; }
.kpi { text-align:center; }
.kpi .v { font-size:44px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; }
.kpi .k { font-size:14.5px; color:#3D4F5E; line-height:1.45; }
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
.verdict { display:inline-block; padding:4px 16px; border-radius:20px; font-weight:bold; font-size:18px;
  background:#0B2535; color:#C49363; }
.verdict.warn { background:#D64541; color:#fff; }
.verdict.hold { background:#8597B2; color:#fff; }
.tl { border-left:4px solid #C49363; margin-left:10px; padding-left:26px; }
.tl .ev { margin-bottom:20px; font-size:18px; line-height:1.55; }
.tl .t { font-weight:bold; color:#0B2535; font-size:20px; }
"""


def slide(n, kicker, title, lead, body, src):
    return (f'<section class="slide"><div class="bar">{kicker}<span class="n">{n} / {TOTAL}</span></div>'
            f'<h1>{title}</h1><p class="lead">{lead}</p><div class="body">{body}</div>'
            f'<div class="src">{src}</div></section>')


def bar(lab, val, maxv, shown, cls=""):
    w = round(200 * val / maxv)
    return (f'<div class="barrow"><span class="lab">{lab}</span>'
            f'<span class="track"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{shown}</span></div>')


def card(h, inner):
    return f'<div class="col"><div class="card"><h3>{h}</h3>{inner}</div></div>'


def kpi(v, k):
    return f'<div class="col"><div class="card kpi"><div class="v">{v}</div><div class="k">{k}</div></div></div>'


PITCH_SVG = """
<svg width="1192" height="430" viewBox="0 0 1050 380">
<rect x="0" y="0" width="1050" height="380" fill="#2E5D3A"/>
<rect x="20" y="20" width="1010" height="340" fill="none" stroke="#fff" stroke-width="2"/>
<line x1="525" y1="20" x2="525" y2="360" stroke="#fff" stroke-width="2"/>
<rect x="870" y="85" width="160" height="210" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="20" y="85" width="160" height="210" fill="none" stroke="#fff" stroke-width="2"/>
<rect x="700" y="20" width="330" height="340" fill="#C49363" opacity="0.16"/>
<text x="1015" y="45" fill="#fff" font-size="17" text-anchor="end">攻撃方向 →</text>
<text x="712" y="45" fill="#fff" font-size="16">ファイナルサード</text>
<!-- 得点1: 33:16 右ワイド奪取 → セーフティ(Sokolowska) → Viklund進入 -->
<circle cx="760" cy="300" r="10" fill="#C49363"/>
<text x="748" y="335" fill="#fff" font-size="16">33:16 奪取（右ワイド）</text>
<line x1="752" y1="292" x2="470" y2="215" stroke="#C49363" stroke-width="3" stroke-dasharray="8 5"/>
<circle cx="460" cy="212" r="9" fill="#fff"/>
<text x="392" y="192" fill="#fff" font-size="16">セーフティ Sokolowska</text>
<line x1="468" y1="205" x2="905" y2="120" stroke="#C49363" stroke-width="3" stroke-dasharray="8 5"/>
<circle cx="915" cy="118" r="10" fill="#C49363"/>
<text x="905" y="95" fill="#fff" font-size="16" text-anchor="end">33:29 Viklund 右ポケットへ進入</text>
<line x1="922" y1="126" x2="985" y2="168" stroke="#fff" stroke-width="3"/>
<text x="1015" y="152" fill="#fff" font-size="17" font-weight="bold" text-anchor="end">33:30 ゴール（xG0.06）</text>
<!-- 得点2: 40:26 左ハーフスペース奪取 → セーフティ(Hazekawa) → Sasai進入 -->
<circle cx="690" cy="80" r="10" fill="#8597B2"/>
<text x="600" y="58" fill="#fff" font-size="16">40:26 奪取（左ハーフスペース）</text>
<line x1="682" y1="88" x2="520" y2="140" stroke="#8597B2" stroke-width="3" stroke-dasharray="8 5"/>
<circle cx="510" cy="143" r="9" fill="#fff"/>
<text x="430" y="128" fill="#fff" font-size="16">セーフティ Hazekawa</text>
<line x1="518" y1="136" x2="880" y2="185" stroke="#8597B2" stroke-width="3" stroke-dasharray="8 5"/>
<circle cx="890" cy="188" r="10" fill="#8597B2"/>
<text x="700" y="238" fill="#fff" font-size="16">40:31 Sasai 走って前向きに中央へ進入</text>
<line x1="898" y1="192" x2="985" y2="192" stroke="#fff" stroke-width="3"/>
<text x="1015" y="222" fill="#fff" font-size="17" font-weight="bold" text-anchor="end">40:31 ゴール（xG0.23）</text>
</svg>
<p style="font-size:14px;color:#3D4F5E;margin-top:6px">模式図（経路の概要。位置は実測座標ではなく、集計の区分＝奪取ゾーン・進入の線・場所で描いた）。2得点とも「奪取→セーフティ接続→手前側の線から進入→本人が2秒以内にシュート」。</p>
"""


def build():
    s = []
    # 1 表紙
    s.append(f"""<section class="slide cover"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick">WE LEAGUE 2029-30　試合後マッチレビュー</div>
<h2>奪って、つないで、手前から入った。<br>仙台 1-2 ノジマ、アウェイで勝ち切った。</h2>
<div class="sub">マイナビ仙台レディース戦　2029-10-27　アウェイ（リーグ）<br>
得点: 33:30 Viklund／40:31 Sasai　失点: 23:58 Salvador（FKのこぼれ球）</div>
</div></section>""")

    # 2 結論
    s.append(slide("2", "結論", "ノジマは内容でも上回って勝った。唯一の穴はセットプレーのこぼれ球だった",
        "現象のまとめを先に置く。判定はすべて分母つきで、スコアそのものでは判定していない。",
        """<div class="navy"><div class="big">保持と到達は作れた（ファイナルサード到達68対49、xG 1.37対0.174、シュート16対5）。<br>
得点2本はどちらも「奪取→セーフティ接続→手前側の線から進入→本人が打った」形だった。<br>
失点はFKのこぼれ球1件のみで、オープンプレーの被シュートは5本・被xG0.174に抑えた。</div></div>
<div class="cols">""" +
        card("当たった読み", "<p>両AM（Endo／Salvador）の内側侵入は閉じられた。相手クロス6本は完了0本で、サイドの1対1を中央のシュートに変えさせなかった。</p>") +
        card("外れた読み", "<p>試合前の主懸念「大外で戻し先を閉じられる」は起きなかった。前向きの内側受け手は起点35局面中28局面にいた。</p>") +
        card("残った宿題", "<p>セットプレーのこぼれ球の回収だけが失点に直結した。既存の定点観測の範囲で追い、新規項目は立てない。</p>") + "</div>",
        "出典: 試合シート「結論（試合後）」。数値は postmatch-verification 集計（.fmlens全フレーム、欠け0）。"))

    # 3 試合の事実
    s.append(slide("3", "試合の事実", "ノジマはxGで約8倍、シュートで3倍以上を記録した",
        "保持率は五分でも、相手ゴール前へ運んだ量と質はノジマが大きく上回った。",
        """<div class="cols">""" +
        kpi("1 - 2", "スコア（仙台 - ノジマ）<br>アウェイ勝利") +
        kpi("1.37 - 0.17", "xG（ノジマ - 仙台）<br>シュート単位で帰属") +
        kpi("16 - 5", "シュート（ノジマ - 仙台）") +
        kpi("68 - 49", "ファイナルサード到達局面<br>（ノジマ - 仙台）") + "</div>" +
        """<div style="height:16px"></div><div class="cols"><div class="col"><div class="card"><h3>攻めの量（ノジマ）</h3>""" +
        bar("ファイナルサード到達", 68, 68, "68局面", "d") +
        bar("クロス", 17, 68, "17本（完了2）", "") +
        bar("コーナー", 6, 68, "6本", "g") +
        """</div></div><div class="col"><div class="card"><h3>守りの量（仙台）</h3>""" +
        bar("ファイナルサード到達", 49, 68, "49局面", "d") +
        bar("クロス", 6, 68, "6本（完了0）", "") +
        bar("コーナー", 6, 68, "6本", "g") +
        """</div></div></div>
<p style="font-size:15px;color:#3D4F5E;margin-top:12px">保持率はノジマ48.2%対仙台51.8%（フレーム比、公式値ではない）。保持の量ではなく、到達とシュートで差がついた。</p>""",
        "出典: 試合シート facts（FORMAT.md第9節の定義版、xGはシュート単位帰属、セットプレーは区間方式で除外）。"))

    # 4 得失点の流れ
    s.append(slide("4", "得失点の流れ", "先制を許しても崩れず、奪取からの2得点で逆転した",
        "失点はセットプレー由来で、流れの中の守備は最後まで保たれた。",
        """<div class="tl">
<div class="ev"><span class="t">23:58 失点 0-1</span>　Salvador。相手FK（23:51）のこぼれ球をEndoが拾い、Salvadorが決めた。xG0.0123と質は低いシュートだった。</div>
<div class="ev"><span class="t">33:30 得点 1-1</span>　Viklund。33:16に右ワイドで奪い、セーフティのSokolowskaへつないでから、Viklundが手前側の線から右ポケットへ進入して本人が打った（xG0.0575）。</div>
<div class="ev"><span class="t">40:31 得点 2-1</span>　Sasai。40:26に左ハーフスペースで奪い、セーフティのHazekawaへ接続。Sasaiが走って前向きに中央へ進入し、本人が2秒以内に打った。この試合で最もxGの高いオープンプレーの形（xG0.2325）。</div>
<div class="ev"><span class="t">57:39 相手の退場</span>　仙台 Satoが退場。この後、ユーザーはチームメンタリティを攻撃的へ変更した（監査は11枚目）。</div>
</div>
<div class="navy"><div class="big">得点2本はどちらも変更前（57:39より前）に生まれている。逆転の形は現行の形の再現として読める。</div></div>""",
        "出典: 試合シート「得失点場面」「戦術変更の監査」。時刻は90分制。"))

    # 5 得点の形
    s.append(slide("5", "現象: 得点の形", "2得点とも、奪取の1本目をセーフティへつなぐ形から生まれた",
        "無理に縦へ急がず、まず安定させてから手前側の線を越えた。ゲームモデルの攻撃トランジション（A-1）の形どおりだった。",
        PITCH_SVG,
        "出典: 試合シート「得失点場面」、検証3集計（奪取105局面）。"))

    # 6 予想との整合
    s.append(slide("6", "事前予想との整合", "読みの中心は当たった。主懸念と失点経路の2点が外れた",
        "試合前に置いた予想と、実際に起きたことを並べる。",
        """<table class="fixed"><tr><th style="width:24%">予想</th><th style="width:38%">当たった点</th><th>外れた点</th></tr>
<tr><td><b>両AMの1対1を中央のシュートにさせない</b></td>
<td>Endo／Salvadorのワイド受領7場面で被シュート0・被xG0。相手クロス6本は完了0本。</td>
<td>—</td></tr>
<tr><td><b>大外で戻し先を閉じられる懸念</b></td>
<td>—</td>
<td>起点35局面中28局面で前向きの内側受け手がいた。仙台の3CB＋2DMでも戻し先は閉じられなかった。</td></tr>
<tr><td><b>失点経路</b></td>
<td>オープンプレーは被xG0.174に抑えた。</td>
<td>唯一の失点はFKのこぼれ球。予想で注意喚起した経路そのものだが、オープンプレーの読みの外側だった。</td></tr>
<tr><td><b>仙台の決定率の上振れ</b></td>
<td>出なかった。シュート5本・xG0.174、得点はxG0.0123の1本のみ。</td>
<td>—</td></tr></table>
<p style="font-size:15px;color:#3D4F5E;margin-top:12px">配置の前提も崩れなかった: 実スタメンはEndo左・Salvador右・Tsujisawa中央で予想どおり、Amanoは欠場だった。</p>""",
        "出典: 試合シート「事前に予測していた試合展開だったか」。"))

    # 7 検証1
    s.append(slide("7", "検証成果 1/4: 保持", "大外で持ったとき、内側の前向きの受け手は用意されていた",
        "検証1（保持）: 大外でボールを持った瞬間、内側に前を向いて受けられる味方がいたか。",
        """<p><span class="verdict">判定: 懸念は不支持</span>　分母は大外の起点35局面（ファイナルサード到達68局面のうち起点が立つ分）。</p>
<div class="cols"><div class="col"><div class="card"><h3>起点時点で受け手がいたか（分母35）</h3>""" +
        bar("前向きの内側受け手あり", 28, 35, "28局面（80%）", "d") +
        bar("受け手はいるが前向きなし", 7, 35, "7局面", "") +
        bar("内側へ移行できた", 13, 35, "13局面（うち5秒以内11）", "g") +
        """</div></div><div class="col"><div class="card"><h3>読み</h3>
<p>「戻し先がなかった」は少数派だった。そのまま入れた13局面のうち10局面は「前向きの戻し先があったが選ばなかった」。</p>
<p>ただし内側へ移した13局面でも、入れ直せず終わったのが7局面ある。「移せば入れる」でもない。</p>
<p>起点1回あたりxGは0.0203（合計0.709／35）、シュートまで行ったのは6/35局面。</p>
</div></div></div>
<p style="font-size:15px;color:#3D4F5E;margin-top:12px">この試合は「中央が厚い相手での実測」の層として記録し、9試合平均とは混ぜない（事前固定A-4）。</p>""",
        "出典: 試合シート 検証1（起点分母は9試合と同じ物差し）。"))

    # 8 検証2
    s.append(slide("8", "検証成果 2/4: 非保持", "両AMの内側への経路は閉じられ、クロスは全部つぶした",
        "検証2（非保持）: Endo／Salvadorがワイドで受けた後、内側へ入る経路を誰が閉じ、エリア内中央に何人残るか。",
        """<p><span class="verdict">判定: 支持</span>　分母はEndo／Salvadorのワイド受領7場面と、相手クロス6本。</p>
<div class="cols"><div class="col"><div class="card"><h3>ワイド受領7場面の結末</h3>""" +
        bar("内側で保持し直された", 2, 7, "2場面", "") +
        bar("大外のままクロスへ追いやった", 2, 7, "2場面", "g") +
        bar("その他（戻し・喪失等）", 3, 7, "3場面", "d") +
        bar("被シュート", 0, 7, "0本・被xG0", "d") +
        """</div></div><div class="col"><div class="card"><h3>読み</h3>
<p>7場面すべてで被シュート0・被xG0。内側を閉じた最寄りは場面ごとに Kitahara（3場面）、Tsutsui、Tomoe、Nagao、Shimabukuro。</p>
<p>相手クロスは6本で完了0本、中央からの被シュートは0本（相手シュート5本が分母）。クロスの本数自体は守備失敗ではない、という試合前の読みどおりになった。</p>
<p>エリア内中央の受け手は各場面ともTsujisawaで、想定した形のままだった。</p>
</div></div></div>""",
        "出典: 試合シート 検証2。誰が閉じたかは最寄り守備者の代理量までで、意図の断定はしていない。"))

    # 9 検証3
    s.append(slide("9", "検証成果 3/4: 攻撃トランジション", "セーフティへつなぐ形は機能した。Sasaiの右ハーフスペースは分母不足で保留",
        "検証3（攻撃トランジション）: 奪った直後の1本目でセーフティの受け手へ繋げたか、その先で走って前向きの受け手がエリアへ入る形が生まれたか。",
        """<p><span class="verdict">判定: 支持寄り</span>　<span class="verdict hold">Sasai右ハーフスペースは保留</span></p>
<div class="cols"><div class="col"><div class="card"><h3>奪取105局面の内訳</h3>""" +
        bar("セーフティへ繋げた", 37, 105, "37局面", "d") +
        bar("エリア進入まで行った", 31, 105, "31局面", "g") +
        bar("走って前向きの進入", 5, 105, "5局面", "") +
        bar("30秒以内シュート", 7, 105, "7本・xG0.969", "d") +
        """</div></div><div class="col"><div class="card"><h3>読み</h3>
<p>得点2本はいずれもセーフティ接続のある奪取局面から生まれた（33:16→Viklund、40:26→Sasai）。</p>
<p>Sasaiのファイナルサード右ハーフスペース受領は4回だけ（受領32回中、最多は中央9回）で、その後のシュートは1回。判定には分母が足りない。</p>
<p>相手2DMの前向き受領はImai 10/17回、Briede 7/35回と、Imai側に寄っていた。</p>
</div></div></div>""",
        "出典: 試合シート 検証3。"))

    # 10 検証4
    s.append(slide("10", "検証成果 4/4: 守備トランジション＋セットプレー", "流れの中で失った後は1本も打たせなかった。穴はセットプレーのこぼれ球だけ",
        "検証4: ファイナルサードで失った後15秒、中央を閉じて遅らせられたか。コーナー／フリーキックのこぼれ球を誰が拾うか。",
        """<p><span class="verdict">判定: オープンプレーは支持</span>　<span class="verdict warn">セットプレーこぼれ球に不支持材料1件</span></p>
<div class="cols"><div class="col"><div class="card"><h3>失った48局面のその後15秒</h3>""" +
        bar("奪い返した", 23, 48, "23/48局面", "d") +
        bar("相手がファイナルサードへ進入", 7, 48, "7/48局面", "") +
        bar("被シュート", 0, 48, "0本・被xG0", "g") +
        """</div></div><div class="col"><div class="card"><h3>セットプレーのこぼれ球</h3>
<p>失点はこの経路だった: 23:51 相手FK → 最初の接触はTsutsui → こぼれをEndo → Salvador得点。</p>
<p>分母は相手のファイナルサードのセットプレー7本で、失点に接続したのはこの1本。</p>
<p>自軍のコーナー6本では、こぼれを拾ってシュートまで行った場面も複数あった（59:24、92:26）。</p>
</div></div></div>""",
        "出典: 試合シート 検証4。セットプレーは流れの局面と混ぜず別欄で集計。"))

    # 11 監査
    s.append(slide("11", "戦術変更の監査", "変更は退場への対応として記録する。変更後の区間は現行維持の証拠に数えない",
        "事前決定は「先制を許しても現行維持で90分」だった。実際の変更は、その決定への違反ではなく前提変化への対応だった。",
        """<table class="fixed"><tr><th style="width:22%">区間</th><th style="width:30%">条件</th><th>読み方</th></tr>
<tr><td><b>0:00〜57:39</b></td><td>現行維持（11対11）</td><td>従来どおり現行の形の再現として読む。得点2本はこの区間で生まれた。</td></tr>
<tr><td><b>57:39〜96:40</b></td><td>相手10人＋自軍メンタリティ攻撃的</td><td>「退場＋変更後の層」として分けて記録する。現行維持で90分通した証拠としては数えない。</td></tr></table>
<div style="height:14px"></div>
<div class="cols">""" +
        card("事実", "<p>退場は57:39頃、仙台 Sato（フレーム実測で特定）。交代5件（35:31／49:00×2／59:41／70:59）は選手交代のみで、45分の一括変更の形ではない。</p>") +
        card("未完了", "<p>Kitahara（35:31）とSasai（49:00）の交代理由はユーザーの一言待ち。埋まるまで監査は未完了として残す。</p>") + "</div>",
        "出典: 試合シート「戦術変更の監査」。変更の確定記録は2026-12-12のユーザー回答による。"))

    # 12 仮説立案
    s.append(slide("12", "仮説立案と次戦への持ち越し", "新規項目は立てない。積み上げと対照で追う",
        "この試合から生まれた問いは、既存の枠組みの中で追えるものだけだった。",
        """<div class="cols">""" +
        card("積み上げる", "<ul><li>Sasaiの右ハーフスペース受領の続き（この試合は分母4回）。次戦以降の同種集計で分母を積む</li><li>セットプレーのこぼれ球の回収は、既存の定点観測の範囲で追う</li><li>「中央が厚い相手での実測」の層は、次に3CB＋2DMの相手と当たる試合で対照する</li></ul>") +
        card("ジェフ戦（10-31）への負荷", "<ul><li>フル出場（96.7分）は Iwasaki、Shimabukuro、Tsutsui、Hazekawa、Viklund、Otake の6人</li><li>Kitaharaは35.5分で交代。理由次第でジェフ戦の起用に影響する</li><li>保留シートT-02: Sasaiの不在時間は累計76.7分。再開条件の150分にはまだ届かない</li></ul>") + "</div>" +
        """<div style="height:14px"></div><div class="navy"><div class="big">決定Cは維持する。この試合の判定は、戦術設定変更の即時採用の根拠にはしない。</div></div>""",
        "出典: 試合シート「未検証再確認リスト」「結論（試合後）」。"))

    # 13 定量付録
    s.append(slide("13", "定量付録", "時間帯と進入の内訳を記録として置く（目標化しない）",
        "従指標は記録のみ。入口レーン自体は操作対象にしない（T-07卒業後の扱い）。",
        """<div class="cols"><div class="col"><div class="card"><h3>時間帯別の保持率（ノジマ、フレーム比）</h3>""" +
        bar("0〜15分", 44.2, 100, "44.2%", "") +
        bar("15〜30分", 43.6, 100, "43.6%", "") +
        bar("30〜45分", 55.5, 100, "55.5%", "d") +
        bar("45〜60分", 43.9, 100, "43.9%", "") +
        bar("60〜75分", 55.8, 100, "55.8%", "d") +
        bar("75〜90分（延長含む）", 40.3, 100, "40.3%", "") +
        """</div></div><div class="col"><div class="card"><h3>エリア進入と入口（従指標）</h3>
<p>進入33局面中、走って前向きは6局面。入った線別に受け手・保持者が同定できた分は、手前側の線から13/19、側面の線から5/12。</p>
<p>入口レーン別にシュートへつながった割合: ワイド 5/29（17.2%）、中央 2/19（10.5%）、ハーフスペース 2/20（10.0%）。</p>
<p>スコア状態別のノジマの局面: 同点34、ビハインド12、リード64。シュートはリード時13本、ビハインド時2本、同点1本。</p>
</div></div></div>""",
        "出典: 試合シート facts。保持率はpossessionフレーム比で公式値ではない。"))

    # 14 意気込み
    s.append(f"""<section class="slide mot"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick" style="color:#C49363;letter-spacing:4px;font-weight:bold">意気込み</div>
<h2>アウェイで、逆転で、内容でも勝った。この形を次も確かめる。</h2>
<p>浦和に続いて仙台でも、奪ってつないで手前から入る形が得点になった。
次のジェフ戦も現行の形のまま入り、出た現象をまた数えて確かめる。
3連戦の最後を、同じ規律で取りにいく。</p>
</div></section>""")

    return ("<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
            f"<title>仙台戦 マッチレビュー 2029-10-27</title><style>{CSS}</style>"
            "</head><body>" + "\n".join(s) + "</body></html>")


SCRIPT = """# 仙台戦 試合後台本（2029-10-27 マイナビ仙台レディース戦、アウェイ、リーグ）

プレゼン（postmatch-presentation.pdf、14枚）と対の文章版。数値の正は試合シート
（match-sheet.md）試合後節と postmatch/postmatch-verification 集計。
時間表示は90分制。スコアで仮説を判定しない。決定C維持。

## 1. 結論
保持と到達は作れた（ファイナルサード到達68対49、xG 1.37対0.174、シュート16対5）。
得点2本はどちらも奪取→セーフティ接続→手前側の線から進入して本人が打った形。
失点はFKのこぼれ球1件のみで、オープンプレーの被シュートは相手5本・被xG0.174に抑えた。

## 2. 試合の事実
スコア 仙台1-2ノジマ。保持率48.2%対51.8%（フレーム比、公式値ではない）。
クロスはノジマ17本（完了2）対仙台6本（完了0）。コーナーは6本ずつ。
得点: 33:30 Viklund（xG0.0575）、40:31 Sasai（xG0.2325）。
失点: 23:58 Salvador（xG0.0123、FKのこぼれ球由来）。

## 3. 得失点場面
- 23:58 失点: 相手FK（23:51、Salvador）のこぼれ球。最初の接触はTsutsui、
  こぼれをEndoが拾い、Salvadorがシュート。検証4の不支持材料の実例（1件のみで全体判定はしない）。
- 33:30 得点: 33:16に右ワイドで奪取し、1本目はセーフティ（Sokolowska）へ接続。
  Viklundが手前側の線から右ポケットへ運んで進入し、本人が2秒以内にシュート。
- 40:31 得点: 40:26に左ハーフスペースで奪取し、1本目はセーフティ（Hazekawa）へ接続。
  Sasaiが走って前向き（速度5.08m/s・向き12.6度）に中央エリアへ進入し、本人が2秒以内にシュート。

## 4. 事前予想との整合
一致: 到達とxGの優位、両AMの内側侵入を閉じたこと（検証2）、仙台の決定率の上振れが出なかったこと、
配置前提（Endo左・Salvador右・Tsujisawa中央、Amano欠場）。
不一致: 主懸念「大外へ追いやられて戻し先を閉じられる」は外れた（検証1）。
失点経路はセットプレーのこぼれ球で、オープンプレーの予想の範囲外だった。
終盤の交代選手の得点という直近の形も出なかった。

## 5. 検証判定（定性検証4つ）
1. 保持: この試合の範囲では「戻し先を閉じられる」形は**不支持**
   （分母: 起点35局面、前向きの内側受け手あり28／前向きなし7、内側へ移行13のうち手前側の線から進入5）。
   起点1回あたりxG 0.0203、シュート局面6/35。A-4どおり「中央が厚い相手での実測」層として記録し、
   9試合平均と混ぜない。T-20は2026-12-12に解決済みで、この1試合では判定し直さない。
2. 非保持: **支持**（分母: Endo／Salvadorのワイド受領7場面で被シュート0・被xG0、
   相手クロス6本で完了0本、中央からの被シュート0/5本）。
3. 攻撃トランジション: セーフティ経由は**支持寄り**（分母: 奪取105局面、セーフティ接続37、
   エリア進入31、30秒以内シュート7本・xG0.969、得点2本ともセーフティ接続のある奪取局面から）。
   Sasaiの右ハーフスペース受領の続きは**保留**（分母4回）。
4. 守備トランジション＋セットプレー: オープンプレーは**支持**
   （分母: ファイナルサード喪失48局面で被シュート0・被xG0、奪い返し23/48）。
   セットプレーのこぼれ球は**不支持材料1件**（相手のファイナルサードのセットプレー7本中1本が失点に接続）。

## 6. 戦術変更の監査
戦術設定変更あり（2026-12-12ユーザー回答で確定）: 相手の退場（57:39頃、仙台 Sato）後に
チームメンタリティを攻撃的へ変更。先制への反応ではなく退場という前提変化への対応として記録する。
変更前（0:00〜57:39）は現行維持の区間として読む。変更後は相手10人＋メンタリティ攻撃的の
条件が重なるため、現行維持で90分通した証拠としては数えない。得点2本は変更前のため影響なし。
Kitahara（35:31）・Sasai（49:00）の交代理由はユーザーの一言待ちで、監査は未完了。

## 7. 仮説立案
新規項目は立てない。Sasai右ハーフスペース受領の分母積み上げと、セットプレーこぼれ球の
回収は既存の定点観測の範囲で追う。「中央が厚い相手での実測」層は、次に3CB＋2DM型の
相手と当たる試合で対照する。保留シートT-02（Sasai不在）は累計76.7分で再開条件150分に未到達。

## 8. 次戦への持ち越し
ジェフ戦（2029-10-31）へ持ち越す負荷: フル出場（96.7分）は Iwasaki, Shimabukuro,
Tsutsui, Hazekawa, Viklund, Otake の6人。Kitaharaは35.5分で交代しており、理由次第で
起用に影響する。ユーザー定性判断は空欄のまま残す（数値で言えない部分はユーザーが正）。

## 9. 意気込み
アウェイで、逆転で、内容でも勝った。奪ってつないで手前から入る形が浦和に続いて
得点になった。次のジェフ戦も現行の形のまま入り、出た現象をまた数えて確かめる。
3連戦の最後を、同じ規律で取りにいく。
"""


if __name__ == "__main__":
    html = build()
    hp = os.path.join(HERE, "postmatch-presentation.html")
    with open(hp, "w", encoding="utf-8") as f:
        f.write(html)
    print("html:", hp, len(html))
    sp = os.path.join(HERE, "postmatch-script.md")
    with open(sp, "w", encoding="utf-8") as f:
        f.write(SCRIPT)
    print("script:", sp, len(SCRIPT))
    from weasyprint import HTML
    out = os.path.join(HERE, "postmatch-presentation.pdf")
    HTML(string=html, base_url=HERE).write_pdf(out)
    print("pdf:", out, os.path.getsize(out))
