#!/usr/bin/env python3
"""T-18 Otake「受けられる位置にいたのに選ばれなかった場面」測定（2026-12-11、B8承認分）。

定義は結果を見る前に固定した:
- 判断点 = ノジマのパス試行（種別7/8/10/11）とクロス試行（12/13/15/16）の蹴った瞬間。
  スローイン/コーナー/FKのflagsと、セットプレー除外区間（FORMAT第9節、除外区間方式）内の
  イベントは除く。出し手がOtake本人のものも除く。
- 主母数 = 蹴った瞬間にOtakeがファイナルサード中央（|lx|<=9.16m）にいて、出し手から30m未満
  だった判断点。30m以上だった判断点は件数だけ併記する。
- 「選ばれた」= 受け手記録がOtake。未完了で彼女を狙った試行は受け手記録では同定できないため、
  感度として「軌跡終点が蹴った瞬間のOtakeから5m以内」を併記する（主判定には使わない）。
- 条件の段階は既存集計の物差しを再利用: フリー=最寄り相手3m以上、コース非遮断=出し手とOtakeを
  結ぶ線分の内側10〜90%で相手（GK除く）まで2m超（daytime-t12-t16-2026-12-11.py の short_outlets と
  同一計算）、向き=身体の向き（angle）がゴール中央への方向と90度以内／45度以内
  （進入専用の境界4.5m/s超・45度以内を受領の物差しへ流用したものではなく、段階の1つとして併記）。
- 同一保持局面のシュート/xG（シュート単位帰属）は集中場所の記述であり、1局面に判断点が複数
  入るため因果・見返りとは読まない。局面数（重複を畳んだ数）も併記する。
- オフサイド位置かどうかは判定していない（限界）。受けた後の選択肢も測っていない。

再利用: 試合読み込み・座標変換・angle変換は daytime-t12-t16-2026-12-11.py の Match クラス等を
そのまま複製（下記）。物差しは fmlens_metrics.py。Otakeのpidは sasai-hazekawa-load-analysis.json。
出力: t18-otake-not-chosen-2026-12-11.json / .png
"""
import collections, json, math, pathlib, statistics as st, sys
BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)
_parse_cache = {}; _orig_parse = B.parse
def _cached_parse(path):
    if path not in _parse_cache: _parse_cache[path] = _orig_parse(path)
    return _parse_cache[path]
B.parse = _cached_parse

def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def angle_between(u, v):
    if u is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / math.hypot(*v)
    return round(math.degrees(math.acos(max(-1.0, min(1.0, c)))), 1)


