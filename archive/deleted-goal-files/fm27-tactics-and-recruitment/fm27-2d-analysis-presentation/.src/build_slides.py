import base64, json, os, re

SRC = os.path.dirname(os.path.abspath(__file__))
SLIDES_DIR = os.path.join(SRC, "slides")
MEDIA = os.path.join(SRC, "media")

def uri(name):
    p = os.path.join(MEDIA, name)
    ext = name.rsplit(".", 1)[-1].lower()
    mime = {"png": "image/png", "webp": "image/webp", "jpg": "image/jpeg", "jpeg": "image/jpeg"}[ext]
    with open(p, "rb") as f:
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode())

COVER = "media-generation-stella-cover-hero-0-beef371d-e142-43f5-874e-c0d6e247c112.webp"
POSS = "media-generation-stella-possession-wide-0-1b97635c-d68d-4b3d-b5f7-57ab1c912474.webp"
DEF = "media-generation-stella-defense-central-0-53a759ac-adcd-4642-91eb-2069e40485c3.webp"
TRANS = "media-generation-stella-transition-counter-0-2af6dcbd-5340-4bc7-ab03-3d93a9f13e7a.webp"

def img(name, alt, cls=""):
    c = (' class="%s"' % cls) if cls else ""
    return '<img%s src="%s" alt="%s">' % (c, uri(name), alt)

def chart(name, alt):
    return img(name, alt, "chart")

def chartn(name, alt):
    return img(name, alt, "stackchart")

S = []  # (id, section_class, inner_html, extra_head)

S.append(("cover", "slide cover",
  '<div class="title-block"><h1>fm27 2D分析<br>8試合・4局面の結論だけ</h1></div>',
  "<style>#cover{background-image:url('%s');--hero-scrim-color:#170520;}</style>" % uri(COVER)))

S.append(("verdict-map", "slide slide-bento fillcol",
  """<h2>解決が必要な要点は、3つだけ</h2>
<p style="max-width:880px;">残りは武器か、様子見。まずこの3つに集中すれば、得点も失点も動く。</p>
<div class="bento">
<div class="card card-accent"><div class="big big-accent">59%</div><div class="label">クロスの主犯は B-high</div><h3 style="margin-top:14px;">人数は入るのに、高く浮く</h3><p>オープンプレー175本中103本。1本あたり直後xGは0.015しかない。</p></div>
<div class="card"><div class="big">72%</div><div class="label">被xGが自陣中央に集中</div><h3 style="margin-top:14px;">空けるな、自陣中央</h3><p>相手シュート60本中40本、xG 5.23 / 7.26。守備の成否はここで決まる。</p></div>
<div class="card"><div class="big">1.36</div><div class="label">左ワイド被クロスの直後xG</div><h3 style="margin-top:14px;">漏れは左サイド</h3><p>左41本・成功22%に対し、右は33本でxG 0.12。Kitahara側の対応が課題。</p></div>
</div>
<p class="note" style="margin-top:18px;">出典: FMMatchLens 8試合（長野・新潟・ベレーザ×2・大宮・セレッソ・ちふれ・ジェフ）</p>""", ""))

S.append(("season-overview", "slide slide-hero-stats",
  """<h2>8試合の収支は、はっきり黒字だ</h2>
<div class="stats3">
<div class="stat"><div class="big">13.48</div><div class="label">自チームのxG（相手は7.26）</div></div>
<div class="stat"><div class="big big-accent">81</div><div class="label">シュート本数（相手は60）</div></div>
<div class="stat"><div class="big">12–5</div><div class="label">得点と失点（8試合）</div></div>
</div>
""" + chartn("chart-season.png", "Season totals chart") + """
<p class="note" style="margin-top:12px;">結果: 長野3-0、新潟2-0、ベレーザ杯0-0、大宮0-0、セレッソ4-1、ちふれ1-0、ジェフ1-1、ベレーザリーグ1-3。負けたのはベレーザ戦だけだ。</p>""", ""))

S.append(("possession", "slide slide-two-column",
  """<div class="grid2"><h2>中央は滞在しない。一瞬で使う場所</h2>
<div class="imgcell">""" + img(POSS, "Wide play") + """</div>
<div class="textcell">""" + chart("chart-possession.png", "Dwell chart") + """
<p><strong>ファイナルサード中央の滞在は3.3%。</strong>でもシュート61本・xG 9.11はここに集中する。</p>
<p>進入は右ワイド206回、左ワイド155回。運ぶのはワイド、仕上げは中央への戻し。</p></div></div>""", ""))

