#!/usr/bin/env python3
"""fm27 T-12（旧U-12）GK長い配球の回収率：ノジマ対相手の対照集計（2026-12-11）。

母数の切り方は daytime-t12-t16-2026-12-11.py の訂正後主母数と同一で、
チームを引数化した同じ関数 gk_start_rows() をノジマと相手の両方に通す:
  そのチームの保持局面（long-possession-analysis.seq_indices、None 2秒超で切断）
  の最初のイベントがGKのパス（種別7・8・10・11、イベント側チーム内番号で
  playerSlot=0、軌跡あり）だった局面。配球距離はイベント軌跡の始点・終点間。
  距離帯は 30m未満／30m以上40m未満／40m以上50m未満／50m以上（下端含む）。
主指標は回収率＝蹴った後30秒以内の最初のボールイベント
（fmlens_metrics.first_ball_event、FORMAT.md第9節3）が蹴ったチーム自身だった
局面の割合。分母はその距離帯の全局面で、30秒以内にボールイベントが無かった
局面は回収に数えない（件数を明記し、除外した感度もJSONに置く）。
完了率＝受け手の記録あり（receiverSlot!=255）は併記のみ。未完了は種別とほぼ
同一（ノジマ128局面では種別7は全完了、8・10・11は全未完了）なので、距離と
独立な測定としては読まない。
軌跡終点（落下点）のレーンは |lx|<=9.16 中央／<=20.16 ハーフスペース／ワイド。
ピッチ外へ出た後の再開も次のボールイベントに含まれるため、第9節3どおり
軌跡終点がピッチ内の局面に絞った回収率を併記する。
シュートは同じ保持局面の配球フレーム以降（除外前）と、セットプレー除外区間
方式（第9節4）の除外後。xGはシュート単位帰属のみ（第9節1）。エリア到達は
シュートの飛行を除いた到達（第9節5）。座標は蹴ったチームの攻撃方向基準
（相手側はノジマ基準座標を反転）。95%区間はWilson、差の区間はNewcombe。
ベレーザ除外は 2029-09-16／2029-10-20 の2試合を両チームとも外す。

相手は「ノジマと対戦した9試合分の相手チーム合算」であり、リーグ平均ではない。
蹴る状況（守り切った直後かどうか、プレスの強さ、スコア）は揃えていないので、
差はGKや前線の競り合いの質だけを表さない。記録と検証のみで、戦術設定変更の
決定は含まない（決定C有効、未解決項目シート運用ルール4）。
出力: t12-recovery-contrast-2026-12-11.json / .png
"""
import collections, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B  # noqa: E402
import fmlens_metrics as FM  # noqa: E402
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location("LP", BASE / "long-possession-analysis.py")
LP = _ilu.module_from_spec(_spec); _spec.loader.exec_module(LP)

_parse_cache = {}
_orig_parse = B.parse
def _cached_parse(path):
    if path not in _parse_cache:
        _parse_cache[path] = _orig_parse(path)
    return _parse_cache[path]
B.parse = _cached_parse

OLD = json.loads((BASE / "daytime-t12-t16-2026-12-11.json").read_text(encoding="utf-8"))
CUTS = ["全体", "30m未満", "30〜40m", "40〜50m", "50m以上", "30m以上", "40m以上"]
LANES = ["中央", "ハーフスペース", "ワイド"]


def in_cut(d, cut):
    return {"全体": True, "30m未満": d < 30, "30〜40m": 30 <= d < 40,
            "40〜50m": 40 <= d < 50, "50m以上": d >= 50,
            "30m以上": d >= 30, "40m以上": d >= 40}[cut]


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), 2) if xs else None


def wilson(k, n, z=1.959964):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * max(0.0, c - h), 1), round(100 * min(1.0, c + h), 1)]


def rate(k, n):
    return dict(k=k, n=n, pct=round(100 * k / n, 1) if n else None, ci95=wilson(k, n))


