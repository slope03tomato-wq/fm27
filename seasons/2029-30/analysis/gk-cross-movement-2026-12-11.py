#!/usr/bin/env python3
"""Q-101 GK前進の全クロス記録（2026-12-11夜）。

問い: Q-097「深いクロス145本ではうちのGKの前進量が大きめ（+0.42m 対
+0.01m）、ただし高い・遅い球と結果で条件づけた量」は、深い以外も含めた
オープンプレーのクロス全件でどう見えるか。

定義（結果を見る前に固定、Q-097と同一の物差し）:
- 母数=Q-084明細274本（オープンプレー、ノジマ174・相手100）。深さ帯は
  Q-092の4帯（蹴った位置のゴールラインからの距離 depth_m: 6m以内／
  6〜11m／11〜16.5m／16.5m以上）。日付+tick+種別+蹴り手で生イベントへ
  一意結合し274/274をassert。6m以内145本はQ-097明細とGK列が一致するか照合。
- 着地=FM.landing_frame、弾道最高点・区分は既存。GK列: 蹴った／着地時点の
  ゴールラインからの記録距離（絶対値はライン後方が普通なので相対と増分を
  読む）、前進量=着地−蹴った時点、横移動量、総移動距離、着地ボールまでの距離。
- 主の読みは結果で条件づけない両軍×深さ帯、両軍×弾道、両軍×飛行時間帯。
  行き先別（完了/GK/他）は結果の後の量として副次に置く。前進量は飛行時間の
  関数でもあるため飛行秒数を必ず併記し、1秒あたりは短い飛行で荒れるので
  飛行1秒以上の部分集合の参考値まで。
- 記述のみ、p値なし、ベレーザ除外感度、質（球の置き所・能力・設定）未分離。
  決定C維持、判定不変、介入の見返り未測定。「出て収める手柄」にしない。
出力: .json/.png。.mdは手書き。--derivedで明細キャッシュから表と図のみ。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="gk-cross-movement-2026-12-11"
BANDS=["6m以内","6〜11m","11〜16.5m","16.5m以上"]
def band(d): return BANDS[0] if d<=6 else BANDS[1] if d<=11 else BANDS[2] if d<=16.5 else BANDS[3]

def extract():
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    S,B,FM=PS.S,PS.B,PS.FM
    rows=json.loads((BASE/"cross-composition-2026-12-11.json").read_text())["rows"]
    assert len(rows)==274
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
                f=M.frames[j]; blx,bay=s*f["blx"],s*f["bay"]; att=[];dfn=[];gk=None
                for pid,p in f["pos"].items():
                    q=dict(pid=pid,lx=s*p["lx"],ay=s*p["ay"],team=p["team"],slot=p["slot"])
                    if p["team"]==other and p["slot"]==FM.frame_gk_slot(other): gk=q
                    elif p["team"]==team and p["slot"]!=FM.frame_gk_slot(team) and pid!=r["kicker_id"]: att.append(q)
                    elif p["team"]==other: dfn.append(q)
                assert gk is not None
                return dict(ball=(blx,bay),gk_pid=gk["pid"],
                    att_box=sum(FM.in_box(p["lx"],p["ay"],halfL) for p in att),
                    def_box=sum(FM.in_box(p["lx"],p["ay"],halfL) for p in dfn),
                    gk_depth=round(halfL-gk["ay"],2),gk_lx=round(gk["lx"],2),
                    gk_ball=round(math.hypot(gk["lx"]-blx,gk["ay"]-bay),2),
                    near_att=round(min(math.hypot(p["lx"]-blx,p["ay"]-bay) for p in att),2),
                    near_def=round(min(math.hypot(p["lx"]-blx,p["ay"]-bay) for p in dfn),2))
            k,l=snap(i),snap(land_i)
            row={kk:r.get(kk) for kk in ("date","opponent","side","minute","tick","type","kicker","kicker_id","lx0","ay0","lane0","depth_m","beleza","destination","shots10_own","shots10_opp","next_player","next_sec")}
            flight=round((M.clock[land_i]-M.clock[i])/4,2); adv=round(l["gk_depth"]-k["gk_depth"],2)
            row.update(band4=band(r["depth_m"]),halfL=round(halfL,3),land_how=land_how,
                flight_sec=flight,height_m=round(height,2),height_class=FM.height_class(height),
                land_lx=round(l["ball"][0],2),land_depth_m=round(halfL-l["ball"][1],2),
                land_in_box=FM.in_box(l["ball"][0],l["ball"][1],halfL),
                gk_pid=k["gk_pid"],gk_advance_m=adv,
                gk_lateral_m=round(abs(l["gk_lx"]-k["gk_lx"]),2),
                gk_move_m=round(math.hypot(adv,l["gk_lx"]-k["gk_lx"]),2),
                gk_advance_per_sec=round(adv/flight,2) if flight>=1 else None)
            for pre,x in (("kick",k),("land",l)):
                for kk in ("att_box","def_box","gk_depth","gk_lx","gk_ball","near_att","near_def"):
                    row[f"{pre}_{kk}"]=x[kk]
            out.append(row)
        print(m["date"],"累計",len(out),flush=True)
    assert len(out)==274
    return out

def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def summ(rs):
    if not rs: return {"n":0}
    return dict(n=len(rs),
      medians={k:med([r[k] for r in rs]) for k in ("kick_gk_depth","land_gk_depth","gk_advance_m","gk_lateral_m","gk_move_m","flight_sec","height_m","land_depth_m","land_gk_ball","kick_att_box","kick_def_box","gk_advance_per_sec")},
      advance_ge1=sum(r["gk_advance_m"]>=1 for r in rs),
      advance_gt0=sum(r["gk_advance_m"]>0 for r in rs),
      retreat_le_m05=sum(r["gk_advance_m"]<=-0.5 for r in rs),
      dest=dict(collections.Counter(r["destination"] for r in rs)),
      height_class=dict(collections.Counter(r["height_class"] for r in rs)))
def main():
    cache=BASE/f"{STEM}.json"
    rows=json.loads(cache.read_text())["rows"] if "--derived" in sys.argv and cache.exists() else extract()
    # Q-097照合
    q97=json.loads((BASE/"deep-cross-frames-2026-12-11.json").read_text())["rows"]
    idx={(r["date"],r["tick"],r["kicker_id"]):r for r in rows}
    chk=dict(n=len(q97),matched=0,gk_advance_match=0,kick_depth_match=0)
    for r in q97:
        x=idx.get((r["date"],r["tick"],r["kicker_id"]))
        if x: chk["matched"]+=1; chk["gk_advance_match"]+=abs(x["gk_advance_m"]-r["gk_advance_m"])<0.01; chk["kick_depth_match"]+=abs(x["kick_gk_depth"]-r["kick_gk_depth"])<0.01
    T={}
    for name,rs in [("all",rows),("beleza_excluded",[r for r in rows if not r["beleza"]])]:
        T[name]={}
        for s in ("ノジマ","相手"):
            x=[r for r in rs if r["side"]==s]
            T[name][s]=dict(total=summ(x),
              by_band={b:summ([r for r in x if r["band4"]==b]) for b in BANDS},
              deep_vs_rest={"6m以内":summ([r for r in x if r["band4"]=="6m以内"]),"6m超":summ([r for r in x if r["band4"]!="6m以内"])},
              by_height={b:summ([r for r in x if r["height_class"]==b]) for b in ("ローボール","ミドルボール","ハイボール")},
              by_flight={b:summ([r for r in x if f(r)]) for b,f in [("1秒未満",lambda r:r["flight_sec"]<1),("1〜2秒",lambda r:1<=r["flight_sec"]<2),("2秒以上",lambda r:r["flight_sec"]>=2)]},
              band_x_height={f"{b}|{h}":summ([r for r in x if r["band4"]==b and r["height_class"]==h]) for b in BANDS for h in ("ローボール","ミドルボール","ハイボール")},
              by_dest_secondary={c:summ([r for r in x if r["destination"]==c]) for c in sorted(set(r["destination"] for r in x))},
              land_depth={b:summ([r for r in x if f(r)]) for b,f in [("着地6m以内",lambda r:r["land_depth_m"]<=6),("着地6〜11m",lambda r:6<r["land_depth_m"]<=11),("着地11m超",lambda r:r["land_depth_m"]>11)]})
    # GK選手別（相手は試合で別人、記録のみ）
    gks={}
    for (s,pid),rs in collections.defaultdict(list,{}).items(): pass
    dd=collections.defaultdict(list)
    for r in rows: dd[(r["side"],r["gk_pid"])].append(r)
    gks={f"{s}|{pid}":dict(matches=sorted(set(r["date"] for r in rs)),**summ(rs)) for (s,pid),rs in sorted(dd.items(),key=lambda kv:-len(kv[1]))}
    out=dict(title="Q-101 GK前進の全クロス記録（2026-12-11夜）",definitions=__doc__,q097_check=chk,tables=T,gk_players=gks,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1))
    print("q097_check",chk)
    for name in T:
      print("\n==",name)
      for s in T[name]:
        print(s,"total",json.dumps(T[name][s]["total"],ensure_ascii=False))
        for sec in ("by_band","deep_vs_rest","by_height","by_flight","land_depth","by_dest_secondary"):
          print(" ",sec)
          for c,v in T[name][s][sec].items(): print("   ",c,json.dumps(v,ensure_ascii=False))
    print("\ngk_players"); 
    for k,v in gks.items(): print(k,v["n"],v["medians"],v["matches"])
    # 図
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f:
            plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    fig,ax=plt.subplots(1,3,figsize=(15,4.8))
    # 帯別前進（結果で分けない）
    for i,b in enumerate(BANDS):
        for j,s in enumerate(("ノジマ","相手")):
            x=[r for r in rows if r["side"]==s and r["band4"]==b]
            c="#7d8a99" if s=="ノジマ" else "#2471a3"
            ax[0].scatter([i-0.18+j*0.36]*len(x),[r["gk_advance_m"] for r in x],c=c,s=28,alpha=.75,label=("相手GK（ノジマのクロス）" if s=="ノジマ" else "うちのGK（相手のクロス）") if i==0 else None)
            ax[0].plot([i-0.32+j*0.36,i-0.04+j*0.36],[med([r["gk_advance_m"] for r in x])]*2,color="k",lw=2)
            ax[0].text(i-0.18+j*0.36,4.6,f"{len(x)}",ha="center",fontsize=9)
    ax[0].axhline(0,color="k",lw=1); ax[0].set_xticks(range(4),BANDS); ax[0].set_ylim(-3,5.2)
    ax[0].set_xlabel("蹴った位置の深さ帯"); ax[0].set_ylabel("GK前進量 蹴った→着地 (m)")
    ax[0].set_title("深さ帯別（結果で分けない、黒線=中央値）"); ax[0].legend(fontsize=8,loc='lower left')
    for s,c,mk in (("ノジマ","#7d8a99","o"),("相手","#2471a3","x")):
        x=[r for r in rows if r["side"]==s]
        ax[1].scatter([r["flight_sec"] for r in x],[r["gk_advance_m"] for r in x],c=c,marker=mk,s=36,alpha=.8,label="ノジマのクロス→相手GK" if s=="ノジマ" else "相手のクロス→うちのGK")
    ax[1].axhline(0,color="k",lw=1); ax[1].set_xlabel("飛行時間 (秒)"); ax[1].set_ylabel("GK前進量 (m)")
    ax[1].set_title("飛行時間と前進（時間の関数でもある）"); ax[1].legend(fontsize=8)
    groups=[]
    for s in ("ノジマ","相手"):
        for h in ("ローボール","ミドルボール","ハイボール"): groups.append((f"{s}\n{h[:3]}",s,h))
    for i,(lab,s,h) in enumerate(groups):
        x=[r for r in rows if r["side"]==s and r["height_class"]==h]
        ax[2].scatter([i]*len(x),[r["gk_advance_m"] for r in x],c="#2471a3" if s=="相手" else "#7d8a99",s=28,alpha=.75)
        ax[2].plot([i-0.25,i+0.25],[med([r["gk_advance_m"] for r in x])]*2,color="k",lw=2)
        ax[2].text(i,4.6,f"{len(x)}本",ha="center",fontsize=9)
    ax[2].axhline(0,color="k",lw=1); ax[2].set_xticks(range(len(groups)),[g[0] for g in groups],fontsize=9); ax[2].set_ylim(-3,5.2)
    ax[2].set_ylabel("GK前進量 (m)"); ax[2].set_title("弾道別（クロスの陣営で表示）")
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160,bbox_inches="tight")
    print("figure done")
if __name__=="__main__": main()
