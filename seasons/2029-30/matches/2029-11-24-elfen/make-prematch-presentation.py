#!/usr/bin/env python3
"""エルフェン埼玉戦 試合前プレゼン生成（Q-1441、2027-01-01）。台本 scouting-script.md の数値のみを使う。デザイン言語はINAC戦 make-prematch-presentation.py のCSS系を踏襲。実行: ~/workspace/tools/venv/bin/python make-prematch-presentation.py（WeasyPrint）"""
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
<div class="kick">PREMATCH SCOUTING — WEリーグ 2029-11-24・アウェイ</div>
<div class="versus">ちふれASエルフェン埼玉 <span class="g">vs</span> ノジマステラ</div>
<h2>作れない相手に、押し込み続ける90分を</h2>
<div class="sub">相手は守備と空中戦で競るチーム。攻撃の量はリーグ最少クラス。<br>ノジマは2連敗からの再出発。判定はスコアでなく、検証ポイントの数値で行う。</div>
</div></section>""")

    # 2 結論3行
    body = """<div class="navy"><div class="big">結論は3つ。①相手は「守って競る」チームで、作れる量はリーグ最少クラス　②警戒は量でなく一点集中（Novak）　③ノジマの勝ち筋は保持とクロスの持続戦</div>
<p>数値は全て台本（scouting-script.md）の実記録に基づく。設定提案は未採用の仮説として分離し、最終決定は監督に委ねる。</p></div>
<div class="cols">
<div class="col"><div class="card"><h3>1. 相手の正体</h3><p>シュート6.37本（12/12位）・xG 0.69（11/12位）と攻撃量は最少クラス。一方で空中戦試行25.8本・クリア16.55本はどちらもリーグ1位。守って競り合う型が徹底している。</p></div></div>
<div class="col"><div class="card"><h3>2. 警戒の置き方</h3><p>チーム9得点のうち Novak が4得点（xG 2.71）。供給は Yamamoto（xA 1.43）とDM Higuchi（3アシスト）に集中。3人への供給路が焦点になる。</p></div></div>
<div class="col"><div class="card"><h3>3. ノジマの勝ち筋</h3><p>相手のパス成功率は86.1％でリーグ最低。ハイプレスが最も効く条件が揃う。押し込んで弾き返されたボールの二次攻撃まで、持続戦で上回る。</p></div></div>
</div>"""
    slides.append(slide(2, "CONCLUSION — 結論", "結論3行", "理由の詳細は台本0節。ここでは試合の見取り図だけを置く。", body,
                        "出典: 各チームのデータ（エルフェン、リーグ10試合）／エルフェンチームシート（第10節終了時点）"))

    # 3 相手の現在地
    body = """<div class="cols">
""" + kpi("9位", "リーグ順位（第10節終了）<br>2勝3分5敗・勝点9") + kpi("9", "チーム得点（10試合）<br>失点は13") + kpi("0勝", "クラシエカップ6試合<br>3分3敗（ノジマは2位・勝点14）") + kpi("1-1", "直近試合: ベレーザ戦（H）<br>首位と引き分け") + """
</div>
<table style="margin-top:14px"><tr><th>直近のリーグ戦</th><th>結果</th><th>読みどころ</th></tr>
<tr><td>浦和（A）／新潟（H）／仙台（H）</td><td>1-1分／2-1勝／1-1分</td><td>競り合いで勝ち点を拾う</td></tr>
<tr><td>セレッソ（A）／INAC（A）</td><td>0-1敗／2-4敗</td><td>上位には競り負けるが、INAC戦は2得点</td></tr>
<tr><td>ベレーザ（H）</td><td>1-1分</td><td>首位相手に守って競る型の最新実例</td></tr></table>
<p style="margin:14px 8px 0;font-size:16px;line-height:1.6">ノジマは4位（6勝0分4敗・勝点18）でリーグ2連敗中。首位（ベレーザ・INACの24点）との差は6点。</p>"""
    slides.append(slide(3, "OPPONENT — 相手の現在地", "下位だが、崩れない", "順位は9位。しかし失点13は順位の割に少なく、「大敗しない」ことがこのチームの土台になっている。", body,
                        "出典: エルフェンチームシート§1・§5（セーブ抽出、第10節終了時点。公式順位表と完全一致を確認済み）。カップ順位はPK戦の扱いにより逆算できないため結果のみ示す"))

    # 4 前回対戦
    body = """<div class="cols">