def diff_newcombe(a, b):
    """a-b（パーセントポイント）とNewcombe 95%区間。a,b は rate() の辞書。"""
    if not a["n"] or not b["n"]:
        return None
    p1, p2 = a["k"] / a["n"], b["k"] / b["n"]
    l1, u1 = [x / 100 for x in a["ci95"]]; l2, u2 = [x / 100 for x in b["ci95"]]
    lo = (p1 - p2) - math.hypot(p1 - l1, u2 - p2)
    hi = (p1 - p2) + math.hypot(u1 - p1, p2 - l2)
    return dict(diff_pp=round(100 * (p1 - p2), 1),
                ci95_pp=[round(100 * lo, 1), round(100 * hi, 1)])


class Match:
    def __init__(self, m):
        self.m = m
        self.frames, self.events = LP.prepare_frames(m)   # ノジマ基準座標
        self.orient = dict(B.ORIENT)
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
        self.halfW = next((f["halfW"] for f in raw if f.get("halfW")), None)
        self.sign = 1 if self.noj == "home" else -1
        self.seqs = {t: LP.seq_indices(self.frames, t) for t in ("home", "away")}
        self._intervals = {}
        self.ball_rows = [dict(tick=e["tick"], period=self.frames[e["_i"]]["per"],
                               type=e["eventType"], disp=self.frames[e["_i"]]["dt"],
                               team=e["team"], _e=e) for e in self.events]

    def conv(self, period, x, y, team):
        """軌跡座標を team の攻撃方向基準へ（ノジマ基準を作って相手なら反転）。"""
        B.ORIENT.clear(); B.ORIENT.update(self.orient)
        lx, ay = B.norm(period, x, y)
        s = self.sign * (1 if team == self.noj else -1)
        return s * lx, s * ay

    def intervals(self, team):
        if team not in self._intervals:
            self._intervals[team] = FM.setpiece_exclusion_intervals(
                self.frames, team, [e for e in self.events if e["team"] == team])
        return self._intervals[team]

    def shots_between(self, team, a, b):
        return [e for e in self.events if e["team"] == team
                and e["eventType"] in FM.SHOT_TYPES and a <= e["_i"] <= b]


