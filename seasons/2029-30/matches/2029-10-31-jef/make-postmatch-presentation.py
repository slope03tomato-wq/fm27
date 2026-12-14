#!/usr/bin/env python3
"""千葉戦 試合後プレゼン生成（ノエル作成、2026-12-15）。
素材: postmatch-verification-record-2026-12-15.md と match-sheet.md 試合後節の確定値のみ。
目的（テンプレ）: 現象まとめ／事前予想との整合／検証成果／仮説立案。末尾は意気込み1枚。
HTML→PDF（WeasyPrint、仙台戦試合後プレゼンと同一CSS系）。あわせて台本 postmatch-script.md を出す。
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
COVER = "media-generation-cover-illustration-jef-0-3677d36b-c8c0-4909-b0d2-cf65ed56159c.webp"
TOTAL = 13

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


def build():
    s = []
    # 1 表紙
    s.append(f"""<section class="slide cover"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick">WE LEAGUE 2029-30　試合後マッチレビュー</div>
<h2>先制して、内容でも譲らなかった。<br>それでも、千葉の2人に決められた。</h2>
<div class="sub">ジェフ千葉レディース戦　2029-10-31　ホーム（リーグ）<br>
得点: 11:56 Viklund　失点: 38:06 Nielsen／80:24 Ogawa　ノジマ 1-2 千葉</div>
</div></section>""")

    # 2 結論＋得点経過
    s.append(slide("2", "結論と得点経過", "ノジマはxGで上回って先制した。負けたのは決定機の質の1本だった",
        "現象のまとめを先に置く。判定はすべて分母つきで、スコアそのものでは判定していない。",
        """<div class="navy"><div class="big">保持は千葉57%でも、ファイナルサード到達はノジマ72対千葉58、xGはノジマ1.326対千葉1.142。<br>
リードした約26分間、千葉のシュートは2本・xG0.055に抑えていた。<br>
それでも同点弾はキープレイヤーNielsen、決勝点はこの試合最大の決定機（xG0.4888）だった。</div></div>
<div class="cols">""" +
        card("当たった読み", "<p>「千葉は後方からつないで握る」は当たった。供給は止まらず、検証1（ハイプレス）は不支持になった。</p>") +
        card("外れた読み", "<p>「先に1点を取った側が極端に有利」は当たらなかった。押し込まれた時間帯はリード中でなく、同点の60〜75分だった。</p>") +
        card("残った宿題", "<p>相手の交代直後の窓と、75分以降の1本。どちらも既存の定点観測の範囲で追い、新規項目は立てない（再判定に進む項目は0件）。</p>") + "</div>",
        "出典: 試合シート「事前に予測していた試合展開だったか」「検証判定」。数値は postmatch-verification 集計（.fmlens全フレーム、欠け0）。"))

    # 3 試合の事実
    s.append(slide("3", "試合の事実", "ノジマはシュート数で負け、到達とxGで勝った",
        "持たれる試合でも、相手ゴールへ運んだ回数はノジマが多かった。",
        """<div class="cols">""" +
        kpi("1 - 2", "スコア（ノジマ - 千葉）<br>ホーム敗戦") +
        kpi("1.33 - 1.14", "xG（ノジマ - 千葉）<br>シュート単位で帰属") +
        kpi("8 - 12", "シュート（ノジマ - 千葉）") +
        kpi("72 - 58", "ファイナルサード到達局面<br>（ノジマ - 千葉）") + "</div>" +
        """<div style="height:16px"></div><div class="cols"><div class="col"><div class="card"><h3>攻めの量（ノジマ）</h3>""" +
        bar("ファイナルサード到達", 72, 72, "72局面", "d") +
        bar("クロス", 20, 72, "20本（完了4）", "") +
        bar("コーナー", 6, 72, "6本", "g") +
        """</div></div><div class="col"><div class="card"><h3>相手の量（千葉）</h3>""" +
        bar("ファイナルサード到達", 58, 72, "58局面", "d") +
        bar("クロス", 15, 72, "15本（完了3）", "") +
        bar("コーナー", 1, 72, "1本", "g") +
        """</div></div></div>
