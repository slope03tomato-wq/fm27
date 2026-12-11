#!/usr/bin/env python3
"""Q-050 母数の地図 (2026-12-11夜): スコア状態×時間帯で、どの層が今読めて
どの層が何試合級で読めるようになるか。既存明細の切り直しのみ、新規抽出なし。
判定の前倒しはしない。決定C維持。

明細: 1分区間856行 (minute-bins-canonical) / 全保持局面1,918行
(sequence-start-and-duration) / パス9,778行 (night-zone-scan) のうち
スコア列つき完了・遷移先あり8,733行 (press-asymmetry-time Q-047)。
時間帯はF-13と揃えた15分帯＋75〜84分・84分以降 (84分は事後の境)。
スコアはノジマ基準 (区間は区間開始時、局面・パスは各明細の既存列)。

読み方の目安は本束の提案で、承認済み閾値ではない:
  頻度・量: ●=寄与4試合以上かつ両軍とも局面50以上 / ◐=3試合以上かつ
  両軍20以上 (記述のみ) / ○=それ以外。試合数を入れるのは、1試合の中の
  本数が多くても相手・展開と分離できないため。
  シュート・xG: 両軍ともシュート30本 (T-18の30本を物差しに借りた目安)。
到達算術は (a) 9試合平均の1試合あたり (無条件) と (b) その層が出た試合
だけの平均 (条件つき) の2本。スコアの出方は試合次第で、(a)は展開の分布が
今の9試合と同じという強い仮定、(b)は「その展開の試合が何試合要るか」。
"""
import json, math
from pathlib import Path
from collections import Counter

H = Path(__file__).resolve().parent
BANDS = [("0〜15分",0,15),("15〜30分",15,30),("30〜45分",30,45),
         ("45〜60分",45,60),("60〜75分",60,75),("75〜84分",75,84),("84分以降",84,999)]
SCORES = ["リード","同点","ビハインド"]
load = lambda f: json.loads((H/f).read_text())
mb = load("minute-bins-canonical-2026-12-11.json")["rows"]
seq = load("sequence-start-and-duration-2026-12-11.json")["rows"]
pa = load("press-asymmetry-time-2026-12-11.json")["rows"]
nz = load("night-zone-scan-2026-12-11.json")["passes"]
idx = load("analysis-data-index.json")["items"]
assert (len(mb),len(seq),len(pa),len(nz),len(idx)) == (856,1918,8733,9778,17)
DATES = sorted({r["date"] for r in mb}); assert len(DATES)==9

def cell(score,a,b):
    m=[r for r in mb if r["score_state"]==score and a<=r["minute"]<b]
    q=[r for r in seq if r["score"]==score and a<=r["minute"]<b]
    p=[r for r in pa if r["score_nojima"]==score and a<=r["minute"]<b]
    c=lambda rs,k,v: sum(r[k]==v for r in rs)
    sn,so=c(q,"possessing","ノジマ"),c(q,"possessing","相手")
    nm=len({r["date"] for r in m})
    shn=sum(r["nojima_shots"] for r in m); sho=sum(r["opp_shots"] for r in m)
    grade = "●" if nm>=4 and min(sn,so)>=50 else ("◐" if nm>=3 and min(sn,so)>=20 else "○")
    def reach(cur,target):
        if cur>=target: return {"無条件_追加試合":0,"条件つき_その展開の試合":0}
        return {"無条件_追加試合": round((target-cur)/(cur/9),1) if cur else None,
                "条件つき_その展開の試合": round((target-cur)/(cur/nm),1) if cur and nm else None}
    return {"スコア":score,"寄与試合数":nm,"試合":sorted({r['date'] for r in m}),
      "区間数":len(m),"実長分":round(sum(r["actual_minutes_frame_dt"] for r in m),1),
      "局面":{"ノジマ":sn,"相手":so,"オープンプレーあり":sum(bool(r["open_exists"]) for r in q)},
      "完了パス":{"ノジマ":c(p,"side","ノジマ"),"相手":c(p,"side","相手"),
        "自陣サード起点":{"ノジマ":sum(r["side"]=="ノジマ" and r["third0"]=="自陣サード" for r in p),
                          "相手":sum(r["side"]=="相手" and r["third0"]=="自陣サード" for r in p)}},
      "シュート_セットプレー込み":{"ノジマ":shn,"相手":sho},
      "頻度の目安":grade,"xGの目安":"○" if min(shn,sho)<30 else "●",
      "到達算術":{"局面50/軍":reach(min(sn,so),50),"局面100/軍":reach(min(sn,so),100),
                  "シュート30本/軍":reach(min(shn,sho),30)},
      "試合別区間数":{d:sum(r["date"]==d for r in m) for d in DATES if any(r["date"]==d for r in m)}}

cells={s:{n:cell(s,a,b) for n,a,b in BANDS} for s in SCORES}
pooled={}
for s in SCORES:
    pooled[f"{s}・全時間"]=cell(s,0,999); pooled[f"{s}・75分以降"]=cell(s,75,999)
    pooled[f"{s}・60分以降"]=cell(s,60,999); pooled[f"{s}・75分より前"]=cell(s,0,75)
