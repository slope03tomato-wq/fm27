#!/usr/bin/env python3
"""fm27夜レポート (2026-12-11夜 Q-102) HTML/PDF生成。

- 承認束 approval-bundle-2026-12-12-morning.md を実行のたび読み直し、
  件数(A/B見出し・依頼表行・R行)と見出しを機械集計する。件数を固定しない。
- 05:00空欄4つは束末尾「05:00に残る空欄」節をそのまま載せる。
  凍結後に埋める場合は night-report-2026-12-11-fill.json を置く:
    {"push": "...", "usage": "...", "queue": "...", "files": "..."}
  存在するキーだけ空欄表示を置き換える。無ければ「05:00確定」のまま。
- 芯の数字は night-cross-check-2 / night-summary 等の確定文書からの転記
  (出所明記)。新規集計なし。決定C維持。mod行は作らない。
- 体裁: FORMAT.md→templates/presentation-template.md (結論先行・
  アクションタイトル・主語・深紺#0B2535/スチールブルー#8597B2/金#C49363)。
  試合前プレゼンではないので表紙イラスト・15枚構成は適用せず、夜の報告用に縮めた。
使い方: PYTHONPATH=~/.local/lib/python3.12/site-packages python3 night-report-2026-12-11.py
"""
import html, json, pathlib, re
from weasyprint import HTML

B = pathlib.Path(__file__).resolve().parent
bundle = (B / "approval-bundle-2026-12-12-morning.md").read_text(encoding="utf-8")
fill_p = B / "night-report-2026-12-11-fill.json"
fill = json.loads(fill_p.read_text(encoding="utf-8")) if fill_p.exists() else {}

def headings(prefix):
    return re.findall(rf"^### ({prefix}-\d+)\. (.+)$", bundle, re.M)
A, Bb = headings("A"), headings("B")
R = re.findall(r"^- \*\*(R-\d+)\. ([^*]+)\*\*", bundle, re.M)
req = re.findall(r"^\| (?:\d+|追加\d+) \|", bundle, re.M)
# 依頼表は仙台8+追加のみ (他の表の数字行を避けるため依頼節に限定)
sec = bundle.split("## C.",1)[-1] if "## C." in bundle else bundle
m = re.search(r"依頼.*?(?=\n## R\.)", bundle, re.S)
req_sec = m.group(0) if m else ""
req = re.findall(r"^\| (?:\d+|追加\d+) \|", req_sec, re.M) or req
blanks_sec = bundle.split("## 05:00に残る空欄",1)[-1] if "## 05:00に残る空欄" in bundle else ""
blank_items = re.findall(r"^\d+\. \*\*(.+?)\*\*", blanks_sec, re.M)
print(f"A{len(A)} B{len(Bb)} 依頼{len(req)} R{len(R)} 空欄{blank_items}")
_idx = (B / "analysis-data-index.md").read_text(encoding="utf-8")
_sec = re.split(r"\n## ", _idx.split("## 4. 共通基盤",1)[1])[0]
n_index = len(re.findall(r"^- \*\*", _sec, re.M))  # 索引共通基盤の項数(固定しない)
print(f"索引共通基盤 {n_index}項")
e = html.escape
def rows(items): return "".join(f"<tr><td class=n>{e(i)}</td><td>{e(t)}</td></tr>" for i,t in items)