class Match:
    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)   # ノジマ基準座標
        self.noj = m["nojima"]
        self.opp = "away" if self.noj == "home" else "home"
        self.by_tick = {f["tick"]: i for i, f in enumerate(self.frames)}
        self.beleza = m["date"] in FM.BELEZA_DATES
        self.halfL = self.frames[-1]["halfL"]
        for e in self.events:
            e["_i"] = self.by_tick.get(e["tick"])
        self.events = sorted((e for e in self.events if e["_i"] is not None),
                             key=lambda e: (e["_i"], e["tick"]))
        self.xg_diag = {t: FM.assign_shot_xg(
            self.frames, self.events, t,
            xg_of_frame=lambda f, tt: f["hxg" if tt == "home" else "axg"],
            idx_key="_i", type_key="eventType") for t in ("home", "away")}
        raw, _ = B.parse(m["path"])
        self.raw = [f for f in raw if f["period"] < 3]
        B.ORIENT.clear()
        for period in (1, 2):
            ys = [p[5] for f in self.raw[::200] if f["period"] == period
                  for p in f["players"] if p[0] == 0 and p[4]]
            if ys:
                B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
        self.orient = dict(B.ORIENT)
        self.raw_by_tick = {f["tick"]: f for f in self.raw}
        self.sign = 1 if self.noj == "home" else -1
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}
        self.halfW = next((f["halfW"] for f in self.raw if f.get("halfW")), None)
        # FM.first_ball_event 用の行（tick順）
        self.noj_intervals = None  # 遅延生成（events確定後）
        self.ball_rows = [dict(tick=e["tick"], period=self.frames[e["_i"]]["per"],
                               type=e["eventType"], disp=self.frames[e["_i"]]["dt"],
                               team=e["team"], _e=e) for e in self.events]

    def conv(self, period, x, y):
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        return self.sign * lx, self.sign * ay

    def players_at(self, tick):
        rf = self.raw_by_tick.get(tick)
        if rf is None:
            return None, []
        out = []
        for p in rf["players"]:
            if not p[4]:
                continue
            lx, ay = self.conv(rf["period"], p[3], p[5])
            out.append(dict(slot=p[0], pid=p[1], team=p[2], lx=lx, ay=ay,
                            angle=p[6] if len(p) > 6 else 361))
        return rf, out

    def body_vector(self, period, ang):
        if ang is None or ang >= 361:
            return None
        s = self.orient.get(period, -1 if period == 1 else 1)
        th = math.radians(ang)
        return (self.sign * (-s * math.sin(th)), self.sign * (s * math.cos(th)))

    def seq_containing(self, team, i):
        for a, b in self.seqs[team]:
            if a <= i <= b:
                return a, b
        return None

    def score_state(self, f):
        ng = f["hg"] if self.noj == "home" else f["ag"]
        og = f["ag"] if self.noj == "home" else f["hg"]
        return "リード" if ng > og else "ビハインド" if ng < og else "同点"

    def intervals(self):
        if self.noj_intervals is None:
            self.noj_intervals = FM.setpiece_exclusion_intervals(
                self.frames, self.noj, [e for e in self.events if e["team"] == self.noj])
        return self.noj_intervals

    def shots_between(self, team, a, b):
        return [e for e in self.events if e["team"] == team
                and e["eventType"] in FM.SHOT_TYPES and a <= e["_i"] <= b]


