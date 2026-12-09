#!/usr/bin/env python3
"""現象2 再検証: Kitaharaが触れた保持局面のシュート率と前進するパス。
保持局面定義は long-possession-analysis.py と同一（possession継続、None2秒超で切断、
前後半境界で切断）。「触れた」= 局面内のイベント主体（パス試行/クロス/シュート）
または完了パスの受け手。「到達前」= ボールが初めてファイナルサードへ入る
フレームより前のイベント（到達しない局面は全区間）。開始時点で既に
ファイナルサードの局面は到達前区間が空になるため、別途除外感度を出す。
出力: phenomenon-02-recheck.json
"""
import collections, json, math, pathlib, statistics, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

SHOT=(1,2,3,4,5); PASS=(7,8,10,11); CROSS=(12,13,15,16)

def wilson(k,n):
    if not n: return None
    z=1.96; p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(100*max(0,c-h),1),round(100*min(1,c+h),1)]

def row(seqs):
    n=len(seqs); k=sum(1 for s in seqs if s["shots"]>0)
    return dict(n=n,shot_seqs=k,shots=sum(s["shots"] for s in seqs),
        rate_pct=round(100*k/n,1) if n else None,wilson95=wilson(k,n),
        xg_per_seq=round(statistics.mean([s["xg"] for s in seqs]),4) if n else None,
        dur_median_s=round(statistics.median([s["dur"] for s in seqs]),1) if n else None,
        ft_arrive_pct=round(100*sum(s["arrive_ft"] for s in seqs)/n,1) if n else None,
        opp_shot15after_pct=round(100*sum(s["opp_shot15"]>0 for s in seqs)/n,1) if n else None)