S.append(("buildup-routes", "slide slide-bento",
  """<h2>ビルドアップは、左右で役割が違う</h2>
<div style="max-width:700px;margin:0 auto;">""" + img("chart-buildup.png", "Buildup routes chart", "chart") + """</div>
<div class="bento">
<div class="card"><h3>右は Tomoe へ一直線</h3><p>Shimabukuro→Tomoe が最太経路。右サイドの前進はこの一本に集約されている。</p></div>
<div class="card"><h3>左は Viklund まで運ぶ</h3><p>Kitahara→Viklund が左の幹線。ただし左は運べても、質への変換は別問題（後のスライド）。</p></div>
<div class="card card-accent"><div class="big big-accent">70%</div><div class="label">自陣起点のハーフウェイ到達率</div><p style="margin-top:10px;">ファイナルサード到達は51%、自陣ロストは4局面だけ。GKはまずCBへ預ける形が安定している。</p></div>
</div>""", ""))

S.append(("zone-map", "slide slide-steps",
  """<h2>進入はワイド、仕上げは中央への戻し</h2>
""" + chartn("chart-zonemap.png", "Entry lanes chart") + """
<div class="rows">
<div class="rowline"><b>504回</b><p>受領ゾーンの最多はミドルサード右ワイド。次いで左ハーフスペース418回、左ワイド397回</p></div>
<div class="rowline"><b>61本</b><p>シュート発生はファイナルサード中央に61本・xG 9.11。ワイドからの直接シュートは少ない</p></div>
<div class="rowline"><b>分業</b><p>運ぶ場所（ミドルサードのワイド〜ハーフスペース）と仕上げる場所（ファイナル中央）が分かれている</p></div>
</div>""", ""))

S.append(("sasai-connection", "slide slide-headline-bullets",
  """<div class="grid2"><h2>Sasaiは、中央で受けたときだけ接続点になる</h2>
<div class="textcell" style="grid-column:1;grid-row:2;">
""" + chart("chart-sasai.png", "Sasai reception chart") + """
<p>中央受領47回で0.046/回、右受領68回で0.006/回。同じ選手でも、受ける場所で価値が7倍以上違う。</p></div>
<div class="textcell">
<div class="card card-accent" style="margin-bottom:16px;"><div class="big big-accent">0</div><div class="label">ファイナル右ワイド浅帯の受領38回が生んだxG</div><p style="margin-top:10px;">喪失率は34.2%。ここは死にゾーンで、受けさせない設計が要る。</p></div>
<div class="card"><h3>ポケットは主経路ではない</h3><p>厳密定義のポケットは8試合で3回だけ。Sasaiは追い越しランナーではなく、中央の接続点＋供給者として使う。</p></div>
</div></div>""", ""))

S.append(("winger-value", "slide slide-headline-bullets",
  """<h2>左の価値は量ではない。対角の一本だ</h2>
""" + chartn("chart-winger.png", "Winger value chart") + """
<div class="gallery2">
<div class="card"><h3>Viklund は右から受ける</h3><p>右発のファイナルサード受領は9回で0.164/回。左発55回の0.018/回とは別物。対角の到達が左の武器。</p></div>
<div class="card card-accent"><h3>Tomoe は量と質が衝突する</h3><p>クロス50本はチーム最多級だが、B-highが33本。右の最終選択を直せば、量がそのまま得点に変わる。</p></div>
</div>""", ""))

S.append(("crossing", "slide slide-comparison",
  """<h2>主犯は無理上げではない。B-highだ</h2>
""" + chartn("chart-crossing.png", "Crossing chart") + """
<div class="bento">
<div class="card"><h3>効くのは中低球</h3><p>0.6〜1.8mの帯だけが効く。低すぎる正面の球はxGゼロだった。</p></div>
<div class="card"><h3>右で増幅する</h3><p>受領の偏りは小さいのに、クロス選択率は右21.1%対左11.2%。最終選択で偏る。</p></div>
<div class="card card-accent"><h3>直すのは質</h3><p>総数を減らすのではなく、高く浮く本数を減らす。それが結論。</p></div>
</div>""", ""))