<p style="font-size:15px;color:#3D4F5E;margin-top:12px">保持率はノジマ43.0%対千葉57.0%（フレーム比、公式値ではない）。時間帯別では同点の60〜75分にノジマ34.4%まで落ちたのが、この試合で最も押し込まれた区間だった。</p>""",
        "出典: 試合シート facts（FORMAT.md第9節の定義版、xGはシュート単位帰属、セットプレーは区間方式で除外）。"))

    # 4 得失点の流れ
    s.append(slide("4", "得失点の流れ", "先制は奪取の形から。同点と逆転は、千葉のキープレイヤー2人が決めた",
        "3得点ともオープンプレー。失点2本はどちらも、止めるべき選手に最大の場面が渡った。",
        """<div class="tl">
<div class="ev"><span class="t">11:56 得点 1-0</span>　Viklund。11:44に右ワイドで奪い、セーフティのSokolowskaへつないで11:55に進入、本人が打った（xG0.1441）。検証4の「奪取の1本目」の形そのもの。</div>
<div class="ev"><span class="t">38:06 失点 1-1</span>　Nielsen。試合前にキープレイヤーとして置いた選手の同点弾（xG0.3009）。リード中の千葉のシュートはこの前まで2本・xG0.055だった。</div>
<div class="ev"><span class="t">62:14 千葉の2枚替え</span>　Ochiai→Nedu、Kojima→Kokubo。直後5分は千葉の8局面中6局面がファイナルサード到達。同点のまま押し込まれる時間帯の起点になった。</div>
<div class="ev"><span class="t">80:24 失点 1-2</span>　Ogawa。79:52開始の局面から。エリア到達時の人数は千葉3対ノジマ3＋GKで、人数合わせ自体は取れていたが、この試合最大の決定機（xG0.4888）を決められた。</div>
</div>
<div class="navy"><div class="big">負けたのは「押し込まれ続けたから」ではない。リードは守れていたのに、決めるべき2人に、決めるべき場面が来た。</div></div>""",
        "出典: 試合シート facts・「事前に予測していた試合展開だったか」。時刻は90分制。"))

    # 5 現象のまとめ
    s.append(slide("5", "現象のまとめ", "千葉は握り続け、ノジマはサイドを止めた。勝敗を分けたのは中央の決定機1本",
        "4局面で起きたことを、検証の判定とは分けて並べる。",
        """<div class="cols">""" +
        card("非保持", "<p>ハイプレスは千葉の後方に届かなかった。CBのHasuwa／Onumaは自陣で47回／48回受け、最寄りのノジマ選手までの距離の中央値は11.6m／12.5m。Murphyは53回受け続けた。</p>") +
        card("保持", "<p>Sasaiの受け方は時間帯で変わった。開始10分はファイナルサード受領0回、ワイド化の後は14回、後半は12回でも前向きが減った。</p>") + "</div>" +
        """<div style="height:14px"></div><div class="cols">""" +
        card("サイドの守備", "<p>Lekvenのクロスは9本で完了1本。Kojimaのクロスは0本で、左SBのNagaoが6場面中4場面で最寄りだった。Kitahara不在の左で恐れた形は出なかった。</p>") +
        card("トランジションと終盤", "<p>奪取97局面の1本目はセーフティ接続43（44%）で、先制点もこの形。一方で75分以降は千葉17局面でエリア到達4、最後の1本が決勝点になった。</p>") + "</div>",
        "出典: 検証記録 postmatch-verification-record-2026-12-15.md 第1・2節。"))

    # 6 予想との整合
    s.append(slide("6", "事前予想との整合", "「千葉は握る」は当たった。「先行した側が有利」は外れた",
        "試合前に置いた予想（台本§7）と、実際に起きたことを並べる。",
        """<table class="fixed"><tr><th style="width:24%">予想</th><th style="width:38%">当たった点</th><th>外れた点</th></tr>
