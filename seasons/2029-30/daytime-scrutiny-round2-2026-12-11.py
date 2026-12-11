#!/usr/bin/env python3
"""第2巡機械検算: 第1巡JSONの明細・集計から主要比率/分母/合計を再計算する。
元データ(.fmlens)再解析ではなく、JSON内部整合と本文主張の算術検算。
実行: python3 daytime-scrutiny-round2-2026-12-11.py
"""
import json, math, pathlib, statistics as st
from collections import Counter
B=pathlib.Path(__file__).resolve().parent
L=lambda n:json.load(open(B/n))
a=L("daytime-f15-t18-2026-12-11.json"); c=L("daytime-t10-t11-2026-12-11.json"); p=L("daytime-phenomena-scan-2026-12-11.json")
def pct(k,n): return round(100*k/n,1) if n else None
def fisher(a1,b1,c1,d1,side="two"):
    # table [[a1,b1],[c1,d1]], hypergeometric exact
    n=a1+b1+c1+d1; r=a1+b1; k=a1+c1
    pr=lambda x: math.comb(k,x)*math.comb(n-k,r-x)/math.comb(n,r)
    lo,hi=max(0,r-(n-k)),min(r,k); obs=pr(a1)
    if side=="two": return sum(pr(x) for x in range(lo,hi+1) if pr(x)<=obs+1e-15)
    if side=="greater": return sum(pr(x) for x in range(a1,hi+1))
    return sum(pr(x) for x in range(lo,a1+1))
def wilson(k,n,z=1.96):
    q=k/n; den=1+z*z/n; m=(q+z*z/(2*n))/den; h=z*math.sqrt(q*(1-q)/n+z*z/(4*n*n))/den
    return round(100*(m-h),1),round(100*(m+h),1)

print("=== F-15 明細87から再計算 ===")
r=a["f15"]["records"]; routes={}
for x in r: routes.setdefault(x["route"],[]).append(x)
for k,v in routes.items():
    print(k,len(v),"shotseq",sum(x["shots"]>0 for x in v),"shots",sum(x["shots"] for x in v),
          "xg",round(sum(x["xg"] for x in v),4),"xg/seq",round(sum(x["xg"] for x in v)/len(v),4),
          "goals",sum(x["goals"] for x in v),"durmed",st.median(x["dur"] for x in v))
print("合計 n/shotseq/shots/xg/goals",len(r),sum(x["shots"]>0 for x in r),sum(x["shots"] for x in r),round(sum(x["xg"] for x in r),4),sum(x["goals"] for x in r))
live=[x for x in r if "奪取" in x["route"] or "こぼれ" in x["route"]]
print("奪取+こぼれ",len(live),round(sum(x["xg"] for x in live),4),"share%",pct(sum(x["xg"] for x in live),sum(x["xg"] for x in r)),"shotseq",sum(x["shots"]>0 for x in live))
restart=[x for x in r if x["route"].endswith("再開")]
print("再開",len(restart),"wait>20",sum((x["wait_s"] or 0)>20 for x in restart),"waitmed",st.median(x["wait_s"] for x in restart),
      "wait合計",round(sum(x["wait_s"] for x in restart),2),"dur合計",round(sum(x["dur"] for x in restart),2))
print("異常含むdur合計",sum(x["dur"] for x in r),"正のdurのみ",sum(x["dur"] for x in r if x["dur"]>0),
      "正のwaitのみ",sum(x["wait_s"] for x in r if x["wait_s"] and x["wait_s"]>0),
      "wait欠測",sum(x["wait_s"] is None for x in r),"負wait",[x["wait_s"] for x in r if x["wait_s"] and x["wait_s"]<0],
      "比率 本文分母",round(100*1406.25/2475.5,1),"正dur分母",round(100*1406.25/2515.75,1))
non=[x for x in r if x not in restart]
print("再開以外45(不明-40.25秒含む)durmed",st.median(x["dur"] for x in non),
      "不明除く44",st.median(x["dur"] for x in non if x["dur"]>0))
for lab,v in [("ベレーザ",[x for x in r if x["beleza"]]),("除外",[x for x in r if not x["beleza"]]),
              ("奪取+こぼれ除外",[x for x in live if not x["beleza"]])]:
    print(lab,len(v),sum(x["shots"]>0 for x in v),pct(sum(x["shots"]>0 for x in v),len(v)),round(sum(x["xg"] for x in v)/len(v),4),sum(x["goals"] for x in v))
