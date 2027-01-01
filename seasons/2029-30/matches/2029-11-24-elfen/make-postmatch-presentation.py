#!/usr/bin/env python3
"""エルフェン埼玉戦 試合後プレゼン生成（Q-1442、2027-01-01）。台本 postmatch-script.md の数値のみを使う。実行: ~/workspace/tools/venv/bin/python make-postmatch-presentation.py（WeasyPrint）"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOTAL = 11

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
.navy p { font-size:15.5px; line-height:1.55; margin:8px 0 0; }
.gold { color:#C49363; } .warn { color:#D64541; font-weight:bold; }
table { border-collapse:collapse; width:100%; font-size:16px; background:#fff; }
th { background:#0B2535; color:#EAF0F5; padding:9px 13px; text-align:left; font-size:15px; }
td { border-bottom:1px solid #C6CFDA; padding:9px 13px; line-height:1.5; vertical-align:top; }
.barrow { margin:9px 0; font-size:16px; }
.barrow .lab { display:inline-block; width:252px; vertical-align:middle; white-space:nowrap; }
.barrow .track { display:inline-block; width:200px; height:20px; background:#DCE3EA; vertical-align:middle; }
.barrow .fill { height:20px; background:#8597B2; }
.barrow .fill.g { background:#C49363; } .barrow .fill.d { background:#0B2535; }
.barrow .val { font-weight:bold; color:#0B2535; margin-left:12px; font-size:18px; white-space:nowrap; }
.kpi { text-align:center; }
.kpi .v { font-size:40px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; }
.kpi .k { font-size:14.5px; color:#3D4F5E; line-height:1.45; }
.cover { background:#0B2535; color:#fff; }
.cover .tx { position:absolute; left:60px; bottom:60px; width:1160px; }
.cover .kick { color:#C49363; letter-spacing:4px; font-size:16px; font-weight:bold; }
.cover h2 { font-family:"Noto Serif CJK JP",serif; font-size:46px; margin:10px 0 8px; line-height:1.3; }
.cover .sub { font-size:19px; color:#C9D4E0; line-height:1.6; }
.cover .versus { font-size:64px; font-weight:bold; font-family:"Noto Serif CJK JP",serif; color:#fff; margin-top:36px; line-height:1.25; }
.cover .versus .g { color:#C49363; font-size:40px; }
.verdict { display:inline-block; padding:4px 16px; border-radius:20px; font-weight:bold; font-size:18px;
  background:#0B2535; color:#C49363; }
.verdict.warn { background:#D64541; color:#fff; }
.verdict.hold { background:#8597B2; color:#fff; }
.concl { background:#fff; border:1.5px solid #8597B2; border-radius:12px; padding:14px 20px; margin:0 8px 10px; display:flex; }
.concl .no { font-family:"Noto Serif CJK JP",serif; font-size:30px; font-weight:bold; color:#C49363; padding-right:16px; }
.concl p { font-size:15.5px; line-height:1.5; margin:2px 0; }
.flow { display:flex; align-items:stretch; margin:0 8px; }
.flow .step { flex:1; background:#fff; border:1.5px solid #8597B2; border-radius:12px; padding:16px 18px; }
.flow .step h3 { margin:0 0 6px; color:#0B2535; font-size:19px; font-family:"Noto Serif CJK JP",serif; }
.flow .step p, .flow .step li { font-size:15.5px; line-height:1.55; }
.flow .step ul { margin:0; padding-left:18px; }
.flow .arrow { align-self:center; font-size:30px; font-weight:bold; color:#C49363; padding:0 8px; }
.ph { border:3px dashed #8597B2; border-radius:12px; background:#EDEAE2; color:#3D4F5E;
  padding:30px 28px; margin:0 8px 14px; text-align:center; }
.ph .t { font-size:21px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; margin-bottom:8px; }
.ph p { font-size:15.5px; line-height:1.6; margin:0; }
.chain { background:#fff; border:1.5px solid #8597B2; border-left:9px solid #D64541; border-radius:10px;
  padding:11px 18px; margin:0 8px 9px; }
.chain h3 { margin:0 0 4px; color:#0B2535; font-size:18.5px; font-family:"Noto Serif CJK JP",serif; }
.chain p { font-size:14.5px; line-height:1.45; margin:0; }
.chain .judge { background:#0B2535; color:#EAF0F5; border-radius:8px; padding:7px 13px; font-size:14px; line-height:1.45; margin-top:7px; }
.chain .judge b { color:#C49363; }
.note-corner { position:absolute; bottom:14px; right:44px; font-size:11.5px; color:#8A97A5; }
.fig { padding:0; background:#0B2535; }
.fig img { width:1280px; height:720px; display:block; }
"""


