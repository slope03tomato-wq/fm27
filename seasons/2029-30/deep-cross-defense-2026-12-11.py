#!/usr/bin/env python3
"""Q-094 深いクロス6m以内の守備記録（2026-12-11夜）

定義（事前固定、新規探索なし）:
- 母数=Q-092明細274本のうち深さ帯「6m以内」145本（ノジマ96/相手49）。
  Q-084明細と日付+tick+陣営+行き先の一致をassert。対照は6m超129本。
- 行き先はQ-084分類そのまま（完了/GK/外/種別24処理/他処理・相手保持/他）。
  「相手保持」は攻撃側から見た相手＝守備側。GK=次のボールイベントが守備側GK
  （捕球の瞬間の証明ではない）。次イベントの選手・種別・間隔・場所は代理記録。
- 両軍を鏡像で並べ、試合別・ベレーザ除外・蹴ったレーン・クロス種別・
  次イベント選手と種別・10秒内シュートを記述。小母数、p値なし。
- 相手分に人数・弾道列（t20d）は無いので、質・人数は推測で埋めない。
- 決定C維持、判定不変。既存JSONのみ、数秒。
"""
import json, collections, statistics as st, pathlib
HERE = pathlib.Path(__file__).parent
comp = json.loads((HERE/"cross-composition-2026-12-11.json").read_text())
dest = json.loads((HERE/"cross-destination-census-2026-12-11.json").read_text())
rows = comp["rows"]
key = lambda r:(r["date"],r["tick"],r["side"],r["destination"])
assert sorted(map(key,rows))==sorted(map(key,dest["rows"])), "Q-084と不一致"
assert len(rows)==274
deep=[r for r in rows if r["band4"]=="6m以内"]; rest=[r for r in rows if r["band4"]!="6m以内"]
assert len(deep)==145 and collections.Counter(r["side"] for r in deep)=={"ノジマ":96,"相手":49}
CATS=["完了","GK","外","種別24処理","他処理・相手保持","他・自軍継続","30秒内イベントなし"]
def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def summ(rs):
    out={"n":len(rs)}
    for c in CATS:
        s=[r for r in rs if r["destination"]==c]
        if s: out[c]={"n":len(s),"next_sec_med":med([r["next_sec"] for r in s]),
          "depth_med":med([r["depth_m"] for r in s]),"angle_med":med([r["goal_angle_deg"] for r in s]),
          "shots10_own_any":sum(1 for r in s if r["shots10_own"]>0),
          "shots10_opp_any":sum(1 for r in s if r["shots10_opp"]>0),
          "next_players":collections.Counter(r["next_player"] for r in s if r["next_player"]).most_common(),
          "next_types":dict(collections.Counter(r["next_type"] for r in s if r["next_type"] is not None)),
          "next_thirds":dict(collections.Counter(r["next_third"] for r in s if r["next_third"])),
          "types":dict(collections.Counter(r["type"] for r in s)),
          "lanes":dict(collections.Counter(r["lane0"] for r in s))}
    return out
T={}
for name,rs in [("deep",deep),("rest",rest)]:
    T[name]={s:summ([r for r in rs if r["side"]==s]) for s in ("ノジマ","相手")}
    T[name+"_beleza_excluded"]={s:summ([r for r in rs if r["side"]==s and not r["beleza"]]) for s in ("ノジマ","相手")}
    T[name+"_beleza_only"]={s:summ([r for r in rs if r["side"]==s and r["beleza"]]) for s in ("ノジマ","相手")}
matches=[]
for d in sorted({r["date"] for r in rows}):
    m={"date":d,"opponent":next(r["opponent"] for r in rows if r["date"]==d)}
    for s in ("ノジマ","相手"):
        rs=[r for r in deep if r["date"]==d and r["side"]==s]
        m[s]={"n":len(rs),**{c:sum(1 for r in rs if r["destination"]==c) for c in CATS if any(r["destination"]==c for r in rs)}}
    matches.append(m)
extra={}
for s in ("ノジマ","相手"):
    rs=[r for r in deep if r["side"]==s]
    extra[s]={
      "kickers":collections.Counter(r["kicker"] for r in rs).most_common(),
      "lanes_x_dest":{l:dict(collections.Counter(r["destination"] for r in rs if r["lane0"]==l)) for l in sorted({r["lane0"] for r in rs})},
      "minute_bands":{b:dict(collections.Counter(r["destination"] for r in rs if lo<=r["minute"]<hi)) for b,lo,hi in [("0-30",0,30),("30-60",30,60),("60+",60,999)]},
      "defense_next_players_all":collections.Counter(r["next_player"] for r in rs if r["destination"] in ("GK","種別24処理","他処理・相手保持") and r["next_player"]).most_common(),
      "gk_next_sec":sorted(r["next_sec"] for r in rs if r["destination"]=="GK" and r["next_sec"] is not None),
      "completed_rows":[{k:r[k] for k in ("date","opponent","minute","kicker","lane0","depth_m","goal_angle_deg","next_sec","next_player","next_type","shots10_own")} for r in rs if r["destination"]=="完了"],
    }