<tr><td><b>千葉は後方からつないで握る</b></td>
<td>保持57.0%。検証1のとおり供給は止まらず、千葉の自陣開始61局面の44%がファイナルサードまで到達した。</td>
<td>—</td></tr>
<tr><td><b>ロースコアの我慢比べ</b></td>
<td>合計xG2.47と決定機の総量は多くなかった。</td>
<td>3得点はいずれも中程度のxGのシュートが決まり、スコアは1-2と動いた。我慢比べのままでは終わらなかった。</td></tr>
<tr><td><b>先に1点を取った側が極端に有利</b></td>
<td>—</td>
<td>先制しながら逆転負け。リード中の被シュートは2本・xG0.055に抑えていたのに、Nielsenの同点弾と試合最大の決定機を許した。</td></tr>
<tr><td><b>終盤は交代で形が動く</b></td>
<td>千葉の62:14の2枚替えが押し込まれる時間帯の起点になり、74:05の交代後の最初の侵入（76:02）の次の波で決勝点が生まれた。</td>
<td>押し込まれる時間帯はリード中でなく同点の60〜75分に来た。焦点の置き場所がずれていた。</td></tr></table>
<p style="font-size:15px;color:#3D4F5E;margin-top:12px">「先制を許した場合は現行維持で90分通す」の分岐は、80:24までビハインドが無く試されなかった。勝敗そのものでは予想を判定していない。</p>""",
        "出典: 試合シート「事前に予測していた試合展開だったか」（台本§7との照合）。"))

    # 7 検証1
    s.append(slide("7", "検証成果 1/4: 非保持（ハイプレス）", "ノジマのハイプレスは千葉の後方に届かず、Murphyは受け続けた",
        "検証1: ハイプレスが千葉の後方（Shimizu・CB・2DM）に届き、千葉がロングボールか横パスへ追いやられたか。",
        """<p><span class="verdict warn">判定: 不支持</span>　分母は千葉の自陣サード開始局面61局面。</p>
<div class="cols"><div class="col"><div class="card"><h3>千葉の自陣開始61局面の結末</h3>""" +
        bar("ファイナルサード到達", 27, 61, "27局面（44%）", "d") +
        bar("ミドルサード到達", 25, 61, "25局面", "") +
        bar("ロング終了／自陣で停滞", 9, 61, "9局面（15%）", "g") +
        """</div></div><div class="col"><div class="card"><h3>読み</h3>
<p>追いやれたのは15%だけ。ShimizuのGK配球40本は30m未満が27本で、短い配球を防ぐ指示は機能しなかった。</p>
<p>Murphyは53回受領し、前向きは23回。試合前の読みの中心（後方供給を止められるか）で、はっきり負けた項目だった。</p>
<p>開始〜10分の千葉の自陣開始4局面は、全てファイナルサード到達だった。</p>
</div></div></div>""",
        "出典: 試合シート 検証1（v1）。誰が寄せたかは最寄り相手距離の代理量まで。"))

    # 8 検証2
    s.append(slide("8", "検証成果 2/4: 保持（Sasai）", "Sasaiの受領は区間で分かれた。開始10分は0回、ワイド化の後に増え、後半は前向きが減った",
        "検証2: Sasaiが千葉の2DMの間で前を向いて受けられたか。試合中の変更の3区間で分けて見る。",
        """<p><span class="verdict hold">判定: 区間で分かれる</span>　分母はSasaiのファイナルサード受領26回（全受領46回）。</p>
<div class="cols"><div class="col"><div class="card"><h3>区間別のファイナルサード受領</h3>""" +
        bar("開始〜10分", 0, 14, "0回（不支持）", "d") +
        bar("10分〜ハーフタイム", 14, 14, "14回・前向き7回（支持寄り）", "g") +
        bar("ハーフタイム以降", 12, 14, "12回・前向き3回（弱い支持）", "") +
        """</div></div><div class="col"><div class="card"><h3>読み</h3>
