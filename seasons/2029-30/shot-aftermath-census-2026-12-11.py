#!/usr/bin/env python3
"""Q-085 シュート全件の直後分母 (2026-12-11夜)。

問い: Q-081のこぼれ68本は種別24処理が出た場合だけで、シュート発は7本。
シュート1本を分母にすると、得点・GK・外/再開・守備処理・攻撃側の拾い直しへ
どれだけ分かれるか。こぼれ議論の分母を両軍で固定する記録束。

定義 (結果を見る前に固定):
- 母数=9試合のシュート種別1〜5全件。種別1=得点 (既存検算: 両軍総得点と一致)。
  種別2〜5の個別の意味 (枠内/枠外/ブロック等) は本プロジェクトで未確定なので
  名前で呼ばず、種別は明細と交差表に残すだけ。「ブロック」とは書かない。
- 主=オープンプレー (再開フラグ スローイン8/FK16/自陣FK32/コーナー64 なし、
  どちらのセットプレー除外区間 FORMAT第9節4 にも入らない)。残りは
  セットプレー系として分離し合算しない。PKは9試合0本と読める既存記録のまま。
- 直後の排他分類は得点を先に分け、他は FORMAT第9節3「後の最初のボール
  イベント」(同ピリオド30秒以内) で:
  守備側GKが次 (スロット0、再開フラグなし) / 守備側FPの種別24処理 /
  守備側FPの他イベント (保持し直し等) / 攻撃側が次 (こぼれ回収側) /
  再開経由・攻撃側 / 再開経由・守備側 / 30秒内イベントなし。
  「GKが次」はGKが収めた証明ではなく、記録された次の球がGKという意味
  (弾いた球をGKが蹴る形も混ざりうる)。外へ出た分は再開経由と30秒内なしに
  混ざるため「枠外」とは呼ばない。着地 (estimate_landing、第9節2/17) の
  ピッチ内/外を補助列にする。
- その後: シュートから10秒以内の両軍シュート本数 (自分は除く)、
  次イベントまでの秒数。保持表示はQ-066の遅れ留保のため使わない。
- 層: 両軍 / エリア内・外 (シュート位置) / 種別 / ベレーザ除外 / 試合別。
  同じ9試合の切り直し・小母数のため判定は動かさず区間も出さない。決定C。
出力: .json/.png。.mdは手書き。--derived で明細から表と図のみ。
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="shot-aftermath-census-2026-12-11"; HALF_W=34.3125
CATS=["得点","守備側GKが次","守備側FP種別24処理","守備側FP他イベント","攻撃側が次","再開経由・攻撃側","再開経由・守備側","30秒内イベントなし"]

def extract():
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    S,B,FM=PS.S,PS.B,PS.FM
    RESTART=FM.THROW_BIT|FM.FK_BIT|32|FM.CORNER_BIT
    rows=[]
    for m in B.collect_matches():
        M=S.Match(m,{})
        view=[dict(period=f["per"],displayTick=M.clock[k],_ball=(f["blx"],f["bay"])) for k,f in enumerate(M.frames)]
        for e in M.events:
            if e["eventType"] not in FM.SHOT_TYPES: continue
            team=e["team"]; other="away" if team=="home" else "home"
            i=e["_i"]; s=M.s_of(team); per=M.frames[i]["per"]
            lx0n,ay0n=M.conv(per,e["lat"],e["lon"]); lx0,ay0=s*lx0n,s*ay0n
            sp = bool(e["flags"]&RESTART) or M.in_sp(team,i) or M.in_sp(other,i)
            elx,eay=(M.conv(per,e["traj"][-1][0],e["traj"][-1][1]) if e.get("traj") else (lx0n,ay0n))
            land_i,end_d,land_src=FM.estimate_landing(view,dict(frame_idx=i,elx=elx,eay=eay))
            lf=M.frames[land_i]; llx,lay=s*lf["blx"],s*lf["bay"]
            nxt=None
            for x in M.events_in(i,M.frame_after(i,30)):
                if x["tick"]>e["tick"] and x["eventType"] in FM.BALL_TYPES and M.frames[x["_i"]]["per"]==per:
                    nxt=x; break
            if e["eventType"]==1: cat="得点"
            elif nxt is None: cat="30秒内イベントなし"
            elif nxt["flags"]&RESTART: cat="再開経由・攻撃側" if nxt["team"]==team else "再開経由・守備側"
            elif nxt["team"]==team: cat="攻撃側が次"
            elif nxt["playerSlot"]==0: cat="守備側GKが次"
            elif nxt["eventType"]==FM.CLEAR_TYPE: cat="守備側FP種別24処理"
            else: cat="守備側FP他イベント"
            win=[x for x in M.events_in(i,M.frame_after(i,10)) if x["tick"]>e["tick"] and M.frames[x["_i"]]["per"]==per]
            depth=M.halfL-ay0
            r=dict(date=m["date"],opponent=m["opponent"],side="ノジマ" if team==M.noj else "相手",
                minute=round(M.frames[i]["dt"]/240,1),tick=e["tick"],type=e["eventType"],flags=e["flags"],
                phase="セットプレー系" if sp else "オープンプレー",
                restart_flag=bool(e["flags"]&RESTART),in_sp_interval=bool(M.in_sp(team,i) or M.in_sp(other,i)),
                shooter=PS.pname(e["playerId"]),shooter_id=e["playerId"],
                lx0=round(lx0,2),ay0=round(ay0,2),depth_m=round(depth,2),lane=S.lane5(lx0),
                in_box=bool(depth<=16.5 and abs(lx0)<=20.16),beleza=m["date"] in FM.BELEZA_DATES,
                category=cat,land_lx=round(llx,2),land_ay=round(lay,2),
                land_in_pitch=bool(abs(llx)<=HALF_W and abs(lay)<=M.halfL),end_closest_m=end_d,
                flight_sec=round((M.clock[land_i]-M.clock[i])/4,2),
                next_type=nxt["eventType"] if nxt else None,
                next_flags=nxt["flags"] if nxt else None,
                next_side=(("攻撃側" if nxt["team"]==team else "守備側") if nxt else None),
                next_player=PS.pname(nxt["playerId"]) if nxt else None,
                next_slot=nxt["playerSlot"] if nxt else None,
                next_sec=round((M.clock[nxt["_i"]]-M.clock[i])/4,2) if nxt else None,
                shots10_atk=sum(x["eventType"] in FM.SHOT_TYPES and x["team"]==team for x in win),
                shots10_def=sum(x["eventType"] in FM.SHOT_TYPES and x["team"]==other for x in win),
                goals10_atk=sum(x["eventType"]==1 and x["team"]==team for x in win))
            rows.append(r)
        print(m["date"],len(rows),flush=True)
    return rows

def pct(k,n): return round(100*k/n,1) if n else None
def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def desc(rr):
    n=len(rr)
    return dict(n=n,categories={c:dict(n=(k:=sum(r["category"]==c for r in rr)),pct=pct(k,n)) for c in CATS},
        types=dict(collections.Counter(str(r["type"]) for r in rr)),
        type_x_category={str(t):{c:sum(r["type"]==t and r["category"]==c for r in rr) for c in CATS} for t in (1,2,3,4,5)},
        land_in=sum(r["land_in_pitch"] for r in rr),
        next_sec_med={c:med([r["next_sec"] for r in rr if r["category"]==c]) for c in CATS},
        next_flags=dict(collections.Counter(str(r["next_flags"]) for r in rr if r["category"].startswith("再開"))),
        shots10_atk=sum(r["shots10_atk"] for r in rr if r["category"]!="得点"),
        shots10_atk_rows=sum(r["shots10_atk"]>0 for r in rr if r["category"]!="得点"),
        shots10_def=sum(r["shots10_def"] for r in rr if r["category"]!="得点"),
        goals10_atk=sum(r["goals10_atk"] for r in rr if r["category"]!="得点"),
        reshots_by_cat={c:dict(rows=sum(r["category"]==c for r in rr),
            atk_shots10=sum(r["shots10_atk"] for r in rr if r["category"]==c),
            def_shots10=sum(r["shots10_def"] for r in rr if r["category"]==c)) for c in CATS})

def main():
    cache=BASE/f"{STEM}.json"
    rows=json.loads(cache.read_text(encoding="utf-8"))["rows"] if "--derived" in sys.argv and cache.exists() else extract()
    T={}
    for phase in ("オープンプレー","セットプレー系"):
        T[phase]={}
        for side in ("ノジマ","相手"):
            rr=[r for r in rows if r["phase"]==phase and r["side"]==side]
            T[phase][side]=dict(all=desc(rr),
                in_box=desc([r for r in rr if r["in_box"]]),out_box=desc([r for r in rr if not r["in_box"]]),
                no_beleza=desc([r for r in rr if not r["beleza"]]),beleza=desc([r for r in rr if r["beleza"]]),
                by_match={d:desc([r for r in rr if r["date"]==d]) for d in sorted({r["date"] for r in rr})})
    checks=dict(rows=len(rows),open=sum(r["phase"]=="オープンプレー" for r in rows),
        sp=sum(r["phase"]=="セットプレー系" for r in rows),
        goals=sum(r["type"]==1 for r in rows),
        goals_by_side={s:sum(r["type"]==1 and r["side"]==s for r in rows) for s in ("ノジマ","相手")},
        category_sum_ok=all(sum(v["n"] for v in T[p][s]["all"]["categories"].values())==T[p][s]["all"]["n"] for p in T for s in T[p]))
    assert checks["category_sum_ok"] and checks["open"]+checks["sp"]==len(rows)
    out=dict(title="Q-085 シュート全件の直後分母",definitions="スクリプト冒頭",checks=checks,tables=T,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps(dict(checks=checks,tables={p:{s:T[p][s]["all"] for s in T[p]} for p in T}),ensure_ascii=False,indent=1))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f: plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    cols=["#1e8449","#2471a3","#c0392b","#e67e22","#f1c40f","#8e44ad","#7fb3d5","#95a5a6"]
    fig,ax=plt.subplots(1,3,figsize=(16,4.8))
    groups=[("ノジマ OP","オープンプレー","ノジマ"),("相手 OP","オープンプレー","相手"),
            ("ノジマ SP系","セットプレー系","ノジマ"),("相手 SP系","セットプレー系","相手")]
    for j,c in enumerate(CATS):
        vals=[T[p][s]["all"]["categories"][c]["n"] for _,p,s in groups]
        bottom=[sum(T[p][s]["all"]["categories"][CATS[q]]["n"] for q in range(j)) for _,p,s in groups]
        ax[0].barh(range(4),vals,left=bottom,color=cols[j],label=c)
        for y,(v,b) in enumerate(zip(vals,bottom)):
            if v>=3: ax[0].text(b+v/2,y,str(v),ha="center",va="center",fontsize=8,color="white")
    ax[0].set_yticks(range(4)); ax[0].set_yticklabels([f"{g[0]} {T[g[1]][g[2]]['all']['n']}本" for g in groups],fontsize=9)
    ax[0].invert_yaxis(); ax[0].set_title("シュート直後の排他分類 (本)"); ax[0].legend(fontsize=7,loc="lower right"); ax[0].grid(axis="x",alpha=.3)
    # OP shot locations colored by category group
    simple={"得点":"得点","攻撃側が次":"攻撃側が次","守備側GKが次":"GKが次"}
    for side,a in (("ノジマ",ax[1]),("相手",ax[2])):
        rr=[r for r in rows if r["phase"]=="オープンプレー" and r["side"]==side]
        for lab,c,mk in (("その他","#95a5a6","o"),("GKが次","#2471a3","s"),("攻撃側が次","#c0392b","^"),("得点","#1e8449","*")):
            q=[r for r in rr if simple.get(r["category"],"その他")==lab]
            a.scatter([r["lx0"] for r in q],[r["depth_m"] for r in q],c=c,marker=mk,s=90 if mk=="*" else 45,alpha=.8,label=f"{lab} {len(q)}")
        a.axhline(16.5,color="k",lw=.8); a.axvline(-20.16,color="k",lw=.5,ls=":"); a.axvline(20.16,color="k",lw=.5,ls=":")
        a.set_xlim(-35,35); a.set_ylim(45,0); a.set_xlabel("横位置 m"); a.set_ylabel("ゴールラインからの深さ m")
        a.set_title(f"{side} OPシュート位置と直後"); a.legend(fontsize=8); a.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160)
if __name__=="__main__": main()