CSS = """
@page { size: 297mm 167mm; margin: 0; }
* { box-sizing: border-box; }
body { margin:0; font-family:'Noto Sans CJK JP',sans-serif; color:#E8EDF2; background:#0B2535; }
.slide { width:297mm; height:167mm; padding:14mm 16mm 12mm; page-break-after:always; position:relative; overflow:hidden; }
.slide:last-child { page-break-after:auto; }
h1 { font-family:'Noto Serif CJK JP',serif; font-size:30pt; line-height:1.35; margin:6mm 0; }
h2 { font-family:'Noto Serif CJK JP',serif; font-size:21pt; line-height:1.4; margin:0 0 5mm; border-bottom:2px solid #C49363; padding-bottom:3mm;}
.gold{color:#C49363} .sub{color:#8597B2; font-size:12pt} p,li{font-size:13.5pt; line-height:1.65}
.big{font-size:16pt; line-height:1.7} .src{position:absolute; bottom:7mm; left:16mm; right:16mm; color:#8597B2; font-size:9.5pt}
table{border-collapse:collapse; width:100%; font-size:10pt} td{border-bottom:1px solid #2A4356; padding:1.2mm 2mm; line-height:1.45; vertical-align:top}
td.n{color:#C49363; font-weight:bold; width:16mm; white-space:nowrap}
.cols{display:table; width:100%; table-layout:fixed; border-spacing:4mm 0; margin-left:-4mm} .cols>div{display:table-cell; vertical-align:top}
.card{background:#122F44; border:1px solid #2A4356; border-radius:3mm; padding:5mm}
img.full{width:100%; max-height:116mm; object-fit:contain; background:#fff; border-radius:2mm}
img.half{width:100%; max-height:82mm; object-fit:contain; background:#fff; border-radius:2mm}
a{color:#C49363} .warn{color:#E88} ul{margin:2mm 0; padding-left:7mm}
.count{font-size:26pt; color:#C49363; font-weight:bold}
"""
slides = []
slides.append(f"""<section class=slide><p class=sub>fm27 夜ルーティン　2026-12-11 22:00 〜 12-12 06:00 JST　／　ノジマステラ参謀チーム</p>
<h1>ノジマは手前で量と陣地を稼いでいる。<br>ただし稼ぎの大半は通常の作り直しに溶け、<span class=gold>変換は薄いが相手より薄くない</span>。</h1>
<p class=big>① 後方の非対称は本物で、約7割は相手が自分で蹴って終わる形。回収した球の変換は両軍とも薄い。<br>
② 終盤の差は「ほぼ0の近辺」で、疲労の絵はスコア・走行・未完了の3方向とも出なかった。<br>
③ 布陣は推定でなく設定そのものが取れた。残る律速はOI当て先1点で、指示とコンディションは未読＝監督の判断。</p>
<p><b>決定C維持</b>：戦術設定の試行・採用はどの件にも含めない。介入の見返りを測った項目は無く、現行が最適という証明でもない。</p>
<p class=src>芯の正本: night-cross-check-2-2026-12-11.md §3 ／ 数字はすべて分母つき、未承認の候補・定義は確定として書いていない</p></section>""")

slides.append("""<section class=slide><h2>一枚で見ると、量→回収→変換のどこで細るかが分かる</h2>
<img class=full src="night-summary-2026-12-11.png">
<p class=src>night-summary-2026-12-11.png（Q-087）。出所 Q-058/059/060/063/064/068/076/078/084。新規集計なし</p></section>""")

slides.append("""<section class=slide><h2>プレスは「奪う」でなく、相手に質の低い出口を蹴らせる形で効いている</h2>
<div class=cols><div>
<p class=big>後方10秒喪失：ノジマ <b>229/1,171本 19.6%</b> 対 相手 <b>509/1,699本 30.0%</b>（差+10.4pt、ベレーザ除外+7.4ptの幅）。</p>
<ul><li>約7割は未完了パス＋クリア等。クリアの回収率は両軍同率（16.5%対16.5%）で、差は質でなく<b>量</b>（91対176本）。</li>
<li>相手クリア176本→回収101本→エリア内20本→シュート8本。ミドル落下78本からは0本、浅い16本から6本。</li>
<li>ただし浅い分の主成分はクロス／シュート処理で、プレスの成果とは別の母数。鏡像51本はエリア内5・シュート1本＝相手の方がさらに変換できていない。</li></ul></div>
<div><img class=half src="clearance-scenes-2026-12-11-check.png"><p class=sub>クリア回収4場面の検算静止画（Q-077、4/4一致）</p></div></div>
<p class=src>Q-058/064/068/072/076/096。表示遅れ（通常0.25秒）では大きな差は説明できない（Q-060/066）</p></section>""")