def gk_start_rows(M, team, side):
    """daytime-t12-t16 の主母数の切り方と t12_row の測定を、チーム引数化したもの。

    ノジマ側で呼ぶと訂正後主母数128局面とその測定値を再現する（下の照合参照）。
    """
    s = 1 if team == M.noj else -1
    rows = []
    for a, b in M.seqs[team]:
        fa, fb = M.frames[a], M.frames[b]
        ev = [e for e in M.events if e["team"] == team and fa["tick"] <= e["tick"] <= fb["tick"]]
        if not ev:
            continue
        e = min(ev, key=lambda e: e["tick"])
        if (e["eventType"] not in FM.PASS_TYPES or not e["traj"]
                or e["playerSlot"] != FM.event_gk_slot):   # イベント側チーム内番号、GK=0
            continue
        i, f = e["_i"], M.frames[e["_i"]]
        (x1, y1), (x2, y2) = e["traj"][0], e["traj"][-1]
        dist = math.hypot(x2 - x1, y2 - y1)
        slx, say = M.conv(f["per"], x1, y1, team)
        elx, eay = M.conv(f["per"], x2, y2, team)
        nb = FM.first_ball_event(M.ball_rows, e["tick"], f["per"], f["dt"], within_sec=30)
        coords = [(s * M.frames[k]["blx"], s * M.frames[k]["bay"]) for k in range(i, b + 1)]
        shots = M.shots_between(team, i, b)
        fs = shots[0] if shots else None
        fs_xy = M.conv(M.frames[fs["_i"]]["per"], fs["lat"], fs["lon"], team) if fs else None
        arr = FM.box_arrival_excl_shot_flight(coords, (fs["_i"] - i) if fs else None,
                                             fs_xy, M.halfL)
        sp = FM.apply_setpiece_split(a, b, M.intervals(team))
        ob = sp["open_b"]
        osh = M.shots_between(team, i, ob) if ob >= i else []
        rows.append(dict(
            side=side, team=team, date=M.m["date"], opponent=M.m["opponent"],
            beleza=M.beleza, home=team == "home", tick=e["tick"],
            minute=round(f["dt"] / 240, 1), type=e["eventType"], flags=e["flags"],
            gk_pid=e["playerId"], dist=round(dist, 2),
            band=next(c for c in ("30m未満", "30〜40m", "40〜50m", "50m以上")
                      if in_cut(dist, c)),
            receiver_recorded=e["receiverSlot"] != FM.EVENT_NO_RECEIVER,
            start_lx=round(slx, 2), start_ay=round(say, 2),
            end_lx=round(elx, 2), end_ay=round(eay, 2),
            end_lane=FM.lane_of(elx), end_third=FM.third_of(eay, M.halfL),
            end_in_pitch=bool(M.halfW and abs(elx) <= M.halfW and abs(eay) <= M.halfL),
            next_ball=("なし" if nb is None else "自チーム" if nb["team"] == team else "相手側"),
            next_ball_sec=round((nb["disp"] - f["dt"]) / 4, 2) if nb else None,
            next_ball_type=nb["type"] if nb else None,
            seq=[a, b], remain_sec=round((M.frames[b]["dt"] - f["dt"]) / 4, 2),
            seq_dur=round((M.frames[b]["dt"] - M.frames[a]["dt"]) / 4, 2),
            reach_final=any(y > M.halfL / 3 for _, y in coords),
            box=arr["box_excl_flight"], pocket=arr["pocket_excl_flight"],
            shots=len(shots), xg=round(sum(x.get("_xg") or 0 for x in shots), 4),
            open_shots=len(osh), open_xg=round(sum(x.get("_xg") or 0 for x in osh), 4),
            open_cut_type=sp["cut_type"]))
    return rows


def agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    rec = [r for r in rows if r["next_ball"] == "自チーム"]
    has_next = [r for r in rows if r["next_ball"] != "なし"]
    inp = [r for r in rows if r["end_in_pitch"]]
    return dict(
        n=n, dist_med=med([r["dist"] for r in rows]),
        dist_min=min(r["dist"] for r in rows), dist_max=max(r["dist"] for r in rows),
        recovery=rate(len(rec), n),
        recovery_excl_none=rate(len(rec), len(has_next)),
        next_ball={k: sum(r["next_ball"] == k for r in rows)
                   for k in ("自チーム", "相手側", "なし")},
        next_ball_sec_med=med([r["next_ball_sec"] for r in rows]),
        completion=rate(sum(r["receiver_recorded"] for r in rows), n),
        incomplete=sum(not r["receiver_recorded"] for r in rows),
        recovery_of_completed=rate(
            sum(r["next_ball"] == "自チーム" for r in rows if r["receiver_recorded"]),
            sum(r["receiver_recorded"] for r in rows)),
        recovery_of_incomplete=rate(
            sum(r["next_ball"] == "自チーム" for r in rows if not r["receiver_recorded"]),
            sum(not r["receiver_recorded"] for r in rows)),
        types=dict(sorted(collections.Counter(str(r["type"]) for r in rows).items())),
        type_x_receiver={t: dict(
            n=sum(str(r["type"]) == t for r in rows),
            receiver=sum(str(r["type"]) == t and r["receiver_recorded"] for r in rows))
            for t in sorted({str(r["type"]) for r in rows})},
        end_lane={k: sum(r["end_lane"] == k for r in rows) for k in LANES},
        recovery_by_lane={k: rate(sum(r["next_ball"] == "自チーム"
                                      for r in rows if r["end_lane"] == k),
                                  sum(r["end_lane"] == k for r in rows)) for k in LANES},
        end_third=dict(collections.Counter(r["end_third"] for r in rows)),
        end_in_pitch=len(inp),
        recovery_in_pitch=rate(sum(r["next_ball"] == "自チーム" for r in inp), len(inp)),
        start_ay_med=med([r["start_ay"] for r in rows]),
        end_ay_med=med([r["end_ay"] for r in rows]),
        remain_sec_med=med([r["remain_sec"] for r in rows]),
        reach_final=rate(sum(r["reach_final"] for r in rows), n),
        box=sum(r["box"] for r in rows),
        shot_seqs=rate(sum(r["shots"] > 0 for r in rows), n),
        shots=sum(r["shots"] for r in rows),
        xg_total=round(sum(r["xg"] for r in rows), 3),
        open_shot_seqs=rate(sum(r["open_shots"] > 0 for r in rows), n),
        open_shots=sum(r["open_shots"] for r in rows),
        open_xg_total=round(sum(r["open_xg"] for r in rows), 3),
        shot_seqs_recovered=rate(sum(r["shots"] > 0 for r in rec), len(rec)),
        matches=len({r["date"] for r in rows}))


