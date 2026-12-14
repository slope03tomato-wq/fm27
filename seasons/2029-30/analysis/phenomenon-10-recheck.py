#!/usr/bin/env python3
"""項目10再検証: コーナー明細91本から層別を再計算する。
入力 press-and-corner-analysis.json detail.corners → phenomenon-10-recheck.json
着地座標 land_ay は攻撃側ゴール方向基準（大きいほどゴールに近い）。
"""
import json, math, statistics
from collections import defaultdict
from pathlib import Path
HERE = Path(__file__).parent
src = json.loads((HERE/"press-and-corner-analysis.json").read_text())
rows = src["detail"]["corners"]

def wilson(k,n,z=1.96):
    if n==0: return [None,None]
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(100*max(0,c-h),1), round(100*min(1,c+h),1)]
def agg(rs):
    n=len(rs)
    if n==0: return {"n":0}
    any15=sum(1 for r in rs if r["shot15"]>0)
    return {"n":n,"shot15":sum(r["shot15"] for r in rs),"shot_any15":any15,
      "shot_any15_rate":{"k":any15,"n":n,"pct":round(100*any15/n,1),"wilson95_pct":wilson(any15,n)},
      "xg15":round(sum(r["xg15"] for r in rs),3),"xg_per":round(sum(r["xg15"] for r in rs)/n,4),
      "goal15":sum(r["goal15"] for r in rs),"shot30":sum(r["shot30"] for r in rs),
      "xg30":round(sum(r["xg30"] for r in rs),3),
      "completed":sum(1 for r in rs if r["completed"]),
      "land_in_box":sum(1 for r in rs if r["land_in_box"])}
def group(rs,key):
    g=defaultdict(list)
    for r in rs: g[str(key(r))].append(r)
    return {k:agg(v) for k,v in sorted(g.items())}

own=[r for r in rows if r["team"]=="ノジマ"]; opp=[r for r in rows if r["team"]=="相手"]
out={"scope":{"matches":9,"beleza_matches":2,"corners_detail":len(rows),
              "source":"press-and-corner-analysis.json detail.corners"},
 "own_all":agg(own),"opp_all":agg(opp),
 "own_excl_beleza":agg([r for r in own if not r["beleze"]]),
 "opp_excl_beleza":agg([r for r in opp if not r["beleze"]]),
 "own_beleza":agg([r for r in own if r["beleze"]]),
 "opp_beleza":agg([r for r in opp if r["beleze"]]),
 "opp_direct":agg([r for r in opp if r["kind"]=="直接"]),
 "opp_short":agg([r for r in opp if r["kind"]!="直接"]),
 "own_by_height":group(own,lambda r:r["height"]),
 "own_by_kicker":group(own,lambda r:r["kicker"]),
 "own_by_completed":group(own,lambda r:"完了" if r["completed"] else "未完了"),
 "own_by_land_lane":group(own,lambda r:r["land_lane"]),
 "own_by_box_atk":group(own,lambda r:f"エリア内味方{r['box_atk']}人"),
 "own_by_box_diff":group(own,lambda r:f"人数差{r['box_atk']-r['box_def_ex_gk']:+d}"),
 "own_land_lx_abs_median":round(statistics.median(abs(r["land_lx"]) for r in own),2),
 "own_max_h_median":round(statistics.median(r["max_h"] for r in own),2),
 "own_dist_median":round(statistics.median(r["dist"] for r in own),1),
 "own_box_atk_median":statistics.median(r["box_atk"] for r in own),
 "own_box_def_ex_gk_median":statistics.median(r["box_def_ex_gk"] for r in own),
 "opp_box_atk_median":statistics.median(r["box_atk"] for r in opp),
 "opp_box_def_ex_gk_median":statistics.median(r["box_def_ex_gk"] for r in opp),
 "own_by_match":group(own,lambda r:r["date"]+" "+r["opponent"]),
}
(HERE/"phenomenon-10-recheck.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
for k in ["own_all","opp_all","own_excl_beleza","opp_excl_beleza","own_by_height","own_by_kicker",
          "own_by_completed","own_by_land_lane","own_by_box_atk","own_by_box_diff"]:
    print(k,json.dumps(out[k],ensure_ascii=False))
