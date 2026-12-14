#!/usr/bin/env python3
"""Q-097 深いクロス145本の人数・弾道・GK距離（2026-12-11夜）。

問い: Q-094「6m以内の差は跳ね返しでなくGK行き14/49本と保持し直し、
ベレーザ以外に集中」は、人数・弾道・GKの出る距離を両軍に足すと
どう見えるか。相手分に無かった列を生フレームで両軍同一に作る。

定義（結果を見る前に固定）:
- 母数=Q-094明細145本（6m以内、ノジマ96・相手49）。日付+tick+種別+
  蹴り手で生イベントへ一意結合し、145/145をassert。行き先はQ-084のまま。
- 座標は攻撃側基準（ay+=攻撃方向、深さ=halfL-ay）。エリア=FM.in_box
  （16.5m×|lx|<=20.16、ライン外含む現行定義）。人数は蹴ったフレームと
  着地フレームの両方で、攻撃FP（蹴り手除く）・守備FP（GK除く）。
  ノジマ分の既存t20d（蹴った時点の人数・最高点）があれば照合に使う。
- 着地=FM.landing_frame（completionTickが8秒以内ならそれ、無ければ実軌跡
  最接近）、弾道最高点=FM.max_height、弾道区分=FM.height_class。
  着地の実ボール位置を主とし、軌跡終点は明細に併記（Q-088の外の罠に注意）。
- GK距離: 蹴った時点・着地時点の守備GKのゴールラインからの距離
  （出ている距離）、横位置、着地ボールまでの距離、蹴ってから着地までの
  GKの前進量（ラインからの距離の増分）。「GK行き」分類自体は次イベント
  代理のままで、飛び出し・捕球の証明にはしない。
- 記述のみ: 両軍×行き先の中央値、ベレーザ除外、GK行きと完了の対照。
  小母数、p値なし、質（蹴り手・受け手の能力、寄せ）は未分離。
  決定C維持、判定不変、介入の見返り未測定。
出力: .json/.png。.mdは手書き。--derivedで明細キャッシュから表と図のみ。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="deep-cross-frames-2026-12-11"
CATS=["完了","GK","外","外・再開経由","種別24処理","他処理・相手保持","他・自軍継続","30秒内イベントなし"]

def extract():
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    S,B,FM=PS.S,PS.B,PS.FM
    deep=json.loads((BASE/"deep-cross-defense-2026-12-11.json").read_text())["rows_deep"]
    assert len(deep)==145
    by_date=collections.defaultdict(list)
    for r in deep: by_date[r["date"]].append(r)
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
                    gk_depth=round(halfL-gk["ay"],2),gk_lx=round(gk["lx"],2),
                    gk_ball=round(math.hypot(gk["lx"]-blx,gk["ay"]-bay),2),
                    near_att=round(min(math.hypot(p["lx"]-blx,p["ay"]-bay) for p in att),2),
                    near_def=round(min(math.hypot(p["lx"]-blx,p["ay"]-bay) for p in dfn),2),
                    n_att=len(att),n_def=len(dfn))
            k,l=snap(i),snap(land_i)
            row=dict(r)
            row.pop("t20d",None)
            row.update(halfL=round(halfL,3),land_how=land_how,land_dist_m=land_d,
                flight_sec=round((M.clock[land_i]-M.clock[i])/4,2),
                height_m=round(height,2),height_class=FM.height_class(height),
                traj_end_lx=round(elx,2),traj_end_depth_m=round(halfL-eay,2),
                land_lx=round(l["ball"][0],2),land_depth_m=round(halfL-l["ball"][1],2),
                land_in_box=FM.in_box(l["ball"][0],l["ball"][1],halfL),
                dist_m=round(math.hypot(l["ball"][0]-r["lx0"],l["ball"][1]-r["ay0"]),2),
                gk_advance_m=round(l["gk_depth"]-k["gk_depth"],2))
            for pre,x in (("kick",k),("land",l)):
                for kk in ("att_box","def_box","gk_depth","gk_lx","gk_ball","near_att","near_def"):
                    row[f"{pre}_{kk}"]=x[kk]
                row[f"{pre}_box_diff"]=x["att_box"]-x["def_box"]
            # 既存t20d照合（ノジマ分のみ存在しうる）
            t=r.get("t20d")
            row["t20d_check"]=None if not t else dict(
                own_box=(t["own_box_n"],k["att_box"]),opp_box=(t["opp_box_n"],k["def_box"]),
                height=(t["height_m"],round(height,2)))
            out.append(row)
        print(m["date"],"累計",len(out),flush=True)
    assert len(out)==145
    return out

def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
KEYS=["kick_att_box","kick_def_box","kick_box_diff","land_att_box","land_def_box","land_box_diff",
      "height_m","flight_sec","dist_m","land_depth_m","kick_gk_depth","land_gk_depth","gk_advance_m",
      "land_gk_ball","land_near_att","land_near_def"]
def summ(rs):
    if not rs: return {"n":0}
    return dict(n=len(rs),medians={k:med([r[k] for r in rs]) for k in KEYS},
        height_class=dict(collections.Counter(r["height_class"] for r in rs)),
        land_in_box=sum(r["land_in_box"] for r in rs),
        att_box_ge3=sum(r["kick_att_box"]>=3 for r in rs),
        att_box_le1=sum(r["kick_att_box"]<=1 for r in rs),
        gk_closest=sum(r["land_gk_ball"]<=min(r["land_near_att"],r["land_near_def"]) for r in rs),
        gk_within3=sum(r["land_gk_ball"]<=3 for r in rs),
        shots10_any=sum(r["shots10_own"]>0 for r in rs))
def main():
    cache=BASE/f"{STEM}.json"
    if "--derived" in sys.argv and cache.exists():
        rows=json.loads(cache.read_text())["rows"]
    else: rows=extract()
    T={}
    for name,rs in [("all",rows),("beleza_excluded",[r for r in rows if not r["beleza"]]),
                    ("beleza_only",[r for r in rows if r["beleza"]])]:
        T[name]={}
        for s in ("ノジマ","相手"):
            x=[r for r in rs if r["side"]==s]
            T[name][s]=dict(total=summ(x),by_dest={c:summ([r for r in x if r["destination"]==c]) for c in CATS if any(r["destination"]==c for r in x)})
    chk=[r for r in rows if r["t20d_check"]]
    checks=dict(n=len(chk),
        own_box_match=sum(r["t20d_check"]["own_box"][0]==r["t20d_check"]["own_box"][1] for r in chk),
        opp_box_match=sum(r["t20d_check"]["opp_box"][0]==r["t20d_check"]["opp_box"][1] for r in chk),
        height_match=sum(abs(r["t20d_check"]["height"][0]-r["t20d_check"]["height"][1])<0.01 for r in chk))
    # 人数・弾道で層に分けた行き先（記述、両軍）
    layers={}
    for s in ("ノジマ","相手"):
        x=[r for r in rows if r["side"]==s]
        layers[s]={
          "att_box_kick":{b:dict(n=len(y),**{c:sum(r["destination"]==c for r in y) for c in ("完了","GK")})
            for b,f in [("1人以下",lambda r:r["kick_att_box"]<=1),("2人",lambda r:r["kick_att_box"]==2),("3人以上",lambda r:r["kick_att_box"]>=3)] if (y:=[r for r in x if f(r)])},
          "height":{b:dict(n=len(y),**{c:sum(r["destination"]==c for r in y) for c in ("完了","GK")})
            for b in ("ローボール","ミドルボール","ハイボール") if (y:=[r for r in x if r["height_class"]==b])},
          "land_depth":{b:dict(n=len(y),**{c:sum(r["destination"]==c for r in y) for c in ("完了","GK")})
            for b,f in [("6m以内",lambda r:r["land_depth_m"]<=6),("6〜11m",lambda r:6<r["land_depth_m"]<=11),("11m超",lambda r:r["land_depth_m"]>11)] if (y:=[r for r in x if f(r)])},
          "gk_depth_kick":{b:dict(n=len(y),**{c:sum(r["destination"]==c for r in y) for c in ("完了","GK")})
            for b,f in [("3m未満",lambda r:r["kick_gk_depth"]<3),("3〜6m",lambda r:3<=r["kick_gk_depth"]<=6),("6m超",lambda r:r["kick_gk_depth"]>6)] if (y:=[r for r in x if f(r)])}}
    out=dict(title="Q-097 深いクロス145本の人数・弾道・GK距離（2026-12-11夜）",definitions=__doc__,
             checks=checks,tables=T,layers=layers,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1))
    print("checks",checks)
    for name in T:
        print("\n==",name)
        for s in T[name]:
            print(s,"total",json.dumps(T[name][s]["total"],ensure_ascii=False))
            for c,v in T[name][s]["by_dest"].items(): print(" ",c,json.dumps(v,ensure_ascii=False))
    print("\nlayers",json.dumps(layers,ensure_ascii=False,indent=1))
    # 図
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f:
            plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    cats=["完了","GK","種別24処理","他処理・相手保持","外"]
    cols=dict(zip(cats,["#c0392b","#2471a3","#e67e22","#7d8a99","#d5d8dc"]))
    fig,ax=plt.subplots(1,3,figsize=(15,4.8))
    for s,mk in (("ノジマ","o"),("相手","x")):
        for c in cats:
            x=[r for r in rows if r["side"]==s and r["destination"]==c]
            ax[0].scatter([r["kick_att_box"]+(0.12 if s=="相手" else -0.12) for r in x],[r["kick_def_box"] for r in x],
                          c=cols[c],marker=mk,s=42,alpha=.8,label=c if s=="ノジマ" else None)
    ax[0].set_xlabel("蹴った時点 エリア内攻撃FP（蹴り手除く）"); ax[0].set_ylabel("エリア内守備FP（GK除く）")
    ax[0].set_title("人数（○ノジマのクロス ×相手）"); ax[0].legend(fontsize=8)
    for s,mk in (("ノジマ","o"),("相手","x")):
        for c in cats:
            x=[r for r in rows if r["side"]==s and r["destination"]==c]
            ax[1].scatter([r["land_depth_m"] for r in x],[r["height_m"] for r in x],c=cols[c],marker=mk,s=42,alpha=.8)
    ax[1].axvline(6,color="k",ls="--",lw=1); ax[1].set_xlabel("着地ボールのゴールラインからの距離 (m)")
    ax[1].set_ylabel("弾道最高点 (m)"); ax[1].set_title("弾道と着地（○ノジマ ×相手）")
    groups=[("ノジマ\n完了","ノジマ","完了"),("ノジマ\nGK","ノジマ","GK"),("相手\n完了","相手","完了"),("相手\nGK","相手","GK"),
            ("ノジマ\n全部","ノジマ",None),("相手\n全部","相手",None)]
    for i,(lab,s,c) in enumerate(groups):
        x=[r for r in rows if r["side"]==s and (c is None or r["destination"]==c)]
        ax[2].scatter([i-0.15]*len(x),[r["kick_gk_depth"] for r in x],c="#aed6f1",s=30,alpha=.8)
        ax[2].scatter([i+0.15]*len(x),[r["land_gk_depth"] for r in x],c="#2471a3",s=30,alpha=.8)
        ax[2].text(i,6.2,f"{len(x)}本",ha="center",fontsize=9)
    ax[2].set_xticks(range(len(groups)),[g[0] for g in groups],fontsize=9); ax[2].set_ylim(-3.5,7.5); ax[2].axhline(0,color="k",lw=1)
    ax[2].set_ylabel("守備GKのゴールラインからの距離 (m)"); ax[2].set_title("GKの出ている距離（淡=蹴った時点 濃=着地）")
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160,bbox_inches="tight")
    print("figure done")
if __name__=="__main__": main()
