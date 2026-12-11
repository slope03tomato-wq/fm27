#!/usr/bin/env python3
"""Q-084 クロス全件の行き先分母 (2026-12-11夜)。

問い: Q-081は「種別24で処理されたクロス/シュート68本」の後だけを見た。
クロス1本あたりで言える形にするには、完了・GK・外・種別24処理・他処理へ
クロス全件を分ける分母が先に要る (Q-081次の一手)。

定義 (結果を見る前に固定):
- 母数=9試合のクロス種別12/13/15/16 (fmlens_metrics.CROSS_TYPES) のうち、
  再開フラグ (スローイン8/FK16/自陣FK32/コーナー64) なし、どちらの
  セットプレー除外区間 (FORMAT第9節4) にも入らないオープンプレー分。
  除外分は診断に本数を残す。クロスは蹴ったレーン別 (第9節5、5レーン) に
  数え、蹴ったサード・ゴールラインからの深さも付ける。
- 種別の既存の読み (第9節17): 12=通った、13=接触で終わったと見られる、
  15=未実現の行き先が混ざる未完了、16=ピッチ外へ出た。軌跡終点の座標は
  行き先の観測値に使わない。
- 行き先分類は次の優先順位で一意に決める。次イベント=同じピリオドで
  クロスの後の最初のボールイベント (30秒以内、第9節3)。
  (1) 種別12 -> 「完了」 (次イベントは明細に残すが分類は変えない)
  (2) 種別16 -> 「外」
  (3) 種別13/15で次イベント無し -> 「30秒内イベントなし」
  (4) 次イベントに再開フラグ -> 「外・再開経由」 (外/ファウル経由)
  (5) 次イベントが相手GK (playerSlot 0) -> 「GK」 (種別は明細。GKが収めて
      しばらく持ってから蹴る分を含むため、間隔の中央値と6秒以内/超を併記。
      間に記録なしの受け渡しがありうる留保つき)
  (6) 次イベントが相手FP種別24 -> 「種別24処理」
  (7) 次イベントが相手FPの他 -> 「他処理・相手保持」
  (8) 次イベントが自軍 -> 「他・自軍継続」 (こぼれを自軍イベントで拾った形。
      完了ではない)
  接触・トラップ・競り合い自体はイベントに無いので、(3)-(8)は「次に記録
  された球」からの代理であり、クロスの弾道が最初に触れた相手の証明では
  ない。間隔が長いほど間に記録なしの保持が入りうる。
- 照合: Q-076の「反対側クロス直結」61本 (相手処理39・ノジマ処理22本、
  自陣サード発種別24の直前がクロスで6秒以内) は、本束の「種別24処理」で
  次イベントtickがその種別24に一致する部分集合のはず。tickで結合して
  本数を検算し、差 (自陣サード発でない処理・6秒超等) の内訳を出す。
- 価値側は記述のみ: クロスから10秒以内の自軍シュート本数/シュートあり
  本数 (xGは付けない。完了分は直接シュートを含みうるが、10秒窓は
  作り直しの中のシュートも含む)。同じ9試合の切り直しで判定は動かさず、
  決定C維持 (記録と検証のみ、クロスを増やす/減らす提案は作らない)。
出力: .json/.png。.mdは手書き。--derived で明細キャッシュから表と図のみ。
"""
import collections, importlib.util, json, pathlib, statistics as st, sys
BASE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(BASE))
STEM="cross-destination-census-2026-12-11"
RESTART=None
CATS=["完了","GK","外","外・再開経由","種別24処理","他処理・相手保持","他・自軍継続","30秒内イベントなし"]