<p>開始10分の0回は、ユーザーが「Sasaiへのマークが厳しい」と感じて変更した区間と一致する。</p>
<p>右ハーフスペースでの受領は全試合5回にとどまり、受領の多くは右ワイドと中央だった。後半は中央受領6回で、経路を閉じられたら中央へ移る動きは確認できた。</p>
<p>入口時点でSasaiが右ハーフスペースにいた局面は0/72（入口の1点測定の留保つき。局面内で受けたのは19/72局面）。</p>
</div></div></div>""",
        "出典: 試合シート 検証2（v2）。変更の正確な分秒は .fmlens で確定できないため、区間は期間と10分の境界で近似。"))

    # 9 検証3
    s.append(slide("9", "検証成果 3/4: 非保持（サイドの1対1）", "左のKojimaはクロス0本に抑えた。Lekvenのクロスも完了は1本だけ",
        "検証3: Lekvenが大外で受けた後、内側へ入る経路を閉じられたか。左サイドではKojimaのクロスを上げる前に寄せられたか。",
        """<p><span class="verdict">判定: 支持寄り</span>　分母は対象2名のワイド受領29場面。</p>
<div class="cols"><div class="col"><div class="card"><h3>ワイド受領29場面の結末</h3>""" +
        bar("内側で保持し直された", 11, 29, "11場面", "") +
        bar("大外のままクロス", 9, 29, "9場面", "g") +
        bar("その他", 9, 29, "9場面", "d") +
        bar("Kojimaのクロス", 0, 29, "0本（試合全体）", "d") +
        """</div></div><div class="col"><div class="card"><h3>読み</h3>
<p>Lekvenは内側で保持し直された場面が7/23あり、経路を完全に閉じたわけではない。それでもクロス9本は完了1本、窓内の被シュートは2本・xG0.164にとどまった。</p>
<p>Kojima側は、ワイド受領6場面中4場面でNagaoが最寄り守備者。ルチルの事前検死④（Kitahara不在でKojimaの供給が増える）の恐れた結果は出ず、反証条件の側に倒れた。</p>
</div></div></div>""",
        "出典: 試合シート 検証3（v3）。誰が閉じたかは最寄り守備者の代理量まで。"))

    # 10 検証4
    s.append(slide("10", "検証成果 4/4: 攻撃トランジション＋終盤", "奪取の1本目は機能した。75分以降の1本だけが止められなかった",
        "検証4: 奪った直後の1本目が前向きの受け手へ繋がったか。75分以降、エリア内の人数合わせと交代直後の最初の侵入を見逃さなかったか。",
        """<p><span class="verdict">判定: 1本目は支持寄り</span>　<span class="verdict warn">75分以降は不利</span></p>
<div class="cols"><div class="col"><div class="card"><h3>奪取97局面の1本目</h3>""" +
        bar("セーフティへ繋げた", 43, 97, "43局面（44%）", "d") +
        bar("1本目なし", 23, 97, "23局面", "") +
        bar("通らなかった", 9, 97, "9局面", "") +
        bar("30秒以内シュート", 4, 97, "4本・xG0.583", "g") +
        """</div></div><div class="col"><div class="card"><h3>終盤と走り込み</h3>
<p>75分以降は千葉17局面でエリア到達4回。人数合わせ（決勝点の場面は千葉3対ノジマ3＋GK）は取れていたが、侵入とシュートは止められなかった。</p>
<p>Viklundの走り込み: 味方のクロス13本のうち、蹴った時点で既にエリア内10本、外からエリア左へ入った3本（指示後は11:07・33:16）、入らなかった0本。対象行動は起きたが、本人のシュートは0本だった。</p>
</div></div></div>""",
        "出典: 試合シート 検証4（v4）。"))

    # 11 試合中の変更
    s.append(slide("11", "試合中の変更とその効き", "10分のワイド化はSasaiの受領を戻した。変更後の区間は現行維持の証拠に数えない",
        "変更はユーザーの試合中の判断として、理由とともに記録する（仙台戦と同じ流儀）。",
        """<table class="fixed"><tr><th style="width:20%">時刻</th><th style="width:34%">変更</th><th>効き（検証で見えたこと）</th></tr>