def figslide(img):
    return f'<section class="slide fig"><img src="{img}"></section>'


def slide(n, kicker, title, lead, body, src):
    return (f'<section class="slide"><div class="bar">{kicker}<span class="n">{n} / {TOTAL}</span></div>'
            f'<h1>{title}</h1><p class="lead">{lead}</p><div class="body">{body}</div>'
            f'<div class="src">{src}</div></section>')


def bar2(lab, val, maxv, shown, cls=""):
    w = round(170 * val / maxv) if maxv else 0
    return (f'<div class="barrow"><span class="lab" style="width:170px">{lab}</span>'
            f'<span class="track" style="width:170px"><div class="fill {cls}" style="width:{w}px"></div></span>'
            f'<span class="val">{shown}</span></div>')


def card(h, inner):
    return f'<div class="col"><div class="card"><h3>{h}</h3>{inner}</div></div>'


def kpi(v, k):
    return f'<div class="col"><div class="card kpi"><div class="v">{v}</div><div class="k">{k}</div></div></div>'



def dots(players, color):
    out = []
    for x, y, name in players:
        out.append(f'<circle cx="{x}" cy="{y}" r="2.3" fill="{color}" stroke="#fff" stroke-width="0.5"/>'
                   f'<text x="{x}" y="{y + 5.2}" font-size="3.1" text-anchor="middle" fill="#16232C">{name}</text>')
    return "".join(out)



