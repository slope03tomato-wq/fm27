#!/usr/bin/env python3
"""深掘り優先順位5 HTML生成（画像埋め込み）。再実行: python3 make_html.py"""
import base64
from pathlib import Path

OUT = Path(__file__).resolve().parent
FILES = OUT.parent


def img(name, alt):
    b64 = base64.b64encode((OUT / name).read_bytes()).decode()
    return f'<figure><img src="data:image/png;base64,{b64}" alt="{alt}"></figure>'


html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ワイド→中央の変換機構＋奪取後の出し方（深掘り優先順位5）</title>
<style>
body{{font-family:"Noto Sans CJK JP",sans-serif;background:#f7f5f1;color:#1c2b36;
margin:0;line-height:1.75}}
header{{background:#0B2535;color:#fff;padding:28px 5vw 22px;border-bottom:4px solid #C49363}}
header h1{{margin:0 0 6px;font-size:26px}} header p{{margin:0;color:#c9d4e2}}
main{{max-width:1080px;margin:0 auto;padding:24px 5vw 48px}}
h2{{color:#0B2535;border-left:5px solid #C49363;padding-left:10px;margin-top:36px}}
figure{{margin:18px 0}} img{{width:100%;height:auto;border:1px solid #d9dee4}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:14px}}
th,td{{border:1px solid #d9dee4;padding:7px 10px;text-align:right}}
th{{background:#0B2535;color:#fff}} td:first-child,th:first-child{{text-align:left}}
.note{{background:#fff;border:1px solid #d9dee4;padding:14px 18px}}
strong{{color:#0B2535}}
</style></head><body>
<header><h1>ワイド→中央の変換機構＋奪取後の出し方</h1>
<p>深掘り優先順位5／2026-12-09／取得済み.fmlens 9試合（2029-08-26〜2029-10-24）、ベレーザ除外7試合を感度として併記</p></header>
<main>
<h2>結論</h2>
<ol>
<li><strong>ワイド入口は中央入口に劣らない。劣るのはハーフスペース入口。</strong>
入口569局面はワイド357（62.7%）・ハーフスペース128（22.5%）・中央84（14.8%）。
同一局面シュート率はワイド15.1%・中央15.5%・ハーフスペース9.4%。
ただしxG/入口は中央0.041、ワイド0.021、ハーフスペース0.014。</li>
<li><strong>中央化は段階的。</strong>ワイド／ハーフスペース入口→中央シュート48局面の手段は
ショートパス到達20・クロス到達19・ミドルパス到達8・運搬1。こぼれ・弾き返しは0。
最後のパスの開始レーンはハーフスペース16・中央10・ワイド2で、一本でワイド→中央はほぼない
（ファイナルサード発パス1,267本中16本、1.3%）。ワイド入口→中央シュートは中央値12.8秒・パス3本。</li>
<li><strong>奪取直後に後ろへ出す局面の方がシュートまで行く。ただし速攻としてではない。</strong>
1本目がある奪取713局面で同一局面シュート率は後ろ14.9%（27/181）・横11.8%（12/102）・前8.4%（36/430）。
15秒内シュートは後ろ1.1%・前2.6%と逆転し、後ろは到達率86.2%（前70.7%）と2本目の前進（67%）で差がつく
「確保→前へ出直す」形である。</li>
<li><strong>交絡は残る。</strong>後ろへ出す局面の奪取位置は中央値で11m高い（ay -12.9m対-23.9m）。
層別後も自陣サードで後ろ15.1%対前5.8%と差は残るが、方向そのものの効果とは未分離。</li>
</ol>
<h2>入口→シュート（同一局面接続）</h2>
{img("entry-to-shot.png", "入口レーンから同一局面の結末まで")}
<table><tr><th>入口レーン</th><th>入口局面</th><th>シュート率</th><th>中央シュート率</th><th>xG/入口</th><th>ベレーザ除外 中央シュート率</th></tr>
<tr><td>ワイド</td><td>357（62.7%）</td><td>15.1%（54）</td><td>10.4%（37）</td><td>0.021</td><td>10.6%（30/284）</td></tr>
<tr><td>ハーフスペース</td><td>128（22.5%）</td><td>9.4%（12）</td><td>8.6%（11）</td><td>0.014</td><td>8.9%（9/101）</td></tr>
<tr><td>中央</td><td>84（14.8%）</td><td>15.5%（13）</td><td>11.9%（10）</td><td>0.041</td><td>14.5%（10/69）</td></tr></table>
{img("centralize-means.png", "中央化の手段と一本での横移動")}
{img("pitch-entry-shot.png", "入口位置とシュート位置")}
<h2>奪取後の出し方</h2>
{img("regain-direction.png", "奪取後1本目の方向とシュート率")}
<table><tr><th>層別</th><th>後ろ</th><th>横</th><th>前</th></tr>
<tr><td>全体（713局面）</td><td>14.9%（27/181）</td><td>11.8%（12/102）</td><td>8.4%（36/430）</td></tr>
<tr><td>自陣サード奪取</td><td>15.1%（11/73）</td><td>11.5%（7/61）</td><td>5.8%（15/258）</td></tr>
<tr><td>ミドルサード奪取</td><td>16.3%（15/92）</td><td>6.5%（2/31）</td><td>12.9%（20/155）</td></tr>
<tr><td>相手前方7人以上</td><td>14.4%（23/160）</td><td>11.8%（11/93）</td><td>7.6%（28/368）</td></tr>
<tr><td>相手パス未完了の直後</td><td>16.4%（10/61）</td><td>15.9%（7/44）</td><td>7.8%（11/141）</td></tr>
<tr><td>自チームのこぼれ回収等</td><td>11.5%（9/78）</td><td>6.2%（2/32）</td><td>11.2%（18/161）</td></tr></table>
{img("regain-strata.png", "奪取の層別")}
<h2>反証条件付き候補</h2>
<div class="note">
<p><strong>候補1</strong> A-1運用の明文化を次戦検証ポイントに入れる。反証条件:
今後3試合分を加えて自陣サード奪取で後ろと前の差が消える、または後ろの到達率が前と同水準以下になれば
「良い奪取の目印」に格下げする。</p>
<p><strong>候補2</strong> ワイド入口後の供給手段別（即クロス／内側パス／作り直し）集計を追加する。反証条件:
即クロスの中央シュート率・xG/入口が内側パスと同水準以上なら段階的中央化の含意を取り下げる。</p>
<p><strong>候補3</strong> ハーフスペース入口は候補に回さず観察項目として残す。</p>
</div>
<h2>承認事項</h2>
<ol>
<li>候補1（A-1運用の明文化を次戦検証ポイントに入れる）を承認してよいか。</li>
<li>候補2（ワイド入口後の供給手段別集計の追加）を承認してよいか。</li>
<li>本成果物をGitHubへプッシュしてよいか（ミラー反映済み、プッシュは未実施）。</li>
<li>ハーフスペース入口の低さを次回の深掘り候補として残してよいか。</li>
</ol>
<p>定義・母数・再現手順は同フォルダのMarkdownとPythonスクリプト冒頭に固定した。
プレーモデルは今シーズン固定で、本書はモデル自体の検証ではなく戦略の実現検証である（参照: H-2、H-3、A-1）。</p>
</main></body></html>
"""
dest = FILES / "wide-to-central-and-regain-distribution-analysis.html"
dest.write_text(html)
print("wrote", dest, len(html))