<tr><td><b>開始10分ごろ</b></td><td>ワイドに開く設定へ変更。Viklundに「クロスが来たらエリア左へ走り込む」指示を追加（理由: Sasaiへのマークが厳しい）</td>
<td>Sasaiのファイナルサード受領は、この区間0回→次の区間14回（前向き7回）へ増えた。Viklundの走り込みも指示後の2場面（11:07・33:16）で発生した。ただし本人のシュートは0本で、得点には直結しなかった。</td></tr>
<tr><td><b>ハーフタイム</b></td><td>Sasaiへの指示を戻し、チーム指示で幅をやや広くへ調整</td>
<td>後半のSasai受領は12回続いたが前向きは3回に減った（弱い支持）。ユーザーの後半目標「押し込んで互角以上の局面を作る」に対し、最も押し込まれたのは同点の60〜75分（保持率34.4%）で、起点は自軍の変更でなく千葉の62:14の交代だった。</td></tr></table>
<div style="height:14px"></div>
<div class="navy"><div class="big">交代（ノジマ）: 52:52 Kamogawa、59:23 Kiryu・Nakao、70:18 Hamada・Shinbori。変更後（開始10分以降）の区間は、現行戦術維持の証拠としては数えない。</div></div>""",
        "出典: 試合シート「試合中の変更」「検証判定」。変更の確定記録は2026-12-15のユーザー連絡による。"))

    # 12 仮説・次へ向けて
    s.append(slide("12", "仮説立案と次戦への持ち越し", "新規項目は立てない。交代直後の窓と、Kitahara不在の間の形を積み上げる",
        "この試合から生まれた問いは、既存の枠組みと定点観測の中で追えるものだけだった。",
        """<div class="cols">""" +
        card("仮説として積む", "<ul><li>相手の交代直後5分は侵入が増える（この試合は62:14直後に8局面中6局面が到達）。F-13の定点観測の材料として、次戦以降も交代直後の窓を分けて数える</li><li>「先行の有利さ」は相手の決定力で変わる。リード中の被シュート2本・xG0.055でも負けた事実を、スコア状態の層の材料として残す</li><li>Sasaiの受領は幅の設定と区間で動く。1試合の材料として、セレッソ戦でも区間別の同種集計を積む</li></ul>") +
        card("セレッソ戦（11-3）への持ち越し", "<ul><li>フル出場（94分）は Iwasaki、Sokolowska、Tsutsui、Nagao、Sasai、Otake の6人。Sasaiは走行距離チーム最長クラスで、負荷の確認が要る</li><li>Kitaharaは手首の骨折で復帰まで5〜8週間。左SBはNagaoが基本線で、T-12（GK配球）はこの試合で30〜40m帯が0本だった材料を持つ。段階4のルチル独立判定が次工程</li><li>順位は2位（勝点15）。首位ベレーザとは勝点2差で、ホームのセレッソ戦が次の節目</li></ul>") + "</div>" +
        """<div style="height:14px"></div><div class="navy"><div class="big">決定Cは維持する。この試合の判定は、戦術設定変更の即時採用の根拠にはしない。</div></div>""",
        "出典: 試合シート「未解決項目への再判定の要否」「取り込みで判明した事実」。再判定に進む項目は0件。"))

    # 13 意気込み
    s.append(f"""<section class="slide mot"><img class="bg" src="{COVER}"><div class="shade"></div>
<div class="tx"><div class="kick" style="color:#C49363;letter-spacing:4px;font-weight:bold">意気込み</div>
<h2>内容は負けていない。だからこそ、次の1本を取る。</h2>
<p>先制して、到達でもxGでも上回った試合を落とした悔しさは残る。
でも、サイドを止め、奪ってつなぐ形はこの試合でも出た。
次のセレッソ戦も現行の形のまま入り、交代直後の窓と終盤の1本を、今度は自分たちのものにする。</p>
</div></section>""")

    return ("<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'>"
            f"<title>千葉戦 マッチレビュー 2029-10-31</title><style>{CSS}</style>"
            "</head><body>" + "\n".join(s) + "</body></html>")


SCRIPT = """# 千葉戦 試合後台本（2029-10-31 ジェフ千葉レディース戦、ホーム、リーグ）