diff={}
for n,a,b in BANDS:
    m=[r for r in mb if a<=r["minute"]<b]
    diff[n]={str(k):{"区間数":v,"試合数":len({r['date'] for r in m if r['score_at_bin_start']==k})}
             for k,v in sorted(Counter(r["score_at_bin_start"] for r in m).items())}

# 未解決17件: 約束と現在値は postmatch-fixed-observation-2026-12-11.md §3 と
# analysis-data-index.json (2026-12-11)。rate=発見標本の1試合あたり。
# (ID, 現在の芯の母数, 1試合あたり, 約束, あと(数値約束のみ), 仕分け, スコア×時間との接続)
U=[
 ("T-01","相手クロス128本(左67/右61)",128/9,"シーズン終わりの一括再集計",None,"シーズン終わり(約束)","xG/本が芯で層別は不可。倍にするのに9試合級"),
 ("T-02","Sasai不在29区間・1試合のみ",29/9,"不在150分",121,"溜まらない/起用次第","不在は全部リード時66分以降。スコア・時間を揃えた対照が先に尽きる"),
 ("T-04","判定中心37局面",37/9,"数値の約束なし・母数待ち",None,"ゆっくり自然","254局面の先の37が芯。層別する余地なし"),
 ("F-05","奪取854局面",854/9,"3試合追加後の主表",None,"次の数試合(3試合で約束到達)","母数は十分。律速は新規分の独立性であって本数ではない"),
 ("T-09","相手GKロング131本(ワイド48)",131/9,"数値の約束なし",None,"相手次第","相手GKが長く蹴るか・ワイドへ蹴るかで1試合の入りが決まる"),
 ("T-10","Tomoe右ワイド受領331回",331/9,"数値の約束なし",None,"母数は足りている","律速は相手SB能力値の欠け。スコア・時間帯の仮説Iだけ層が薄い"),
 ("T-11","自軍コーナー49本(主判定15/27本)",49/9,"数値の約束なし",None,"ゆっくり自然","コーナーは1試合5.4本、主判定の分母はその半分級"),
 ("T-12","GK起点128局面(相手160)",128/9,"次3試合の再集計",None,"次の数試合(3試合で約束到達)","相手対照も同じ速さで溜まる。スコア層別はまだ薄い"),
 ("F-13","相手942局面(75〜84分82)",82/9,"シーズン終わり",None,"シーズン終わり(約束)+展開次第","終盤セルはリードに寄る。同点の終盤が最後まで薄い"),
 ("F-14","ビハインド相手86局面・1試合のみ",None,"他相手のビハインド母数",None,"相手・展開次第(最重要)","本数は86でも試合数1。先制される試合が来るかどうかが全て"),
 ("T-16","ノジマ958局面",958/9,"シーズン終わり",None,"シーズン終わり(約束)","終盤×スコアのセルはF-13と同じ壁"),
 ("T-17","Hazekawa不在189区間",189/9,"不在300分超",112,"次の数試合(起用次第の留保つき)","不在はほぼ終盤。リード終盤セルと重なり疲労・展開と分離しにくい"),
 ("T-18","Otakeシュート15本",15/9,"シュート30本",15,"9試合級","1試合0〜6本。判断点1,553回は十分で、律速はシュート本数だけ"),
 ("T-19","Kiryu出場177区間",177/9,"出場300分超",124,"次の数試合(起用次第)","出場は終盤寄り。T-17と同じ区間を共有"),
 ("T-20","進入者あり261局面/小仮説2は6局面",6/9,"小仮説2: 新規10局面級",10,"本体は自然/小仮説2は溜まらない","本体29局面/試合は十分。20度以上×走って前向きでないセルだけ桁が違う"),
 ("T-21","喪失840回(発見)",840/9,"新規800回級またはシーズン終わり",800,"9試合級","回数は速く溜まるが被シュート15回が芯で、そちらは1.7回/試合"),
 ("F-22","スローイン132本(発見)",132/9,"新規150本級以降の喪失系再集計",150,"10試合級/シーズン終わり寄り","本数だけ数える約束。方向×スコアの層別は想定外"),
]
unres=[]
for i,cur,rate,promise,need,cls,note in U:
    unres.append({"ID":i,"重要度":idx[i]["imp"],"題":idx[i]["title"],"現在":cur,
      "1試合あたり":round(rate,2) if rate else None,"約束":promise,"あと":need,
      "到達_追加試合_算術":round(need/rate,1) if need and rate else None,
      "仕分け":cls,"接続":note})