S.append(("cross-bands", "slide slide-steps",
  """<h2>効くのは、中低球の帯だけだ</h2>
""" + chartn("chart-crossbands.png", "Cross bands chart") + """
<div class="rows">
<div class="rowline"><b>0.6〜1.8m</b><p>効くのはこの中低球の帯だけ。0.6m未満は0.012/本まで落ちる</p></div>
<div class="rowline"><b>正面の低球</b><p>正面からの低球はxGゼロ。「低ければ効く」は棄却された</p></div>
<div class="rowline"><b>遷移 × 中低球</b><p>効く条件は、遷移局面×人数×到達点の組み合わせ。帯だけでは決まらない</p></div>
</div>""", ""))

S.append(("cross-abc", "slide slide-hero-stats fillcol",
  """<h2>クロスは、上げる瞬間の状況で判定する</h2>
<div class="stats3">
<div class="stat"><div class="big big-accent">0.097</div><div class="label">真A（背後取得＋中球）の1本あたりxG</div></div>
<div class="stat"><div class="big">59%</div><div class="label">B-high の本数シェア（103/175本）</div></div>
<div class="stat"><div class="big">11%</div><div class="label">人数4人以上×中低球の成立率（目標は20%）</div></div>
</div>
<div class="gallery2">
<div class="card"><h3>判定は A / B / C</h3><p>Aはカウンターや背後からの低く速い球、Bはエリア内に3人以上そろった通常クロス、Cは追い込まれて1〜2人へ上げる無理上げ。結果ではなく、上げる瞬間で決める。</p></div>
<div class="card card-accent"><h3>機械判定Aは、真Aではなかった</h3><p>旧定義のAで条件を満たしたのは23本中3本だけ。真Aは「背後取得＋中球」に再定義し、n=40で0.05/本を割れば定義ごと棄却する停止条件も決めた。</p></div>
</div>""", ""))

S.append(("defense", "slide slide-gallery",
  """<h2>守備は「中央を空けない」に集約する</h2>
<div class="grid-l4" style="height:480px;"><div class="imgcell">""" + img(DEF, "Central defense") + """</div>
<div class="textcell">""" + chart("chart-defense.png", "Defense chart") + """
<p>相手シュート60本中40本が自陣サード中央。エリア内の人数は味方7人対相手4人で勝っているのに、中央と左が漏れる。</p></div></div>""", ""))

S.append(("press-distance", "slide slide-hero-stats",
  """<h2>形は高い。でも寄せは、まだ遠い</h2>
""" + chartn("chart-press.png", "Press distance chart") + """
<div class="stats3">
<div class="stat"><div class="big">4.0%</div><div class="label">相手自陣で3m以内に寄せた割合</div></div>
<div class="stat"><div class="big big-accent">21.4%</div><div class="label">ミドルサードでの同割合</div></div>
<div class="stat"><div class="big">36.4%</div><div class="label">自陣サードでの同割合</div></div>
</div>
<p class="note" style="margin-top:12px;">相手GK・CBのフリー保持が混ざっている可能性があり、分離して再検証する。実例: ジェフ戦83分、右ワイドを約40m縦断され、寄せ切れないまま同点ゴールを許した。</p>""", ""))

S.append(("line-gaps", "slide slide-comparison",
  """<h2>ラインが下がる時間帯に、被xGが集まる</h2>
""" + chartn("chart-linegaps.png", "Line gaps chart") + """
<div class="gallery2">
<div class="card"><h3>ライン間は、後ろが広い</h3><p>非保持時の間隔はDF–MF間10.3〜12.8m、MF–FW間5.7〜6.9m。前は詰まるが、後ろが開く。</p></div>
<div class="card card-accent"><h3>危ないのは終盤ではない</h3><p>15〜45分相当でDFラインが下がり、被xG最大帯と一致する。終盤帯は0.40で最小。交代前倒しでは解けない。</p></div>
</div>""", ""))

S.append(("left-leak", "slide slide-hero-stats",
  """<h2>被クロスの漏れは、左だけだ</h2>
""" + chartn("chart-leftleak.png", "Left leak chart") + """
<div class="stats3">
<div class="stat"><div class="big">41本</div><div class="label">左ワイドからの相手クロス（成功22.0%）</div></div>
<div class="stat"><div class="big big-accent">33本</div><div class="label">右ワイドから（直後xGは0.12）</div></div>
<div class="stat"><div class="big">9.1%</div><div class="label">ハーフスペース供給の成功率（左右とも抑制）</div></div>
</div>
<p class="note" style="margin-top:12px;">人数では勝っているのに左だけ漏れる。Kitahara側の寄せと、ニア側の受け渡しが次の検証点。</p>""", ""))

