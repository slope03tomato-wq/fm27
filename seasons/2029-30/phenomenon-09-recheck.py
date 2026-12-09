#!/usr/bin/env python3
"""項目9再検証: 既存深掘りJSONから比率・Wilson区間・層別差を再計算する。
入力 winger-brake-sb-acceleration-analysis.json（9試合集計）→ phenomenon-09-recheck.json
"""
import json, math
from pathlib import Path
HERE = Path(__file__).parent
w = json.loads((HERE/"winger-brake-sb-acceleration-analysis.json").read_text())

def wilson(k,n,z=1.96):
    if n==0: return [None,None]
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d
    h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(100*max(0,c-h),1), round(100*min(1,c+h),1)]
def rate(k,n): return {"k":k,"n":n,"pct":round(100*k/n,1) if n else None,"wilson95_pct":wilson(k,n)}

t=w["wide_reception"]["tomoe_right_wide"]; na=t["next_action"]
out={"scope":{"matches":9,"beleza_matches":2,"source":"winger-brake-sb-acceleration-analysis.json"},
 "phenomenon":{"receptions":t["n"],"back":rate(na["後ろ向きパス"],t["n"]),
   "lateral":rate(na["横向きパス"],t["n"]),"forward":rate(na["前向きパス"],t["n"]),
   "cross":rate(na["クロス"],t["n"]),
   "no_next":rate(na.get("喪失（受け手の次行動なし）",0)+na.get("保持継続（15秒以内に次行動なし）",0),t["n"]),
   "back_or_lateral_attempt":rate(na["後ろ向きパス"]+na["横向きパス"],t["n"]),
   "return_completed":rate(w["returns"]["tomoe_right_wide"]["return_completed_n"],t["n"]),
   "hold_median_sec":t["hold_sec_median"],"hold_n":t["hold_n"],
   "open_ge5_pct":t["open_ge5_pct"],"nearest_opp_median_m":t["nearest_opp_median_m"]},
 "contrasts":{}}
for key,label in [("viklund_left_wide","Viklund左ワイド"),("hamada_right_wide","Hamada右ワイド")]:
    r=w["wide_reception"][key]; a=r["next_action"]
    out["contrasts"][label]={"n":r["n"],"back":rate(a["後ろ向きパス"],r["n"]),
      "cross":rate(a["クロス"],r["n"]),"forward":rate(a["前向きパス"],r["n"]),
      "open_ge5_pct":r["open_ge5_pct"],"hold_median_sec":r["hold_sec_median"]}
# 層別（受領条件・内側受け手）
out["strata"]={}
for name,node in [("ファイナルサード受領",w["tomoe_strata"]["by_third"]["ファイナルサード"]["reception"]),
                  ("ミドルサード受領",w["tomoe_strata"]["by_third"]["ミドルサード"]["reception"]),
                  ("自陣サード受領",w["tomoe_strata"]["by_third"]["自陣サード"]["reception"]),
                  ("Sasai受けられる位置",w["inner_and_sb_support"]["tomoe_right_wide"]["inner_available"]),
                  ("Sasai受けられない位置",w["inner_and_sb_support"]["tomoe_right_wide"]["inner_not_available"])]:
    a=node["next_action"]
    out["strata"][name]={"n":node["n"],"back":rate(a.get("後ろ向きパス",0),node["n"]),
      "forward":rate(a.get("前向きパス",0),node["n"]),"cross":rate(a.get("クロス",0),node["n"]),
      "open_ge5_pct":node["open_ge5_pct"],"shot15_pct":node["shot15_pct"],"xg15_per":node["xg15_per"]}
for name in ["by_openness","by_sender","by_score"]:
    if name in w["tomoe_strata"]:
        out["strata"][name]=w["tomoe_strata"][name]
out["inner_support"]={k:w["inner_and_sb_support"]["tomoe_right_wide"][k] for k in
  ["inner_dist_median_m","inner_fwd_median_m","inner_fwd_ge0_pct","inner_nearest_opp_median_m",
   "sb_dist_median_m","sb_fwd_median_m","sb_ahead_pct","sb_behind_within15_pct"]}
out["returns"]=w["returns"]["tomoe_right_wide"]
out["next_action_outcomes"]={k:{"n":v["reception"]["n"],
   "shot15_pct":v["after_reception15"]["shot_pct"],"xg15_per":v["after_reception15"]["xg_per"],
   "loss15_pct":v["after_reception15"]["loss_pct"],
   "final_central_hs_pct":v["after_reception15"]["final_central_hs_pct"],
   "left_pct":v["after_reception15"]["left_pct"]} for k,v in w["next_action_outcomes"]["tomoe_right_wide"].items()}
out["sensitivity"]=w["sensitivity"]["tomoe_right_wide"]
out["sb"]={s:{k:w["sb"][s][k] for k in ["completed_n","progressive_n","progressive_pct","gain_median_m","back_pass_pct"]}
           for s in ["shimabukuro","kitahara"]}
out["crosses_tomoe"]=w["crosses"]["tomoe_right_wide"]
(HERE/"phenomenon-09-recheck.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out["phenomenon"],ensure_ascii=False))
print(json.dumps(out["strata"],ensure_ascii=False)[:1200])