def extract():
    spec=importlib.util.spec_from_file_location("PS",BASE/"press-scenes-2026-12-11.py")
    PS=importlib.util.module_from_spec(spec); spec.loader.exec_module(PS)
    S,B,FM=PS.S,PS.B,PS.FM
    restart=FM.THROW_BIT|FM.FK_BIT|32|FM.CORNER_BIT
    rows,diag=[],collections.Counter()
    for m in B.collect_matches():
        M=S.Match(m,{})
        for e in M.events:
            if e["eventType"] not in FM.CROSS_TYPES: continue
            diag["クロス全件"]+=1; diag[f"種別{e['eventType']}"]+=1
            team=e["team"]; other="away" if team=="home" else "home"
            i=e["_i"]; s=M.s_of(team); per=M.frames[i]["per"]
            if e["flags"]&restart: diag["除外_再開フラグ"]+=1; continue
            if M.in_sp(team,i) or M.in_sp(other,i): diag["除外_セットプレー区間"]+=1; continue
            lx0,ay0=M.conv(per,e["lat"],e["lon"]); lx0,ay0=s*lx0,s*ay0
            nxt=None
            for x in M.events_in(i,M.frame_after(i,30)):
                if x["tick"]>e["tick"] and x["eventType"] in FM.BALL_TYPES and M.frames[x["_i"]]["per"]==per:
                    nxt=x; break
            t=e["eventType"]
            if t==12: cat="完了"
            elif t==16: cat="外"
            elif nxt is None: cat="30秒内イベントなし"
            elif nxt["flags"]&restart: cat="外・再開経由"
            elif nxt["team"]==other and nxt["playerSlot"]==0: cat="GK"
            elif nxt["team"]==other and nxt["eventType"]==24: cat="種別24処理"
            elif nxt["team"]==other: cat="他処理・相手保持"
            else: cat="他・自軍継続"
            w=M.frame_after(i,10)
            shots=[x for x in M.events_in(i,w) if x["tick"]>e["tick"] and x["eventType"] in FM.SHOT_TYPES and M.frames[x["_i"]]["per"]==per]
            r=dict(date=m["date"],opponent=m["opponent"],
                side="ノジマ" if team==M.noj else "相手",
                minute=round(M.frames[i]["dt"]/240,1),tick=e["tick"],type=t,flags=e["flags"],
                kicker=PS.pname(e["playerId"]),kicker_id=e["playerId"],
                receiver_id=e.get("receiverId"),receiver_slot=e.get("receiverSlot"),
                lx0=round(lx0,2),ay0=round(ay0,2),lane0=S.lane5(lx0),
                third0=FM.third_of(ay0,M.halfL),depth_m=round(M.halfL-ay0,2),
                beleza=m["date"] in FM.BELEZA_DATES,destination=cat,
                shots10_own=sum(x["team"]==team for x in shots),
                shots10_opp=sum(x["team"]==other for x in shots))
            if nxt is None:
                r.update({k:None for k in ("next_tick","next_side","next_type","next_flags","next_sec","next_player","next_slot","next_lx","next_ay","next_third")})
            else:
                xlx,xay=M.conv(per,nxt["lat"],nxt["lon"]); xlx,xay=s*xlx,s*xay
                r.update(next_tick=nxt["tick"],next_side="自軍" if nxt["team"]==team else "相手",
                    next_type=nxt["eventType"],next_flags=nxt["flags"],
                    next_sec=round((M.clock[nxt["_i"]]-M.clock[i])/4,2),
                    next_player=PS.pname(nxt["playerId"]),next_slot=nxt["playerSlot"],
                    next_lx=round(xlx,2),next_ay=round(xay,2),next_third=FM.third_of(xay,M.halfL))
            rows.append(r)
        print(m["date"],"累計",len(rows),flush=True)
    return rows,dict(diag)

def pct(k,n): return round(100*k/n,1) if n else None
def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def desc(rr):
    return dict(n=len(rr),by_dest={c:dict(n=(k:=sum(r["destination"]==c for r in rr)),pct=pct(k,len(rr))) for c in CATS},
        by_type=dict(collections.Counter(str(r["type"]) for r in rr)),
        shots10_own=sum(r["shots10_own"] for r in rr),
        with_shot10=sum(r["shots10_own"]>0 for r in rr))