プレゼン（postmatch-presentation.pdf、13枚）と対の文章版。数値の正は検証記録
（postmatch-verification-record-2026-12-15.md）と試合シート（match-sheet.md）試合後節。
時間表示は90分制。スコアで仮説を判定しない。決定C維持。

## 1. 結論
ノジマ 1-2 千葉（逆転負け）。保持は千葉57.0%でも、ファイナルサード到達は
ノジマ72対千葉58、xGはノジマ1.326（シュート8本）対千葉1.142（12本）。
リードした約26分間、千葉のシュートは2本・xG0.055に抑えていた。それでも
同点弾はキープレイヤーNielsen（38:06、xG0.3009）、決勝点はこの試合最大の
決定機（80:24 Ogawa、xG0.4888）だった。

## 2. 試合の事実
スコア ノジマ1-2千葉。保持率43.0%対57.0%（フレーム比、公式値ではない）。
クロスはノジマ20本（完了4）対千葉15本（完了3）。コーナーはノジマ6本対千葉1本。
時間帯別のノジマ保持率は、同点の60〜75分に34.4%まで落ちたのが最も押し込まれた区間。
実スタメンは予想どおりで左SBはNagao（Kitaharaは手首の骨折で欠場）。
ノジマの交代: 52:52 Hazekawa→Kamogawa、59:23 Shimabukuro→Kiryu・Barreiros→Nakao、
70:18 Tomoe→Hamada・Viklund→Shinbori。
千葉の交代: 62:14 Ochiai→Nedu・Kojima→Kokubo、74:05 Shiragaki→Onishi・
Lekven→Morcillo、84:30 Nielsen→Vélez。

## 3. 得失点場面
- 11:56 得点: 11:44に右ワイドで奪取し、1本目はセーフティ（Sokolowska）へ接続。
  11:55に進入し、Viklund本人がシュート（xG0.1441）。3得点ともオープンプレー。
- 38:06 失点: Nielsenの同点弾（xG0.3009）。リード中の千葉のシュートは
  この前まで2本（26:49 xG0.047、33:38 xG0.0082）だけだった。
- 80:24 失点: Ogawaの逆転弾（xG0.4888）。79:52開始の局面から。エリア到達時の
  人数は千葉3対ノジマ3＋GKで、人数合わせ自体は取れていた。

## 4. 事前予想との整合（台本§7）
一致: 「千葉は後方からつないで握る」（保持57.0%、供給は止まらなかった）。
「終盤は交代で形が動く」（62:14の2枚替えが押し込まれる時間帯の起点、
74:05の交代後の最初の侵入76:02の次の波で決勝点）。
半分: 「ロースコアの我慢比べ」（合計xG2.47で決定機は多くないが、3得点が決まった）。
不一致: 「先に1点を取った側が極端に有利」は当たらなかった。押し込まれた時間帯は
リード中でなく同点の60〜75分（保持率34.4%）で、焦点の置き場所がずれていた。
「先制を許した場合は現行維持で90分通す」の分岐は、80:24までビハインドが無く
試されなかった。勝敗そのものでは予想を判定しない。

## 5. 検証判定（定性検証4つ、台本§8の文言が正）
1. 非保持（ハイプレスとMurphy）: **不支持**（分母: 千葉の自陣サード開始61局面。
   ファイナルサード到達27（44%）・ミドルサード到達25、ロングボールで終了と
   自陣で停滞は合わせて9/61（15%）。CBの自陣受領はHasuwa 47回・Onuma 48回、
   最寄りのノジマ選手までの距離の中央値11.6m／12.5m。ShimizuのGK配球40本は
   30m未満27本。Murphyは53回受領・前向き23回）。
2. 保持（Sasai）: **区間で分かれる**（分母: ファイナルサード受領26回／全受領46回。
   開始〜10分は0回で不支持＝ユーザーの「マークが厳しい」の感触と一致。
   10分〜ハーフタイムは14回・前向き7回で支持寄り。ハーフタイム以降は12回・
   前向き3回で弱い支持、中央への移行は中央受領6回で確認。右ハーフスペース受領は
   全試合5回。入口時点でSasaiが右ハーフスペースにいた局面は0/72＝入口の1点測定の
   留保つき、局面内で受けたのは19/72局面）。
