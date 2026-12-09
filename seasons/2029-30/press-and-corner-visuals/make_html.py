#!/usr/bin/env python3
"""press-and-corner-analysis.md の要点を画像埋め込みHTMLにする。"""
import base64, pathlib

BASE = pathlib.Path(__file__).resolve().parent.parent
VIS = BASE / "press-and-corner-visuals"

def img(name, alt):
    b = base64.b64encode((VIS / name).read_bytes()).decode()
    return f'<figure><img alt="{alt}" src="data:image/png;base64,{b}"></figure>'

html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>プレス評価＋コーナー深掘り（優先順位6）</title>
<style>
body{{font-family:"Noto Sans CJK JP",sans-serif;max-width:960px;margin:0 auto;padding:24px;line-height:1.7;color:#1b3a5c}}
h1{{font-size:26px}} h2{{border-bottom:3px solid #1f9d8a;padding-bottom:4px;margin-top:36px}}
figure{{margin:16px 0}} img{{max-width:100%;height:auto}}
table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}}
th,td{{border:1px solid #c9d4e0;padding:6px 8px;text-align:right}}
th:first-child,td:first-child{{text-align:left}} th{{background:#eef4f8}}
.key{{background:#eef8f5;border-left:5px solid #1f9d8a;padding:12px 16px;margin:16px 0}}
.warn{{background:#fdf3e7;border-left:5px solid #f08c2e;padding:12px 16px;margin:16px 0}}
</style></head><body>
<h1>プレス評価＋コーナー深掘り（優先順位6）</h1>
<p>対象: .fmlens 9試合（2029-08-26〜2029-10-24）。感度としてベレーザ2試合除外（7試合）を併記。
プレーモデル参照: プレス主目的＝ゴールを決める（templates/game-model.md 第1章・N-1）。モデル自体は検証せず、
戦略の実現を見る。セットプレーはアシスタント委任中（同・確認10）。詳細・定義・反証条件は
press-and-corner-analysis.md、集計は press-and-corner-analysis.py / .json。</p>

<h2>結論</h2>
<div class="key"><ol>
<li><b>「蹴らせている」は本数では支持、割合では不支持。</b>相手GK配球320本中ロング131本（40.9%）、
自GK配球193本中ロング81本（42.0%）。差は相手GKの配球回数自体の多さから生じている。</li>
<li><b>成果は到達抑制と奪回後の質。</b>相手後方開始局面556局面のファイナル到達48.2%（自軍56.9%）、
奪回後15秒xG3.239（逆は0.861）。</li>
<li><b>蹴らせた先の回収は弱い。</b>相手GKロング131本の回収はノジマ26本（19.8%）。
ワイド着地48本では4本（8.3%）、中央着地53本では18本（34.0%）。</li>
<li><b>ワイドへ逃げられても被xGは増えない</b>（0.56/100回、中央0.66）。
危険は自陣サードのワイド受領（被xG0.95/100回）とノジマ左側ワイド受領（0.91、右側0.21）。</li>
<li><b>「コーナー得点化の弱さ」はベレーザ除外で不支持。</b>自軍40本→xG0.656・得点2（0.016/本）、
相手29本→xG0.339（0.012/本）。委任の前提は崩れていない。</li>
</ol></div>

<h2>GK配球の漏斗</h2>
{img("gk-distribution.png", "GK配球の距離構成とロング回収先")}
<table><tr><th>配球</th><th>母数</th><th>ロング</th><th>ロング回収（ノジマ/相手/不明）</th>
<th>ロング後15秒 自シュート・xG</th><th>被シュート・xG</th></tr>
<tr><td>相手GK</td><td>320</td><td>131（40.9%）</td><td>26/86/19</td><td>5本・2.459</td><td>1本・0.286</td></tr>
<tr><td>自GK</td><td>193</td><td>81（42.0%）</td><td>47/26/8</td><td>0本・0.000</td><td>0本・0.486</td></tr></table>
<p>プレス距離（GKへの最寄りノジマ選手）の中央値は13.2m、10m以内は51/320本（15.9%）。
10m以内ではロング割合49.0%、10m超では39.4%。「GKを追い込む」より「短い配球先を消す」形に近い。</p>
{img("opp-gk-long-landing.png", "相手GKロング配球の着地")}

<h2>後方開始局面と奪回</h2>
{img("back-sequence.png", "後方開始局面の到達")}
<table><tr><th>後方開始局面</th><th>母数</th><th>最初の配球ロング</th><th>ファイナル到達</th>
<th>奪回後15秒シュート・xG</th></tr>
<tr><td>相手</td><td>556</td><td>112（20.1%）</td><td>268（48.2%）</td><td>16本・3.239</td></tr>
<tr><td>自軍</td><td>462</td><td>116（25.1%）</td><td>263（56.9%）</td><td>10本・0.861</td></tr></table>
<p>奪回854回中、相手陣での奪回159回は15秒以内シュート11本・xG2.407（到達率6.9%）、
ファイナルサード奪回51回は5本・xG1.030（9.8%）、自陣サード奪回461回は5本・xG0.878（1.1%）。
ベレーザ戦では相手後方開始局面111局面から奪回後シュート1本・xG0.000で、機会に変換できていない。</p>

<h2>ワイド逃げ後の被クロス</h2>
{img("wide-escape.png", "受領レーン別15秒")}
<table><tr><th>相手受領レーン</th><th>母数</th><th>15秒以内に被クロスあり</th><th>被xG/100回</th></tr>
<tr><td>中央</td><td>908</td><td>10.5%</td><td>0.66</td></tr>
<tr><td>ハーフスペース</td><td>998</td><td>10.9%</td><td>0.73</td></tr>
<tr><td>ワイド</td><td>1,531</td><td>14.0%</td><td>0.56</td></tr>
<tr><td>ワイド・自陣サード</td><td>514</td><td>23.3%</td><td>0.95</td></tr>
<tr><td>ワイド・ノジマ左側</td><td>764</td><td>16.0%</td><td>0.91</td></tr>
<tr><td>ワイド・ノジマ右側</td><td>767</td><td>12.1%</td><td>0.21</td></tr></table>

<h2>コーナー（統一定義）</h2>
<p>定義: flags bit6 のイベント全種別。直接（クロス種別）とショート等（パス種別）に分ける。
本数はFMチームスタッツと完全一致（自軍49本、相手42本）。</p>
{img("corner-funnel.png", "コーナー1本あたりxG")}
{img("corner-landing.png", "コーナー着地")}
<table><tr><th>コーナー</th><th>母数</th><th>直接/ショート等</th><th>15秒シュート</th>
<th>15秒xG（1本あたり）</th><th>得点</th></tr>
<tr><td>自軍</td><td>49</td><td>49/0</td><td>9本</td><td>0.720（0.015）</td><td>2</td></tr>
<tr><td>相手</td><td>42</td><td>30/12</td><td>7本</td><td>1.188（0.028）</td><td>0</td></tr>
<tr><td>自軍（ベレーザ除外）</td><td>40</td><td>40/0</td><td>6本</td><td>0.656（0.016）</td><td>2</td></tr>
<tr><td>相手（ベレーザ除外）</td><td>29</td><td>27/2</td><td>3本</td><td>0.339（0.012）</td><td>0</td></tr></table>
<div class="warn">局所課題は2つだけ。自軍ミドルボール7本はシュート0本・xG0.000（ハイボール42本は9本・xG0.720・得点2）。
相手ショート12本中10本がベレーザ戦で、ショート対策は個別対応として扱う。</div>

<h2>反証条件付き候補と承認事項</h2>
<ol>
<li>プレス評価指標を「相手後方開始局面のファイナル到達率＋奪回後15秒xG」に差し替える。
反証: 到達率が自軍水準（56.9%）まで上がる試合が続けば読みを格下げ。</li>
<li>相手GKロングのワイド着地48本について、着地時点の最寄り味方距離・人数を2Dで確認する。
反証: 人数・距離で回収可否が説明できなければ個人能力・補強側へ切り分け。</li>
<li>左側ワイド受領後のクロス供給阻止を項目3と合わせて確認する。
反証: 被xGがクロス以外の経路に集中していれば内側封鎖を優先。</li>
<li>コーナーは委任継続、ミドルボール7本の意図だけ確認する。</li>
<li>ベレーザ級相手のショートコーナー対応を相手シートへ個別記載する。</li>
</ol>
<p><b>承認事項:</b> (1) 評価指標の差し替え (2) ワイド着地48本の2D確認を次検証へ
(3) コーナー委任継続＋ミドルボール意図確認 (4) GitHubプッシュ可否（今回はミラー反映のみ）。</p>
</body></html>
"""
(BASE / "press-and-corner-analysis.html").write_text(html, encoding="utf-8")
print("written", len(html))