S.append(("setpiece-defense", "slide slide-statement",
  """<p class="statement-big">セットプレーの危険は、<br>直撃よりセカンドボールだ</p>
<div class="stats3">
<div class="stat"><div class="big">40本</div><div class="label">相手のCK（8試合）</div></div>
<div class="stat"><div class="big big-accent">1.09</div><div class="label">CK後15秒以内の被xG（シュート5本）</div></div>
<div class="stat"><div class="big">0.04</div><div class="label">CK近傍クロス自体の直後xG</div></div>
</div>
<p class="note" style="margin-top:20px;">セットプレーはアシスタントに委任中。ここは介入せず、観察だけ続ける。</p>""", ""))

S.append(("transition", "slide slide-two-column",
  """<h2>奪回15秒が、最大の武器</h2>
<div class="gallery2"><div>
""" + img(TRANS, "Counterattack", "chart") + """
<p style="margin-top:12px;">奪回741回、15秒以内のファイナルサード到達43.6%。ミドルサード奪回が最も効率的で、ファイナルサード奪回は1回あたりのxGが最大。</p></div>
<div>
""" + chart("chart-transition.png", "Transition chart") + """
<div class="card" style="margin-top:14px;"><div class="big">474回</div><div class="label">ファイナルサードでの喪失 — 被シュート0本</div><p style="margin-top:10px;">高い位置で失うのは安全。カウンタープレスと帰陣で吸収できている。</p></div>
</div></div>""", ""))

S.append(("attack-transition", "slide slide-comparison",
  """<h2>奪う場所で、武器の形が変わる</h2>
""" + chartn("chart-attacktrans.png", "Attack transition chart") + """
<div class="bento">
<div class="card"><h3>ミドル奪回が本命</h3><p>292回、到達率60.6%、xG 1.83。奪ってすぐ前が空いている帯。</p></div>
<div class="card card-accent"><h3>ファイナル奪回は単価最大</h3><p>44回でシュート5本、xG 1.13。回数は少なくても、1回の価値が最も高い。</p></div>
<div class="card"><h3>自陣奪回は運ぶ局面</h3><p>405回、到達率25.2%。多くはビルドアップへ移行する。無理に速攻へ寄せない。</p></div>
</div>""", ""))

S.append(("defense-transition", "slide slide-gallery",
  """<h2>高い位置で失うのは、安全だ</h2>
""" + chartn("chart-defensetrans.png", "Defense transition chart") + """
<div class="gallery2">
<div class="card"><h3>危ない喪失は真ん中だけ</h3><p>ミドルサード喪失の被xG 0.57、自陣喪失0.46。ファイナルサード喪失474回は被シュート0本だった。</p></div>
<div class="card card-accent"><h3>収支はプラス、ただし方向性で</h3><p>奪回xG 3.84 対 喪失後被xG 1.03。15秒窓が重なる近似なので、倍率ではなく向きとして扱う。</p></div>
</div>""", ""))

S.append(("midfield-load", "slide slide-two-column",
  """<div class="grid2"><h2>中盤の疲労が、プレスを買っている</h2>
<div class="textcell" style="grid-column:1;grid-row:2;">
""" + chart("chart-midfield.png", "Midfield stamina chart") + """
<p>先発中盤のスタミナは平均10.0で、チーム平均11.5を下回る。BarreirosとHazekawaは運動量13で、消耗が集中しやすい。</p></div>
<div class="textcell">
<div class="card" style="margin-bottom:16px;"><h3>交代でプレス強度を維持する</h3><p>DM・CMの疲労ペースが最も早く、交代カードを多く使うのは構造的な話。</p></div>
<div class="card card-accent"><h3>でも、前倒しは解ではない</h3><p>被xGの最大帯は30〜45分相当で、交代が集中する帯は最小だった。直すのは交代時刻ではなく、前半の入り方。</p></div>
</div></div>""", ""))

S.append(("hypotheses", "slide slide-bento fillcol",
  """<h2>仮説の判定 — 何を信じて、何を捨てるか</h2>
<div class="bento">
<div class="card"><h3>支持 — 8件</h3><p>B-highが主犯／右偏重は最終選択で増幅／ポケットは主経路でない／Sasaiは中央受領時のみ接続点／左の価値は対角到達／保持で負けて運んで勝つ／左ワイドが漏れ／トランジション収支はプラス</p></div>
<div class="card card-accent"><h3>棄却 — 6件</h3><p>B-low効率5倍／低ければ効くという信仰／機械判定A＝真A／交代前倒しで終盤が良くなる／クリア後カウンター搾取／左の量を増やせば解ける</p></div>
<div class="card"><h3>保留 — 7件</h3><p>条件ゾーン到達／真A新定義（背後＋中球）／15〜45分の重心後退／ハイプレスの距離／セットプレー被xGの実体 ほか。浦和戦で判定する。</p></div>
</div>
<p style="margin-top:16px;">捨てた仮説が多いのは失敗ではない。次に見るべきものが絞れた、ということ。</p>""", ""))