3. 非保持（サイドの1対1）: **支持寄り**（分母: 対象2名のワイド受領29場面＝
   大外のままクロス9、内側で保持し直された11、その他9。Lekvenのクロス9本は
   完了1本、窓内の被シュートは二重数えを除き2本・xG0.164。Kojimaのクロスは
   試合全体で0本、ワイド受領6場面中4場面でNagaoが最寄り守備者。ルチル事前検死④の
   恐れた結果は出ず、反証条件の側に倒れた）。
4. 攻撃トランジション＋終盤: **分割**（1本目は支持寄り＝分母は奪取97局面:
   セーフティ接続43（44%）、1本目なし23、通らなかった9、セーフティ条件を
   満たさない22。30秒以内のシュート4本・xG0.583、先制点はこの形。
   75分以降は不利＝千葉17局面でファイナルサード到達5・エリア到達4、被シュート
   1本が決勝点。62:14の2枚替え直後5分は8局面中6局面がファイナルサード到達）。
   Viklundの走り込み: 味方のオープンプレークロス13本のうち、蹴った時点で既に
   エリア内10本、外からエリア左へ入った3本（0:16は指示前、11:07・33:16は指示後）、
   入らなかった0本。対象行動は起きたが、本人のシュートは0本。

## 6. 試合中の変更の監査
戦術設定変更あり（2026-12-15ユーザーの試合中連絡で確定）:
開始10分ごろに2件（ワイドに開く設定／Viklundへクロス時にエリア左へ走り込む指示。
理由はSasaiへのマークが厳しいため）、ハーフタイムに2件（Sasaiへの指示を戻す／
チーム指示で幅をやや広く）。
効き: Sasaiのファイナルサード受領は変更前の区間0回→変更後の区間14回へ増えた。
Viklundの走り込みは指示後の2場面で発生したが、得点には直結しなかった。
後半のユーザーの目標（押し込んで互角以上の局面を作る）に対し、最も押し込まれた
のは同点の60〜75分で、起点は千葉の62:14の交代だった。
扱い: 変更後（開始10分以降）の区間は現行戦術維持の証拠として数えない。
変更の正確な分秒は .fmlens では確定できないため、検証2の区間は期間と10分の
境界で近似した。

## 7. 仮説立案
新規項目は立てない。再判定に進む未解決項目は0件で、この試合の分は定点観測・
材料の追加にとどまる。
- 相手の交代直後の窓: 62:14直後5分の到達増を、F-13の定点観測の材料として
  次戦以降も交代直後の窓を分けて数える。
- 先行の有利さと相手の決定力: リード中の被シュート2本・xG0.055でも負けた事実を、
  スコア状態の層（F-14はビハインド16局面が増えて累計115/200、未達）の材料として残す。
- Sasaiの受領と幅の設定: 1試合の材料として、セレッソ戦でも区間別の同種集計を積む。
- T-12（GK配球）: この試合はKitahara不在でノジマの30〜40m帯が0本だった。
  段階3（材料そろえ）まで実施済みで、段階4のルチル独立判定が必須の次工程。

## 8. 次戦への持ち越し
セレッソ戦（2029-11-3、ホーム）へ持ち越す負荷: フル出場（94分）は Iwasaki、
Sokolowska、Tsutsui、Nagao、Sasai、Otake の6人。
Kitaharaは手首の骨折で復帰まで5週間〜8週間。左SBはNagaoが基本線になる。
順位は2位（7試合 5勝0分2敗、13得点7失点、勝点15）。1位ベレーザは勝点17。
ユーザー定性判断は空欄のまま残す（数値で言えない部分はユーザーが正）。

## 9. 意気込み（末尾1枚、スライド文言と完全一致）
内容は負けていない。だからこそ、次の1本を取る。
先制して、到達でもxGでも上回った試合を落とした悔しさは残る。
でも、サイドを止め、奪ってつなぐ形はこの試合でも出た。
次のセレッソ戦も現行の形のまま入り、交代直後の窓と終盤の1本を、今度は自分たちのものにする。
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