slides.append("""<section class=slide><h2>クロスの本体はこぼれでなく、完了するかどうかである</h2>
<p class=big>オープンプレー274本（ノジマ174・相手100）。種別24処理は22.4%対22.0%と同率で、10秒内シュート30/174本中<b>25本が完了クロス</b>から。</p>
<ul><li>完了の事前条件は今夜も分かれなかった。分かれたのは失い方：GK24本は長く作った先、外18本は低くて長い球。</li>
<li>深いクロス（ゴールライン6m以内）の完了差 18/96本18.8% 対 3/49本6.1% は深さ・人数で揃えても残るが、薄い人数＋高い球が受け手から遠くへ落ちる構成で、守備の手柄か蹴り手の質かは未分離。</li>
<li>シュート後のこぼれはほぼ存在しない（攻撃側が次は2/71・2/49本）。こぼれはクロス処理に限る話。</li>
<li>GK配球：短く出して蹴り直す形は両軍で中身が別物。TI-07の指標は初球だけでなく自陣サードからの蹴り直しを併記する候補。</li></ul>
<p class=src>Q-081/084/085/086/090/092/094/097/099/101。介入の見返りは未測定</p></section>""")

slides.append("""<section class=slide><h2>終盤に大きな非対称は残っておらず、疲労とは言えない</h2>
<p class=big>75分より前 +12.9pt、75〜84分は<b>ほぼ0の近辺</b>（境界誤差±3pt級、符号に意味を置かない）。</p>
<ul><li>中身はスコア構成の入れ替わりと、ノジマ自身の後方の未完了パス上昇。走行の落ちはDM/CM固有でなく、関与の落ちとも連動しない。</li>
<li>Hazekawaは試行最多級で未完了43/475本9.1%と一番静か。Sasaiは838分・111.7kmと累積が突出。交代・戦術の提案は含まない。</li>
<li>同点で75分を迎える試合と先制される試合が、次に母数の質を変える。仙台1試合で再判定に届く項目は0件。</li></ul>
<p class=src>Q-047/050/057/060/065/066。コンディション系の値は読んでいない（束B-17の判断）</p></section>""")

slides.append("""<section class=slide><h2>布陣は設定そのものが取れ、律速はOI当て先1点に絞れた</h2>
<p class=big>戦術スナップショット<b>639件</b>、自チーム9/9画面どおり、判別不能だった917/917回が時刻つき設定枠に対応。</p>
<ul><li>保持時／非保持時で長野と浦和がまるごと入れ替わるため、「OIの当て先未特定」は誤差でなく対照の顔ぶれそのもの。</li>
<li>指示・ロール・OI表の中身は解釈していない。キー対応だけ見るかは束B-16。</li>
<li>確認候補2点：2029-10-20ベレーザ戦のHazekawa DM起用、浦和戦62.8分のKitahara DL→WBL。</li>
<li>ジェフはリーグ骨格6人が見え、得点源は不在側。撮影は仙台戦後の基本6枚に絞った。</li></ul>
<p class=src>Q-049/056/059/061/063/069/082。相手能力値は画面照合の門の前＝未承認</p></section>""")

slides.append("""<section class=slide><h2>集計が数えているものは、25場面の再生で自分の目で確かめられる</h2>
<p class=big>再生6本25場面とも判定は座標の上で映像と一致。定義事故は2場面で、どちらも判定を動かす大きさではない。</p>
<div class=cols><div><img class=half src="press-scenes-2026-12-11-check.png"><p class=sub>プレス4場面（Q-051）</p></div>
<div><p>入口（HTML、静止画つきカード6枚・約7分）：<br><a href="night-scenes-2026-12-11.html">night-scenes-2026-12-11.html</a></p>
<ul><li>右SB受領／GK長い配球／終盤被シュート／プレス／クリア回収／GK+外クロス</li>
<li>場面は映像前に機械固定。25場面は率の証拠でなく検算標本</li>
<li>時間が無い場合の見方は入口に明記</li></ul></div></div>
<p class=src>Q-028/034/041/051/077/088、入口Q-055/079/091</p></section>""")