S.append(("rejected-lessons", "slide slide-gallery fillcol",
  """<h2>捨てた仮説が、次の無駄を消す</h2>
<div class="gallery2">
<div class="card"><h3>数字の盛りすぎ — 2件</h3><p>「B-low効率5倍」は、ちふれ1試合を除くと約2.1倍だった。「低ければ効く」も、正面からの低球はxGゼロ。倍率と信仰は捨て、条件で語る。</p></div>
<div class="card"><h3>思い込みの仕組み — 2件</h3><p>機械判定Aは真Aではなかった（条件を満たすのは23本中3本）。交代前倒しも、被xG最大帯とは噛み合わなかった。</p></div>
</div>
<div class="gallery2">
<div class="card card-accent"><h3>存在しない経路 — 1件</h3><p>クリア後カウンターの搾取は、クロス後15秒以内の相手シュート152本中0本。追う価値なし。</p></div>
<div class="card"><h3>量の処方箋 — 1件</h3><p>左の保持量を増やしても右偏重は解けない。左の循環は、質に変換されていなかった。</p></div>
</div>""", ""))

S.append(("pending-tests", "slide slide-hero-stats fillcol",
  """<h2>保留は、止める条件まで決めてある</h2>
<div class="rows">
<div class="rowline"><b>真A 新定義</b><p>背後取得＋中球で0.097/本。n=40で0.05/本を割れば、定義ごと棄却する</p></div>
<div class="rowline"><b>条件ゾーン到達</b><p>深さ5m以内×幅14〜22mへの到達回数を分母にし、到達後の選択まで数える</p></div>
<div class="rowline"><b>重心の後退</b><p>15〜45分の重心 −8m割れを早期サインとして、浦和戦で観察する</p></div>
<div class="rowline"><b>プレスの距離</b><p>相手GK・CB保持を除いた分離版で、最寄り距離を測り直す</p></div>
<div class="rowline"><b>セット局面の本数</b><p>大宮戦B-high 15本を、遷移とセットに分けて数え直す</p></div>
</div>""", ""))

S.append(("next-match", "slide closing",
  """<div style="text-align:center;max-width:920px;"><h2>浦和戦では、この5点だけ見る</h2></div>
<div class="steps">
<div class="step"><b>1</b><p><strong>自陣中央の被シュート</strong> — 本数と、左ワイド供給か中央受領かという経路</p></div>
<div class="step"><b>2</b><p><strong>プレスの寄せ</strong> — GK・CBを除いた最寄り距離。本当に寄せ切れているか</p></div>
<div class="step"><b>3</b><p><strong>15〜45分のライン</strong> — DFラインが下がったら、それが重心後退のサイン</p></div>
<div class="step"><b>4</b><p><strong>奪回15秒</strong> — ファイナルサード到達率と、ミドルサード喪失時の被シュート</p></div>
<div class="step"><b>5</b><p><strong>クロスの質</strong> — 条件ゾーン到達と、Sasaiの中央受領比率</p></div>
</div>
<p class="note" style="text-align:center;margin-top:22px;">現在の戦術は維持（B案）。このプレゼンは採用指示ではなく、検証用の仮説として扱う。</p>""", ""))

TPL = """<!doctype html>
<html><head>
<meta charset="utf-8">
<link rel="stylesheet" href="deck.css">
%s</head><body>
<section class="%s" id="%s">%s</section>
</body></html>
"""

order = []
for sid, cls, inner, head in S:
    html = TPL % (head, cls, sid, inner)
    with open(os.path.join(SLIDES_DIR, sid + ".html"), "w", encoding="utf-8") as f:
        f.write(html)
    order.append({"id": sid})

with open(os.path.join(SLIDES_DIR, "deck.json"), "w", encoding="utf-8") as f:
    json.dump({"main_title": "fm27 2D分析プレゼン", "slides": order}, f, ensure_ascii=False, indent=2)
print("slides written:", len(order))