matches, rows_by_side = {}, {"ノジマ": [], "相手": []}
for m in B.collect_matches():
    M = Match(m); matches[m["date"]] = M
    rows_by_side["ノジマ"] += gk_start_rows(M, M.noj, "ノジマ")
    rows_by_side["相手"] += gk_start_rows(M, M.opp, "相手")
    print(m["date"], m["opponent"], "noj", sum(r["date"] == m["date"] for r in rows_by_side["ノジマ"]),
          "opp", sum(r["date"] == m["date"] for r in rows_by_side["相手"]), flush=True)

# --- 再現照合: ノジマ128局面が daytime-t12-t16 の明細と局面単位で一致すること
old_rows = {(r["date"], r["tick"]): r for r in OLD["T-12（旧U-12）"]["rows"]}
new_rows = {(r["date"], r["tick"]): r for r in rows_by_side["ノジマ"]}
mismatch = []
BASELINE_DATES = {"2029-08-26","2029-09-01","2029-09-16","2029-09-22","2029-09-26","2029-10-07","2029-10-13","2029-10-20","2029-10-24"}  # Q-147当日分: 門は既存9試合分の部分集合で再現（Q-132と同形）
for k in sorted(set(old_rows) | set(new_rows)):
    if k[0] not in BASELINE_DATES:
        continue
    o, w = old_rows.get(k), new_rows.get(k)
    if o is None or w is None:
        mismatch.append([str(k), "局面の有無"]); continue
    pairs = dict(dist=(o["dist"], w["dist"]), type=(o["type"], w["type"]),
                 receiver=(o["receiver_recorded"], w["receiver_recorded"]),
                 end_lane=(o["end_lane"], w["end_lane"]),
                 end_in_pitch=(o["end_in_pitch"], w["end_in_pitch"]),
                 shots=(o["shots"], w["shots"]), open_shots=(o["open_shots"], w["open_shots"]),
                 reach_final=(o["reach_final"], w["reach_final"]),
                 next_ball=({"ノジマ": "自チーム", "相手": "相手側", None: "なし"}[o["next_ball_team"]],
                            w["next_ball"]))
    mismatch += [[str(k), f, v] for f, v in pairs.items() if v[0] != v[1]]
assert not mismatch, mismatch[:10]
known = dict(n=len([k for k in new_rows if k[0] in BASELINE_DATES]),
             long30=agg([r for r in rows_by_side["ノジマ"] if r["dist"] >= 30 and r["date"] in BASELINE_DATES]))
assert known["n"] == 128 and known["long30"]["n"] == 73
assert known["long30"]["next_ball"] == {"自チーム": 32, "相手側": 40, "なし": 1}
assert known["long30"]["incomplete"] == 41

SCOPES = {"9試合": lambda r: True,
          "ベレーザ除外（7試合）": lambda r: not r["beleza"],
          "ベレーザ2試合のみ": lambda r: r["beleza"]}