<div class="col"><div class="card"><h3>2029-10-07 クラシエカップ（ノジマH）</h3><p style="font-size:26px;font-weight:bold;color:#0B2535">ノジマ 1 - 0 エルフェン</p>
<p>エルフェンは3-5-2。自陣サード起点が66.3％と最も深い位置から始める一方、深い起点からのファイナルサード到達率は47.6％と対象チーム中最も高かった。「深く守って運び出す」側面がある。</p></div></div>
<div class="col"><div class="card"><h3>割引の明記</h3><ul>
<li>大会はカップ。GKはカップ用の Nawa で、リーグの Schuldt（900分フル出場）とは配球傾向が違う</li>
<li>約7週間が経ち、リーグのCBは Umezaki（788分）が Tsuge（300分）より主軸になっている</li>
<li>数値は1試合の機械推定。確からしさは一段低く置く</li></ul></div></div>
</div>
<p style="margin:14px 8px 0;font-size:16px;line-height:1.6">前回対戦でエルフェンが許した被クロス完了率は <b>29.5％（13/44本）</b>。同試合のノジマの被完了率は7.7％だった。クロスの質で差が出る可能性を示す1試合分の材料として扱う。</p>"""
    slides.append(slide(4, "LAST MEETING — 前回対戦", "前回は1-0。ただし条件は違う", "カップ戦・相手GKも別。勝った事実より、形の手がかりとして使う。", body,
                        "出典: fmlens推定シート tactics-chifure-elfen-estimate.md（2029-10-07の1試合、機械推定）／チームシート§5"))

    # 5 保持（エルフェンの攻撃）
    body = """<div class="cols"><div class="col" style="flex:1.2"><div class="card"><h3>量を作れない（1試合平均／リーグ順位）</h3>
""" + bar2("シュート", 6.37, 12, "6.37本（12/12位）", "d") + bar2("xG", 0.69, 1.6, "0.69（11/12位）", "d") + bar2("キーパス", 6.68, 12, "6.68本（12/12位）", "d") + bar2("クロス成功", 1.23, 4, "1.23本（12/12位）", "d") + bar2("パス成功率", 86.1, 100, "86.1％（12/12位）", "d") + """
<p>枠内率50.0％（3/12位）と xG/シュート0.108（6/12位）は悪くない。「打つ数は少ないが、場面は選んでいる」。</p></div></div>
<div class="col"><div class="card"><h3>起点と進み方</h3><ul>
<li>起点は深い（自陣サード起点66.3％、前回対戦）</li>
<li>パス成功率はリーグ最低で、保持の精度は高くない</li>
<li>進み方は中央寄り。サイドのクロスは成功率7.0％（12/12位）と機能していない</li>
<li>終端は Novak（シュート20本・xG 2.71）に集中</li></ul>
<p><b>ノジマへの含意:</b> ハイプレスが最も効く条件。ただし外された1本で到達される到達率47.6％が裏側にある。ローラインの備えは崩さない。</p></div></div></div>"""
    slides.append(slide(5, "IN POSSESSION — 相手の保持", "深くから運ぶが、量は出ない", "起点の深さと到達率の高さが同居する。プレスで潰すか、外されて運ばれるかの二択が続く。", body,
                        "出典: 各チームのデータ（エルフェン）／fmlens推定シート（2029-10-07、1試合の機械推定）"))

    # 6 非保持（エルフェンの守備）
    body = """<div class="cols"><div class="col" style="flex:1.2"><div class="card"><h3>守りの実績（1試合平均／リーグ順位）</h3>