out={"title":"Q-050 母数の地図: スコア状態×時間帯 (2026-12-11夜)",
 "definitions":{"明細":"1分区間856/全保持局面1,918/パス9,778のうちスコア列つき完了8,733。9試合 2029-08-26〜10-24",
  "時間帯":"15分帯+75〜84分・84分以降 (84分はF-13由来の事後の境)。45〜48分の区間は両ピリオド混在で実長約2分の区間を含む",
  "スコア":"ノジマ基準。区間=区間開始時、局面・パス=既存列。ビハインドは2029-10-20ベレーザ戦のみ",
  "目安":"提案であり承認済み閾値ではない。頻度●=4試合以上かつ両軍局面50以上、◐=3試合以上かつ20以上、○=他。xG=両軍シュート30本(T-18の物差しを借用)",
  "到達算術":"無条件=9試合平均(展開の分布が同じという仮定)、条件つき=その層が出た試合だけの平均。スコアの出方は試合次第で予測ではない",
  "残り試合数":"本束の明細には無い。シーズン終わりまでの断定はせず、追加試合数で示す",
  "判定":"していない。母数の記述と算術まで。決定C維持"},
 "checks":{"区間":len(mb),"局面":len(seq),"パス全":len(nz),"パス完了スコア列つき":len(pa),
   "セル区間合計":sum(cells[s][n]["区間数"] for s in SCORES for n,_,_ in BANDS),
   "セル局面合計":sum(sum(cells[s][n]["局面"][k] for k in ("ノジマ","相手")) for s in SCORES for n,_,_ in BANDS)},
 "cells":cells,"pooled":pooled,"score_diff_bins":diff,"unresolved17":unres,
 "per_match_score_bins":{d:dict(Counter(r["score_state"] for r in mb if r["date"]==d)) for d in DATES}}
assert out["checks"]["セル区間合計"]==856 and out["checks"]["セル局面合計"]==1918
(H/"sample-map-2026-12-11.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f: plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name()
fig,axes=plt.subplots(1,2,figsize=(15,4.6),gridspec_kw={"width_ratios":[1.25,1]})
COL={"●":"#1b7f5a","◐":"#e3b505","○":"#c0392b"}
ax=axes[0]
for i,s in enumerate(SCORES):
    for j,(n,a,b) in enumerate(BANDS):
        c=cells[s][n]
        ax.add_patch(plt.Rectangle((j,i),1,1,facecolor=COL[c["頻度の目安"]],alpha=.82,edgecolor="white",lw=2))
        ax.text(j+.5,i+.68,f"{c['頻度の目安']} {c['寄与試合数']}試合",ha="center",fontsize=10,weight="bold",color="white")
        ax.text(j+.5,i+.42,f"局面 {c['局面']['ノジマ']}/{c['局面']['相手']}",ha="center",fontsize=9,color="white")
        ax.text(j+.5,i+.18,f"シュート {c['シュート_セットプレー込み']['ノジマ']}/{c['シュート_セットプレー込み']['相手']}",ha="center",fontsize=9,color="white")
ax.set_xlim(0,7); ax.set_ylim(0,3); ax.invert_yaxis()
ax.set_xticks([j+.5 for j in range(7)]); ax.set_xticklabels([n for n,_,_ in BANDS],fontsize=10)
ax.set_yticks([i+.5 for i in range(3)]); ax.set_yticklabels(SCORES,fontsize=12)
ax.tick_params(length=0); [sp.set_visible(False) for sp in ax.spines.values()]
ax.set_title("頻度・量の地図（●4試合以上かつ両軍局面50以上／◐記述のみ／○読めない）\n数字は ノジマ/相手。シュートはどのセルも30本に遠く、xGは全セル○",fontsize=11)
ax=axes[1]
rows=[u for u in unres if u["到達_追加試合_算術"]]
rows.sort(key=lambda u:u["到達_追加試合_算術"])
labels=[f"{u['ID']} {u['約束']}" for u in rows]+["F-05 3試合追加","T-12 次3試合"]
vals=[u["到達_追加試合_算術"] for u in rows]+[3,3]
order=sorted(range(len(vals)),key=lambda i:vals[i])
labels=[labels[i] for i in order]; vals=[vals[i] for i in order]
ax.barh(range(len(vals)),vals,color=["#1b7f5a" if v<=7 else "#e3b505" if v<=16 else "#c0392b" for v in vals])
for i,v in enumerate(vals): ax.text(v+.4,i,f"{v:g}試合",va="center",fontsize=10)
ax.set_yticks(range(len(vals))); ax.set_yticklabels(labels,fontsize=10); ax.invert_yaxis()
ax.set_xlabel("約束の母数までの追加試合数（1試合あたり実績からの算術。予測ではない）",fontsize=10)
ax.set_title("数値の約束がある項目の到達距離",fontsize=11); ax.grid(axis="x",alpha=.3); ax.set_axisbelow(True)
fig.tight_layout(); fig.savefig(H/"sample-map-2026-12-11.png",dpi=170)
for s in SCORES:
    for n,_,_ in BANDS:
        c=cells[s][n]; print(s,n,c["頻度の目安"],c["寄与試合数"],"区間",c["区間数"],"局面",c["局面"],"パス",c["完了パス"]["ノジマ"],c["完了パス"]["相手"],"自陣",c["完了パス"]["自陣サード起点"],"シュート",c["シュート_セットプレー込み"],"到達",c["到達算術"])
print("\nPOOLED")
for k,c in pooled.items(): print(k,c["寄与試合数"],c["区間数"],c["局面"],c["シュート_セットプレー込み"],c["到達算術"])
print("\nUNRES"); [print(u) for u in unres]