tables = {scope: {side: {cut: agg([r for r in rows if fn(r) and in_cut(r["dist"], cut)])
                         for cut in CUTS}
                  for side, rows in rows_by_side.items()}
          for scope, fn in SCOPES.items()}
diffs = {scope: {cut: dict(
    recovery_nojima_minus_opponent=diff_newcombe(
        tables[scope]["ノジマ"][cut].get("recovery", rate(0, 0)),
        tables[scope]["相手"][cut].get("recovery", rate(0, 0))),
    completion_nojima_minus_opponent=diff_newcombe(
        tables[scope]["ノジマ"][cut].get("completion", rate(0, 0)),
        tables[scope]["相手"][cut].get("completion", rate(0, 0))))
    for cut in CUTS} for scope in SCOPES}
per_match = {d: dict(opponent=M.m["opponent"], beleza=M.beleza,
                     **{side: {cut: agg([r for r in rows
                                         if r["date"] == d and in_cut(r["dist"], cut)])
                               for cut in ("全体", "30m未満", "30〜40m", "40〜50m",
                                           "50m以上", "30m以上")}
                        for side, rows in rows_by_side.items()})
             for d, M in matches.items()}

out = dict(
    definitions=dict(
        population="保持局面の最初のイベントがGKのパス（種別7・8・10・11、イベント側チーム内番号playerSlot=0、軌跡あり）。daytime-t12-t16-2026-12-11.py の訂正後主母数と同一の切り方を、チーム引数化した同じ関数でノジマ・相手の両方に適用",
        distance="イベント軌跡の始点・終点間距離。帯は30m未満／30m以上40m未満／40m以上50m未満／50m以上",
        recovery="主指標。蹴った後30秒以内の最初のボールイベント（fmlens_metrics.first_ball_event、FORMAT.md第9節3）が蹴ったチーム自身だった局面／その帯の全局面。30秒以内にボールイベントなしは回収に数えない（件数明記、除外感度は recovery_excl_none）。ピッチ外の後の再開を含むため軌跡終点がピッチ内の局面に絞った recovery_in_pitch を併記",
        completion="受け手の記録あり（receiverSlot!=255）。種別とほぼ同一のため距離と独立な測定として読まない",
        lane="軌跡終点のレーン。|lx|<=9.16 中央／<=20.16 ハーフスペース／ワイド。座標は蹴ったチームの攻撃方向基準",
        shots="同じ保持局面の配球フレーム以降のシュート（除外前）とセットプレー除外区間方式の除外後（open_*）。xGはシュート単位帰属のみ",
        ci="95%区間はWilson、差はNewcombe（パーセントポイント）",
        opponent="ノジマと対戦した9試合分の相手チーム合算（リーグ平均ではない）。蹴る状況は揃えていない",
        beleza="ベレーザ除外は2029-09-16／2029-10-20の2試合を両チームとも外す"),
    reproduction=dict(nojima_rows=len(new_rows), old_rows=len(old_rows),
                      row_level_mismatch=mismatch,
                      checked_fields=["dist", "type", "receiver", "end_lane", "end_in_pitch",
                                      "shots", "open_shots", "reach_final", "next_ball"],
                      source="daytime-t12-t16-2026-12-11.json T-12 rows"),
    xg_diag={d: {t: {k: v for k, v in x.items() if k != "delay_frames"}
                 for t, x in M.xg_diag.items()} for d, M in matches.items()},
    tables=tables, diffs=diffs, per_match=per_match,
    rows=rows_by_side)