out={"title":"Q-094 深いクロス6m以内の守備記録（2026-12-11夜）","definitions":__doc__,
     "tables":T,"matches_deep":matches,"extra":extra,"rows_deep":deep}
(HERE/"deep-cross-defense-2026-12-11.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
for name in ("deep","rest","deep_beleza_excluded","deep_beleza_only"):
    print(name)
    for s,v in T[name].items():
        print(" ",s,v["n"],{c:v[c]["n"] for c in CATS if c in v})
        for c in CATS:
            if c in v: print("   ",c,{k:v[c][k] for k in ("next_sec_med","depth_med","angle_med","shots10_own_any","shots10_opp_any","next_types","next_thirds","types")})
print(json.dumps(matches,ensure_ascii=False))
print(json.dumps(extra,ensure_ascii=False,indent=1))

# 深さの内訳（負=記録座標がゴールラインの外側）と図
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f or "NotoSansJP" in f:
        plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
sub={}
for s in ("ノジマ","相手"):
    rs=[r for r in deep if r["side"]==s]
    sub[s]={b:{"n":len(x:=[r for r in rs if lo(r)]),**dict(collections.Counter(r["destination"] for r in x))}
            for b,lo in [("0m以下",lambda r:r["depth_m"]<=0),("0〜3m",lambda r:0<r["depth_m"]<=3),("3〜6m",lambda r:3<r["depth_m"]<=6)]}
out["subdepth"]=sub
(HERE/"deep-cross-defense-2026-12-11.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print("subdepth",json.dumps(sub,ensure_ascii=False))
cats=["完了","GK","種別24処理","他処理・相手保持","外"]
cols=["#c0392b","#2471a3","#e67e22","#7d8a99","#d5d8dc"]
fig,ax=plt.subplots(1,3,figsize=(15,4.6))
groups=[("ノジマの6m以内\n96本",T["deep"]["ノジマ"]),("相手の6m以内\n49本",T["deep"]["相手"]),
        ("ノジマの6m超\n78本",T["rest"]["ノジマ"]),("相手の6m超\n51本",T["rest"]["相手"])]
for i,(lab,v) in enumerate(groups):
    left=0
    for c,col in zip(cats,cols):
        n=v.get(c,{}).get("n",0); ax[0].barh(i,100*n/v["n"],left=left,color=col,label=c if i==0 else None)
        if n: ax[0].text(left+50*n/v["n"],i,str(n),ha="center",va="center",fontsize=9,color="white")
        left+=100*n/v["n"]
ax[0].set_yticks(range(4),[g[0] for g in groups]); ax[0].invert_yaxis()
ax[0].set_xlabel("割合%（数字=本数、他は省略）"); ax[0].set_title("行き先：差は6m以内のGKと完了"); ax[0].legend(fontsize=8,loc="lower center",bbox_to_anchor=(.5,-.32),ncol=3)
for j,s in enumerate(("ノジマ","相手")):
    rs=[r for r in deep if r["side"]==s]
    for c,col in zip(cats,cols):
        x=[r for r in rs if r["destination"]==c]
        ax[1].scatter([r["lx0"] for r in x],[r["depth_m"] for r in x],s=28,c=col,alpha=.8,marker="o" if s=="ノジマ" else "x",label=s if c=="完了" else None)
ax[1].axhline(0,color="k",lw=1); ax[1].set_xlabel("蹴った横位置 lx (m)"); ax[1].set_ylabel("ゴールラインからの深さ (m)")
ax[1].set_title("6m以内の蹴った場所（○ノジマ ×相手）"); ax[1].legend(fontsize=9)
labels=list(sub["ノジマ"]); xpos=range(3)
for k,s in enumerate(("ノジマ","相手")):
    ax[2].bar([i+.2*k-.1 for i in xpos],[100*sub[s][b].get("GK",0)/sub[s][b]["n"] for b in labels],width=.38,
              label=f"{s}のクロス→GK",color="#2471a3" if s=="相手" else "#aed6f1")
    for i,b in enumerate(labels):
        ax[2].text(i+.2*k-.1,100*sub[s][b].get("GK",0)/sub[s][b]["n"]+1,f'{sub[s][b].get("GK",0)}/{sub[s][b]["n"]}',ha="center",fontsize=9)
ax[2].set_xticks(list(xpos),labels); ax[2].set_ylabel("GK行き %"); ax[2].set_title("深さの内訳とGK行き"); ax[2].legend(fontsize=9); ax[2].set_ylim(0,55)
fig.tight_layout(); fig.savefig(HERE/"deep-cross-defense-2026-12-11.png",dpi=160,bbox_inches="tight")
print("figure done")
