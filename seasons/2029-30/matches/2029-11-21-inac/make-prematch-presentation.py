#!/usr/bin/env python3
"""INAC神戸戦 試合前プレゼン生成（Q-1370、2026-12-30）。
本来は Canva コネクタで生成する予定だったが、Canva の AI クレジット枯渇
（使用率92%、リセット2027-01-01）で生成ジョブが失敗したため、確立済みの
フォールバック手順（大宮戦 postmatch-presentation が前例）で HTML→PDF で作る。
デザイン言語は大宮戦 make-postmatch-presentation.py の CSS 系を踏襲する。
数値は台本 scouting-script.md の実記録どおりに限り、台本に無い数値は作らない。
設定提案は「未採用の仮説（最終決定は監督）」と明記する。
図解4点（噛み合わせ2・キープレイヤー・マッチアップ）はリリ作成の完成図を全面スライドとして差し込む（統括が実物確認済み）。
実行: ~/workspace/tools/venv/bin/python make-prematch-presentation.py（WeasyPrint 70）
"""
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


def build():
    slides = []

    # 1 表紙
    slides.append(f"""<section class="slide cover"><div class="tx">
<div class="kick">PREMATCH SCOUTING — WEリーグ 2029-11-21（水）15:00・相模原ギオンスタジアム・微風 11°C</div>
<div class="versus">ノジマステラ <span class="g">vs</span> INAC神戸レオネッサ</div>
<h2>勝てば勝点21で並ぶ、シーズンの分岐点</h2>
<p class="sub">リーグ4位・勝点18のノジマ（ホーム）と、2位・勝点21のINACの直接対決。勝てば勝点21で並び、INACが勝てば差は6点に開く。
クラシエカップでも1位INAC（15点）・2位ノジマ（14点）の上位対決。相手の攻撃は「アンカー役の起点 → 両翼の運搬 → Uenoの終端」という読み切れる構造をしている。</p>
</div></section>""")

    # 2 決めてほしいこと＋結論3行
    body2 = (
        '<div class="navy"><div class="big">決めてほしいこと: 相手指示で AMR（Aikawa）への「常に厳しくマーク」追加を採るかどうか'
        '<span class="gold">（未採用の仮説。最終決定は監督）</span></div>'
        '<p>現在は「プレス常に」のみ（マーク未設定）。期待効果: Aikawa の運搬の起点を Nagao の初期位置から潰し、カットインの入口を減らす。'
        'リスク: Nagao が引きずられて左サイドの背後が開き、右SB（Mizuno／Ide）のオーバーラップや Ueno の裏抜けに使われる。'
        '加えて「マーク常に」自体が効いていない疑い（2026-12-19 上書き点検）があり、効果の前提は弱い。検証は V1 で行う。</p></div>'
        '<div class="concl"><div class="no">1</div><p>INAC の攻撃は「アンカー役 Kimura が起点を作り、右の Aikawa と左の Kuwahara／Yumura が運び、Ueno が決める」構造。'
        '勝ち筋は起点（Kimura、プログレッシブパス 9.24/90）と運び手（Aikawa、ドリブル 7.11/90）の両方への圧力にある。'
        'ただし圧力は90分の一律持続でなく、時間帯とトリガーを選ぶ設計とする（ノジマは中2日、INAC は交代カードが厚い）。</p></div>'
        '<div class="concl"><div class="no">2</div><p>INAC は終盤に落ちない。仙台戦は90分以降の得点で逆転し、大宮戦は89分の一発で勝ち切った。'
        '交代カード（Arisu Ota・Yumura・Haruna）の質が厚く、ノジマは終盤の守備の集中と交代の使い方が勝敗を分ける。</p></div>'
        '<div class="concl"><div class="no">3</div><p>判定はスコアでなく検証ポイント V1〜V5 の数値で行う。供給側を止めて INAC の得点を1以下に抑えることが、勝ち筋と負け筋回避の両方に重なる。'
        '<br><span class="warn">最大の変数は Kuwahara の出場可否（未確定）。本資料は両ケースの分岐を用意したうえでの結論</span></p></div>'
    )
    slides.append(slide(2, "DECISION & CONCLUSIONS — 決めてほしいこと", "決めてほしいのは1件だけ。結論は「起点と運び手の両方に圧力を掛ける」",
                        "設定提案は未採用の仮説として分離し、現行戦術（ハイプレス＋ローライン等）は決定済み事項として扱う。",
                        body2, "出典: 台本 §0（結論3行）・§7（設定提案）。Kimura 不在時は Hayashi がアンカー役で形を保った実績があるため、圧力の対象は「役」として置く。"))

    # 3 INACの現在地
    body3 = (
        '<div class="cols">' + kpi("2位・21点", "リーグ順位（9試合 7勝0分2敗・得失点差+8）") + kpi("4位・18点", "ノジマ（勝てば勝点21で並ぶ）")
        + kpi("1位・15点", "クラシエカップ（ノジマ2位・14点）") + kpi("4連勝中", "直近のリーグ（ベレーザ戦の敗戦を挟む）") + "</div>"
        '<div class="cols" style="margin-top:16px">'
        + card("直近のリーグ6試合", "<ul><li>長野 2-1 勝 ／ ベレーザ 1-3 敗 ／ 新潟 2-0 勝</li><li>仙台 2-1 勝 ／ RB大宮 1-0 勝 ／ ちふれ 4-2 勝</li>"
               "<li>首位ベレーザは23点、3位千葉は19点（第9節終了時点）</li></ul>")
        + card("日程の厳しさは互角以上", "<ul><li>全大会では ACL 3試合（3-0・1-0・7-0）と WCC 6-0 を含む過密日程</li>"
               "<li>11/14 → 11/17 → 11/21 → 11/24 と中3日が続く</li><li>ノジマは 11/18 の大宮戦から中2日</li></ul>")
        + "</div>"
    )
    slides.append(slide(3, "STANDING — INACの現在地", "INACはリーグ2位・カップ首位で4連勝中。付け入る材料は過密日程だけ",
                        "順位は順位表（第9節終了・2029-11-18時点）が正本。リーグとクラシエカップの分母は分けて扱う。",
                        body3, "出典: 台本 §1。カップ順位は 2029-11-03 時点。試合詳細が判明しているのはリーグ9試合中8試合（残り1勝分は相手・内容が未確認）。"))

    # 4 攻撃構造
    body4 = (
        '<div class="flow">'
        '<div class="step"><h3>起点: Kimura（アンカー）</h3><ul><li>プログレッシブパス <b>9.24/90</b>・パス成功率 <b>94%</b></li>'
        '<li>最終ラインの前で受け、前進の第一手を作る</li><li>アシスト実績: 新潟戦48分→Ide、ベレーザ戦20分→Ueno</li><li>ただし強靭さは <b>3</b> と低い</li></ul></div>'
        '<div class="arrow">→</div>'
        '<div class="step"><h3>運搬: 両翼のドリブル</h3><ul><li>右 Aikawa: ドリブル <b>7.11/90</b>、カットイン型</li>'
        '<li>左 Kuwahara: ドリブル 2.73/90・プログレッシブパス 4.97/90（不在時は Yumura）</li>'
        '<li>アシスト（全大会）: Aikawa 12・Kuwahara 10・Taranto 7</li></ul></div>'
        '<div class="arrow">→</div>'
        '<div class="step"><h3>終端: Ueno（ST）</h3><ul><li>全大会 <b>14得点</b>（チーム得点王）</li>'
        '<li>WEリーグ: 得点 0.56/90・xG 0.53/90</li><li>供給はこの2点（起点と運搬）に集中している</li></ul></div>'
        '</div>'
        '<div class="navy" style="margin:16px 8px 0"><div class="big">チーム全体のパス成功率は判明試合で 89〜93%。クロス成功率は 6%（大宮戦）〜46%（長野戦）と試合ごとに大きく変動し、'
        '決定機の作り方はクロス一辺倒ではない。ノジマのハイプレスは、Kimura の受け手の自由をどこまで奪えるかにかかる。</div></div>'
    )
    slides.append(slide(4, "ATTACK — INACの攻撃構造", "攻撃は「Kimura の起点 → 両翼の運搬 → Ueno の終端」に集約される",
                        "per90 は WEリーグ今季の範囲表示、アシスト内訳と得点は全大会。分母は混ぜない。",
                        body4, "出典: 台本 §3-1・§4。代表場面: 2029-10-28 新潟戦、2029-10-24 ベレーザ戦（いずれも Kimura のアシスト）。"))

    # 5 保持の噛み合わせ図（リリ作成・全面差し込み）
    slides.append(figslide("slide5-matchup-inac-possession.png"))

    # 6 INACの守備
    body6 = (
        '<div class="cols">'
        + card("プレスは相手適応", "<ul><li>OPPDA は <b>8.76</b>（仙台戦）〜<b>27.70</b>（新潟戦）と幅が大きい</li>"
               "<li>支配率41%の新潟戦で 2-0 勝ち。一律のハイプレスではなく、持たせて守る試合もある</li>"
               "<li>大宮戦（11-14）は xG 0.41-0.49 と互角の内容を 1-0 で勝ち切った</li></ul>")
        + card("最終ラインの安定", "<ul><li>Miyake: パス成功率96%・判断力15</li><li>Mitsuki Ota: タックル成功率88%・タックル15</li>"
               "<li>Kingetsu: インターセプト 3.88/90 と読みで守る</li><li>リーグ9試合で2敗・得失点差+8</li></ul>")
        + "</div>"
        '<div class="navy" style="margin:16px 8px 0"><div class="big">穴の候補は2点（能力値からの仮説。実測の裏づけは試合後の検証 V4 等で取る）</div>'
        '<p>① 右SB Mizuno のマーキング <b>7</b>・ヘディング 6（対面は Viklund 側）　② GK Miyaji の空中対応（高さ 9・飛び出し 9・パンチング 5。セーブ率71%・失点 1.11/90）<br>'
        'INAC の守備は「崩し切る」より「ミスを待つ」側に寄せると付け入る隙が小さい。</p></div>'
    )
    slides.append(slide(6, "DEFENCE — INACの守備", "守備は相手適応で崩しにくい。穴の候補は右SBと GK の空中の2点だけ",
                        "非保持の形の詳細（ブロックの高さ・プレスの掛け方）は画面資料からは未確認。材料は OPPDA の変動幅が中心。",
                        body6, "出典: 台本 §3-2。穴の候補2点はいずれも能力値からの仮説であり、断定ではない。"))

    # 7 非保持の噛み合わせ図（リリ作成・全面差し込み）
    slides.append(figslide("slide6-matchup-nojima-possession.png"))

    # 8 キープレイヤー図（リリ作成・全面差し込み。数値は台本 §4 と照合済み）
    slides.append(figslide("slide-keyplayers-stats.png"))

    # 9 マッチアップ図（リリ作成・全面差し込み。論点は台本 §5 と照合済み）
    slides.append(figslide("slide-matchup-focus.png"))

    # 9 失敗連鎖3本
    body9 = (
        '<div class="chain"><h3>連鎖1: ハイプレスが Kimura に外され続ける</h3>'
        '<p>Otake／Barreiros の寄せを Kimura が前向きで回避 → ハーフスペースへの配球 → Aikawa の運搬か Taranto の2列目の前進 → Ueno が終端。'
        '裏づけ: アンカーからの最終供給が2件（新潟戦・ベレーザ戦）、大宮戦89分は Kimura 自身が決勝点。</p>'
        '<div class="judge"><b>判定条件:</b> 前半30分時点で Kimura のプログレッシブパスが基準ペース（9.24/90 ≒ 30分で約3本）以上、または Kimura 経由の決定機（xG 0.15以上）が前半に1件発生したら「プレスが外されている」と宣言する</div></div>'
        '<div class="chain"><h3>連鎖2: 終盤（75分以降）の交代カード差で押し切られる</h3>'
        '<p>中2日の持続コストが終盤に出て連鎖1が再点火 → Arisu Ota（547分で3得点3アシスト）・Yumura・Haruna（決定力17）がフレッシュに入る → 疲労した左サイド（Nagao）と最終ラインが後手に回る。'
        '裏づけ: 仙台戦は90分・90+4分、大宮戦は89分、ちふれ戦は85分と、INAC の終盤得点は3試合の型。</p>'
        '<div class="judge"><b>判定条件:</b> 75分以降、INAC の交代出場選手がシュートまたは最終供給に関与した決定機（xG 0.15以上）が1件発生、または75分以降の被xG がそれ以前の15分あたり被xG を明確に上回るペースになった時点</div></div>'
        '<div class="chain"><h3>連鎖3: Kuwahara 先発（前提崩れ）で左サイドから崩される</h3>'
        '<p>Kuwahara（アシスト10・クロス15）が左W に入ると供給量と質が上がり、Kingetsu（インターセプト3.88/90・ドリブル16・クロス15）のオーバーラップと重なってノジマの右サイドが数的不利を受け続ける → クロスとカットバックが Ueno／Taranto の終端へ。'
        '裏づけ: ちふれカップ戦では Kuwahara が Ueno の2得点を供給。</p>'
        '<div class="judge"><b>判定条件:</b> 前半30分時点で INAC の左サイド起点のファイナルサード進入が INAC 全体の3割以上、かつ Kuwahara のキーパスまたはクロス到達が2件以上。なお先発の事実だけで前提崩れと宣言しない（大宮戦では負傷表示つきで先発し評価6.4）</div></div>'
    )
    slides.append(slide(10, "FAILURE CHAINS — 失敗連鎖", "失敗は3本の連鎖で起きる。判定点は前半30分と75分に置く",
                        "各連鎖に「入ったと判定する条件」を試合前に固定する。直す手は連鎖ごとに台本 §8 に用意済み。",
                        body9, "出典: 台本 §8（ルチル検討・統括統合済み）。反証条件は検証 V1〜V3・V5 の支持条件と対応する。"))

    # 10 検証ポイント＋意気込み
    rows10 = """<table><tr><th style="width:56px">項目</th><th style="width:330px">問い</th><th>支持条件（試合前に固定）</th></tr>
<tr><td>V1</td><td>Aikawa の運搬を抑えられたか</td><td>ドリブル成功が基準 7.11/90 の7割以下、かつ右ハーフスペース進入からのシュート・アシスト性の供給が1件以下</td></tr>
<tr><td>V2</td><td>Kimura の前進を止められたか</td><td>プログレッシブパスが基準 9.24/90 の7割以下（主張は「アンカー役の前進を抑えた」までに留める）</td></tr>
<tr><td>V3</td><td>終盤（75分以降）に交代カードへやられないか</td><td>交代出場選手の関与する決定機（xG 0.15以上）が0件</td></tr>
<tr><td>V4</td><td>GK Miyaji の空中対応の弱さを突けたか（オープンプレーのみ）</td><td>ハイ／ミドルボールのクロスから決定機が1件以上、または処理ミスに起因する二次攻撃が1件以上</td></tr>
<tr><td>V5</td><td>Kuwahara の出場分岐（前提の答え合わせ）</td><td>Kuwahara 先発時は左起点の比率が INAC 全体の3割以上、Yumura 先発時はそれ以下、という想定と実測が一致する</td></tr></table>"""
    body10 = (rows10 +
              '<div class="navy" style="margin:14px 8px 0"><div class="big">勝てば勝点21で INAC と並ぶ、シーズンの分岐点の一戦。読めている相手に、読んだとおりの対策で臨む。'
              '圧力は一律に掛け続けず、時間帯とトリガーを選んで掛ける。終盤の交代カード勝負まで含めて、90分を設計し切って勝ちにいく。</div></div>'
              '<div class="note-corner">制作: Canva AIクレジット枯渇のためHTML→PDF形式で作成</div>')
    slides.append(slide(11, "VERIFICATION — 検証ポイント", "判定はスコアでなく V1〜V5 の数値で行う",
                        "集計は全てノエル担当。V1・V2 は全体差・両軍差に関わるため、判定にはルチルの独立判定を必須とする。",
                        body10, "出典: 台本 §9（検証ポイント）・§14（意気込み）。分母・判定不能条件の詳細は台本に固定済み。"))

    html = "<!DOCTYPE html><html lang='ja'><head><meta charset='utf-8'><style>" + CSS + "</style></head><body>" + "\n".join(slides) + "</body></html>"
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