""" + bar2("空中戦 試行", 25.8, 30, "25.8本（1/12位）", "g") + bar2("クリア", 16.55, 20, "16.55本（1/12位）", "g") + bar2("タックル成功", 13.06, 16, "13.06本（3/12位）", "g") + bar2("プレス試行", 54.79, 60, "54.79本（4/12位）", "") + bar2("プレス成功率", 19.7, 30, "19.7％（11/12位）", "d") + """
<p>失点は1.34本/試合（5/12位）。順位9位の割に失点は多くない。</p></div></div>
<div class="col"><div class="card"><h3>形と穴</h3><ul>
<li>守備ラインは低い（最終ライン中央値 -23.1、前回対戦）</li>
<li>寄せの回数は多いが奪い切れない（プレス成功率11位）</li>
<li>判断力12/12位・運動量12/12位の弱さが、終盤の集中に出る可能性（能力値からの仮説）</li>
<li>ボックス内は空中戦とクリアで守る</li></ul>
<p><b>ノジマへの含意:</b> 勝ち筋は持続戦。弾き返されたボールの二次攻撃を続ける設計が本体になる。</p></div></div></div>"""
    slides.append(slide(6, "OUT OF POSSESSION — 相手の守備", "低いブロック、強い空中戦", "崩し切るより、押し込み続けて相手の判断と集中を削る試合になる。", body,
                        "出典: 各チームのデータ（エルフェン）／fmlens推定シート（2029-10-07）"))

    # 7 噛み合わせ模式図
    nojima = [(10, 34, "Iwasaki"), (22, 10, "Nagao"), (16, 26, "Tsutsui"), (16, 42, "Sokolowska"), (22, 58, "Shimabukuro"),
              (32, 34, "Barreiros"), (42, 24, "Hazekawa"), (52, 40, "Sasai"), (58, 12, "Viklund"), (58, 56, "Tomoe"), (72, 34, "Otake")]
    elfen = [(101, 34, "Schuldt"), (88, 20, "Vasović"), (86, 34, "Miaki"), (88, 48, "Umezaki"), (80, 8, "Sakuma"), (80, 60, "Mitani"),
             (76, 34, "Higuchi"), (72, 24, "Briggs"), (72, 44, "Ota"), (62, 27, "Novak"), (62, 41, "Yamamoto")]
    svg = ('<svg viewBox="0 0 105 68" style="width:100%;background:#2E7D4F;border-radius:8px">'
           '<rect x="0.5" y="0.5" width="104" height="67" fill="none" stroke="#ffffff" stroke-width="0.4"/>'
           '<line x1="52.5" y1="0" x2="52.5" y2="68" stroke="#ffffff" stroke-width="0.4"/>'
           '<circle cx="52.5" cy="34" r="9.15" fill="none" stroke="#ffffff" stroke-width="0.4"/>'
           '<rect x="0" y="13.84" width="16.5" height="40.32" fill="none" stroke="#ffffff" stroke-width="0.4"/>'
           '<rect x="88.5" y="13.84" width="16.5" height="40.32" fill="none" stroke="#ffffff" stroke-width="0.4"/>'
           + dots(nojima, "#0B2535") + dots(elfen, "#C0392B") + '</svg>')
    body = f"""<div class="card" style="margin:0 8px"><h3>保持の噛み合わせ（模式図）</h3><div style="width:600px;margin:0 auto">{svg}</div>
<p style="font-size:14.5px;color:#3D4F5E;margin:8px 0 0">紺＝ノジマ（左→右へ攻める保持時の形。Kitahara 欠場のため左SBは Nagao）、赤＝エルフェン（3-5-2の守備ブロック、予想スタメン）。実測の位置データではなく、布陣の噛み合わせを示す模式図。エルフェンの左WBは Mitani／Briggs の判別に資料間の食い違いがあり、確定は先発発表による。</p></div>"""
    slides.append(slide(7, "MATCHUP MAP — 噛み合わせ", "3-5-2のブロックに、どう入るか", "相手の中央は Higuchi の前の管理が焦点。サイドではWBの背後が空きやすい形になる。", body,
                        "模式図: 台本3節の予想布陣に基づく。ノジマの形は2029-10-24時点の戦術画面の記録"))

    # 8 キープレイヤー
    body = """<div class="cols">
<div class="col"><div class="card"><h3>Kaila Novak（ST）</h3><p><b>4得点</b>（チーム最多）／シュート20本・枠内9本／xG 2.71／714分</p><p>チームの終端。供給が集中する先であり、彼女のシュート数を抑えることが相手の攻撃量そのものを抑えることに等しい。</p></div></div>
<div class="col"><div class="card"><h3>Yuina Yamamoto（ST）</h3><p><b>2得点3アシスト</b>／xA 1.43（チーム最高）／キーパス11本／760分</p><p>作る側と決める側の両用。Novak だけを見ていると、こちらから決められる。</p></div></div>
<div class="col"><div class="card"><h3>Rinka Higuchi（DM）</h3><p><b>3アシスト</b>／シュート11本・枠内7本／882分／平均評価6.88</p><p>配球の起点と飛び出し。前回対戦ではロスト12回（機械推定）と、起点であると同時に揺れどころ。セットプレー担当の検出もある。</p></div></div>
</div>"""
    slides.append(slide(8, "KEY PLAYERS — 警戒すべき3人", "決める人、作る人、起点", "得点の構造はこの3人に集約される。供給路を断つことが対策の本体。", body,
                        "出典: エルフェンチームシート§3（セーブ抽出、2029-11-24時点、WEリーグ10試合）"))

    # 9 マッチアップ
    body = """<div class="cols">