ROSTER = json.loads((BASE / "sasai-hazekawa-load-analysis.json").read_text())["roster"]
PID2NAME = {v["pid"]: k for k, v in ROSTER.items()}
OTAKE = ROSTER["Otake"]["pid"]
rows, far, diag = [], 0, {}
for m in B.collect_matches():
    M = Match(m); diag[m["date"]] = {t: {k: v for k, v in x.items() if k != "delay_frames"} for t, x in M.xg_diag.items()}
    iv = M.intervals()
    for e in M.events:
        if e["team"] != M.noj or e["eventType"] not in FM.PASS_TYPES + FM.CROSS_TYPES: continue
        if e["flags"] & (FM.THROW_BIT | FM.CORNER_BIT | FM.FK_BIT): continue
        if e["playerId"] == OTAKE: continue
        if any(lo <= e["_i"] <= hi for lo, hi, *_ in iv): continue
        rf, players = M.players_at(e["tick"])
        if rf is None: continue
        me = next((p for p in players if p["pid"] == OTAKE), None)
        actor = next((p for p in players if p["pid"] == e["playerId"]), None)
        if me is None or actor is None: continue
        if FM.third_of(me["ay"], M.halfL) != "ファイナルサード" or FM.lane_of(me["lx"]) != "中央": continue
        vx, vy = me["lx"] - actor["lx"], me["ay"] - actor["ay"]
        dist = math.hypot(vx, vy)
        if dist >= 30: far += 1; continue
        opps = [p for p in players if p["team"] == M.opp and p["slot"] not in (0, 18)]
        nearest = min((math.hypot(me["lx"]-o["lx"], me["ay"]-o["ay"]) for o in opps), default=None)
        ds = []
        for o in opps:
            t = ((o["lx"]-actor["lx"])*vx + (o["ay"]-actor["ay"])*vy) / dist**2 if dist else 0
            if 0.1 <= t <= 0.9:
                ds.append(math.hypot(o["lx"]-(actor["lx"]+t*vx), o["ay"]-(actor["ay"]+t*vy)))
        clearance = min(ds) if ds else 99.0
        facing = angle_between(M.body_vector(rf["period"], me["angle"]), (0-me["lx"], M.halfL-me["ay"]))
        f = M.frames[e["_i"]]; seq = M.seq_containing(M.noj, e["_i"])
        sh = M.shots_between(M.noj, *seq) if seq else []
        elx = eay = None
        if e.get("traj"): elx, eay = M.conv(f["per"], e["traj"][-1][0], e["traj"][-1][1])
        rows.append(dict(date=m["date"], opponent=m["opponent"], beleza=M.beleza,
            minute=round(f["dt"]/240, 1), tick=e["tick"], type=e["eventType"],
            kind="クロス" if e["eventType"] in FM.CROSS_TYPES else "パス",
            passer=PID2NAME.get(e["playerId"], "不明"), passer_lane=FM.lane_of(actor["lx"]),
            passer_third=FM.third_of(actor["ay"], M.halfL),
            receiver=PID2NAME.get(e.get("receiverId"), None),
            chosen=e.get("receiverId") == OTAKE,
            traj_end_within5m=bool(elx is not None and math.hypot(elx-me["lx"], eay-me["ay"]) <= 5),
            pass_forward_m=None if eay is None else round(eay-actor["ay"], 2),
            dist_m=round(dist, 2), otake_lx=round(me["lx"], 2), otake_ay=round(me["ay"], 2),
            in_box=FM.in_box(me["lx"], me["ay"], M.halfL),
            nearest_opp_m=round(nearest, 2) if nearest else None,
            course_clearance_m=round(clearance, 2), facing_goal_deg=facing,
            free=bool(nearest and nearest >= 3), course_open=clearance > 2,
            seq=None if seq is None else [m["date"], seq[0]],
            seq_shots=len(sh), seq_xg=round(sum(s["_xg"] for s in sh), 4),
            seq_otake_shot=any(s["playerId"] == OTAKE for s in sh)))
    print(m["date"], len(rows), flush=True)

def agg(rs):
    n = len(rs)
    if not n: return dict(n=0)
    c = [r for r in rs if r["chosen"]]; u = [r for r in rs if not r["chosen"]]
    def sub(xs):
        return dict(n=len(xs), nearest_med=med([r["nearest_opp_m"] for r in xs]),
            clearance_med=med([r["course_clearance_m"] for r in xs]),
            facing_med=med([r["facing_goal_deg"] for r in xs]),
            dist_med=med([r["dist_m"] for r in xs]),
            in_box=sum(r["in_box"] for r in xs),
            seqs=len({tuple(r["seq"]) for r in xs if r["seq"]}),
            seq_shot_points=sum(r["seq_shots"] > 0 for r in xs),
            traj5=sum(r["traj_end_within5m"] for r in xs))
    return dict(n=n, chosen=len(c), chosen_pct=pct(len(c), n), not_chosen=len(u),
                chosen_detail=sub(c), not_chosen_detail=sub(u))