def main():
    cache=BASE/f"{STEM}.json"
    if "--derived" in sys.argv and cache.exists():
        d=json.loads(cache.read_text(encoding="utf-8")); rows,diag=d["rows"],d["diag"]
    else: rows,diag=extract()
    # Q-076照合
    q76=json.loads((BASE/"clearance-origin-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
    direct=[x for x in q76 if x.get("origin")=="反対側クロス直結"]
    by_next={(r["date"],r["next_tick"]):r for r in rows if r["next_tick"]}
    matched=[]; unmatched=[]
    for x in direct:
        r=by_next.get((x["date"],x["tick"]))
        (matched if r else unmatched).append((x,r))
    check=dict(q076_cross_direct=len(direct),matched=len(matched),
        matched_dest=dict(collections.Counter(r["destination"] for _,r in matched)),
        unmatched=[dict(date=x["date"],side=x["side"],tick=x["tick"],prev_type=x["prev"]["type"],gap=x["prev"]["gap_sec"]) for x,_ in unmatched])
    T={}
    for side in ("ノジマ","相手"):
        rr=[r for r in rows if r["side"]==side]
        lanes=sorted({r["lane0"] for r in rr})
        T[side]=dict(total=desc(rr),
            by_lane={k:desc([r for r in rr if r["lane0"]==k]) for k in lanes},
            by_third={k:desc([r for r in rr if r["third0"]==k]) for k in ("自陣サード","ミドルサード","ファイナルサード")},
            final_third=desc([r for r in rr if r["third0"]=="ファイナルサード"]),
            dest_detail={c:dict(n=len(g:=[r for r in rr if r["destination"]==c]),
                types=dict(collections.Counter(str(r["type"]) for r in g)),
                next_types=dict(collections.Counter(str(r["next_type"]) for r in g)),
                next_sec_med=med([r["next_sec"] for r in g]),
                next_le6=sum((r["next_sec"] or 99)<=6 for r in g),
                depth_med=med([r["depth_m"] for r in g]),
                shots10_own=sum(r["shots10_own"] for r in g),
                with_shot10=sum(r["shots10_own"]>0 for r in g),
                shots10_opp=sum(r["shots10_opp"] for r in g)) for c in CATS},
            type_x_dest={str(t):dict(collections.Counter(r["destination"] for r in rr if r["type"]==t)) for t in (12,13,15,16)},
            beleza={b:desc([r for r in rr if r["beleza"]==b]) for b in (True,False)},
            by_match={d:desc([r for r in rr if r["date"]==d]) for d in sorted({r["date"] for r in rr})},
            kickers=dict(collections.Counter(r["kicker"] for r in rr).most_common(8)),
            lomo_completed_pct=[pct(sum(r["destination"]=="完了" for r in rr if r["date"]!=d),
                                    sum(r["date"]!=d for r in rr)) for d in sorted({r["date"] for r in rr})],
            lomo_type24_pct=[pct(sum(r["destination"]=="種別24処理" for r in rr if r["date"]!=d),
                                 sum(r["date"]!=d for r in rr)) for d in sorted({r["date"] for r in rr})])
    out=dict(title="Q-084 クロス全件の行き先分母",definitions="スクリプト冒頭",diag=diag,
             q076_check=check,tables=T,rows=rows)
    cache.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print("DIAG",diag); print("CHECK",json.dumps(check,ensure_ascii=False))
    print(json.dumps({s:{k:T[s][k] for k in ("total","by_third","dest_detail","type_x_dest","beleza","kickers","lomo_completed_pct","lomo_type24_pct")} for s in T},ensure_ascii=False,indent=1))
    print("LANES",json.dumps({s:T[s]["by_lane"] for s in T},ensure_ascii=False))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if "NotoSansCJK" in f or "NotoSansJP" in f: plt.rcParams["font.family"]=font_manager.FontProperties(fname=f).get_name(); break
    cols=["#27ae60","#7d3c98","#95a5a6","#bdc3c7","#c0392b","#e67e22","#2471a3","#2c3e50"]
    fig,ax=plt.subplots(1,3,figsize=(16,4.8))
    # 全件ファイナルサード発だったため、層はベレーザ除外を出す
    for s_ in T: T[s_]["nonbeleza"]=T[s_]["beleza"][False]
    groups=[("ノジマ 全体","ノジマ","total"),("ノジマ ベレーザ除外","ノジマ","nonbeleza"),
            ("相手 全体","相手","total"),("相手 ベレーザ除外","相手","nonbeleza")]
    for j,c in enumerate(CATS):
        vals=[T[s][k]["by_dest"][c]["pct"] or 0 for _,s,k in groups]
        bottom=[sum(T[s][k]["by_dest"][CATS[q]]["pct"] or 0 for q in range(j)) for _,s,k in groups]
        ax[0].barh(range(4),vals,left=bottom,color=cols[j],label=c)
        for y,((lab,s,k),v,b) in enumerate(zip(groups,vals,bottom)):
            n=T[s][k]["by_dest"][c]["n"]
            if v>=5: ax[0].text(b+v/2,y,str(n),ha="center",va="center",fontsize=8,color="white")
    ax[0].set_yticks(range(4)); ax[0].set_yticklabels([f"{g[0]} {T[g[1]][g[2]]['n']}本" for g in groups],fontsize=9)
    ax[0].invert_yaxis(); ax[0].set_xlabel("% (数字は本数)"); ax[0].set_title("クロスの行き先構成")
    ax[0].legend(fontsize=7,loc="lower center",bbox_to_anchor=(.5,-.32),ncol=4); ax[0].grid(axis="x",alpha=.3)
    # 蹴った場所
    for side,mark in (("ノジマ","o"),("相手","x")):
        rr=[r for r in rows if r["side"]==side]
        for j,c in enumerate(CATS):
            g=[r for r in rr if r["destination"]==c]
            ax[1].scatter([r["lx0"] for r in g],[r["depth_m"] for r in g],s=18,c=cols[j],marker=mark,alpha=.75)
    ax[1].set_xlabel("蹴った横位置 (m、攻撃側基準)"); ax[1].set_ylabel("ゴールラインからの深さ (m)")
    ax[1].set_title("蹴った場所と行き先 (○ノジマ ×相手)"); ax[1].invert_yaxis(); ax[1].grid(alpha=.3)
    for lx in (-20.16,-9.16,9.16,20.16): ax[1].axvline(lx,color="k",lw=.6,ls="--")
    # 10秒内シュートあり率
    x=range(len(CATS))
    for j,(side,c) in enumerate((("ノジマ","#2471a3"),("相手","#c0392b"))):
        v=[pct(T[side]["dest_detail"][k]["with_shot10"],T[side]["dest_detail"][k]["n"]) or 0 for k in CATS]
        b=ax[2].bar([q+(j-.5)*.38 for q in x],v,.38,label=side,color=c)
        for rect,k in zip(b,CATS):
            d=T[side]["dest_detail"][k]
            ax[2].text(rect.get_x()+rect.get_width()/2,rect.get_height()+1,f"{d['with_shot10']}/{d['n']}",ha="center",fontsize=7)
    ax[2].set_xticks(list(x)); ax[2].set_xticklabels(CATS,fontsize=8,rotation=22,ha="right")
    ax[2].set_title("行き先別 10秒以内に自軍シュートあり (%)"); ax[2].legend(); ax[2].grid(axis="y",alpha=.3)
    fig.tight_layout(); fig.savefig(BASE/f"{STEM}.png",dpi=160)
if __name__=="__main__": main()