<div class="col"><div class="card"><h3>局面1: ノジマのクロス 対 空中戦の守備</h3>
<p>相手は空中戦試行・クリアがリーグ1位で、クロスを正面から競る強さがある。一方、前回対戦の被クロス完了率は29.5％と高かった。</p>
<p><b>読み:</b> 差が出るのはクロスの質。相手CBが競る前に決まる形（低いクロス、カットバック）へ寄せる価値がある。逆方向では、相手のクロス成功率は7.0％でリーグ最低。ノジマの「クロスを止める」指示にとって最も条件の良い相手になる。</p></div></div>
<div class="col"><div class="card"><h3>局面2: ノジマのハイプレス 対 ビルドアップ</h3>
<p>相手のパス成功率86.1％はリーグ最低。Higuchi と両CBの配球に圧力を掛け続ければ、相手陣内での攻撃開始が増える。</p>
<p><b>読み:</b> 条件はノジマ優位。ただし深い起点からの到達率47.6％が高い相手でもあり、「奪うプレス」と「外された時のローライン」はセットで扱う。</p></div></div>
</div>"""
    slides.append(slide(9, "MATCHUPS — マッチアップ2局面", "クロスの質と、プレスの持続", "どちらも「量」ではなく「質と続けること」で差がつく局面。", body,
                        "根拠: 台本5節。各チームのデータと前回対戦の機械推定に基づく"))

    # 10 設定提案
    body = """<table><tr><th style="width:16%">区分</th><th style="width:34%">提案（未採用の仮説）</th><th>根拠と判定材料</th></tr>
<tr><td>保持</td><td>クロスは高いボール一辺倒にせず、低いクロスとカットバックの比率を上げる</td><td>相手は空中戦が最強クラスだが被クロス完了率は高かった。試合後は種別ごとの完了率で判定（V2）</td></tr>
<tr><td>非保持</td><td>ハイプレス現行維持。Higuchi への常時厳しくマークを徹底（現行の相手指示の範囲内）</td><td>相手のパス成功率はリーグ最低、Higuchi は起点かつロストが多い。試合後は彼女のロスト数と相手陣内での奪取回数で判定（V3・V5）</td></tr>
<tr><td>非保持</td><td>セットプレー守備で Higuchi の飛び出しを担当つきで見る</td><td>DMながら枠内シュート7本。試合後はセットプレー由来の被決定機で判定（V4）</td></tr>
<tr><td>個人指示</td><td>Novak の担当を最終ラインで固定し、Yamamoto 側の供給をサイドの戻りで消す</td><td>決める人と作る人の分担が明確。試合後は両者のシュート・キーパス数で判定（V1・V3）</td></tr></table>
<p style="margin:12px 8px 0;font-size:15.5px">いずれも最終決定は監督。現行維持も理由つきで成立する。</p>"""
    slides.append(slide(10, "PROPOSALS — 設定提案", "提案は仮説、決定は監督", "根拠と、試合後に何で判定するかをセットで置く。", body,
                        "台本7節。ノジマの現行戦術（ハイプレス＋ローライン等）は決定済み事項として扱い、提案と分離した"))

    # 11 検証ポイント＋意気込み
    body = """<table><tr><th style="width:8%">#</th><th style="width:38%">問い</th><th>支持条件（試合前に固定）</th></tr>
<tr><td>V1</td><td>相手の攻撃量は今季平均の範囲か</td><td>シュート7本以下 かつ xG 0.8以下</td></tr>
<tr><td>V2</td><td>クロスの種別で完了率に差が出るか</td><td>低いクロス／カットバックの完了率が高いクロスを上回る</td></tr>
<tr><td>V3</td><td>Higuchi を封じられるか</td><td>彼女のロスト複数回 かつ 枠内シュート0</td></tr>
<tr><td>V4</td><td>相手の決定機はセットプレーに寄るか</td><td>決定機の半分以上がセットプレー由来なら警戒どおり</td></tr>
<tr><td>V5</td><td>プレスは相手のビルドアップを壊したか</td><td>相手のパス成功率が86％未満 かつ 相手陣内での奪取が複数回</td></tr>
<tr><td>V6</td><td>TI-07（GK配球の指定）は適用されているか</td><td>適用あり／なし／判別不能の3値で、戦術の良否と分けて記録</td></tr></table>
<div class="navy" style="margin-top:16px"><div class="big">「2連敗の後は、内容で取り戻す試合にしよう。相手は競り合いに強いが、作れる量は少ない。自分たちの保持とクロスを信じて押し込み続け、決めるべき場面で決め切る。勝ち点3を持ち帰ろう」</div></div>"""
    slides.append(slide(11, "VERIFICATION — 検証ポイントと意気込み", "判定はスコアでなく、数値で", "物差しは試合前に固定した。試合後はこの表のとおりに判定する。", body,
                        "台本9節・14節。V3はルチルの独立判定（結論を見せない）で再判定する"))

    html = "<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'><style>" + CSS + "</style></head><body>" + "".join(slides) + "</body></html>"
    out_html = os.path.join(HERE, "prematch-presentation.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote", out_html, len(html))

    out_pdf = os.path.join(HERE, "prematch-presentation.pdf")
    try:
        from weasyprint import HTML
        HTML(filename=out_html).write_pdf(out_pdf)
        print("wrote", out_pdf, os.path.getsize(out_pdf))
    except ImportError:
        print("weasyprint not importable; run with ~/workspace/tools/venv/bin/python to also write the PDF")


if __name__ == "__main__":
    build()