tiers = {
 "位置のみ（ファイナルサード中央・30m未満）": rows,
 "+フリー3m以上＋コース非遮断2m超": [r for r in rows if r["free"] and r["course_open"]],
 "+ゴール中央へ90度以内": [r for r in rows if r["free"] and r["course_open"] and (r["facing_goal_deg"] or 999) <= 90],
 "+ゴール中央へ45度以内": [r for r in rows if r["free"] and r["course_open"] and (r["facing_goal_deg"] or 999) <= 45],
 "うちエリア内（位置のみ）": [r for r in rows if r["in_box"]],
 "うちエリア内＋フリー＋コース非遮断": [r for r in rows if r["in_box"] and r["free"] and r["course_open"]],
}
strict = tiers["+ゴール中央へ90度以内"]; un = [r for r in strict if not r["chosen"]]
out = dict(definitions="スクリプト冒頭docstring参照。主母数は蹴った瞬間にOtakeがファイナルサード中央・出し手から30m未満のパス/クロス試行（セットプレー除外区間・再開flags・本人出しを除く）",
    far_30m_or_more=far, xg_diag=diag, tiers={k: agg(v) for k, v in tiers.items()},
    beleza_excluded={k: agg([r for r in v if not r["beleza"]]) for k, v in tiers.items()},
    strict90_not_chosen_breakdown=dict(
        by_kind=dict(collections.Counter(r["kind"] for r in un)),
        by_passer=dict(collections.Counter(r["passer"] for r in un).most_common()),
        by_passer_lane=dict(collections.Counter(r["passer_lane"] for r in un)),
        by_passer_third=dict(collections.Counter(r["passer_third"] for r in un)),
        actual_receiver=dict(collections.Counter(r["receiver"] or "受け手記録なし" for r in un).most_common()),
        pass_forward_med=med([r["pass_forward_m"] for r in un]),
        backward_or_side=sum((r["pass_forward_m"] or 0) <= 2 for r in un),
        traj_end_within5m=sum(r["traj_end_within5m"] for r in un),
        seqs=len({tuple(r["seq"]) for r in un if r["seq"]}),
        seqs_with_shot=len({tuple(r["seq"]) for r in un if r["seq"] and r["seq_shots"]}),
        by_match=dict(collections.Counter(r["date"] for r in un))),
    distance_bands={f"{lo}-{hi}m": dict(n=len([r for r in rows if lo <= r["dist_m"] < hi]),
        chosen=sum(r["chosen"] for r in rows if lo <= r["dist_m"] < hi),
        free_open_n=len([r for r in rows if lo <= r["dist_m"] < hi and r["free"] and r["course_open"]]),
        free_open_chosen=sum(r["chosen"] for r in rows if lo <= r["dist_m"] < hi and r["free"] and r["course_open"]))
        for lo, hi in ((0,15),(15,20),(20,25),(25,30))},
    all_points_by_match=dict(collections.Counter(r["date"] for r in rows)),
    rows=rows)
(BASE / "t18-otake-not-chosen-2026-12-11.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print(json.dumps({k: out[k] for k in ("far_30m_or_more", "tiers", "beleza_excluded", "strict90_not_chosen_breakdown", "all_points_by_match")}, ensure_ascii=False, indent=1))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for fp in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(fp).exists(): font_manager.fontManager.addfont(fp); plt.rcParams["font.family"] = "Noto Sans CJK JP"; break
ks = list(tiers)[:4]; fig, ax = plt.subplots(figsize=(9, 4.6))
ch = [out["tiers"][k].get("chosen", 0) for k in ks]; un2 = [out["tiers"][k].get("not_chosen", 0) for k in ks]
ax.barh(range(len(ks)), ch, color="#1b7f6e", label="選ばれた（受け手記録がOtake）")
ax.barh(range(len(ks)), un2, left=ch, color="#c9c9c9", label="選ばれなかった")
for i, k in enumerate(ks):
    t = out["tiers"][k]; ax.text(t.get("n", 0)+2, i, f'{t.get("chosen",0)}/{t.get("n",0)}回（{t.get("chosen_pct")}%）', va="center", fontsize=10)
ax.set_yticks(range(len(ks))); ax.set_yticklabels([k.replace("（", "\n（") for k in ks], fontsize=9)
ax.invert_yaxis(); ax.set_xlabel("判断点（パス・クロス試行の蹴った瞬間、9試合）")
ax.set_title("Otakeがファイナルサード中央にいた判断点と、条件を締めたときの選ばれ方", fontsize=11)
ax.legend(fontsize=9, loc="lower right"); ax.set_xlim(0, max([out["tiers"][k].get("n",0) for k in ks]+[1])*1.28)
fig.tight_layout(); fig.savefig(BASE / "t18-otake-not-chosen-2026-12-11.png", dpi=170)