print("開始サード合計",sum(v["n"] for v in a["f15"]["opp_by_start_third"].values()),"(相手960と照合)")
print("レーン×経路セル合計",sum(v["n"] for d in a["f15"]["lane_x_route"].values() for v in d.values()))

print("\n=== T-18 明細から再計算 ===")
rec=a["t18"]["reception_records"]; sh=a["t18"]["shots"]["detail"]
print("受領",len(rec),Counter(x["third"] for x in rec),Counter((x["third"],x["lane"]) for x in rec if x["third"]=="ファイナルサード"))
ftc=[x for x in rec if x["third"]=="ファイナルサード" and x["lane"]=="中央"]
print("FT中央",len(ftc),"エリア内",sum(x["in_box"] for x in ftc),"最寄り中央値",st.median(x["nearest_opp_m"] for x in ftc))
print("供給元",Counter(x["from_name"] for x in rec).most_common(5))
print("per90 受領/FT",round(len(rec)*90/a["t18"]["minutes"],2),round(62*90/a["t18"]["minutes"],2))
print("シュート明細キー",sorted(sh[0])); print("シュート",len(sh),"xg",round(sum(x["xg"] for x in sh),4))
# 交差(中央 かつ エリア内)を集計表から: 中央14中エリア内13
print("中央14・エリア内14・交差",a["t18"]["shots"]["by_lane"]["中央"]["in_box"],
      "オープンプレー中央/エリア内",a["t18"]["shots"]["open_play"]["central"],a["t18"]["shots"]["open_play"]["in_box"])
dist=[1.0]
for x in sh:
    q=x["xg"]; dist=[0]*(len(dist)+1) if False else dist
    nd=[0.0]*(len(dist)+1)
    for i,v in enumerate(dist): nd[i]+=v*(1-q); nd[i+1]+=v*q
    dist=nd
print("Poisson二項 P(>=6)/P(>=5)",round(sum(dist[6:]),4),round(sum(dist[5:]),4),"期待",round(sum(x["xg"] for x in sh),3))
print("他選手 xg/本",round(a["t18"]["shots"]["team_rest"]["xg"]/71,4),"クロス次share%",pct(2.214,4.110))

print("\n=== T-10 明細331から再計算 ===")
d=[x for x in c["t10_detail"] if x.get("who","Tomoe") in ("Tomoe",None)] if len(c["t10_detail"])!=331 else c["t10_detail"]
print("detail n",len(c["t10_detail"]),"採用",len(d),"keys sample", {k:c["t10_detail"][0][k] for k in c["t10_detail"][0] if k in ("who","player","receiver")})
for f in ("前向き","横向き","後ろ向き"):
    v=[x for x in d if x["facing"]==f]; n=len(v); na=Counter(x["next_action"] for x in v)
    ret=sum(x["next_action"] in ("後ろ向きパス","横向きパス") for x in v)
    print(f,n,"戻し試行(後ろ+横)",ret,pct(ret,n),"内訳",dict(na),
          "運び5m+",sum((x["carry_max_gain_m"] or -99)>=5 for x in v),
          "運び中央値",st.median(x["carry_max_gain_m"] for x in v if x["carry_max_gain_m"] is not None),
          "喪失15",sum(x["loss15"] for x in v),"シュート15",sum(x["shot15"] for x in v))
print("Fisher両側 戻し 前30/91 vs 後49/92",round(fisher(30,61,49,43),4),
      "後ろパス25/91 vs37/92",round(fisher(25,66,37,55),4),
      "前進系34/91 vs31/92",round(fisher(34,57,31,61),4))
ex=[x for x in d if not x["beleza"]]
for f in ("前向き","後ろ向き"):
    v=[x for x in ex if x["facing"]==f]; print("ベレーザ除外",f,len(v),sum(x["next_action"] in ("後ろ向きパス","横向きパス") for x in v))
print("Fisher除外 26/79 vs32/65?",round(fisher(26,53,32,33),4))
print("来たパス",Counter(x["incoming"] for x in d),"後ろ向きの来た方向",Counter(x["incoming"] for x in d if x["facing"]=="後ろ向き"))
print("次行動なし内訳(喪失/継続)",Counter((x["facing"],x["next_action"]) for x in d if "次行動なし" in x["next_action"]))
print("横向きパス総数",sum(x["next_action"]=="横向きパス" for x in d),"(戻し試行130中の横)")
# 依存性: 試合別
for date in sorted({x["date"] for x in d}):
    v=[x for x in d if x["date"]==date]
    print(" 試合",date,len(v),{f:(sum(x["next_action"] in ("後ろ向きパス","横向きパス") for x in v if x["facing"]==f),sum(x["facing"]==f for x in v)) for f in ("前向き","後ろ向き")})