def build():
    slides = []

    # 1 表紙
    slides.append(f"""<section class="slide cover"><div class="tx">
<div class="kick">POSTMATCH — WEリーグ第11節 2029-11-24・アウェイ</div>
<div class="versus">ちふれASエルフェン埼玉 <span class="g">0 - 3</span> ノジマステラ</div>
<h2>プレスでなく、陣地と交代で勝った試合</h2>
<div class="sub">得点: 18分 Sasai／74分 PK（Shinbori または Kamogawa）／90分 残る交代選手<br>2連敗を止めて4位・勝点21。首位INACとの差は6点、ベレーザとの差は3点に縮まった。</div>
</div></section>""")

    # 2 結論3行
    body = """<div class="navy"><div class="big">勝因は「ハイプレスが効いた」ではない。陣地と前進で上回り、交代の質で締めた試合</div>
<p>検証ポイントは V1支持／V5反証 が両極。判定の詳細は5枚目と台本に置く。数値は公式スタッツ（セーブ抽出）が正、fmlens導出は照合済みの項目のみ併記した。</p></div>
<div class="cols">
<div class="col"><div class="card"><h3>1. 陣地の勝利</h3><p>ファイナルサードのパス 155対91、プログレッシブパス 55対39。相手の保持率54%でも、相手は前に進めず決定機0件。</p></div></div>
<div class="col"><div class="card"><h3>2. 交代の質</h3><p>相手は Higuchi（52分）・Yamamoto（58分）と spine を自ら下げ、最大の警戒対象 Novak はベンチ外。ノジマは交代2人が得点した。</p></div></div>
<div class="col"><div class="card"><h3>3. 正直な反証</h3><p>相手のパス成功率87.4%は今季平均（86.1%）を下回らなかった。「プレスで壊した」という説明はこの試合では成り立たない。</p></div></div>
</div>"""
    slides.append(slide(2, "CONCLUSION — 結論", "結論3行", "理由の詳細は台本0節。ここでは試合の読みだけを置く。", body,
                        "出典: セーブ抽出の公式スタッツ（2029-11-24試合後セーブ）／台本 postmatch-script.md"))

    # 3 得点経過とKPI
    body = """<div class="cols">
""" + kpi("0-3", "スコア（アウェイ）<br>今季リーグ2度目の3得点") + kpi("1.92", "ノジマ xG（公式）<br>うちPK 0.845、非PK 1.076") + kpi("0", "相手の決定機（公式）<br>相手xGは0.626") + kpi("2点", "交代選手の得点<br>Shinbori・Kamogawa") + """
</div>
<table style="margin-top:14px"><tr><th>時刻</th><th>得点</th><th>形</th></tr>
<tr><td>17:43</td><td>Sasai（評価7.7・チーム最高）</td><td>オープンプレー（xG 0.035、fmlens導出）</td></tr>
<tr><td>73:44</td><td>Shinbori または Kamogawa（同定未了）</td><td>PK（xG 0.845。総xGと非PK xGの差分と一致）</td></tr>
<tr><td>89:44</td><td>上記の残る1人</td><td>オープンプレー（xG 0.039、fmlens導出）</td></tr></table>
<p style="margin:12px 8px 0;font-size:15.5px">アシストの記録は Viklund の1つのみ。先制点は細い決定機から生まれており、「決定機の量」で勝った試合ではない。</p>"""
    slides.append(slide(3, "FACTS — 試合の事実", "得点経過", "先制、PKで追加、交代選手が締め。流れとしては理想的なアウェイの勝ち方だった。", body,
                        "出典: fmlens得点イベント（時刻・xG）＋セーブ抽出の選手スタッツ（得点者）。PKのキッカーは同定未了"))

    # 4 公式スタッツ
    body = """<table><tr><th>項目</th><th>エルフェン（H）</th><th>ノジマ（A）</th><th>読み</th></tr>
<tr><td>保持率</td><td>54%</td><td>46%</td><td>持たれたが、進ませていない</td></tr>
<tr><td>シュート／枠内</td><td>7／2</td><td>15／5</td><td>量で2倍以上</td></tr>
<tr><td>xG</td><td>0.626</td><td>1.921</td><td>非PKでも 0.626 対 1.076</td></tr>
<tr><td>パス成功率</td><td>87.4%（485/555）</td><td>87.3%（419/480）</td><td>相手の配球は崩れていない（V5）</td></tr>
<tr><td>ファイナルサードのパス</td><td>91</td><td>155</td><td>陣地の差が最も大きい項目</td></tr>
<tr><td>プログレッシブパス</td><td>39</td><td>55</td><td>前進の量でも上回る</td></tr>
<tr><td>クロス（成功/試行）</td><td>2/13</td><td>5/38</td><td>ノジマの完了率は13.2%と高くない</td></tr>
<tr><td>空中戦 試行／勝利</td><td>19／11</td><td>19／8</td><td>競り合い自体は相手が上（想定どおり）</td></tr>
<tr><td>コーナー</td><td>5</td><td>9</td><td>セットプレーの本数でも圧倒</td></tr></table>"""
    slides.append(slide(4, "STATS — 公式スタッツ", "数字の並びが示す試合", "保持率だけ見ると互角に見えるが、前進と陣地の数字は一方的にノジマへ寄っている。", body,
                        "出典: セーブ抽出の公式チームスタッツ。シュート本数とxGはfmlens導出とも完全一致を確認済み"))

    # 5 検証ポイント判定
    body = """<table><tr><th style="width:7%">#</th><th style="width:30%">問い</th><th style="width:14%">判定</th><th>理由</th></tr>
<tr><td>V1</td><td>相手の攻撃量は平均の範囲か</td><td><b>支持</b></td><td>シュート7本・xG 0.626（条件: 7本以下・0.8以下）。決定機0件</td></tr>
<tr><td>V2</td><td>クロスの種別で完了率に差が出るか</td><td><b>支持</b></td><td>高 0/17本（0%）に対し、低 2/6本（33.3%）・カットバック 3/11本（27.3%）。届いた5本は全て低いボール。オープンプレー限定では p=0.12 と不確かさは大きい（台本2節）</td></tr>
<tr><td>V3</td><td>Higuchi を封じられるか</td><td><b>判定不能</b></td><td>ロスト数が位置データ欠落で数えられない。事実として52分で交代・パス成功率90%・決定機関与なし</td></tr>
<tr><td>V4</td><td>相手の決定機はセットプレーに寄るか</td><td><b>判定不能</b></td><td>決定機の由来の切り分けができない。警戒した形での決定機は無かった</td></tr>
<tr><td>V5</td><td>プレスは相手のビルドアップを壊したか</td><td><b>反証</b></td><td>相手のパス成功率87.4%は今季平均86.1%を下回らなかった</td></tr>
<tr><td>V6</td><td>TI-07（GK配球の指定）は適用されているか</td><td><b>判別不能</b></td><td>配球先の同定材料なし。Iwasaki のパスは14/19。ゲーム内設定の確認が別途必要</td></tr></table>
<p style="margin:12px 8px 0;font-size:15.5px">判定不能が多いのは、今回のfmlens記録に選手位置データが無かったため（次ページ）。測れないものは測れないと書くのが、この台本の約束。</p>"""
    slides.append(slide(5, "VERIFICATION — 検証ポイント", "判定は試合前の物差しのまま", "支持と反証ははっきり書き、測れないものは理由つきで判定不能に置く。", body,
                        "台本2節。物差しは試合前台本9節で固定したもの"))

    # 6 陣地と前進
    body = """<div class="cols"><div class="col" style="flex:1.2"><div class="card"><h3>前進の量（公式）</h3>
""" + bar2("ファイナルサードのパス（ノジマ）", 155, 160, "155", "g") + bar2("同（エルフェン）", 91, 160, "91", "") + bar2("プログレッシブパス（ノジマ）", 55, 160, "55", "g") + bar2("同（エルフェン）", 39, 160, "39", "") + bar2("ファイナルサード到達局面（ノジマ）", 79, 160, "79（fmlens導出）", "g") + bar2("同（エルフェン）", 60, 160, "60（fmlens導出）", "") + """
</div></div>
<div class="col"><div class="card"><h3>読み</h3><ul>
<li>相手は自陣では回せたが、ノジマの陣地では回せなかった</li>
<li>ノジマの保持率46%は「持たせた」のではなく「持つ場所を選んだ」結果として読める</li>
<li>ただし決定機は1件のみ。陣地を取った分を決定機の量へ変えることが次の課題</li></ul></div></div></div>"""
    slides.append(slide(6, "TERRITORY — 陣地と前進", "この試合の勝因の本体", "プレス成功の数字ではなく、相手を自陣側に押し戻し続けたことがスコアの土台になった。", body,
                        "出典: セーブ抽出の公式スタッツ／fmlens導出（到達局面）"))

    # 7 ベンチの質
    body = """<div class="cols">
<div class="col"><div class="card"><h3>ノジマの交代</h3><ul>
<li>64分: Shinbori（→得点）・Hamada を投入</li>
<li>67分: Kamogawa（→得点）・M. Nakao を投入</li>
<li>82分: Hemmi を投入し、Sasai と交代</li>
<li>交代5枠を使い切り、うち2人が得点。評価も Shinbori 7.6・Kamogawa 7.0</li></ul></div></div>
<div class="col"><div class="card"><h3>エルフェンの交代</h3><ul>
<li>最大の警戒対象 Novak はベンチ外（出場なし）</li>
<li>52分: Higuchi と Vasović を同時に下げる</li>
<li>58分: Yamamoto を下げる</li>
<li>spine を下げた後に失点を重ね、反撃の形は作れなかった</li></ul></div></div>
</div>
<p style="margin:14px 8px 0;font-size:16px;line-height:1.6">試合前の想定との最大の差は Novak の不在だった。前提が崩れたときの試合運び（先制して、交代で締める）は、結果として最も良い形になった。</p>"""
    slides.append(slide(7, "BENCH — ベンチの質", "交代で決まった試合", "相手は前提が崩れ、ノジマは交代が得点に直結した。", body,
                        "出典: セーブ抽出の選手スタッツ（出場分・交代時刻・得点・評価）"))

    # 8 相手の答え合わせ
    body = """<table><tr><th style="width:34%">試合前の見立て</th><th style="width:14%">結果</th><th>実測</th></tr>
<tr><td>攻撃量はリーグ最少クラス</td><td><b>的中</b></td><td>シュート7本・xG 0.626・決定機0件（V1支持）</td></tr>
<tr><td>空中戦とクリアで競る</td><td><b>的中</b></td><td>ヘディング勝利 11対8。ただし試合の決め手にはならなかった</td></tr>
<tr><td>得点は Novak へ一点集中</td><td><b>前提崩れ</b></td><td>Novak はベンチ外。警戒の置き先そのものが消えた</td></tr>
<tr><td>供給は Yamamoto と Higuchi</td><td><b>的中（無力化）</b></td><td>Yamamoto 58分・Higuchi 52分で交代。ともに無得点</td></tr>
<tr><td>ビルドアップはリーグ最低の精度</td><td><b>外れ</b></td><td>パス成功率87.4%は今季平均以上（V5反証）</td></tr>
<tr><td>布陣は3-5-2</td><td><b>概ね一致</b></td><td>読み取れた配置は推定と矛盾しない（3人のスタッツ行が読めず完全確定はできていない）</td></tr></table>"""
    slides.append(slide(8, "ANSWER CHECK — 相手の答え合わせ", "見立ての当たり外れ", "当たったものと外れたものを分けて記録する。外れた理由は次の対戦の材料になる。", body,
                        "台本4節。試合前台本（scouting-script.md）の見立てとの照合"))

    # 9 失敗連鎖の答え合わせ
    body = """<div class="cols">
<div class="col"><div class="card"><h3>起きなかった連鎖</h3><ul>
<li>連鎖1（クロスを弾かれ続けて焦れ、カウンターで先制される）: 18分に先制したため不成立</li>
<li>連鎖3（終盤のセットプレーで均衡が破れる）: リードして終えたため不成立</li></ul></div></div>
<div class="col"><div class="card"><h3>半分起きた連鎖</h3><ul>
<li>連鎖2（Higuchi に時間を与え、相手のペースになる）: パス成功率と保持率の面では相手に時間があった</li>
<li>ただし「相手のペース＝少ない決定機の競り合い」にはならず、決定機0件で終わった。連鎖の後半は不成立</li></ul>
<p><b>学び:</b> 相手にボールを持たれること自体は、相手が前進できない形なら敗因にならない。「持たれる恐怖」と「進まれる恐怖」は分けて見る。</p></div></div>
</div>"""
    slides.append(slide(9, "FAILURE CHAINS — 失敗要因の答え合わせ", "想定した負け筋は、どれも完成しなかった", "ルチルの事前の失敗要因検討（試合前台本8節）との照合。", body,
                        "台本5節"))

    # 10 データの留保
    body = """<div class="card" style="margin:0 8px"><h3>今回のfmlens記録には、選手の位置データが入っていなかった</h3>
<ul>
<li>記録ファイルは旧形式（アーカイブ2.13）で、全フレームで選手位置が0件。イベントとボールの軌跡だけが記録されていた</li>
<li>そのため、平均位置図・ボロノイ・受領位置・レストディフェンス等の位置依存の分析と、局面クリップの生成が今回はできない（復元もできない）</li>
<li>集計できたのは、イベント・ボール由来の基本量（シュート・xG・クロス本数・到達局面など）と、セーブ抽出の公式スタッツ。シュート本数とxGは公式と完全一致しており、使った数値の裏づけは取れている</li>
<li>INAC戦の記録は新形式（2.18）で位置データがあった。今回だけ旧形式だった原因は、こちらでは特定できない</li></ul>
<p>次回の録画前に、FMMatchLens の版と記録設定を確認してもらえると、同じ欠落を防げる。</p></div>"""
    slides.append(slide(10, "DATA NOTE — データの留保", "測れなかったもの、正直に書く", "判定不能が3件ある理由はこれ。数値を推測で埋めることはしていない。", body,
                        "記録の状態: フレーム23,589、イベント1,767件。位置データの欠落は postmatch-verification.md の「測れない分」にも明記"))

    # 11 次戦と申し送り
    body = """<div class="cols">
<div class="col"><div class="card"><h3>次戦</h3><p style="font-size:19px"><b>2029-12-15 クラシエカップ ノックアウト</b><br>ジェフ千葉レディース（アウェイ）</p>
<p>リーグの次戦は冬の中断明け、2030-02-09 長野（アウェイ）。カップはリーグ2位（千葉3位）と勝点差4の相手で、リーグフェーズでノジマが2位・千葉がその下という構図の続きになる。</p></div></div>
<div class="col"><div class="card"><h3>申し送り</h3><ul>
<li>V2（クロスの種別）は判定確定（支持）。台本2節に数値と留保を追記済み</li>
<li>V6（TI-07）はゲーム内のGK配球設定の確認が取れたら判定する</li>
<li>Otake のシュート累計など蓄積項目は、この試合の分を台帳へ反映する</li>
<li>今回の局面クリップは生成できない（位置データ欠落のため）。IAアップロードも対象なし</li></ul></div></div>
</div>"""
    slides.append(slide(11, "NEXT — 次戦と申し送り", "次はカップの千葉戦", "リーグは中断へ。判定の残りはV6（TI-07）のみで、ゲーム内設定の確認待ち。", body,
                        "日程はセーブ抽出のフィクスチャ記録による"))

    html = "<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'><style>" + CSS + "</style></head><body>" + "".join(slides) + "</body></html>"
    out_html = os.path.join(HERE, "postmatch-presentation.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote", out_html, len(html))

    out_pdf = os.path.join(HERE, "postmatch-presentation.pdf")
    try:
        from weasyprint import HTML
        HTML(filename=out_html).write_pdf(out_pdf)
        print("wrote", out_pdf, os.path.getsize(out_pdf))
    except ImportError:
        print("weasyprint not importable; run with ~/workspace/tools/venv/bin/python to also write the PDF")


if __name__ == "__main__":
    build()