def main():
    matches=B.collect_matches()
    # 選手ID学習（浦和戦名簿）
    id2name={}
    for m in matches:
        if m["date"]=="2029-10-24":
            frames,_=B.parse(m["path"]); slot=B.player_names()
            for f in frames:
                for p in f["players"]:
                    if p[0] in slot and p[1]: id2name[p[1]]=slot[p[0]]
    seqs_all=[]
    for m in sorted(matches,key=lambda x:x["date"]):
        frames,events=B.parse(m["path"])
        frames=[f for f in frames if f["period"]<3]
        B.ORIENT.clear()
        for period in (1,2):
            ys=[p[5] for f in frames[::200] if f["period"]==period for p in f["players"] if p[0]==0 and p[4]]
            if ys: B.ORIENT[period]=-1 if sum(ys)/len(ys)>0 else 1
        noj=m["nojima"]; opp="away" if noj=="home" else "home"
        sign=1 if noj=="home" else -1
        halfL=frames[-1]["halfL"] or 50.325
        for f in frames:
            lx,ay=B.norm(f["period"],f["ballX"]/100,f["ballY"]/100)
            f["_bay"]=sign*ay; f["_blx"]=sign*lx
        by_tick={f["tick"]:i for i,f in enumerate(frames)}
        evs=[e for e in events if e["team"]==noj and e["tick"] in by_tick]
        opp_shots=[e for e in events if e["team"]==opp and e["eventType"] in SHOT and e["tick"] in by_tick]
        # sequences
        seq_idx=[]; cur=None; none_run=0
        for i,f in enumerate(frames):
            if cur is not None and f["period"]!=frames[cur[0]]["period"]:
                seq_idx.append(cur); cur=None
            if f["possession"]==noj:
                cur=[i,i] if cur is None else [cur[0],i]; none_run=0
            elif f["possession"] is None:
                none_run+=1
                if cur is not None:
                    if none_run>8: seq_idx.append(cur); cur=None
                    else: cur[1]=i
            else:
                if cur is not None: seq_idx.append(cur); cur=None
                none_run=0
        if cur: seq_idx.append(cur)
        for a,b in seq_idx:
            fa,fb=frames[a],frames[b]
            dur=(fb["displayTick"]-fa["displayTick"])/4
            if dur<0: continue
            sev=[e for e in evs if fa["tick"]<=e["tick"]<=fb["tick"]]
            ft=[k for k in range(a,b+1) if frames[k]["_bay"]>halfL/3]
            ft_tick=frames[ft[0]]["tick"] if ft else None
            start_third=("ファイナルサード" if fa["_bay"]>halfL/3 else
                         "自陣サード" if fa["_bay"]<-halfL/3 else "ミドルサード")
            def touched(name,before_ft,actor_only=False):
                for e in sev:
                    if before_ft and ft_tick is not None and e["tick"]>=ft_tick: continue
                    if e["eventType"] in PASS+CROSS+SHOT and id2name.get(e["playerId"],"").endswith(name):
                        return True
                    if not actor_only and e["eventType"]==7 and id2name.get(e.get("receiverId"),"").endswith(name):
                        return True
                return False
            # xG: 終了後4秒まで（long-possessionと同一）
            j4=b
            while j4+1<len(frames) and frames[j4+1]["period"]==fb["period"] and frames[j4+1]["displayTick"]-fb["displayTick"]<=16:
                j4+=1
            xg=max(0.0,frames[j4][noj]["xg"]-fa[noj]["xg"])
            opp15=sum(1 for e in opp_shots if fb["tick"]<e["tick"] and
                      frames[by_tick[e["tick"]]]["displayTick"]-fb["displayTick"]<=60 and
                      frames[by_tick[e["tick"]]]["period"]==fb["period"])
            ng=fa[noj]["goals"]; og=fa[opp]["goals"]
            s=dict(date=m["date"],opponent=m.get("opponent",""),beleza="ベレーザ" in str(m.get("opponent","")),
                dur=dur,shots=sum(1 for e in sev if e["eventType"] in SHOT),xg=round(xg,4),
                start_third=start_third,arrive_ft=bool(ft),score=ng-og,opp_shot15=opp15,
                passes=sum(1 for e in sev if e["eventType"] in PASS))
            for name in ["Kitahara","Shimabukuro","Tsutsui","Sokołowska","Barreiros","Hazekawa","Viklund","Sasai","Tomoe"]:
                s[f"touch_before_ft_{name}"]=touched(name,True)
                s[f"touch_any_{name}"]=touched(name,False)
            s["touch_before_ft_actor_Kitahara"]=touched("Kitahara",True,True)
            seqs_all.append(s)
        print(m["date"],m.get("opponent"),"seqs cumulative",len(seqs_all),flush=True)

    def split(seqs,key):
        return {"touched":row([s for s in seqs if s[key]]),
                "not_touched":row([s for s in seqs if not s[key]]),
                "all":row(seqs)}
    out={"definition":{"matches":9,"sequence":"long-possessionと同一","touch":"イベント主体(パス試行/クロス/シュート)または完了パス受け手",
                       "before_ft":"ボール初回ファイナルサード進入フレームより前。到達なしは全区間。開始時FTは到達前区間なし"},
         "n_sequences":len(seqs_all)}
    subsets={"9matches":seqs_all,
             "8matches_excl_urawa":[s for s in seqs_all if s["date"]!="2029-10-24"],
             "beleza_excl":[s for s in seqs_all if not s["beleza"]],
             "start_not_ft":[s for s in seqs_all if s["start_third"]!="ファイナルサード"],
             "arrive_ft_only":[s for s in seqs_all if s["arrive_ft"]],
             "start_not_ft_and_arrive":[s for s in seqs_all if s["start_third"]!="ファイナルサード" and s["arrive_ft"]]}
    out["kitahara_before_ft"]={k:split(v,"touch_before_ft_Kitahara") for k,v in subsets.items()}
    out["kitahara_any"]=split(seqs_all,"touch_any_Kitahara")
    out["kitahara_before_ft_actor_only"]=split(seqs_all,"touch_before_ft_actor_Kitahara")
    out["by_start_third"]={t:split([s for s in seqs_all if s["start_third"]==t],"touch_before_ft_Kitahara")
                           for t in ["自陣サード","ミドルサード","ファイナルサード"]}
    out["by_duration"]={}
    for lo,hi in [(0,10),(10,20),(20,45),(45,999)]:
        out["by_duration"][f"{lo}-{hi if hi<999 else ''}s"]=split(
            [s for s in seqs_all if lo<=s["dur"]<hi],"touch_before_ft_Kitahara")
    out["by_score"]={str(k):split([s for s in seqs_all if s["score"]==k],"touch_before_ft_Kitahara")
                     for k in sorted(set(s["score"] for s in seqs_all))}
    out["other_players_before_ft"]={name:split(seqs_all,f"touch_before_ft_{name}")
        for name in ["Shimabukuro","Tsutsui","Sokołowska","Barreiros","Hazekawa","Viklund","Sasai","Tomoe"]}
    out["by_match"]={}
    for d in sorted(set(s["date"] for s in seqs_all)):
        out["by_match"][d]=split([s for s in seqs_all if s["date"]==d],"touch_before_ft_Kitahara")
    (BASE/"phenomenon-02-recheck.json").write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
    print(json.dumps(out["kitahara_before_ft"],ensure_ascii=False,indent=1))
    print("by_start",json.dumps(out["by_start_third"],ensure_ascii=False))
    print("others",{k:(v["touched"]["n"],v["touched"]["rate_pct"],v["not_touched"]["rate_pct"]) for k,v in out["other_players_before_ft"].items()})

if __name__=="__main__":
    main()