(BASE / "t12-recovery-contrast-2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

for scope in SCOPES:
    print("\n==", scope)
    for side in rows_by_side:
        for cut in CUTS:
            c = tables[scope][side][cut]
            if c["n"]:
                print(side, cut, "n", c["n"], "回収", c["recovery"], "次", c["next_ball"],
                      "完了", c["completion"]["k"], "レーン", c["end_lane"],
                      "ピッチ内回収", c["recovery_in_pitch"]["k"], "/", c["recovery_in_pitch"]["n"],
                      "シュート局面", c["shot_seqs"]["k"], "本", c["shots"], "xG", c["xg_total"],
                      "除外後", c["open_shot_seqs"]["k"], c["open_shots"], c["open_xg_total"],
                      "到達", c["reach_final"]["k"], "エリア", c["box"],
                      "距離中央値", c["dist_med"], "種別", c["types"])
    print("差(ノジマ-相手)", {c: diffs[scope][c]["recovery_nojima_minus_opponent"] for c in CUTS})

# ---------------------------------------------------------------- 図1枚
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
    if pathlib.Path(p).exists():
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
        break
NAVY, ORANGE, GREY = "#1b3a6b", "#d97706", "#6b7280"
plt.rcParams.update({"axes.edgecolor": "#cbd5e1", "axes.grid": True,
                     "grid.color": "#e5e7eb", "grid.linewidth": .7,
                     "axes.axisbelow": True, "figure.facecolor": "white"})


def panel(ax, items, title):
    """items: [(ラベル, ノジマagg, 相手agg)]"""
    w = .37
    for j, (side, col) in enumerate((("ノジマ", NAVY), ("相手（9試合合算）", ORANGE))):
        cells = [it[1 + j] for it in items]
        xs = [i + (j - .5) * w for i in range(len(items))]
        vals = [c["recovery"]["pct"] or 0 for c in cells]
        err = [[v - c["recovery"]["ci95"][0] for v, c in zip(vals, cells)],
               [c["recovery"]["ci95"][1] - v for v, c in zip(vals, cells)]]
        ax.bar(xs, vals, width=w, color=col, label=side)
        ax.errorbar(xs, vals, yerr=err, fmt="none", ecolor="#111827",
                    elinewidth=1.1, capsize=3)
        for x, c in zip(xs, cells):
            ax.text(x, c["recovery"]["ci95"][1] + 2.5,
                    f"{c['recovery']['pct']:.1f}%\n{c['recovery']['k']}/{c['n']}",
                    ha="center", va="bottom", fontsize=8.5,
                    color=col, weight="bold")
    ax.set_xticks(range(len(items)))
    ax.set_xticklabels([it[0] for it in items], fontsize=9.5)
    ax.set_ylim(0, 122); ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("回収率（%）", fontsize=9.5)
    ax.set_title(title, fontsize=11, color=NAVY, weight="bold")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)


T, X = tables["9試合"], tables["ベレーザ除外（7試合）"]
fig, axes = plt.subplots(1, 2, figsize=(12.4, 5.4),
                         gridspec_kw={"width_ratios": [1, 1]})
panel(axes[0], [(c, T["ノジマ"][c], T["相手"][c])
                for c in ("30m未満", "30〜40m", "40〜50m", "50m以上")],
      "距離帯別（9試合）")
panel(axes[1], [(c, T["ノジマ"][c], T["相手"][c]) for c in ("30m以上", "40m以上", "50m以上")]
      + [("30m以上\nベレーザ除外", X["ノジマ"]["30m以上"], X["相手"]["30m以上"])],
      "しきい値別とベレーザ除外")
axes[0].legend(fontsize=9, frameon=False, loc="upper right")
fig.suptitle("T-12 GK配球の回収率：ノジマ 対 相手（同じ定義・同じ関数）",
             fontsize=13.5, color=NAVY, weight="bold")
fig.text(.5, .015,
         "数字は回収局面／その帯の全局面。回収＝蹴った後30秒以内の最初のボールイベントが蹴ったチーム自身。縦線は95%区間（Wilson）。\n"
         "母数は保持局面の最初のイベントがGKのパス（種別7・8・10・11）。相手はノジマと対戦した9試合分の合算で、蹴る状況は揃えていない。",
         ha="center", fontsize=8.5, color=GREY, wrap=True)
fig.tight_layout(rect=(0, .06, 1, .93))
fig.savefig(BASE / "t12-recovery-contrast-2026-12-11.png", dpi=180)
print("figure done")
