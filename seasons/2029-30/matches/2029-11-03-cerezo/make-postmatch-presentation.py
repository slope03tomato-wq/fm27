#!/usr/bin/env python3
"""セレッソ戦（2029-11-03）試合後プレゼン生成。

正本は postmatch-script.md。構成は templates/postmatch-presentation-template.md
（総17枚 = 固定11 + 検証4 + 提案2）。噛み合わせ図は replay JSON の実測
フレームから作った postmatch-visuals/ の2枚（予想図ではない）。
補足動画はクリップ未生成のため作らず、選定リストを留保として明記する。
HTMLを書き、WeasyPrintでPDF化する。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COVER = "media-generation-cover-illustration-cerezo-0-01c93a4a-efeb-4330-a745-0d6421b6e4b3.webp"
TOTAL = 17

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
.ok { color:#1E7B34; font-weight:bold; }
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
.barrow .lab { display:inline-block; width:170px; vertical-align:middle; }
.barrow .track { display:inline-block; width:220px; height:20px; background:#DCE3EA; vertical-align:middle; }
.barrow .fill { height:20px; background:#8597B2; }
.barrow .fill.g { background:#C49363; } .barrow .fill.d { background:#0B2535; }
.barrow .val { font-weight:bold; color:#0B2535; margin-left:12px; font-size:18px; }
.kpi { text-align:center; }
.kpi .v { font-size:40px; font-weight:bold; color:#0B2535; font-family:"Noto Serif CJK JP",serif; }
.kpi .k { font-size:14.5px; color:#3D4F5E; line-height:1.45; }
.fig img { width:1280px; height:720px; }
.figcap { position:absolute; left:0; bottom:0; width:1280px; background:rgba(11,37,53,0.92);
  color:#EAF0F5; padding:14px 44px; font-size:16.5px; line-height:1.55; }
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
.verdict { display:inline-block; padding:4px 16px; border-radius:20px; font-weight:bold;
  font-size:19px; color:#fff; }
.v-ng { background:#D64541; } .v-ok { background:#1E7B34; } .v-na { background:#6B7C8C; }
.v-mid { background:#C49363; }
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
<div class="tx"><div class="kick">試合後レポート　2029-11-03　WEリーグ　ホーム</div>
<h2>ノジマは2-0でセレッソを下した。決めたのは交代で出た2人だった</h2>
<div class="sub">1．ノジマは2-0で勝ち、2点とも交代選手（M. Nakao 50:15、Kamogawa 64:27）が決めた。<br>
2．Hurtréのクロスは入口で落とせた（V2 支持）。Takawaは内側こそ消えたがボックス到達が残った（V1 反証）。<br>
3．奪った直後の前進は形になった（V4 到達率78.4%）。V3は物差しの前提崩れで判定不能。</div></div></section>""")

    # 2 結論3行
    s.append(slide("02", "結論", "勝ち点3は、ベンチを含めた全員の形で取った",
        "無失点で抑え、交代選手2人が決めた。検証4件の判定は、支持1・反証1・どちらでもない1・判定不能1。",
        """<div class="navy"><div class="big">1. 2点とも交代で入った選手が決めた（M. Nakao 50:15／Kamogawa 64:27）。<br>
2. 両ワイドへの対処は左右で分かれた: Hurtréは消えた（V2 支持）、Takawaはボックス到達が残った（V1 反証）。<br>
3. 奪った直後の前進は形になった（V4）。V3は物差しの前提崩れで判定不能 — 直してから測り直す。</div></div>
<div class="cols">""" +
        kpi("2-0", "スコア<br>シュート ノジマ14本／セレッソ10本") +
        kpi("53.5%", "支配率（フレーム比）<br>ノジマが握って進めた") +
        kpi("0", "失点<br>セレッソのシュートは10本") +
        kpi("3件", "セレッソが高い位置で奪った場面<br>実測ではこれだけだった") + "</div>",
        "出典: 検証記録（postmatch/postmatch-verification.md）。数値の正本は postmatch-verification.json。台本§1。"))

    # 3 現象サマリー
    s.append(slide("03", "試合の現象", "前半は0-0、ハーフタイムの2枚替えから試合が動いた",
        "ノジマはハーフタイムに Kiryu・M. Nakao を入れ、その M. Nakao が先制。セレッソの反撃は56分以降の交代選手に固まったが、無失点で閉じた。",
        """<table class="fixed"><tr><th style="width:16%">時刻</th><th style="width:30%">出来事</th><th>内容</th></tr>
<tr><td>前半</td><td><b>0-0</b></td><td>ノジマが握る（保持セグメント77件）。セレッソはブロックで受け、決定機は少ない</td></tr>
<tr class="hl"><td>50:15</td><td><b>1-0 M. Nakao</b></td><td>ハーフタイムに交代で入った M. Nakao の得点</td></tr>
<tr><td>56:07〜</td><td>セレッソの交代</td><td>Tamura・Tago（56:07）、Wada（61:37）。セレッソのシュート10本中6本は交代選手</td></tr>
<tr class="hl"><td>64:27</td><td><b>2-0 Kamogawa</b></td><td>60:26に交代で入った Kamogawa の追加点</td></tr>
<tr><td>終盤</td><td><b>無失点で終了</b></td><td>Takawa は63.8分で退き、セレッソの得点は生まれなかった</td></tr></table>
<p style="font-size:15.5px;margin-top:12px">先発は両チームとも試合前の前提どおり（セレッソは Ebert を含む予想の11人、ノジマは左SB Nagao）。前提崩れは起きなかった。</p>""",
        "出典: replay JSON の得点イベント・交代の初出場フレーム。時間は90分制換算。台本§2。"))

    # 4 保持（実況図）
    s.append(f"""<section class="slide fig"><img src="postmatch-visuals/matchup-possession-actual.png">
<div class="figcap"><b>保持（実況）</b>: 1P 21:27〜22:26 の保持セグメント（59.5秒）から取った実測配置（全22人）。
ノジマが握る時間帯、セレッソは 4-4-2 のブロックを敷いて受けた。保持セグメントは全77件・1,323秒。<span style="float:right">4 / {TOTAL}</span></div></section>""")

    # 5 非保持（実況図）
    s.append(f"""<section class="slide fig"><img src="postmatch-visuals/matchup-block-actual.png">
<div class="figcap"><b>非保持（実況）</b>: 2P 38:07〜38:56 の非保持セグメント（49.2秒）から取った実測配置（全22人）。
ノジマのブロックはコンパクトに保たれ、セレッソのシュートは試合全体で10本・無得点に抑えた。非保持セグメントは全65件・929秒。<span style="float:right">5 / {TOTAL}</span></div></section>""")

    # 6 攻撃トランジション
    s.append(slide("06", "局面3: 攻撃トランジション", "奪った直後、ノジマはミドルサードを越えられた",
        "攻撃トランジション74件のうち、ミドルサード到達以上は58件（78.4%）。保持へ移行したのは42件（56.8%）だった（詳細は検証V4）。",
        """<div class="cols"><div class="col"><div class="card"><h3>起点（物理方向）</h3>""" +
        bar("ディフェンシブ", 36, 74, "36件") + bar("ミドル", 33, 74, "33件", "g") +
        bar("ファイナル", 5, 74, "5件", "d") +
        """<p>低い位置の奪回が中心でも、前へ運べていた。</p></div></div>""" +
        card("終わり方", """<ul><li>保持へ移行 42件（56.8%）</li><li>7秒以内に再喪失 15件（20.3%）</li><li>セットプレーへ 15件（20.3%）</li></ul>
<p>2点とも交代選手の得点で、奪ってからの速さだけが得点経路ではないことも示した。</p>""") + "</div>",
        "出典: 検証記録 §5（V4）。起点は期間ごとの実測の攻撃方向で読み直した物理方向。台本§2。"))

    # 7 守備トランジション
    s.append(slide("07", "局面4: 守備トランジション", "高い位置で奪われた場面は、実測で3件しかなかった",
        "セレッソの攻撃トランジションは84件。起点は低い位置に寄っており（ディフェンシブ56件／ミドル25件／ファイナル3件）、3件のファイナル起点は全てボックス到達したが得点にはつながらなかった。",
        """<div class="cols"><div class="col"><div class="card"><h3>セレッソの起点（物理方向）</h3>""" +
        bar("ディフェンシブ", 56, 84, "56件") + bar("ミドル", 25, 84, "25件", "g") +
        bar("ファイナル", 3, 84, "3件", "d") +
        """<p>ファイナル起点は 1P 02:09、1P 09:38、1P 36:36 の3件のみ。</p></div></div>""" +
        card("ノジマの対応", """<ul><li>ファイナルサードでの安い喪失そのものが少なかった</li><li>3件ともボックス到達を許したが、シュートの質までは作らせず無失点</li><li>セレッソのシュート10本のうち6本は56分以降の交代選手から</li></ul>""") + "</div>",
        "出典: 検証記録 §4（V3 の独立判定）。固定手順のゾーン読みとの差はスライド11に置く。台本§2。"))

    # 8 予想との整合
    s.append(slide("08", "事前の予想との整合", "結論2行は半分、1行は当たり寄り、1行は判定不能",
        "試合前の結論3行（台本§0）と、検証の判定で照合した。スコアでは判定しない（試合前の宣言どおり）。",
        """<table class="fixed"><tr><th style="width:44%">試合前の結論</th><th style="width:14%">照合</th><th>理由</th></tr>
<tr><td>1. セレッソは高い位置で奪ったときだけ深くなる</td><td><b>判定不能</b></td><td>物差しの前提崩れ（V3）。高い位置の奪回は実測3件のみで無失点。方向は否定されなかったが裏付けは失われた</td></tr>
<tr><td>2. 得点源は両ワイド、対面を個別に消す</td><td><b>半分</b></td><td>Hurtré側は消えた（V2 支持）。Takawa側は内側が消えてもボックス到達が残った（V1 反証）</td></tr>
<tr><td>3. 即時奪回に来ない、奪った直後に前へ</td><td><b>当たり寄り</b></td><td>V4: 到達率78.4%・保持への移行56.8%。再喪失20.3%が条件を1件差で外した</td></tr>
<tr><td>前提: Ebert は先発（本線）</td><td><b>当たり</b></td><td>予想どおりの11人で、Ebert はフル出場した</td></tr></table>""",
        "出典: 試合前台本 §0・§1、検証記録 §2〜§5。判定の記録は較正台帳へ登録済み。台本§3。"))

    # 9 V1
    s.append(slide("09", "検証結果 V1", "Takawa の内側は消えたが、ボックス到達は残った",
        "問い: Takawa が右ワイド／右ハーフスペースで受けた局面で、内側へ運ぶ割合とボックス到達は前回対戦より下がったか。",
        """<p><span class="verdict v-ng">反証</span></p>
<table class="fixed"><tr><th style="width:30%">項目</th><th style="width:22%">今回</th><th style="width:22%">基準値（前回対戦）</th><th>条件</th></tr>
<tr><td>分母（受領局面）</td><td>31件</td><td>46件</td><td>Takawa 出場63.8分（判定可能）</td></tr>
<tr><td>内側進行</td><td><b>1件（3.2%）</b></td><td>4件（8.7%）</td><td>支持には10ポイント以上の低下が必要（実績5.5）</td></tr>
<tr class="hl"><td>ボックス到達</td><td><b>5件</b>（系列全体では18件）</td><td>9件（系列全体20件）</td><td>反証条件「4件以上」に該当</td></tr></table>
<p style="font-size:15.5px;margin-top:10px">ファイナルサードで受けた8件は、系列全体では<b>8件全て</b>がボックス到達まで進んだ。鏡像の Hurtré 側も同じ形（内側2.1%、ボックス到達スペル内5件）。</p>""",
        "出典: 検証記録 §2。ボックス到達は本人の保持スペル内／受領から始まる系列全体の2通りで数え、どちらでも判定は変わらない。台本§4。"))

    # 10 V2
    s.append(slide("10", "検証結果 V2", "Hurtré のクロスは入口で落とせた",
        "問い: Hurtré がファイナルサード左ワイドで保持した局面から、クロス試行とエリア内到達は抑えられたか。",
        """<p><span class="verdict v-ok">支持</span></p>
<table class="fixed"><tr><th style="width:34%">項目</th><th style="width:20%">実測</th><th>条件</th></tr>
<tr><td>分母（FT左ワイド保持局面）</td><td>9件</td><td>Hurtré・Shimabukuro ともフル出場（判定可能）</td></tr>
<tr class="hl2"><td>クロス試行（FT左ワイド起点、オープンプレー）</td><td><b>1本</b></td><td>支持条件 3本以下を満たす</td></tr>
<tr class="hl2"><td>エリア内到達</td><td><b>1件</b></td><td>支持条件 1件以下を満たす</td></tr></table>
<p style="font-size:15.5px;margin-top:10px">Hurtré のオープンプレーのクロスは試合全体でも2本だけだった（セットプレーを含めると5本。キッカーとしての供給は本検証の対象外）。</p>""",
        "出典: 検証記録 §3。クロスは .fmlens イベントで同定し、セットプレー区間内は除外。台本§4。"))

    # 11 V3
    s.append(slide("11", "検証結果 V3", "物差しの前提が崩れていたため、判定不能とする",
        "問い: ファイナルサードで奪ったセレッソがボックスまで到達する割合は、前回対戦の17/21件（81%）から下がったか。",
        """<p><span class="verdict v-na">判定不能（前提崩れ）</span></p>
<table class="fixed"><tr><th style="width:26%">読み方</th><th style="width:24%">今回</th><th style="width:24%">前回対戦</th><th>扱い</th></tr>
<tr><td>固定手順（試合前に置いた機械判定）</td><td>20/27件 = 74.1%</td><td>17/21件 = 81.0%</td><td>閾値だけなら反証側の数値</td></tr>
<tr class="hl"><td>独立判定（物理方向で読み直し）</td><td><b>FT起点 3件のみ</b></td><td><b>FT起点 1件</b></td><td>判定不能条件（10件未満）に該当</td></tr></table>
<p style="font-size:15.5px;margin-top:10px">局面分割ツールのゾーンは攻撃方向を期間で切り替えない固定符号で読むため、両試合とも片方の期間で方向が反転し、基準値81%自体がその癖が作った数値だった。固定手順の74.1%は記録するが、問いを測っていないため<b>反証とは数えない</b>。物差しを直し、両試合を再測してから基準値を置き直す。</p>""",
        "出典: 検証記録 §4。攻撃方向はGK保持位置とゴール位置で実測確定。台本§4・§5。"))

    # 12 V4
    s.append(slide("12", "検証結果 V4", "前へ出る形はできた。再喪失が1件差で条件を外した",
        "問い: ノジマの攻撃トランジションはミドルサード到達以上まで進めたか。",
        """<p><span class="verdict v-mid">どちらでもない（支持寄り）</span></p>
<table class="fixed"><tr><th style="width:34%">項目</th><th style="width:20%">実測</th><th>条件</th></tr>
<tr><td>分母（攻撃トランジション）</td><td>74件</td><td>判定不能条件15件以上を満たす</td></tr>
<tr class="hl2"><td>ミドルサード到達以上</td><td><b>58件（78.4%）</b></td><td>支持条件 60%以上を満たす</td></tr>
<tr class="hl"><td>奪回直後のロスト（7秒以内）</td><td><b>15件（20.3%）</b></td><td>支持条件 20%以下を1件差で満たさない</td></tr>
<tr><td>保持へ移行</td><td>42件（56.8%）</td><td>反証条件（非保持へ戻された50%以上）は不成立</td></tr></table>""",
        "出典: 検証記録 §5。台本§4。"))

    # 13 仮説
    s.append(slide("13", "仮説", "新しい種が1つ、格下げが1つ、定点観測が1つ",
        "検証結果から、次の仮説の扱いを決めた。未解決シートへの進級は行わず、送り先を明記する。",
        """<div class="cols">""" +
        card("新規 → 候補台帳", """<p><b>Takawa はファイナルサードで受けると、その系列が必ずボックスまで進む（今回 8/8件）</b></p>
<p>標本は1試合分で小さい。次回セレッソ戦の検証候補として候補台帳に登録する。</p>""") +
        card("格下げ", """<p><b>「セレッソは高い位置で奪ったときだけ深くなる」</b></p>
<p>根拠にした物差しの前提が崩れたため格下げする。物差しを直して両試合を再測するまで、この形では主張しない。</p>""") +
        card("継続（定点観測）", """<p><b>奪った直後の再喪失 20.3%</b></p>
<p>形の弱みとして次戦以降も同じ定義で数える。Kemelli のロング配球の回収先（セレッソ回収 3/13件）も次回対戦の材料に残す。</p>""") + "</div>",
        "出典: 台本§5。"))

    # 14 提案1
    s.append(slide("14", "戦術提案 1", "Takawa のボックス到達を消す",
        "根拠: 検証V1（反証）。内側進行は消えたが、受領の自由そのものが残り、ファイナルサード受領8件全てがボックス到達につながった。",
        """<table class="fixed"><tr><th style="width:22%">項目</th><th>内容</th></tr>
<tr><td><b>指示</b></td><td>相手指示・MFR: マークを厳しく <b>-（未設定）→ 常に</b>。彼女の登録ポジション AMR 行は既に「常に」のため、次回対戦では表示ポジションを確認し、MFR/AMR の両行を「常に」に揃える</td></tr>
<tr><td><b>発動条件</b></td><td>次回セレッソ戦の開始から</td></tr>
<tr><td><b>期待効果</b></td><td>受領自体の自由を削り、ファイナルサード受領の件数を減らす</td></tr>
<tr><td><b>代償</b></td><td>左SBが引き出され、Ikeda（ドリブル16・加速力15）に裏を使われる</td></tr>
<tr><td><b>採用条件</b></td><td>Takawa が右MF/右AMで先発すること</td></tr>
<tr><td><b>検証指標</b></td><td>次回対戦で V1 と同一定義（分母・ボックス到達）を再測する</td></tr></table>""",
        "出典: 現行設定の正本 current-tactics-settings.md §2-6（MFR 行: マーク -／プレス 常に。AMR 行: マーク 常に）。台本§6。"))

    # 15 提案2
    s.append(slide("15", "戦術提案 2", "Kemelli へのプレスでロングを誘う",
        "根拠: 付録C の実測。Kemelli の40m以上の配球13件のうち、セレッソが回収できたのは3件だけで、10件は受け手のいないボールになった。",
        """<table class="fixed"><tr><th style="width:22%">項目</th><th>内容</th></tr>
<tr><td><b>指示</b></td><td>相手指示・GK: プレス <b>-（未設定）→ 常に</b>（チーム指示「GKからの短い配球=はい」は設定済み）</td></tr>
<tr><td><b>発動条件</b></td><td>次回セレッソ戦で、セレッソが GK から短く繋ぐ場面が続いたとき</td></tr>
<tr><td><b>期待効果</b></td><td>配球を急がせてロングを増やすほど、ノジマの回収につながりやすい（今回の回収先の実測が根拠）</td></tr>
<tr><td><b>代償</b></td><td>Otake/Viklund のプレス走行が増える。Fukuzawa へのロングでは CB の競りが増える</td></tr>
<tr><td><b>採用条件</b></td><td>GK が Kemelli のとき。先行されている時間帯には使わない</td></tr>
<tr><td><b>検証指標</b></td><td>次回対戦で Kemelli のロング配球割合と回収先を同一定義で記録する</td></tr></table>""",
        "出典: 検証記録 §6（付録C）。現行設定は current-tactics-settings.md §2-6（GK 行: プレス -）。台本§6。"))

    # 16 結論の再提示
    s.append(slide("16", "結論の再提示", "勝った試合でこそ、次の課題を正直に数える",
        "結論3行はスライド2と同一。次の試合へ持ち越す判定基準を置く。",
        """<div class="navy"><div class="big">1. 2点とも交代選手が決めた、ベンチを含めた全員の勝利。<br>
2. Hurtré は消えた（V2 支持）。Takawa はボックス到達が残った（V1 反証）。<br>
3. 奪った直後の前進は形になった（V4）。V3 は物差しを直してから測り直す。</div></div>
<div class="cols">""" +
        card("持ち越す判定基準", """<ul><li>V1・V2・V4 は同一定義のまま次回セレッソ戦でも数える</li><li>V3 は物差し（期間ごとの攻撃方向でゾーンを読む）を直し、前回対戦と今回を再測してから基準値を置き直す</li><li>Takawa のファイナルサード受領は候補台帳の種として追う</li></ul>""") +
        card("補足動画（留保）", """<p>選定リストは台本§9に置いた（母集団はシーズン内全試合）。クリップライブラリは生成途上のため、動画そのものは未生成で、生成が揃った時点で連結する。</p>""") + "</div>",
        "出典: 台本§8・§9。"))

    # 17 意気込み
    s.append(f"""<section class="slide mot"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick" style="color:#C49363;letter-spacing:4px;font-size:16px;font-weight:bold">意気込み</div>
<h2>止める人を止め、決める場面で決めた。次も全員で取る</h2>
<p>無失点で抑え、交代で出た2人が決めた。準備した形が、ベンチを含めた全員の力で結果になった試合だ。<br>
ただ、Takawa のボックス到達は残ったし、物差しの間違いも見つかった。勝った試合でこそ、次の課題は正直に数える。<br>
<b>消し切ることと、奪って前へ出ること。次の相手にも、自分たちの形で勝ちにいく。</b></p></div></section>""")

    html = ("<!DOCTYPE html><html lang=\"ja\"><head><meta charset=\"utf-8\">"
            f"<style>{CSS}</style></head><body>" + "\n".join(s) + "</body></html>")
    out_html = os.path.join(HERE, "postmatch-presentation.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print("html:", out_html, len(html))
    from weasyprint import HTML
    out = os.path.join(HERE, "postmatch-presentation.pdf")
    HTML(string=html, base_url=HERE).write_pdf(out)
    print("pdf:", out, os.path.getsize(out))


if __name__ == "__main__":
    build()
