#!/usr/bin/env python3
"""Q-073 浅いクリア56本の記録母数と条件 (2026-12-11夜)。

問い: Q-064で相手クリア176本の10秒窓シュート4本は全部、相手自陣サードに
落ちた56本から。Q-068でも回収できた浅い16本から6本。では浅く落ちるのは
どんな条件か。プレスを強めれば増えるという介入の見返りは測らない。

定義 (既存束をそのまま使い、新規は条件列だけ):
- 母数=Q-064主母数267本 (ノジマ91・相手176、自陣サード発オープンプレー
  種別24)。浅い=着地が蹴った側の自陣サード (相手56・ノジマ37本をassert)。
  ピッチ外着地も浅いに含まれる定義なので内/外を必ず分ける。
- 幾何の恒等式を先に分ける: 浅い ⇔ 前進距離 < サード境界までの距離。
  したがって「深くから蹴る」「前進が短い」は発見でなく定義の部品。
  条件として意味があるのは、境界までの距離を揃えた上で前進が短くなる
  条件 (寄せ・レーン・出し手・GK) の側。
- 寄せ=蹴ったフレームの出し手実位置から最寄り相手選手までの距離と
  5m/10m以内の相手人数 (生フレーム、Q-051基盤)。速度・身体の向き・
  ボールの出所 (跳ね返りか保持からか) はこの束では判別しない。
- 価値側はQ-064の10秒窓シュートと、Q-068回収局面 (tick結合) の
  シュートまで。本数が小さいので条件別の価値は判定に使わない。
- 同じ9試合の発見標本の切り直し。信頼区間は出さず分母と試合別を併記。
  決定C維持。
出力: .json/.png。.mdは手書き。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="shallow-clearances-2026-12-11"
Q64=json.loads((BASE/"clearance-recovery-2026-12-11.json").read_text(encoding="utf-8"))
Q68=json.loads((BASE/"cb-recovery-possessions-2026-12-11.json").read_text(encoding="utf-8"))

def enrich(rows):
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    by={(r["date"],r["tick"]):r for r in rows}
    for m in PS.B.collect_matches():
        want={t:r for (d,t),r in by.items() if d==m["date"]}
        if not want: continue
        M=PS.S.Match(m,{})
        for e in M.events:
            r=want.get(e["tick"])
            if r is None or e["eventType"]!=24: continue
            f=M.frames[e["_i"]]; kp=f["pos"].get(e["playerId"])
            r["halfL"]=M.halfL
            if kp is None: r["nearest_opp_m"]=None; continue
            ds=sorted(math.hypot(p["lx"]-kp["lx"],p["ay"]-kp["ay"]) for p in f["pos"].values() if p["team"]!=e["team"])
            tm=sorted(math.hypot(p["lx"]-kp["lx"],p["ay"]-kp["ay"]) for pid,p in f["pos"].items() if p["team"]==e["team"] and pid!=e["playerId"])
            r["nearest_opp_m"]=round(ds[0],2); r["opp_within5"]=sum(d<=5 for d in ds)
            r["opp_within10"]=sum(d<=10 for d in ds); r["nearest_mate_m"]=round(tm[0],2)
            r["mates_within10"]=sum(d<=10 for d in tm)
        print(m["date"],flush=True)
    return rows

def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),1) if xs else None
def rate(rr): return dict(n=len(rr),shallow=sum(r["shallow"] for r in rr),
    pct=round(100*sum(r["shallow"] for r in rr)/len(rr),1) if rr else None,
    shallow_in=sum(r["shallow"] and r["land_in_pitch"] for r in rr))
def bands(rows,key,cuts,labels):
    out={}
    for lab,lo,hi in zip(labels,[-1e9]+cuts,cuts+[1e9]):
        out[lab]=rate([r for r in rows if r.get(key) is not None and lo<=r[key]<hi])
    return out

def main():
    cache=BASE/f"{STEM}.json"
    if "--derived" in sys.argv and cache.exists():
        rows=json.loads(cache.read_text(encoding="utf-8"))["rows"]
    else:
        rows=[dict(r) for r in Q64["rows"] if r["main"]]; enrich(rows)
        q68={(r["date"],r["tick"]):r for r in Q68["rows"]}
        for r in rows:
            r["shallow"]=r["land_third"]=="自陣サード"
            r["need_m"]=round(-r["halfL"]/3-r["ay0"],2)  # 境界まで
            r["shortfall_m"]=round(r["need_m"]-r["forward_m"],2)
            x=q68.get((r["date"],r["tick"]))
            r["q068_shots_open"]=x["shots_open"] if x else None
            r["q068_cohort"]=x["cohort"] if x else None
    assert len(rows)==267
    assert sum(r["shallow"] for r in rows if r["side"]=="相手")==56
    assert sum(r["shallow"] for r in rows if r["side"]=="ノジマ")==37
    T={}
    for side in ("相手","ノジマ"):
        rr=[r for r in rows if r["side"]==side]; sh=[r for r in rr if r["shallow"]]; de=[r for r in rr if not r["shallow"]]
        fp=[r for r in rr if not r["kicker_gk"]]
        T[side]=dict(
         total=rate(rr), field=rate(fp), gk=rate([r for r in rr if r["kicker_gk"]]),
         shallow_in_pitch=sum(r["land_in_pitch"] for r in sh),
         recovery_shallow=dict(collections.Counter(r["recovery"] for r in sh)),
         recovery_deep=dict(collections.Counter(r["recovery"] for r in de)),
         medians={k:dict(shallow=med([r.get(k) for r in sh]),deep=med([r.get(k) for r in de]))
                  for k in ("ay0","need_m","forward_m","clearance_m","flight_sec","nearest_opp_m","opp_within10","nearest_mate_m","minute","end_closest_m")},
         by_need=bands(fp,"need_m",[10,20,30],["境界まで10m未満","10-20m","20-30m","30m以上"]),
         by_pressure=bands(fp,"nearest_opp_m",[3,6,10],["最寄り3m未満","3-6m","6-10m","10m以上"]),
         by_lane={k:rate([r for r in fp if r["lane0"]==k]) for k in sorted({r["lane0"] for r in fp})},
         by_group={k:rate([r for r in fp if r["kicker_group"]==k]) for k in sorted({r["kicker_group"] for r in fp})},
         by_score={k:rate([r for r in rr if r["score_nojima"]==k]) for k in ("同点","リード","ビハインド")},
         late=dict(before75=rate([r for r in rr if r["minute"]<75]),from75=rate([r for r in rr if r["minute"]>=75])),
         by_match={d:rate([r for r in rr if r["date"]==d]) for d in sorted({r["date"] for r in rr})},
         beleza=dict(beleza=rate([r for r in rr if r["beleza"]]),other=rate([r for r in rr if not r["beleza"]])),
         # 境界までの距離を揃えた寄せ (FP, 20mで二分 x 最寄り6m)
         need_x_pressure={f"{a}/{b}":rate([r for r in fp if (r["need_m"]<20)==(a=="境界20m未満") and r.get("nearest_opp_m") is not None and (r["nearest_opp_m"]<6)==(b=="最寄り6m未満")])
                          for a in ("境界20m未満","境界20m以上") for b in ("最寄り6m未満","最寄り6m以上")},
         forward_by_pressure={k:med([r["forward_m"] for r in fp if r.get("nearest_opp_m") is not None and lo<=r["nearest_opp_m"]<hi])
                              for k,lo,hi in (("3m未満",0,3),("3-6m",3,6),("6-10m",6,10),("10m以上",10,1e9))},
         shots10=dict(shallow=sum(r["shots10_opp"] for r in sh),deep=sum(r["shots10_opp"] for r in de),
                      shallow_in=sum(r["shots10_opp"] for r in sh if r["land_in_pitch"])),
         q068=dict(shallow_recovered=sum(r["q068_shots_open"] is not None for r in sh),
                   shallow_shots=sum(r["q068_shots_open"] or 0 for r in sh),
                   deep_recovered=sum(r["q068_shots_open"] is not None for r in de),
                   deep_shots=sum(r["q068_shots_open"] or 0 for r in de)),
         kickers_shallow=collections.Counter(r["kicker"] for r in sh).most_common(8),
         land_lane_shallow=dict(collections.Counter(r["land_lane"] for r in sh)),
         deep20={f"{kind}:{k}":dict(rate(rr),forward_med=med([r["forward_m"] for r in rr]),need_med=med([r["need_m"] for r in rr]))
                 for kind,groups in (("lane",{k:[r for r in fp if r["need_m"]>=20 and r["lane0"]==k] for k in sorted({r["lane0"] for r in fp})}),
                                     ("group",{k:[r for r in fp if r["need_m"]>=20 and r["kicker_group"]==k] for k in sorted({r["kicker_group"] for r in fp})}),
                                     ("press",{f"{lo}-{hi}m":[r for r in fp if r["need_m"]>=20 and lo<=r["nearest_opp_m"]<hi] for lo,hi in ((0,2),(2,3),(3,4.5),(4.5,99))}))
                 for k,rr in groups.items() if rr},
         negative_forward=dict(shallow=sum(r["forward_m"]<=0 for r in sh),all=sum(r["forward_m"]<=0 for r in rr)),
        )
    out=dict(title="Q-073 浅いクリアの条件",definitions="スクリプト冒頭",
             checks=dict(rows=len(rows),pressure_missing=sum(r.get("nearest_opp_m") is None for r in rows)),
             tables=T,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps(T,ensure_ascii=False,indent=1))
    # figure
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f: plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    fig,ax=plt.subplots(1,3,figsize=(15,4.6))
    for side,c in (("相手","#c0392b"),("ノジマ","#2471a3")):
        rr=[r for r in rows if r["side"]==side and not r["kicker_gk"]]
        ax[0].scatter([r["need_m"] for r in rr],[r["forward_m"] for r in rr],s=22,alpha=.65,label=f"{side}FP {len(rr)}本",color=c)
    ax[0].plot([0,40],[0,40],"k--",lw=1); ax[0].set_xlabel("サード境界までの距離 (m)"); ax[0].set_ylabel("前進距離 (m)")
    ax[0].set_title("線より下=浅い (定義の恒等式)"); ax[0].legend(); ax[0].grid(alpha=.3)
    for i,(key,title) in enumerate((("by_need","境界までの距離別 浅い率"),("by_pressure","最寄り相手距離別 浅い率")),1):
        labs=list(T["相手"][key]); x=range(len(labs))
        for j,(side,c) in enumerate((("相手","#c0392b"),("ノジマ","#2471a3"))):
            v=[T[side][key][l]["pct"] or 0 for l in labs]; n=[T[side][key][l]["n"] for l in labs]
            b=ax[i].bar([q+(j-.5)*.38 for q in x],v,.38,label=side,color=c)
            for rect,nn,s in zip(b,n,[T[side][key][l]["shallow"] for l in labs]):
                ax[i].text(rect.get_x()+rect.get_width()/2,rect.get_height()+1,f"{s}/{nn}",ha="center",fontsize=8)
        ax[i].set_xticks(list(x)); ax[i].set_xticklabels(labs,fontsize=8,rotation=15); ax[i].set_ylim(0,100)
        ax[i].set_title(title+" (FPのみ)"); ax[i].legend(); ax[i].grid(axis="y",alpha=.3)
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160)
if __name__=="__main__": main()