slides.append(f"""<section class=slide><h2>承認は今回分{len(A)}件から選べばよく、後回し可{len(Bb)}件は次回でもよい</h2>
<div class=cols>
<div class=card><span class=count>A {len(A)}</span><p>今回決める分</p></div>
<div class=card><span class=count>B {len(Bb)}</span><p>後回し可</p></div>
<div class=card><span class=count>依頼 {len(req)}</span><p>仙台8件＋追加（別枠）</p></div>
<div class=card><span class=count>R {len(R)}</span><p>報告のみ・承認不要</p></div></div>
<p class=big>(1) 推奨案で全部承認　／　(2) 今回決める分Aだけ承認してBは次回　／　(3) 1つずつ見たい</p>
<p>新規の判断件はB-16（指示／OI当て先を読むか）とB-17（コンディション値を読むか）の2件だけ。戦術設定の試行・採用はどの件にも含めない。</p>
<p class=src>正本: approval-bundle-2026-12-12-morning.md（本レポートは実行時に束を読み直して件数を機械集計）</p></section>""")

slides.append(f"""<section class=slide><h2>A. 今回決める分（{len(A)}件）</h2><table>{rows(A)}</table>
<p>各件の推奨案・後回し可否・理由・出典は承認束が正。本枚は見出しのみ。</p></section>""")
half = (len(Bb)+1)//2
slides.append(f"""<section class=slide><h2>B. 後回し可（{len(Bb)}件）</h2>
<div class=cols><div><table>{rows(Bb[:half])}</table></div><div><table>{rows(Bb[half:])}</table></div></div></section>""")
slides.append(f"""<section class=slide><h2>R. 報告のみ（{len(R)}件）と依頼{len(req)}件</h2>
<div class=cols><div><table>{rows(R[:(len(R)+1)//2])}</table></div><div><table>{rows(R[(len(R)+1)//2:])}</table></div></div>
<p>依頼は仙台表4〜11の8件＋追加分。試合前が望ましいのは版数確認（表10）だけ。詳細は束の依頼表。</p></section>""")

labels = [("push","プッシュ最終再集計"),("usage","使用量"),("queue","完了件数"),("files","変更ファイル一覧")]
items = ""
for k,lab in labels:
    v = fill.get(k)
    items += f"<li><b>{lab}</b>：" + (e(str(v)) if v else "<span class=gold>05:00凍結後に確定（空欄）</span>") + "</li>"
slides.append(f"""<section class=slide><h2>数字が動く所は、05:00凍結後にここへ入る</h2>
<ul class=big>{items}</ul>
<p>束末尾の空欄見出し（機械抽出）：{e('／'.join(blank_items)) if blank_items else '（節なし＝最終化済みの可能性。束を確認）'}</p>
<p>埋め方：<code>night-report-2026-12-11-fill.json</code> に push / usage / queue / files を置いて本スクリプトを再実行する。暫定値を確定のように読まない。</p>
<p class=big>結論の再提示：手前の量は本物、変換は薄いが相手より薄くない。次に母数の質を変えるのは先制される試合と同点の終盤で、今日変える理由は今夜の測定からは出ていない。</p>
<p class=src>成果品本体: night-summary-2026-12-11.png ／ night-scenes-2026-12-11.html ／ analysis-data-index.md（共通基盤{n_index}項・生成時に機械集計） ／ approval-bundle-2026-12-12-morning.md</p></section>""")

doc = f"<!doctype html><html lang=ja><head><meta charset=utf-8><title>fm27夜レポート 2026-12-11夜</title><style>{CSS}</style></head><body>{''.join(slides)}</body></html>"
(B/"night-report-2026-12-11.html").write_text(doc, encoding="utf-8")
HTML(string=doc, base_url=str(B)).write_pdf(str(B/"night-report-2026-12-11.pdf"))
print("slides", len(slides), "pdf", (B/"night-report-2026-12-11.pdf").stat().st_size)
