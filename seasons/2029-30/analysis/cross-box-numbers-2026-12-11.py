#!/usr/bin/env python3
"""Q-099 エリア内人数とクロス：深い145本から全274本へ（2026-12-11夜）。

問い: Q-097「6m以内では相手のエリア内攻撃FPが薄い分が多く、3人以上に
絞っても完了・GK行きの差は残る」は、クロス全件でも同じか。深さ帯が
進むと人数と行き先の関係はどう変わるか。

定義（結果を見る前に固定。物差しはQ-097と同一で新規探索なし）:
- 母数=Q-084オープンプレークロス274本（ノジマ174・相手100）。Q-086明細を
  正としQ-084と日付+tick+陣営+行き先の一致をassert。深さ帯=Q-092の4帯
  （6m以内/6〜11/11〜16.5/16.5m以上、25m超6本は16.5m以上へ合算）。
- 人数・着地・弾道・GK距離はQ-097と同一の作り（エリア16.5m×|lx|<=20.16
  ライン外含む、攻撃FP蹴り手除く・守備FP GK除く、蹴った/着地フレーム、
  FM.landing_frame・max_height・height_class）。6m以内145本がQ-097明細と
  人数・最高点で一致することをassertする（拡張が同じ物差しである検算）。
- 人数層=攻撃FP 1人以下/2人/3人/4人以上（Q-097の3人以上を1段だけ割る。
  結果を見た帯の作り直しはしない）。人数揃え=攻撃FP層での直接標準化
  （基準=両軍合算構成）と反対側率を当てた期待本数。小母数、p値なし。
- 「GK行き」は次イベント代理。質（蹴り手・受け手・寄せ・位置）は未分離。
  決定C維持、判定不変、介入の見返り未測定。
出力: .json/.png。.mdは手書き。--derivedで明細キャッシュから表と図のみ。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="cross-box-numbers-2026-12-11"
BANDS=["6m以内","6〜11m","11〜16.5m","16.5m以上"]
LAYERS=["1人以下","2人","3人","4人以上"]
def band(r): return "16.5m以上" if r["depth_band"] in ("16.5〜25m","25m超") else r["depth_band"]
def layer(n): return "1人以下" if n<=1 else "2人" if n==2 else "3人" if n==3 else "4人以上"

def extract():
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    S,B,FM=PS.S,PS.B,PS.FM
    rows=json.loads((BASE/"completed-cross-conditions-2026-12-11.json").read_text())["rows"]
    base=json.loads((BASE/"cross-destination-census-2026-12-11.json").read_text())["rows"]
    assert len(rows)==len(base)==274
    key=lambda r:(r["date"],r["tick"],r["side"]); bm={key(r):r for r in base}
    assert all(key(r) in bm and bm[key(r)]["destination"]==r["destination"] for r in rows)
    by_date=collections.defaultdict(list)
    for r in rows: by_date[r["date"]].append(r)
    out=[]
    for m in B.collect_matches():
        if m["date"] not in by_date: continue
        M=S.Match(m,{})
        raw,_=B.parse(m["path"]); zmap={f["tick"]:f["ballZ"] for f in raw}
        for f in M.frames:
            f["period"],f["displayTick"]=f["per"],f["dt"]
            f["ballZ"]=zmap.get(f["tick"],0); f["_ball"]=(f["blx"],f["bay"])
        for r in by_date[m["date"]]:
            cand=[e for e in M.events if e["tick"]==r["tick"] and e["eventType"]==r["type"] and e["playerId"]==r["kicker_id"]]
            assert len(cand)==1,(r["date"],r["tick"],len(cand))
            e=cand[0]; team=e["team"]; other="away" if team=="home" else "home"
            assert (team==M.noj)==(r["side"]=="ノジマ")
            s=M.s_of(team); i=e["_i"]; per=M.frames[i]["per"]; halfL=M.halfL
            if e.get("traj"):
                elx,eay=M.conv(per,e["traj"][-1][0],e["traj"][-1][1]); elx,eay=s*elx,s*eay
            else: elx,eay=r["lx0"],r["ay0"]
            rr=dict(frame_idx=i,type=e["eventType"],comp=e["completionTick"],tick=e["tick"],elx=s*elx,eay=s*eay)
            land_i,land_d,land_how=FM.landing_frame(M.frames,rr,M.by_tick)
            height=FM.max_height(M.frames,rr,land_i)
            def snap(j):
                f=M.frames[j]; blx,bay=s*f["blx"],s*f["bay"]
                att=[]; dfn=[]; gk=None
                for pid,p in f["pos"].items():
                    q=dict(pid=pid,lx=s*p["lx"],ay=s*p["ay"],team=p["team"],slot=p["slot"])
                    if p["team"]==other and p["slot"]==FM.frame_gk_slot(other): gk=q
                    elif p["team"]==team and p["slot"]!=FM.frame_gk_slot(team) and pid!=r["kicker_id"]: att.append(q)
                    elif p["team"]==other: dfn.append(q)
                assert gk is not None
                return dict(ball=(blx,bay),
                    att_box=sum(FM.in_box(p["lx"],p["ay"],halfL) for p in att),
                    def_box=sum(FM.in_box(p["lx"],p["ay"],halfL) for p in dfn),
                    gk_depth=round(halfL-gk["ay"],2),
                    gk_ball=round(math.hypot(gk["lx"]-blx,gk["ay"]-bay),2),
                    near_att=round(min(math.hypot(p["lx"]-blx,p["ay"]-bay) for p in att),2),
                    near_def=round(min(math.hypot(p["lx"]-blx,p["ay"]-bay) for p in dfn),2))
            k,l=snap(i),snap(land_i)
            row=dict(r); row.pop("t20d",None)
            row.update(band4=band(r),halfL=round(halfL,3),land_how=land_how,
                flight_sec=round((M.clock[land_i]-M.clock[i])/4,2),
                height_m=round(height,2),height_class=FM.height_class(height),
                land_lx=round(l["ball"][0],2),land_depth_m=round(halfL-l["ball"][1],2),
                land_in_box=FM.in_box(l["ball"][0],l["ball"][1],halfL),
                gk_advance_m=round(l["gk_depth"]-k["gk_depth"],2))
            for pre,x in (("kick",k),("land",l)):
                for kk in ("att_box","def_box","gk_depth","gk_ball","near_att","near_def"):
                    row[f"{pre}_{kk}"]=x[kk]
                row[f"{pre}_box_diff"]=x["att_box"]-x["def_box"]
            row["att_layer"]=layer(k["att_box"])
            out.append(row)
        print(m["date"],"累計",len(out),flush=True)
    assert len(out)==274
    return out

def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def cell(rs):
    if not rs: return {"n":0}
    return dict(n=len(rs),
        dest=dict(collections.Counter(r["destination"] for r in rs)),
        completed=sum(r["destination"]=="完了" for r in rs),
        gk=sum(r["destination"]=="GK" for r in rs),
        out=sum(r["destination"]=="外" for r in rs),
        shots10_any=sum(r["shots10_own"]>0 for r in rs),
        kick_att_med=med([r["kick_att_box"] for r in rs]),
        kick_def_med=med([r["kick_def_box"] for r in rs]),
        kick_diff_med=med([r["kick_box_diff"] for r in rs]),
        land_att_med=med([r["land_att_box"] for r in rs]),
        land_def_med=med([r["land_def_box"] for r in rs]),
        att_gain_med=med([r["land_att_box"]-r["kick_att_box"] for r in rs]),
        att_dist=dict(sorted(collections.Counter(r["kick_att_box"] for r in rs).items())),
        height_med=med([r["height_m"] for r in rs]),
        land_in_box=sum(r["land_in_box"] for r in rs))

def standardize(rs,what):
    # 攻撃FP層で直接標準化（基準=両軍合算）＋反対側率の期待本数
    res={}
    total={L:sum(r["att_layer"]==L for r in rs) for L in LAYERS}
    for s in ("ノジマ","相手"):
        x=[r for r in rs if r["side"]==s]; o=[r for r in rs if r["side"]!=s]
        std=exp=0.0; usable=0
        for L in LAYERS:
            y=[r for r in x if r["att_layer"]==L]; z=[r for r in o if r["att_layer"]==L]
            if y and total[L]: std+=total[L]/len(rs)*sum(r["destination"]==what for r in y)/len(y); usable+=total[L]
            if y and z: exp+=len(y)*sum(r["destination"]==what for r in z)/len(z)
        res[s]=dict(n=len(x),actual=sum(r["destination"]==what for r in x),
            crude=round(sum(r["destination"]==what for r in x)/len(x),4) if x else None,
            standardized=round(std,4),std_coverage=usable,
            expected_at_other_rates=round(exp,1))
    return res

def main():
    cache=BASE/f"{STEM}.json"
    rows=json.loads(cache.read_text())["rows"] if "--derived" in sys.argv and cache.exists() else extract()
    # Q-097検算: 6m以内145本の人数・最高点一致
    q97=json.loads((BASE/"deep-cross-frames-2026-12-11.json").read_text())["rows"]
    key=lambda r:(r["date"],r["tick"],r["side"]); mine={key(r):r for r in rows}
    checks=dict(q97_n=len(q97),
        q97_match=sum(all(mine[key(r)][k]==r[k] for k in ("kick_att_box","kick_def_box","land_att_box","land_def_box","height_m")) for r in q97))
    assert checks["q97_match"]==145, checks
    T={}
    for name,rs in [("all",rows),("beleza_excluded",[r for r in rows if not r["beleza"]])]:
        T[name]=dict(
            by_side={s:cell([r for r in rs if r["side"]==s]) for s in ("ノジマ","相手")},
            by_band={s:{b:cell([r for r in rs if r["side"]==s and r["band4"]==b]) for b in BANDS} for s in ("ノジマ","相手")},
            by_layer={s:{L:cell([r for r in rs if r["side"]==s and r["att_layer"]==L]) for L in LAYERS} for s in ("ノジマ","相手")},
            band_x_ge3={s:{b:{g:cell([r for r in rs if r["side"]==s and r["band4"]==b and (r["kick_att_box"]>=3)==(g=="3人以上")])
                              for g in ("2人以下","3人以上")} for b in BANDS} for s in ("ノジマ","相手")},
            def_layers={s:{b:cell([r for r in rs if r["side"]==s and f(r)]) for b,f in
                [("守備4人以下",lambda r:r["kick_def_box"]<=4),("守備5〜6人",lambda r:5<=r["kick_def_box"]<=6),("守備7人以上",lambda r:r["kick_def_box"]>=7)]} for s in ("ノジマ","相手")},
            diff_layers={s:{b:cell([r for r in rs if r["side"]==s and f(r)]) for b,f in
                [("差-4以下",lambda r:r["kick_box_diff"]<=-4),("差-3〜-2",lambda r:-3<=r["kick_box_diff"]<=-2),("差-1以上",lambda r:r["kick_box_diff"]>=-1)]} for s in ("ノジマ","相手")},
            standardized={w:standardize(rs,w) for w in ("完了","GK")},
            by_lane={s:{b:cell([r for r in rs if r["side"]==s and ("ワイド" in r["lane0"])==(b=="ワイド")]) for b in ("ワイド","ハーフスペース")} for s in ("ノジマ","相手")},
            matches={d:{s:cell([r for r in rs if r["date"]==d and r["side"]==s]) for s in ("ノジマ","相手")} for d in sorted(set(r["date"] for r in rs))})
    out=dict(title="Q-099 エリア内人数とクロス全274本（2026-12-11夜）",definitions=__doc__,
             checks=checks,tables=T,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1))
    print("checks",checks)
    for name in T:
        print("\n==",name)
        for sec in ("by_side","by_band","by_layer","band_x_ge3","def_layers","diff_layers","standardized","by_lane"):
            print(sec,json.dumps(T[name][sec],ensure_ascii=False))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f:
            plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    fig,ax=plt.subplots(1,3,figsize=(15,4.8))
    cols={"ノジマ":"#c0392b","相手":"#2471a3"}
    for j,s in enumerate(("ノジマ","相手")):
        vals=[T["all"]["by_band"][s][b]["kick_att_med"] for b in BANDS]
        ax[0].bar([i+(j-.5)*.36 for i in range(4)],vals,width=.36,color=cols[s],label=s)
        for i,b in enumerate(BANDS):
            c=T["all"]["by_band"][s][b]; ax[0].text(i+(j-.5)*.36,(vals[i] or 0)+.1,f"{c['n']}本",ha="center",fontsize=8)
    ax[0].set_xticks(range(4),BANDS); ax[0].set_ylabel("エリア内攻撃FP 中央値（蹴った時点）")
    ax[0].set_title("深さ帯別の攻撃側人数"); ax[0].legend(); ax[0].set_ylim(0,6)
    for j,s in enumerate(("ノジマ","相手")):
        for i,L in enumerate(LAYERS):
            c=T["all"]["by_layer"][s][L]
            if not c["n"]: continue
            ax[1].bar(i+(j-.5)*.36,c["completed"]/c["n"]*100,width=.36,color=cols[s],label=s if i==0 else None)
            ax[1].text(i+(j-.5)*.36,c["completed"]/c["n"]*100+1,f"{c['completed']}/{c['n']}",ha="center",fontsize=8)
    ax[1].set_xticks(range(4),LAYERS); ax[1].set_ylabel("完了率 (%)"); ax[1].set_title("攻撃FP層別の完了（全274本）"); ax[1].legend()
    for j,s in enumerate(("ノジマ","相手")):
        for i,L in enumerate(LAYERS):
            c=T["all"]["by_layer"][s][L]
            if not c["n"]: continue
            ax[2].bar(i+(j-.5)*.36,c["gk"]/c["n"]*100,width=.36,color=cols[s],label=s if i==0 else None)
            ax[2].text(i+(j-.5)*.36,c["gk"]/c["n"]*100+1,f"{c['gk']}/{c['n']}",ha="center",fontsize=8)
    ax[2].set_xticks(range(4),LAYERS); ax[2].set_ylabel("GK行き率 (%)"); ax[2].set_title("攻撃FP層別のGK行き（次イベント代理）"); ax[2].legend()
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160,bbox_inches="tight")
    print("figure done")
if __name__=="__main__": main()
