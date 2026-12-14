#!/usr/bin/env python3
"""Q-076 クリア等の直前イベント別分離 (2026-12-11夜)。

問い: Q-073で浅いクリアの条件は「深い中央で守備選手が蹴ること」までで、
一番大きい未分離はボールの出所だった。深い中央の浅いクリアがクロス・
シュートの処理ならプレスの話でなく「エリアへ運ばれた後のこぼれ」の話に
なる。直前イベントで分けて、どの出所がどれだけを占めるかを両軍で数える。

定義 (結果を見る前に固定。既存束をそのまま使い、新規は直前列だけ):
- 母数=Q-064主母数267本 (自陣サード発オープンプレー種別24、ノジマ91・
  相手176本) にQ-073の浅い/寄せ列を付けた明細。浅い=着地が蹴った側の
  自陣サード (相手56・ノジマ37本をassert)。セットプレー除外区間
  (FORMAT第9節4、コーナー/FKから次の保持交代まで) の中は母数に無い。
  したがってT-11のコーナーこぼれ (除外区間の中) とは重ならない別母数で、
  接続は機序の類推まで。本数を足したり率を直接比べたりしない。
- 直前イベント=同じピリオドでクリア等の前に記録された最後のボール
  イベント (種別1-5シュート/7完了パス/8・10・11未完了パス/12・13・15・16
  クロス/24クリア等)。ドリブル・タックル・競り合い・トラップはイベントに
  無いので、直前イベントは「最後に記録された球」であってボールの出所の
  証明ではない。間隔が長いほど間に記録なしの保持・奪取が入りうる。
- 出所分類は直前イベントの側 (蹴った側から見て自軍/反対側) × 種別群を
  そのまま使い、間隔で「直結」(6秒以内。クロス・シュートの飛行と処理が
  収まる目安として事前固定) と「間隔あり」(6秒超30秒以内) を分ける。
  30秒内に直前記録が無い分は「記録なし・遠い」。6秒の感度として3秒/10秒
  の直結本数も併記する。クロスの種別12/13/15/16の内訳 (完了/未完了等の
  意味) は未確定なのでクロスは一括り、種別は明細に残す。
- 自軍完了パスが直前の分は、受け手がクリアした選手本人か (receiverId) を
  付ける。本人でない分は間に記録なしの受け渡し・奪い返しがありうる。
- 頭/足、身体の向き、ボールの高さは判別しない。価値側はQ-064回収・
  10秒窓シュートとQ-068回収局面シュートの既存列のみで、小母数の
  条件別価値は判定に使わない。同じ9試合の発見標本の切り直し。
  決定C維持 (記録と検証のみ、判定は動かさない)。
出力: .json/.png。.mdは手書き。--derived で明細キャッシュから表と図のみ。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="clearance-origin-2026-12-11"
Q73=json.loads((BASE/"shallow-clearances-2026-12-11.json").read_text(encoding="utf-8"))
SHOT=(1,2,3,4,5); CROSS=(12,13,15,16); INCOMP=(8,10,11)
def tgroup(t):
    return ("シュート" if t in SHOT else "クロス" if t in CROSS else "完了パス" if t==7
            else "未完了パス" if t in INCOMP else "クリア等" if t==24 else str(t))

def enrich(rows):
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    S,B,FM=PS.S,PS.B,PS.FM
    RESTART=FM.THROW_BIT|FM.FK_BIT|32|FM.CORNER_BIT
    by={(r["date"],r["tick"]):r for r in rows}
    for m in B.collect_matches():
        want={t:r for (d,t),r in by.items() if d==m["date"]}
        if not want: continue
        M=S.Match(m,{})
        ball=[e for e in M.events if e["eventType"] in FM.BALL_TYPES]
        ball.sort(key=lambda e:(e["_i"],e["tick"]))
        for e in M.events:
            r=want.get(e["tick"])
            if r is None or e["eventType"]!=24: continue
            i=e["_i"]; per=M.frames[i]["per"]; s=M.s_of(e["team"])
            prev=None
            for x in ball:
                if x["_i"]>=i or (x["_i"]==i and x["tick"]>=e["tick"]): break
                if M.frames[x["_i"]]["per"]==per: prev=x
            r["prev"]=None
            if prev is not None:
                gap=round((M.clock[i]-M.clock[prev["_i"]])/4,2)
                xlx,xay=M.conv(per,prev["lat"],prev["lon"]); xlx,xay=s*xlx,s*xay
                r["prev"]=dict(
                    side="自軍" if prev["team"]==e["team"] else "反対側",
                    type=prev["eventType"], group=tgroup(prev["eventType"]),
                    flags=prev["flags"], restart=bool(prev["flags"]&RESTART),
                    gap_sec=gap, player=PS.pname(prev["playerId"]),
                    player_id=prev["playerId"], lx=round(xlx,2), ay=round(xay,2),
                    third=FM.third_of(xay,M.halfL), lane=S.lane5(xlx),
                    receiver_is_kicker=prev.get("receiverId")==e["playerId"],
                    same_player=prev["playerId"]==e["playerId"],
                    dist_to_clear_m=round(math.hypot(xlx-r["lx0"],xay-r["ay0"]),2))
            p=r["prev"]
            if p is None or p["gap_sec"]>30: r["origin"]="記録なし・遠い"
            else: r["origin"]=f"{p['side']}{p['group']}"+("直結" if p["gap_sec"]<=6 else "・間隔あり")
            r["origin_coarse"]=("記録なし・遠い" if r["origin"]=="記録なし・遠い" else
                "反対側クロス/シュート直結" if p["side"]=="反対側" and p["group"] in ("クロス","シュート") and p["gap_sec"]<=6 else
                "反対側の他・直結" if p["side"]=="反対側" and p["gap_sec"]<=6 else
                "反対側・間隔あり" if p["side"]=="反対側" else
                "自軍完了パス後" if p["group"]=="完了パス" else "自軍の他イベント後")
        print(m["date"],flush=True)
    return rows

def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),1) if xs else None
def pct(k,n): return round(100*k/n,1) if n else None
def desc(rr):
    return dict(n=len(rr),shallow=sum(r["shallow"] for r in rr),
        shallow_pct=pct(sum(r["shallow"] for r in rr),len(rr)),
        shallow_in=sum(r["shallow"] and r["land_in_pitch"] for r in rr),
        forward_med=med([r["forward_m"] for r in rr]), need_med=med([r["need_m"] for r in rr]),
        gap_med=med([r["prev"]["gap_sec"] for r in rr if r["prev"]]),
        recovery=dict(collections.Counter(r["recovery"] for r in rr)),
        shots10_opp=sum(r["shots10_opp"] for r in rr),
        q068_recovered=sum(r["q068_shots_open"] is not None for r in rr),
        q068_shots=sum(r["q068_shots_open"] or 0 for r in rr))
COARSE=["反対側クロス/シュート直結","反対側の他・直結","反対側・間隔あり","自軍完了パス後","自軍の他イベント後","記録なし・遠い"]

def main():
    cache=BASE/f"{STEM}.json"
    if "--derived" in sys.argv and cache.exists():
        rows=json.loads(cache.read_text(encoding="utf-8"))["rows"]
    else:
        rows=enrich([dict(r) for r in Q73["rows"]])
    assert len(rows)==267 and all("origin" in r for r in rows)
    assert sum(r["shallow"] for r in rows if r["side"]=="相手")==56
    assert sum(r["shallow"] for r in rows if r["side"]=="ノジマ")==37
    T={}
    for side in ("相手","ノジマ"):
        rr=[r for r in rows if r["side"]==side]; fp=[r for r in rr if not r["kicker_gk"]]
        sh=[r for r in fp if r["shallow"]]
        deep=[r for r in fp if r["need_m"]>=20]
        deep_central=[r for r in deep if r["lane0"]=="中央"]
        T[side]=dict(
         total=desc(rr), field=desc(fp), gk=desc([r for r in rr if r["kicker_gk"]]),
         by_origin={k:desc([r for r in fp if r["origin"]==k]) for k in sorted({r["origin"] for r in fp})},
         by_coarse={k:desc([r for r in fp if r["origin_coarse"]==k]) for k in COARSE},
         gk_by_coarse={k:desc([r for r in rr if r["kicker_gk"] and r["origin_coarse"]==k]) for k in COARSE},
         shallow_by_coarse={k:sum(r["origin_coarse"]==k for r in sh) for k in COARSE},
         deep20={k:desc([r for r in deep if r["origin_coarse"]==k]) for k in COARSE},
         deep_central=dict(all=desc(deep_central),
             by_coarse={k:desc([r for r in deep_central if r["origin_coarse"]==k]) for k in COARSE},
             shallow_by_coarse={k:sum(r["origin_coarse"]==k for r in deep_central if r["shallow"]) for k in COARSE}),
         # 浅い・ピッチ内・反対側回収 (=価値が出うる分。recoveryは蹴った側基準)
         shallow_recovered_by_opp=dict(
             n=len([r for r in sh if r["land_in_pitch"] and r["recovery"]=="相手回収"]),
             by_coarse={k:sum(r["origin_coarse"]==k for r in sh if r["land_in_pitch"] and r["recovery"]=="相手回収") for k in COARSE},
             q068_shots={k:sum(r["q068_shots_open"] or 0 for r in sh if r["origin_coarse"]==k) for k in COARSE}),
         gap_sensitivity={f"{c}秒以内":dict(
             opp_cross_shot=sum(1 for r in fp if r["prev"] and r["prev"]["side"]=="反対側" and r["prev"]["group"] in ("クロス","シュート") and r["prev"]["gap_sec"]<=c),
             opp_all=sum(1 for r in fp if r["prev"] and r["prev"]["side"]=="反対側" and r["prev"]["gap_sec"]<=c))
             for c in (3,6,10)},
         prev_restart=sum(1 for r in fp if r["prev"] and r["prev"]["restart"] and r["prev"]["gap_sec"]<=30),
         own_completed=dict(
             n=sum(1 for r in fp if r["origin_coarse"]=="自軍完了パス後"),
             receiver_is_kicker=sum(1 for r in fp if r["origin_coarse"]=="自軍完了パス後" and r["prev"]["receiver_is_kicker"]),
             gap_med=med([r["prev"]["gap_sec"] for r in fp if r["origin_coarse"]=="自軍完了パス後"])),
         by_match_coarse={d:{k:sum(r["origin_coarse"]==k for r in fp if r["date"]==d) for k in COARSE}
                          for d in sorted({r["date"] for r in fp})},
         beleza={b:{k:desc([r for r in fp if r["beleza"]==b and r["origin_coarse"]==k]) for k in COARSE}
                 for b in (True,False)},
         cross_direct_detail=desc([r for r in fp if r["origin"]=="反対側クロス直結"]),
         shot_direct_detail=desc([r for r in fp if r["origin"]=="反対側シュート直結"]),
         negative_forward_by_coarse={k:sum(r["origin_coarse"]==k and r["forward_m"]<=0 for r in sh) for k in COARSE},
        )
    out=dict(title="Q-076 クリア等の直前イベント別分離",definitions="スクリプト冒頭",
             checks=dict(rows=len(rows),prev_missing=sum(r["prev"] is None for r in rows)),
             tables=T,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps(T,ensure_ascii=False,indent=1))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f: plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    cols=["#c0392b","#e67e22","#f1c40f","#2471a3","#7fb3d5","#95a5a6"]
    fig,ax=plt.subplots(1,3,figsize=(16,4.8))
    # 1: FP出所構成 (両軍 x 全体/浅い)
    groups=[("相手 全体","相手","by_coarse"),("相手 浅い","相手",None),("ノジマ 全体","ノジマ","by_coarse"),("ノジマ 浅い","ノジマ",None)]
    for j,k in enumerate(COARSE):
        vals=[]; left=[]
        for lab,side,src in groups:
            vals.append(T[side]["by_coarse"][k]["n"] if src else T[side]["shallow_by_coarse"][k])
        bottom=[sum((T[s]["by_coarse"][COARSE[q]]["n"] if src else T[s]["shallow_by_coarse"][COARSE[q]]) for q in range(j)) for _,s,src in groups]
        ax[0].barh(range(4),vals,left=bottom,color=cols[j],label=k)
        for y,(v,b) in enumerate(zip(vals,bottom)):
            if v>=4: ax[0].text(b+v/2,y,str(v),ha="center",va="center",fontsize=8,color="white")
    ax[0].set_yticks(range(4)); ax[0].set_yticklabels([g[0] for g in groups],fontsize=9)
    ax[0].invert_yaxis(); ax[0].set_title("FPクリア等の出所構成 (本)"); ax[0].legend(fontsize=7,loc="lower right"); ax[0].grid(axis="x",alpha=.3)
    # 2: 出所別 浅い率
    x=range(len(COARSE))
    for j,(side,c) in enumerate((("相手","#c0392b"),("ノジマ","#2471a3"))):
        v=[T[side]["by_coarse"][k]["shallow_pct"] or 0 for k in COARSE]
        b=ax[1].bar([q+(j-.5)*.38 for q in x],v,.38,label=side,color=c)
        for rect,k in zip(b,COARSE):
            d=T[side]["by_coarse"][k]
            ax[1].text(rect.get_x()+rect.get_width()/2,rect.get_height()+1,f"{d['shallow']}/{d['n']}",ha="center",fontsize=7.5)
    ax[1].set_xticks(list(x)); ax[1].set_xticklabels(COARSE,fontsize=8,rotation=20,ha="right")
    ax[1].set_ylim(0,100); ax[1].set_title("出所別 浅い率 (FPのみ)"); ax[1].legend(); ax[1].grid(axis="y",alpha=.3)
    # 3: 直前間隔の分布
    for side,c in (("相手","#c0392b"),("ノジマ","#2471a3")):
        g=[min(r["prev"]["gap_sec"],30) for r in rows if r["side"]==side and not r["kicker_gk"] and r["prev"]]
        ax[2].hist(g,bins=[0,2,4,6,10,15,20,30],alpha=.55,label=f"{side}FP {len(g)}本",color=c)
    ax[2].axvline(6,color="k",ls="--",lw=1); ax[2].set_xlabel("直前イベントからの間隔 (秒、30秒で打ち切り)")
    ax[2].set_title("間隔の分布 (破線=直結6秒)"); ax[2].legend(); ax[2].grid(axis="y",alpha=.3)
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160)
if __name__=="__main__": main()
