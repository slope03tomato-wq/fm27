#!/usr/bin/env python3
"""本文mdの要点＋図版を画像埋め込みHTMLにする。正本は ../sasai-hazekawa-load-analysis.md"""
import base64, pathlib
OUT = pathlib.Path(__file__).resolve().parent
def img(name, alt):
    b = base64.b64encode((OUT / name).read_bytes()).decode()
    return f'<figure><img src="data:image/png;base64,{b}" alt="{alt}"></figure>'
html = f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<title>Sasai／Hazekawaの負荷と代替</title>
<style>body{{font-family:sans-serif;background:#f7f5f1;color:#1c2b36;max-width:980px;margin:0 auto;padding:24px;line-height:1.7}}
h1{{background:#0B2535;color:#fff;padding:18px 22px;border-bottom:4px solid #C49363}}
img{{width:100%;height:auto}} .box{{background:#fff;border:1px solid #d9dee4;padding:14px 20px;margin:16px 0}}</style></head><body>
<h1>Sasai／Hazekawaの負荷と代替（深掘り優先順位2）</h1>
<p>プレーモデル「賢い規律で、個人はさらに輝く」今季固定。モデル自体は検証せず、戦略の実現を見る。母数: .fmlens 9試合（2029-08-26〜2029-10-24）。正本は sasai-hazekawa-load-analysis.md。</p>
<div class="box"><h2>結論</h2>
<p><b>Sasaiは「不在の証拠がないまま機能が集中している」編成リスク、Hazekawaは「不在時にリード時の攻撃が細る」代替不足である。</b></p>
<ul>
<li>Sasai 838分（最多）、不在29分のみ（全てリード時・60分以降）で依存は判定できない。集中は種類の多さ: ファイナルサード受け手188回（チームの14.6%）、コーナー20本（40.8%）、シュート11本（12.8%）の兼任。</li>
<li>Hazekawa不在218分では完了パス483→359本/90と保持が細り、リード時のシュートは14.2→4.4本/90。同点時は逆転（7.2対11.1本/90）するため、依存はスコア条件付き。</li>
<li>代替Nakaoは受け手50.8回/90・前進パス13.3本/90で、Hazekawa（63.7回・18.2本/90）に約2割届かない。</li>
</ul></div>
{img("function-share.png","図1 機能の集中")}
{img("presence-by-score.png","図2 出場有無とシュートのスコア層別")}
{img("load-by-band.png","図3 時間帯別の負荷と関与")}
{img("alternatives.png","図4 代替候補の機能の近さ")}
{img("reception-zones.png","図5 受け手のゾーン分布")}
<div class="box"><h2>承認事項</h2><ol>
<li>Hazekawa不在時の既定をNakaoを内側の受け手に寄せる形として観察してよいか。</li>
<li>Sasaiのコーナー分散を試してよいか（出場上限なし決定は変えない）。</li>
<li>補強基準（受け手55回/90以上・前進パス14本/90以上・スタミナと強靭さがHazekawa超え）を最低条件として置いてよいか。</li>
<li>GitHubへプッシュしてよいか（現時点はミラー反映のみ）。</li></ol></div>
</body></html>"""
(OUT.parent / "sasai-hazekawa-load-analysis.html").write_text(html, encoding="utf-8")
print("html written", len(html))