print("\n=== T-11 明細91から再計算 ===")
t=c["t11"]["detail"]
for team in ("ノジマ","相手"):
    allv=[x for x in t if x["team"]==team and x["kind"]=="直接"]
    v=[x for x in allv if x["spill"]]; rec=[x for x in v if x["spill"]["recovery"]]
    dist=lambda x: math.hypot(x["spill"]["land_lx"]-x["spill"]["recovery"]["lx"],x["spill"]["land_ay"]-x["spill"]["recovery"]["ay"])
    atk=lambda xs: sum(1 for x in xs if x["spill"]["recovery"] and x["spill"]["recovery"]["rel"]=="攻撃側")
    print(team,"直接",len(allv),"完了",sum(x["completed"] for x in allv),"E1守備",len(v),"E1完了受け手",sum(x["e1"]["completed_receiver"] for x in v),
          "E2あり",len(rec),"攻撃回収",atk(rec),"着地",Counter(x["spill"]["land_zone"] for x in v))
    print(" E2秒 中央/最大/>5s",st.median(x["spill"]["recovery"]["sec_from_e1"] for x in rec),max(x["spill"]["recovery"]["sec_from_e1"] for x in rec),
          sum(x["spill"]["recovery"]["sec_from_e1"]>5 for x in rec),"着地-E2距離 中央/最大/>10m",round(st.median(map(dist,rec)),1),round(max(map(dist,rec)),1),sum(dist(x)>10 for x in rec))
    w=[x for x in rec if not x["e1"]["completed_receiver"]]
    print(" 感度 E1未完了のみ回収",atk(w),"/",len(w),"帯",atk([x for x in w if x["spill"]["land_zone"]=="エリア手前10m帯"]),"/",sum(x["spill"]["land_zone"]=="エリア手前10m帯" for x in w))
    sw=[x for x in v if x["second_wave_shot"]]
    print(" 第二波 コーナー",len(sw),"シュート本数",sum(x["shot30"] for x in sw),"xg",round(sum(x["xg30_shot_unit"] for x in sw),4),
          "E2側",Counter(x["spill"]["recovery"]["rel"] if x["spill"]["recovery"] else None for x in sw),
          "全30秒xg/シュート",round(sum(x["xg30_shot_unit"] for x in allv),4),sum(x["shot30"] for x in allv))
print("相手ショート",sum(1 for x in t if x["team"]=="相手" and x["kind"]!="直接"),"完了",sum(x["completed"] for x in t if x["team"]=="相手" and x["kind"]!="直接"))
print("自軍ミドルボール",[(x["e1"]["rel"] if x["e1"] else None,x["spill"]["land_zone"] if x["spill"] else None,x["kicker"],x["shot30"]) for x in t if x["team"]=="ノジマ" and x["height"]=="ミドルボール"])

print("\n=== スキャン T-21/F-22 集計表の算術 ===")
A=p["A_nojima_losses"]; print("喪失 all",A["all"]); print("レーン",A["by_lane"]); print("サード",A["by_third"])
print("レーン合計 n/shot_n/xg",sum(v["n"] for v in A["by_lane"].values()),sum(v["shot_n"] for v in A["by_lane"].values()),round(sum(v["xg_total"] for v in A["by_lane"].values()),3))
print("中央10/286 vs 他5/554 Fisher 片側/両側",round(fisher(10,276,5,549,"greater"),4),round(fisher(10,276,5,549),4),
      "Wilson95 中央",wilson(10,286),"他",wilson(5,554))
print("ベレーザ除外 9/223 vs3/442 両側",round(fisher(9,214,3,439),4))
print("1局面感度 9/286 vs5/554 / 10/286 vs6/554",round(fisher(9,277,5,549),4),round(fisher(10,276,6,548),4))
print("鏡像",p["A_opponent_losses_mirror"]["all"],p["A_opponent_losses_mirror"]["by_lane"])
print("事後",A["posthoc"])
C=p["C_throw_ins"]
for s in ("ノジマ","相手"): print(s,C[s])
print("スローイン前27/57 vs後8/50 Fisher両側",round(fisher(27,30,8,42),5),"相手27/73 vs4/48",round(fisher(27,46,4,44),5))
print("Wilson ノジマ前/後",wilson(27,57),wilson(8,50))
print("落とした観点 B",p["B_block_exit"]["carried_by_entry_lane"],"D FK",p["D_free_kicks"]["ノジマ"])
