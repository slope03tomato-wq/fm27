#!/usr/bin/env python3
"""夜間ルーティン第2巡 2026-12-10（ノエル）: T-09着地点の配置／T-04候補への配球。

第1巡 nightly-2d-recheck-2026-12-10.md §5 で特定された次の一手の実施。
既存明細に無かった tick・候補選手・受け手を抽出時に記録し直し、xGは
シュート単位帰属（累積xGの段差を時刻順にシュートと1対1対応。出典
t07-open-play-recount-2026-12-10.py assign_shot_xg）だけを使う。

母数と定義は既存スクリプトから変えない（一致確認を出力に含める）:
  T-09（旧U-09）: press-and-corner-analysis.py のGK配球513件。
    主対象は相手GK・30m超（ロング）・ワイド着地48本。回収の旧定義
    （完了なら配球チーム／未完了なら完了+2秒時点の保持、不明あり）を
    そのまま再現し、不明の内訳（その後の最初の保持・次のボールイベント・
    着地点がピッチ内か）を別欄で監査する。対照として相手GKロングの
    中央／ハーフスペース着地も同じ物差しで出す。
    配置の物差し: 蹴ったフレームと着地（完了）フレームの両方で、着地点への
    最寄りフィールド選手までの距離（両チーム、GK除く）と5/10/15m以内の人数。
    完了した配球は着地フレームでは受け手が着地点にいるのが当然なので、
    配置の比較は蹴ったフレームを主とし、着地フレームは完了／未完了で分ける。
  T-04（旧U-04）: block-exit-and-left-cross-far-post-analysis-2026-12-09.py の
    (a) 相手保持が自陣ペナルティエリア内へ入った254局面（受け手候補=
        ボール最深フレームでミドルサード以上にいるノジマのフィールド選手）、
    (b) ノジマのクリア（種別24）154本（候補=蹴ったフレームで同条件）。
    「候補へ出たか」は3段で分けて数え、混ぜない:
      1) 受け手IDが候補本人（完了が記録された配球のみ判定可能）
      2) 着地点が着地フレームの候補の5m以内（候補の競り合い圏へ入った）
      3) 着地後の最初のボールイベントの実行者が候補本人
    着地フレームの注意（今夜の監査で判明）: 種別24は completionTick が
    蹴った tick と同じ（または27秒後など）で着地時刻になっていない。そこで
    種別24は、実フレームのボール位置が軌跡終点へ最初に最接近したフレーム
    （距離が減ってから0.5m超増える最初の極小、8秒以内）を着地とする。
    推定器は完了時刻が正常なパス類で照合し、差の分布を出力する。旧定義の
    回収・保持はそのまま残し、着地基準（着地以降で最初に確定した保持／
    蹴った後の最初のボールイベント）を併記して、定義の産物と現象を分ける。
    ボールイベント = シュート1-5／パス7・8・10・11／クロス12・13・15・16／
    種別24。空中戦28・29は着地点7.5m以内・蹴ってから着地+2秒までを別に記録
    （7.5mは既存クロス分析の約束に合わせた）。
    局面側は候補が最深フレーム時点の定義のため、感度として奪回フレームと
    配球フレームでも候補を取り直す（主指標は既存定義のまま）。
    保持率（候補あり58.7%対なし30.6%）の経路として、蹴り始めの位置
    （エリア内か・サード）・着地サード・距離・高さで層別し、旧「保持」
    （完了以降で最初に確定した保持チーム）と着地後の最初のボールイベントの
    チームの食い違いも監査する。

座標: ノジマ基準 ay+ = ノジマ攻撃方向、lx+ = ノジマ左。5レーンは中央
|lx|<=9.16／ハーフスペース<=20.16／ワイド>20.16。時間は90分制の分表記。
T-01（旧U-01）はシーズン終わり検証の決定があるため触らない。
記録と検証のみ。戦術設定変更の決定は含まない。
出力: bundle-a-t09-new3-2026-12-18.json
"""
import collections, json, math, pathlib, statistics, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "data/2029-30/cross-ledger"))
import build_cross_ledger as B  # noqa: E402

PASS_TYPES = (7, 8, 10, 11)
DIST_TYPES = (7, 8, 10, 11, 24)
CROSS_TYPES = (12, 13, 15, 16)
SHOT_TYPES = (1, 2, 3, 4, 5)
BALL_TYPES = SHOT_TYPES + PASS_TYPES + CROSS_TYPES + (24,)
AERIAL = (28, 29)
THROW_BIT = 8
BELEZA = {"2029-09-16", "2029-10-20"}


def lane(lx):
    d = abs(lx)
    return "中央" if d <= 9.16 else "ハーフスペース" if d <= 20.16 else "ワイド"


def third(ay, halfL):
    return "ファイナルサード" if ay > halfL / 3 else "自陣サード" if ay < -halfL / 3 else "ミドルサード"


def dist_class(d):
    return "ショート" if d < 15 else "ミドル" if d <= 30 else "ロング"


def pct(k, n):
    return round(100 * k / n, 1) if n else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def cnt(rows, key):
    return dict(collections.Counter(r[key] for r in rows))


def extract(match, id2name):
    frames, events = B.parse(match["path"])
    frames = [f for f in frames if f["period"] < 3]
    B.ORIENT.clear()
    for period in (1, 2):
        ys = [p[5] for f in frames[::200] if f["period"] == period
              for p in f["players"] if p[0] == 0 and p[4]]
        if ys:
            B.ORIENT[period] = -1 if sum(ys) / len(ys) > 0 else 1
    halfL = frames[-1]["halfL"] or 50.325
    halfW = frames[-1]["halfW"] or None
    nojima = match["nojima"]
    opp = "away" if nojima == "home" else "home"
    by_tick = {f["tick"]: i for i, f in enumerate(frames)}
    slot_names = B.player_names() if match["date"] == "2029-10-24" else {}

    def to_nojima(period, x, y):
        lx, ay = B.norm(period, x, y)
        s = 1 if nojima == "home" else -1
        return s * lx, s * ay

    for f in frames:
        f["_ball"] = to_nojima(f["period"], f["ballX"] / 100, f["ballY"] / 100)
        pos = {}
        for p in f["players"]:
            if p[4]:
                lx, ay = to_nojima(f["period"], p[3], p[5])
                pos[p[1]] = (lx, ay, p[2], p[0])
            if slot_names and p[0] in slot_names and p[1]:
                id2name[p[1]] = slot_names[p[0]]
        f["_pos"] = pos

    def name_of(pid):
        return id2name.get(pid, "")

    def outfield(f, team):
        return [(pid, lx, ay) for pid, (lx, ay, tm, slot) in f["_pos"].items()
                if tm == team and slot not in (0, 18)]

    def layout(f, x, y):
        """着地点(x,y)への両チームのフィールド選手の近さと人数。"""
        out = {}
        for label, team in (("nojima", nojima), ("opp", opp)):
            ds = sorted((math.hypot(lx - x, ay - y), pid) for pid, lx, ay in outfield(f, team))
            out[label + "_nearest_m"] = round(ds[0][0], 2) if ds else None
            out[label + "_nearest_name"] = name_of(ds[0][1]) if ds and label == "nojima" else None
            out[label + "_nearest_pid"] = ds[0][1] if ds else None
            for r in (5, 10, 15):
                out[f"{label}_within{r}m"] = sum(d <= r for d, _ in ds)
        return out

    # イベント行（両既存スクリプトと同一のノジマ基準座標）
    rows = []
    for e in events:
        if e["tick"] not in by_tick:
            continue
        f = frames[by_tick[e["tick"]]]
        lx, ay = to_nojima(f["period"], e["lat"], e["lon"])
        if e["traj"]:
            elx, eay = to_nojima(f["period"], e["traj"][-1][0], e["traj"][-1][1])
        else:
            elx, eay = lx, ay
        rows.append(dict(date=match["date"], opponent=match["opponent"],
                         beleze=match["date"] in BELEZA, team=e["team"],
                         type=e["eventType"], flags=e["flags"], tick=e["tick"],
                         comp=e["completionTick"], disp=f["displayTick"],
                         period=f["period"], pid=e["playerId"], slot=e["playerSlot"],
                         rid=e["receiverId"], rslot=e["receiverSlot"],
                         lx=lx, ay=ay, elx=elx, eay=eay,
                         dist=math.hypot(elx - lx, eay - ay),
                         frame_idx=by_tick[e["tick"]], xg=None))
    rows.sort(key=lambda r: (r["tick"], r["type"]))

    # xGシュート単位帰属（段差とシュートの時刻順1対1。件数不一致時は直前の未使用シュートへ）
    shot_diag = {}
    for team in ("home", "away"):
        steps = [(i, frames[i][team]["xg"] - frames[i - 1][team]["xg"])
                 for i in range(1, len(frames))
                 if abs(frames[i][team]["xg"] - frames[i - 1][team]["xg"]) > 1e-9]
        shots = sorted((r for r in rows if r["team"] == team and r["type"] in SHOT_TYPES),
                       key=lambda r: r["frame_idx"])
        if len(steps) == len(shots):
            pairs = list(zip(shots, steps))
        else:
            pairs, used = [], set()
            for i, v in steps:
                cand = [r for r in shots if r["frame_idx"] <= i and id(r) not in used]
                if cand:
                    used.add(id(cand[-1])); pairs.append((cand[-1], (i, v)))
        for r, (i, v) in pairs:
            r["xg"] = round(v, 4)
        shot_diag["nojima" if team == nojima else "opp"] = dict(
            shots=len(shots), xg_steps=len(steps), matched=len(pairs))

    def frame_at_disp(start_i, delta_ticks):
        sf = frames[start_i]; j = start_i
        while (j + 1 < len(frames) and frames[j + 1]["period"] == sf["period"]
               and frames[j + 1]["displayTick"] - sf["displayTick"] <= delta_ticks):
            j += 1
        return j

    def shots15(start_i, team):
        sf = frames[start_i]
        return [r for r in rows if r["team"] == team and r["type"] in SHOT_TYPES
                and r["period"] == sf["period"]
                and 0 < r["disp"] - sf["displayTick"] <= 60]

    def next_ball_event(after_tick, period, from_disp, within_sec=15, exclude=None):
        for r in rows:
            if (r["tick"] > after_tick and r["period"] == period
                    and r["type"] in BALL_TYPES and r is not exclude
                    and r["disp"] - from_disp <= within_sec * 4):
                return r
        return None

    def aerials_near(r, comp_i):
        end_disp = frames[comp_i]["displayTick"] + 8  # 着地+2秒
        return [a for a in rows if a["type"] in AERIAL and a["period"] == r["period"]
                and r["disp"] <= a["disp"] <= end_disp
                and math.hypot(a["lx"] - r["elx"], a["ay"] - r["eay"]) <= 7.5]

    def event_brief(r, from_disp):
        if r is None:
            return None
        return dict(team="ノジマ" if r["team"] == nojima else "相手", type=r["type"],
                    pid=r["pid"], name=name_of(r["pid"]) if r["team"] == nojima else "",
                    sec_after=round((r["disp"] - from_disp) / 4, 2),
                    lx=round(r["lx"], 1), ay=round(r["ay"], 1), tick=r["tick"])

    def estimate_landing(r):
        """ボール実位置が軌跡終点へ最初に最接近したフレーム（8秒以内）。"""
        i = r["frame_idx"]; sf = frames[i]
        idx = []
        k = i
        while (k < len(frames) and frames[k]["period"] == sf["period"]
               and frames[k]["displayTick"] - sf["displayTick"] <= 32):
            idx.append(k); k += 1
        ds = [math.hypot(frames[k]["_ball"][0] - r["elx"], frames[k]["_ball"][1] - r["eay"])
              for k in idx]
        for j in range(1, len(idx) - 1):
            if ds[j] <= ds[j - 1] and ds[j + 1] > ds[j] + 0.5:
                return idx[j], round(ds[j], 2), "軌跡終点への最初の最接近"
        j = min(range(len(idx)), key=lambda j: ds[j])
        return idx[j], round(ds[j], 2), "8秒内の最接近（極小なし）"

    def landing_frame(r):
        """種別24と、完了時刻が欠ける／8秒超のイベントは実軌跡で着地を取る。"""
        if r["type"] != 24 and r["comp"] in by_tick and 0 < r["comp"] - r["tick"] <= 32:
            j = by_tick[r["comp"]]
            d = math.hypot(frames[j]["_ball"][0] - r["elx"], frames[j]["_ball"][1] - r["eay"])
            return j, round(d, 2), "completionTick"
        return estimate_landing(r)

    def first_possession_from(i, seconds=10):
        j = frame_at_disp(i, seconds * 4)
        for k in range(i, j + 1):
            if frames[k]["possession"]:
                return ("ノジマ" if frames[k]["possession"] == nojima else "相手",
                        round((frames[k]["displayTick"] - frames[i]["displayTick"]) / 4, 2))
        return None, None

    def max_height(r, land_i=None):
        i = r["frame_idx"]
        j = land_i if land_i is not None else by_tick.get(r["comp"], i)
        j = max(i, min(j, len(frames) - 1))
        # 蹴ったフレームのボール高は直前のプレーの残りでありうるので次フレームから
        return max(frames[k]["ballZ"] / 100 for k in range(min(i + 1, j), j + 1))

    # 着地推定器の照合（完了時刻が正常なパス類のみ）
    landing_diag = []
    for r in rows:
        if (r["type"] in (7, 8, 10, 11) and r["comp"] in by_tick
                and 0 < r["comp"] - r["tick"] <= 32 and r["dist"] > 15):
            est_i, est_d, _ = estimate_landing(r)
            landing_diag.append(dict(
                type=r["type"],
                diff_sec=round((frames[est_i]["displayTick"]
                                - frames[by_tick[r["comp"]]]["displayTick"]) / 4, 2),
                ball_dist_m=est_d))

    def clock(i):
        s = frames[i]["displayTick"] / 4
        return f"{int(s // 60)}:{int(s % 60):02d}"

    # ---------------- T-09 GK配球（press-and-corner と同一母数＋tick・配置） ----------------
    gk = []
    for r in rows:
        if r["slot"] != 0 or r["type"] not in DIST_TYPES or r["flags"] & THROW_BIT:
            continue
        i = r["frame_idx"]; f = frames[i]
        comp_found = r["comp"] in by_tick
        comp_i = by_tick.get(r["comp"], i)
        team_label = "ノジマ" if r["team"] == nojima else "相手"
        if r["rslot"] != 255:
            recovery = team_label
        else:
            j = frame_at_disp(comp_i, 8)
            poss = frames[j]["possession"]
            recovery = ("ノジマ" if poss == nojima else "相手") if poss else "不明"
        # 不明監査: 完了以降30秒で最初に確定した保持と、そのまでの秒数
        first_poss = first_poss_sec = None
        j30 = frame_at_disp(comp_i, 120)
        for k in range(comp_i, j30 + 1):
            if frames[k]["possession"]:
                first_poss = "ノジマ" if frames[k]["possession"] == nojima else "相手"
                first_poss_sec = round((frames[k]["displayTick"] - frames[comp_i]["displayTick"]) / 4, 2)
                break
        press_ds = [math.hypot(lx - r["lx"], ay - r["ay"])
                    for pid, (lx, ay, tm, slot) in f["_pos"].items() if tm != r["team"]]
        land_i, land_ball_d, land_src = landing_frame(r)
        poss_land, poss_land_sec = first_possession_from(land_i, 10)
        nb = next_ball_event(r["tick"], r["period"], r["disp"], within_sec=30, exclude=r)
        rec = dict(date=r["date"], opponent=r["opponent"], beleze=r["beleze"],
                   team=team_label, type=r["type"], tick=r["tick"], comp_tick=r["comp"],
                   comp_found=comp_found, minute=round(r["disp"] / 240, 1), time=clock(i),
                   period=r["period"], dist=round(r["dist"], 1),
                   dist_class=dist_class(r["dist"]),
                   start_lx=round(r["lx"], 1), start_ay=round(r["ay"], 1),
                   land_lane=lane(r["elx"]), land_third=third(r["eay"], halfL),
                   land_lx=round(r["elx"], 1), land_ay=round(r["eay"], 1),
                   land_in_pitch=(abs(r["elx"]) <= halfW and abs(r["eay"]) <= halfL)
                   if halfW else None, halfW=halfW, halfL=halfL,
                   height_m=round(max_height(r, land_i), 2),
                   comp_minus_tick=r["comp"] - r["tick"],
                   possession_at_kick=("ノジマ" if f["possession"] == nojima else
                                       "相手" if f["possession"] else None),
                   landing_source=land_src, landing_ball_dist_m=land_ball_d,
                   flight_sec=round((frames[land_i]["displayTick"] - r["disp"]) / 4, 2),
                   completed=r["rslot"] != 255, receiver_pid=r["rid"] or None,
                   recovery=recovery, first_possession_30s=first_poss,
                   first_possession_sec=first_poss_sec,
                   first_possession_after_landing=poss_land,
                   first_possession_after_landing_sec=poss_land_sec,
                   recovery_landing_possession=(team_label if r["rslot"] != 255
                                                else poss_land or "不明"),
                   press_m=round(min(press_ds), 1) if press_ds else None,
                   kick_layout=layout(f, r["elx"], r["eay"]),
                   land_layout=layout(frames[land_i], r["elx"], r["eay"]),
                   next_ball_event=event_brief(nb, r["disp"]),
                   aerials=[dict(team="ノジマ" if a["team"] == nojima else "相手",
                                 won=a["type"] == 28, pid=a["pid"],
                                 name=name_of(a["pid"]) if a["team"] == nojima else "")
                            for a in aerials_near(r, land_i)])
        for label, team in (("nojima", nojima), ("opp", opp)):
            sh = shots15(i, team)
            rec[label + "_shot15"] = len(sh)
            rec[label + "_xg15_shot_unit"] = round(sum(s["xg"] or 0 for s in sh), 4)
        gk.append(rec)

    # ---------------- T-04 共通: 候補と配球の3段判定 ----------------
    def candidates(f):
        """ミドルサード以上（ay>=-halfL/3）のノジマのフィールド選手。"""
        return [(pid, lx, ay) for pid, lx, ay in outfield(f, nojima) if ay >= -halfL / 3]

    def distribution_record(r, cand_pids, cand_label):
        """配球イベントrが候補集合へ出たかを3段で。候補が空なら判定欄はNone。"""
        comp_found = r["comp"] in by_tick
        comp_i, land_ball_d, land_src = landing_frame(r)
        poss_land, poss_land_sec = first_possession_from(comp_i, 10)
        nb = next_ball_event(r["tick"], r["period"], r["disp"], within_sec=30, exclude=r)
        out = dict(type=r["type"], tick=r["tick"], comp_found=comp_found,
                   actor=name_of(r["pid"]), actor_pid=r["pid"],
                   start_lx=round(r["lx"], 1), start_ay=round(r["ay"], 1),
                   end_lx=round(r["elx"], 1), end_ay=round(r["eay"], 1),
                   end_third=third(r["eay"], halfL), end_lane=lane(r["elx"]),
                   dist=round(r["dist"], 1), gain_m=round(r["eay"] - r["ay"], 1),
                   comp_minus_tick=r["comp"] - r["tick"], landing_source=land_src,
                   landing_ball_dist_m=land_ball_d,
                   flight_sec=round((frames[comp_i]["displayTick"] - r["disp"]) / 4, 2),
                   first_possession_after_landing=poss_land,
                   first_possession_after_landing_sec=poss_land_sec,
                   height_m=round(max_height(r, comp_i), 2),
                   receiver_recorded=r["rslot"] != 255, receiver_pid=r["rid"] or None,
                   receiver=name_of(r["rid"]) if r["rid"] else "",
                   next_ball_event=event_brief(nb, r["disp"]),
                   aerials=[dict(team="ノジマ" if a["team"] == nojima else "相手",
                                 won=a["type"] == 28, pid=a["pid"],
                                 name=name_of(a["pid"]) if a["team"] == nojima else "")
                            for a in aerials_near(r, comp_i)])
        if cand_pids:
            def nearest_cand(f):
                ds = [(math.hypot(f["_pos"][p][0] - r["elx"], f["_pos"][p][1] - r["eay"]), p)
                      for p in cand_pids if p in f["_pos"]]
                return min(ds) if ds else (None, None)
            dk, _ = nearest_cand(frames[r["frame_idx"]])
            dl, pl = nearest_cand(frames[comp_i])
            out.update(
                candidate_basis=cand_label,
                to_candidate_receiver=(r["rid"] in cand_pids) if r["rslot"] != 255 else None,
                landing_to_candidate_kick_m=round(dk, 2) if dk is not None else None,
                landing_to_candidate_land_m=round(dl, 2) if dl is not None else None,
                nearest_candidate_at_landing=name_of(pl) if pl else None,
                landing_within5m_candidate=(dl is not None and dl <= 5),
                landing_within10m_candidate=(dl is not None and dl <= 10),
                candidate_next_touch=(nb is not None and nb["team"] == nojima
                                      and nb["pid"] in cand_pids
                                      and nb["disp"] - r["disp"] <= 60),
                candidate_next_touch_30s=(nb is not None and nb["team"] == nojima
                                          and nb["pid"] in cand_pids),
                candidate_aerial=any(a["pid"] in cand_pids for a in out["aerials"]))
        return out

    # 保持局面（block-exit と同一: Noneは直前継続）
    seqs, cur = [], None
    for i, f in enumerate(frames):
        poss = f["possession"]
        if poss is None:
            if cur is not None and f["period"] == cur["period"]:
                cur["end"] = i
            continue
        if cur is None or poss != cur["team"] or f["period"] != cur["period"]:
            if cur is not None:
                seqs.append(cur)
            cur = dict(team=poss, period=f["period"], start=i, end=i)
        else:
            cur["end"] = i
    if cur is not None:
        seqs.append(cur)
    for k, s in enumerate(seqs):
        nxt = seqs[k + 1] if k + 1 < len(seqs) and seqs[k + 1]["period"] == s["period"] else None
        s["next_team"] = nxt["team"] if nxt else None
        s["next_start"] = nxt["start"] if nxt else None

    box = []
    for s in seqs:
        if s["team"] != opp:
            continue
        idxs = range(s["start"], s["end"] + 1)
        if not any(frames[i]["_ball"][1] <= -halfL + 16.5 and abs(frames[i]["_ball"][0]) <= 20.16
                   for i in idxs):
            continue
        deep_i = min(idxs, key=lambda i: frames[i]["_ball"][1])
        f = frames[deep_i]
        defs = outfield(f, nojima)
        front_pid, front_lx, front_ay = max(defs, key=lambda t: t[2])
        cand = candidates(f)
        seq_shots = [r for r in rows if r["team"] == opp and r["type"] in SHOT_TYPES
                     and s["start"] <= r["frame_idx"] <= s["end"]]
        rec = dict(date=match["date"], opponent=match["opponent"],
                   beleze=match["date"] in BELEZA, time=clock(s["start"]),
                   minute=round(frames[s["start"]]["displayTick"] / 240, 1),
                   tick=frames[s["start"]]["tick"], deep_tick=frames[deep_i]["tick"],
                   deepest_ball_ay=round(frames[deep_i]["_ball"][1], 1),
                   front_ay_from_center=round(front_ay, 2), front_player=name_of(front_pid),
                   exit_candidate=bool(cand), exit_candidate_n=len(cand),
                   candidates=[dict(pid=p, name=name_of(p), lx=round(lx, 1), ay=round(ay, 1))
                               for p, lx, ay in cand],
                   seq_shots=len(seq_shots),
                   seq_xg_shot_unit=round(sum(r["xg"] or 0 for r in seq_shots), 4),
                   regain=(s["next_team"] == nojima))
        if s["next_start"] is not None and s["next_team"] == nojima:
            ri = s["next_start"]
            rec["regain_tick"] = frames[ri]["tick"]
            rec["regain_ball_ay"] = round(frames[ri]["_ball"][1], 1)
            rec["deep_to_regain_sec"] = round(
                (frames[ri]["displayTick"] - frames[deep_i]["displayTick"]) / 4, 2)
            cand_regain = candidates(frames[ri])
            rec["candidates_at_regain"] = [dict(pid=p, name=name_of(p)) for p, _, _ in cand_regain]
            j15 = frame_at_disp(ri, 60)
            ball_ays = [frames[k]["_ball"][1] for k in range(ri, j15 + 1)]
            rec["reach_middle_15"] = max(ball_ays) >= -halfL / 3
            rec["reach_final_15"] = max(ball_ays) >= halfL / 3
            for label, team in (("nojima", nojima), ("opp", opp)):
                sh = shots15(ri, team)
                rec[label + "_shot15"] = len(sh)
                rec[label + "_xg15_shot_unit"] = round(sum(x["xg"] or 0 for x in sh), 4)
            within = [r for r in rows if r["team"] == nojima and r["frame_idx"] >= ri
                      and r["period"] == frames[ri]["period"]
                      and r["disp"] - frames[ri]["displayTick"] <= 60]
            rec["first_event_any_type"] = within[0]["type"] if within else None
            rec["first_event_any_player"] = name_of(within[0]["pid"]) if within else None
            dists = [r for r in within if r["type"] in DIST_TYPES + CROSS_TYPES]
            if dists:
                r0 = dists[0]
                rec["first_distribution"] = distribution_record(
                    r0, {p for p, _, _ in cand}, "最深フレーム候補（既存定義）")
                rec["first_distribution_sec_after_regain"] = round(
                    (r0["disp"] - frames[ri]["displayTick"]) / 4, 2)
                cand_kick = candidates(frames[r0["frame_idx"]])
                rec["candidates_at_kick"] = [dict(pid=p, name=name_of(p)) for p, _, _ in cand_kick]
                # 感度: 奪回フレーム候補／配球フレーム候補でも同じ3段
                for key, cs, lab in (("sens_regain", cand_regain, "奪回フレーム候補"),
                                     ("sens_kick", cand_kick, "配球フレーム候補")):
                    d = distribution_record(r0, {p for p, _, _ in cs}, lab)
                    rec[key] = {k: d.get(k) for k in (
                        "to_candidate_receiver", "landing_within5m_candidate",
                        "landing_within10m_candidate", "candidate_next_touch",
                        "landing_to_candidate_land_m")} if cs else None
        box.append(rec)

    # クリア（ノジマの種別24、block-exit と同一母数）
    clears = []
    for r in rows:
        if r["type"] != 24 or r["team"] != nojima:
            continue
        f = frames[r["frame_idx"]]
        defs = outfield(f, nojima)
        cand = candidates(f)
        ci = by_tick.get(r["comp"], r["frame_idx"])
        next_poss = None
        for k in range(max(ci, r["frame_idx"]), min(len(frames), r["frame_idx"] + 80)):
            if frames[k]["period"] != r["period"]:
                break
            if frames[k]["possession"] is not None:
                next_poss = frames[k]["possession"]; break
        land_i, land_ball_d, land_src = landing_frame(r)
        poss_land, poss_land_sec = first_possession_from(land_i, 10)
        h = max_height(r, land_i)
        rec = dict(date=match["date"], opponent=match["opponent"],
                   beleze=match["date"] in BELEZA, time=clock(r["frame_idx"]),
                   minute=round(r["disp"] / 240, 1), tick=r["tick"],
                   player=name_of(r["pid"]), player_pid=r["pid"],
                   player_is_gk=r["slot"] == 0,
                   start_lx=round(r["lx"], 1), start_ay=round(r["ay"], 1),
                   start_third=third(r["ay"], halfL), start_lane=lane(r["lx"]),
                   start_in_box=(abs(r["lx"]) <= 20.16 and r["ay"] <= -halfL + 16.5),
                   end_lx=round(r["elx"], 1), end_ay=round(r["eay"], 1),
                   end_third=third(r["eay"], halfL), end_lane=lane(r["elx"]),
                   end_in_pitch=(abs(r["elx"]) <= halfW and abs(r["eay"]) <= halfL) if halfW else None,
                   gain_m=round(r["eay"] - r["ay"], 1), distance_m=round(r["dist"], 1),
                   height=("ローボール" if h < 0.6 else "ミドルボール" if h <= 1.8 else "ハイボール"),
                   max_height_m=round(h, 2),
                   front_ay_from_center=round(max(t[2] for t in defs), 2),
                   exit_candidate=bool(cand), exit_candidate_n=len(cand),
                   candidates=[dict(pid=p, name=name_of(p), lx=round(lx, 1), ay=round(ay, 1))
                               for p, lx, ay in cand],
                   next_possession=("ノジマ" if next_poss == nojima else
                                    "相手" if next_poss == opp else "不明"),
                   kept_by_clearing_team=(next_poss == nojima),
                   comp_minus_tick=r["comp"] - r["tick"],
                   possession_at_kick=("ノジマ" if f["possession"] == nojima else
                                       "相手" if f["possession"] else None),
                   landing_source=land_src, landing_ball_dist_m=land_ball_d,
                   flight_sec=round((frames[land_i]["displayTick"] - r["disp"]) / 4, 2),
                   first_possession_after_landing=poss_land,
                   first_possession_after_landing_sec=poss_land_sec,
                   kept_landing_possession=(poss_land == "ノジマ"),
                   kick_layout=layout(f, r["elx"], r["eay"]),
                   land_layout=layout(frames[land_i], r["elx"], r["eay"]),
                   distribution=distribution_record(r, {p for p, _, _ in cand},
                                                    "蹴ったフレーム候補（既存定義）"))
        for label, team in (("nojima", nojima), ("opp", opp)):
            sh = shots15(r["frame_idx"], team)
            rec[label + "_shot15"] = len(sh)
            rec[label + "_xg15_shot_unit"] = round(sum(x["xg"] or 0 for x in sh), 4)
        clears.append(rec)
    return dict(gk=gk, box=box, clears=clears, shot_diag=shot_diag,
                landing_diag=landing_diag,
                date=match["date"], halfL=halfL, halfW=halfW)


# ---------------- 集計 ----------------
def layout_agg(rows, which):
    n = len(rows)
    if not n:
        return dict(n=0)
    L = [r[which] for r in rows]
    return dict(
        n=n,
        nojima_nearest_m_median=med([x["nojima_nearest_m"] for x in L]),
        opp_nearest_m_median=med([x["opp_nearest_m"] for x in L]),
        nojima_closer_n=sum(x["nojima_nearest_m"] < x["opp_nearest_m"] for x in L),
        nojima_closer_pct=pct(sum(x["nojima_nearest_m"] < x["opp_nearest_m"] for x in L), n),
        nearest_diff_nojima_minus_opp_median=med(
            [round(x["nojima_nearest_m"] - x["opp_nearest_m"], 2) for x in L]),
        **{f"{t}_within{r}m_median": med([x[f"{t}_within{r}m"] for x in L])
           for t in ("nojima", "opp") for r in (5, 10, 15)},
        nojima_none_within10m_n=sum(x["nojima_within10m"] == 0 for x in L),
        opp_none_within10m_n=sum(x["opp_within10m"] == 0 for x in L))


def gk_agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(
        n=n, types=cnt(rows, "type"), completed_n=sum(r["completed"] for r in rows),
        completed_pct=pct(sum(r["completed"] for r in rows), n),
        recovery=cnt(rows, "recovery"),
        recovery_nojima_pct=pct(sum(r["recovery"] == "ノジマ" for r in rows), n),
        recovery_landing_possession=cnt(rows, "recovery_landing_possession"),
        recovery_landing_nojima_pct=pct(
            sum(r["recovery_landing_possession"] == "ノジマ" for r in rows), n),
        comp_eq_tick_n=sum(r["comp_minus_tick"] == 0 for r in rows),
        flight_sec_median=med([r["flight_sec"] for r in rows]),
        landing_ball_dist_m_median=med([r["landing_ball_dist_m"] for r in rows]),
        landing_source=cnt(rows, "landing_source"),
        next_ball_over15s_n=sum(bool(r["next_ball_event"]) and
                                r["next_ball_event"]["sec_after"] > 15 for r in rows),
        dist_median=med([r["dist"] for r in rows]),
        land_ay_median=med([r["land_ay"] for r in rows]),
        land_third=cnt(rows, "land_third"), press_m_median=med([r["press_m"] for r in rows]),
        land_in_pitch_n=sum(bool(r["land_in_pitch"]) for r in rows),
        kick_layout=layout_agg(rows, "kick_layout"),
        land_layout=layout_agg(rows, "land_layout"),
        next_ball_team=dict(collections.Counter(
            (r["next_ball_event"] or {}).get("team", "30秒内なし") for r in rows)),
        aerial_any_n=sum(bool(r["aerials"]) for r in rows),
        nojima_shot15=sum(r["nojima_shot15"] for r in rows),
        nojima_xg15_shot_unit=round(sum(r["nojima_xg15_shot_unit"] for r in rows), 4),
        opp_shot15=sum(r["opp_shot15"] for r in rows),
        opp_xg15_shot_unit=round(sum(r["opp_xg15_shot_unit"] for r in rows), 4))


def three_stage(dists):
    """候補がいた配球の3段。dists は distribution 辞書のリスト（候補ありのみ）。"""
    n = len(dists)
    recv = [d for d in dists if d.get("to_candidate_receiver") is not None]
    return dict(
        n=n, receiver_recorded_n=len(recv),
        stage1_receiver_is_candidate_n=sum(bool(d["to_candidate_receiver"]) for d in recv),
        stage1_pct_of_recorded=pct(sum(bool(d["to_candidate_receiver"]) for d in recv), len(recv)),
        stage2_landing_within5m_n=sum(bool(d.get("landing_within5m_candidate")) for d in dists),
        stage2_within5m_pct=pct(sum(bool(d.get("landing_within5m_candidate")) for d in dists), n),
        stage2_landing_within10m_n=sum(bool(d.get("landing_within10m_candidate")) for d in dists),
        stage2_within10m_pct=pct(sum(bool(d.get("landing_within10m_candidate")) for d in dists), n),
        landing_to_candidate_land_m_median=med([d.get("landing_to_candidate_land_m") for d in dists]),
        landing_to_candidate_kick_m_median=med([d.get("landing_to_candidate_kick_m") for d in dists]),
        stage3_candidate_next_touch_n=sum(bool(d.get("candidate_next_touch")) for d in dists),
        stage3_pct=pct(sum(bool(d.get("candidate_next_touch")) for d in dists), n),
        candidate_aerial_n=sum(bool(d.get("candidate_aerial")) for d in dists),
        types=dict(collections.Counter(d["type"] for d in dists)),
        stage3_candidate_next_touch_30s_n=sum(bool(d.get("candidate_next_touch_30s")) for d in dists),
        first_possession_after_landing=dict(collections.Counter(
            d.get("first_possession_after_landing") or "不明" for d in dists)),
        next_ball_team=dict(collections.Counter(
            (d.get("next_ball_event") or {}).get("team", "30秒内なし") for d in dists)),
        next_ball_team_within15s=dict(collections.Counter(
            (d["next_ball_event"]["team"] if d.get("next_ball_event")
             and d["next_ball_event"]["sec_after"] <= 15 else "15秒内なし") for d in dists)))


def clear_agg(rows):
    n = len(rows)
    if not n:
        return dict(n=0)
    return dict(
        n=n, kept_n=sum(r["kept_by_clearing_team"] for r in rows),
        kept_pct=pct(sum(r["kept_by_clearing_team"] for r in rows), n),
        kept_landing_possession_n=sum(r["kept_landing_possession"] for r in rows),
        kept_landing_possession_pct=pct(sum(r["kept_landing_possession"] for r in rows), n),
        first_possession_after_landing=dict(collections.Counter(
            r["first_possession_after_landing"] or "不明" for r in rows)),
        comp_minus_tick=dict(collections.Counter(
            "0" if r["comp_minus_tick"] == 0 else "1-32" if r["comp_minus_tick"] <= 32
            else "33超" for r in rows)),
        possession_at_kick=dict(collections.Counter(
            r["possession_at_kick"] or "None" for r in rows)),
        flight_sec_median=med([r["flight_sec"] for r in rows]),
        landing_ball_dist_m_median=med([r["landing_ball_dist_m"] for r in rows]),
        next_ball_team_within15s=dict(collections.Counter(
            (r["distribution"]["next_ball_event"]["team"]
             if r["distribution"].get("next_ball_event")
             and r["distribution"]["next_ball_event"]["sec_after"] <= 15
             else "15秒内なし") for r in rows)),
        next_possession=cnt(rows, "next_possession"),
        start_ay_median=med([r["start_ay"] for r in rows]),
        start_third=cnt(rows, "start_third"),
        start_in_box_n=sum(r["start_in_box"] for r in rows),
        player_is_gk_n=sum(r["player_is_gk"] for r in rows),
        end_third=cnt(rows, "end_third"), end_lane=cnt(rows, "end_lane"),
        end_in_pitch_n=sum(bool(r["end_in_pitch"]) for r in rows),
        distance_median=med([r["distance_m"] for r in rows]),
        gain_median=med([r["gain_m"] for r in rows]),
        height=cnt(rows, "height"),
        front_ay_median=med([r["front_ay_from_center"] for r in rows]),
        next_ball_team=dict(collections.Counter(
            (r["distribution"].get("next_ball_event") or {}).get("team", "30秒内なし")
            for r in rows)),
        kept_vs_next_ball_agree_n=sum(
            r["kept_by_clearing_team"] ==
            ((r["distribution"].get("next_ball_event") or {}).get("team") == "ノジマ")
            for r in rows if r["distribution"].get("next_ball_event")),
        next_ball_recorded_n=sum(bool(r["distribution"].get("next_ball_event")) for r in rows),
        kick_layout=layout_agg(rows, "kick_layout"),
        land_layout=layout_agg(rows, "land_layout"),
        nojima_shot15=sum(r["nojima_shot15"] for r in rows),
        nojima_xg15_shot_unit=round(sum(r["nojima_xg15_shot_unit"] for r in rows), 4),
        opp_shot15=sum(r["opp_shot15"] for r in rows),
        opp_shot15_any_n=sum(r["opp_shot15"] > 0 for r in rows),
        nojima_shot15_any_n=sum(r["nojima_shot15"] > 0 for r in rows),
        next_ball_types=dict(collections.Counter(
            str((r["distribution"].get("next_ball_event") or {}).get("type", "30秒内なし"))
            for r in rows)),
        opp_xg15_shot_unit=round(sum(r["opp_xg15_shot_unit"] for r in rows), 4))


def main():
    matches = [m for m in B.collect_matches() if m["date"] in {"2029-10-27","2029-10-31","2029-11-03"}]
    id2name = {}
    ordered = sorted(matches, key=lambda m: m["date"] != "2029-10-24")  # 浦和戦で名前を学習
    gk, box, clears, diags, landing_diag = [], [], [], [], []
    for m in ordered:
        r = extract(m, id2name)
        gk += r["gk"]; box += r["box"]; clears += r["clears"]; landing_diag += r["landing_diag"]
        diags.append(dict(date=r["date"], halfL=r["halfL"], halfW=r["halfW"], **r["shot_diag"]))
        print(m["date"], "gk", len(r["gk"]), "box", len(r["box"]), "clears", len(r["clears"]),
              r["shot_diag"], flush=True)
    for rows in (gk, box, clears):
        rows.sort(key=lambda r: (r["date"], r["tick"]))

    # ---- 母数の既存一致確認 ----
    old_gk = json.loads((BASE / "press-and-corner-analysis.json").read_text(encoding="utf-8"))["detail"]["gk"]
    old = json.loads((BASE / "block-exit-and-left-cross-far-post-analysis-2026-12-09.json")
                     .read_text(encoding="utf-8"))["detail"]
    def key_gk(r):
        return (r["date"], r["team"], r["type"], r["dist"], r["land_lx"], r["land_ay"],
                r["completed"], r["recovery"])
    def key_box(r):
        return (r["date"], r["time"], r["deepest_ball_ay"], r["exit_candidate"],
                r["exit_candidate_n"], r["front_player"], r["regain"])
    def key_cl(r):
        return (r["date"], r["time"], r["player"], r["start_ay"], r["end_ay"],
                r["exit_candidate"], r["kept_by_clearing_team"])
    checks = {}
    for label, new, oldrows, key in (("gk513", gk, old_gk, key_gk),
                                     ("box254", box, old["box_seqs"], key_box),
                                     ("clears154", clears, old["clears_nojima"], key_cl)):
        a, b = collections.Counter(map(key, new)), collections.Counter(map(key, oldrows))
        checks[label] = dict(new_n=len(new), old_n=len(oldrows), exact_multiset_match=(a == b),
                             only_new=[list(map(str, k)) for k in (a - b)][:5],
                             only_old=[list(map(str, k)) for k in (b - a)][:5])

    # ---- T-09 ----
    opp_long = [r for r in gk if r["team"] == "相手" and r["dist_class"] == "ロング"]
    wide = [r for r in opp_long if r["land_lane"] == "ワイド"]
    t09 = dict(
        denominator="相手GKロング（30m超）ワイド着地48本。対照は同ロングの中央／ハーフスペース着地",
        wide_all=gk_agg(wide),
        wide_completed=gk_agg([r for r in wide if r["completed"]]),
        wide_incomplete=gk_agg([r for r in wide if not r["completed"]]),
        wide_by_type={str(t): gk_agg([r for r in wide if r["type"] == t])
                      for t in sorted({r["type"] for r in wide})},
        wide_by_recovery={k: gk_agg([r for r in wide if r["recovery"] == k])
                          for k in ("ノジマ", "相手", "不明")},
        wide_unknown_audit=[{k: r[k] for k in ("date", "time", "type", "dist", "land_lx",
                                               "land_ay", "land_in_pitch", "first_possession_30s",
                                               "first_possession_sec", "next_ball_event")}
                            for r in wide if r["recovery"] == "不明"],
        wide_by_land_third={t: gk_agg([r for r in wide if r["land_third"] == t])
                            for t in ("ファイナルサード", "ミドルサード", "自陣サード")},
        wide_by_press={b: gk_agg([r for r in wide if
                                  ("10m未満" if r["press_m"] < 10 else
                                   "10-15m" if r["press_m"] < 15 else "15m以上") == b])
                       for b in ("10m未満", "10-15m", "15m以上")},
        wide_incomplete_by_kick_closeness=dict(
            nojima_closer_at_kick=gk_agg([r for r in wide if not r["completed"] and
                                          r["kick_layout"]["nojima_nearest_m"] <
                                          r["kick_layout"]["opp_nearest_m"]]),
            opp_closer_at_kick=gk_agg([r for r in wide if not r["completed"] and
                                       r["kick_layout"]["nojima_nearest_m"] >=
                                       r["kick_layout"]["opp_nearest_m"]])),
        wide_no_beleza=gk_agg([r for r in wide if not r["beleze"]]),
        wide_beleza=gk_agg([r for r in wide if r["beleze"]]),
        contrast_central=gk_agg([r for r in opp_long if r["land_lane"] == "中央"]),
        contrast_halfspace=gk_agg([r for r in opp_long if r["land_lane"] == "ハーフスペース"]),
        contrast_central_incomplete=gk_agg([r for r in opp_long if r["land_lane"] == "中央"
                                            and not r["completed"]]),
        contrast_halfspace_incomplete=gk_agg([r for r in opp_long if r["land_lane"] == "ハーフスペース"
                                              and not r["completed"]]),
        wide_incomplete_in_pitch=gk_agg([r for r in wide if not r["completed"]
                                         and r["land_in_pitch"]]),
        wide_incomplete_out_of_pitch=gk_agg([r for r in wide if not r["completed"]
                                             and not r["land_in_pitch"]]),
        central_incomplete_in_pitch=gk_agg([r for r in opp_long if r["land_lane"] == "中央"
                                            and not r["completed"] and r["land_in_pitch"]]),
        halfspace_incomplete_in_pitch=gk_agg([r for r in opp_long
                                              if r["land_lane"] == "ハーフスペース"
                                              and not r["completed"] and r["land_in_pitch"]]),
        opp_long_all=gk_agg(opp_long),
        nojima_gk_long_wide_mirror=gk_agg([r for r in gk if r["team"] == "ノジマ"
                                           and r["dist_class"] == "ロング"
                                           and r["land_lane"] == "ワイド"]))

    # ---- T-04 局面側 ----
    cand_box = [r for r in box if r["exit_candidate"]]
    reg_cand = [r for r in cand_box if r.get("first_distribution")]
    reg_none = [r for r in box if not r["exit_candidate"] and r.get("first_distribution")]
    def box_agg(rows):
        reg = [r for r in rows if r["regain"]]
        return dict(n=len(rows), regain_n=len(reg),
                    first_distribution_n=sum(bool(r.get("first_distribution")) for r in rows),
                    reach_middle_15_n=sum(bool(r.get("reach_middle_15")) for r in reg),
                    reach_middle_15_pct=pct(sum(bool(r.get("reach_middle_15")) for r in reg), len(reg)),
                    reach_final_15_n=sum(bool(r.get("reach_final_15")) for r in reg),
                    reach_final_15_pct=pct(sum(bool(r.get("reach_final_15")) for r in reg), len(reg)),
                    seq_shots=sum(r["seq_shots"] for r in rows),
                    seq_xg_shot_unit=round(sum(r["seq_xg_shot_unit"] for r in rows), 4),
                    seq_xg_per=round(sum(r["seq_xg_shot_unit"] for r in rows) / len(rows), 4) if rows else None,
                    nojima_shot15_after_regain=sum(r.get("nojima_shot15", 0) for r in reg),
                    opp_shot15_after_regain=sum(r.get("opp_shot15", 0) for r in reg),
                    opp_xg15_shot_unit=round(sum(r.get("opp_xg15_shot_unit", 0) for r in reg), 4),
                    first_distribution_types=dict(collections.Counter(
                        r["first_distribution"]["type"] for r in rows if r.get("first_distribution"))),
                    first_distribution_end_third=dict(collections.Counter(
                        r["first_distribution"]["end_third"] for r in rows if r.get("first_distribution"))))
    def sens_agg(rows, key):
        v = [r[key] for r in rows if r.get(key)]
        recv = [d for d in v if d.get("to_candidate_receiver") is not None]
        return dict(n_with_candidate=len(v), receiver_recorded_n=len(recv),
                    stage1_n=sum(bool(d["to_candidate_receiver"]) for d in recv),
                    stage2_within5m_n=sum(bool(d.get("landing_within5m_candidate")) for d in v),
                    stage2_within10m_n=sum(bool(d.get("landing_within10m_candidate")) for d in v),
                    stage3_n=sum(bool(d.get("candidate_next_touch")) for d in v),
                    landing_to_candidate_m_median=med([d.get("landing_to_candidate_land_m") for d in v]))
    all_reg = [r for r in box if r.get("first_distribution")]
    t04_box = dict(
        denominator="相手保持が自陣ペナルティエリア内へ入った254局面。候補=最深フレームでミドルサード以上",
        candidate_present=box_agg(cand_box),
        candidate_absent=box_agg([r for r in box if not r["exit_candidate"]]),
        candidate_names=dict(collections.Counter(c["name"] for r in cand_box for c in r["candidates"])),
        candidate_n_dist=cnt(cand_box, "exit_candidate_n"),
        deep_to_regain_sec_median=med([r.get("deep_to_regain_sec") for r in cand_box]),
        first_distribution_three_stage=three_stage([r["first_distribution"] for r in reg_cand]),
        first_distribution_by_type={str(t): three_stage(
            [r["first_distribution"] for r in reg_cand if r["first_distribution"]["type"] == t])
            for t in sorted({r["first_distribution"]["type"] for r in reg_cand})},
        sensitivity_all_regain_seqs=dict(
            n_first_distribution=len(all_reg),
            candidates_at_regain=sens_agg(all_reg, "sens_regain"),
            candidates_at_kick=sens_agg(all_reg, "sens_kick")),
        reach_by_stage2=dict(
            within5m=box_agg([r for r in reg_cand
                              if r["first_distribution"].get("landing_within5m_candidate")]),
            over5m=box_agg([r for r in reg_cand
                            if not r["first_distribution"].get("landing_within5m_candidate")]),
            candidate_next_touch=box_agg([r for r in reg_cand
                                          if r["first_distribution"].get("candidate_next_touch")]),
            no_candidate_next_touch=box_agg([r for r in reg_cand
                                             if not r["first_distribution"].get("candidate_next_touch")])))

    # ---- T-04 クリア側 ----
    cl_cand = [r for r in clears if r["exit_candidate"]]
    cl_none = [r for r in clears if not r["exit_candidate"]]
    def strat(rows_c, rows_n, key, values):
        return {str(v): dict(candidate=clear_agg([r for r in rows_c if r[key] == v]),
                             none=clear_agg([r for r in rows_n if r[key] == v])) for v in values}
    t04_clears = dict(
        denominator="ノジマのクリア（種別24）154本。候補=蹴ったフレームでミドルサード以上のフィールド選手",
        candidate_present=clear_agg(cl_cand), candidate_absent=clear_agg(cl_none),
        candidate_names=dict(collections.Counter(c["name"] for r in cl_cand for c in r["candidates"])),
        candidate_n_dist=cnt(cl_cand, "exit_candidate_n"),
        three_stage=three_stage([r["distribution"] for r in cl_cand]),
        by_start_third=strat(cl_cand, cl_none, "start_third",
                             ("自陣サード", "ミドルサード", "ファイナルサード")),
        by_start_in_box=strat(cl_cand, cl_none, "start_in_box", (True, False)),
        by_end_third=strat(cl_cand, cl_none, "end_third",
                           ("自陣サード", "ミドルサード", "ファイナルサード")),
        own_third_start_only=dict(
            candidate=clear_agg([r for r in cl_cand if r["start_third"] == "自陣サード"]),
            none=clear_agg([r for r in cl_none if r["start_third"] == "自陣サード"]),
            three_stage=three_stage([r["distribution"] for r in cl_cand
                                     if r["start_third"] == "自陣サード"])),
        kept_by_stage=dict(
            within5m=clear_agg([r for r in cl_cand if r["distribution"].get("landing_within5m_candidate")]),
            over5m=clear_agg([r for r in cl_cand if not r["distribution"].get("landing_within5m_candidate")]),
            within10m=clear_agg([r for r in cl_cand if r["distribution"].get("landing_within10m_candidate")]),
            over10m=clear_agg([r for r in cl_cand if not r["distribution"].get("landing_within10m_candidate")]),
            candidate_next_touch=clear_agg([r for r in cl_cand if r["distribution"].get("candidate_next_touch")]),
            no_candidate_next_touch=clear_agg([r for r in cl_cand if not r["distribution"].get("candidate_next_touch")])),
        own_third_non_gk=dict(
            candidate=clear_agg([r for r in cl_cand if r["start_third"] == "自陣サード"
                                 and not r["player_is_gk"]]),
            none=clear_agg([r for r in cl_none if r["start_third"] == "自陣サード"
                            and not r["player_is_gk"]]),
            three_stage=three_stage([r["distribution"] for r in cl_cand
                                     if r["start_third"] == "自陣サード"
                                     and not r["player_is_gk"]])),
        in_box_start=dict(
            candidate=clear_agg([r for r in cl_cand if r["start_in_box"]]),
            none=clear_agg([r for r in cl_none if r["start_in_box"]]),
            three_stage=three_stage([r["distribution"] for r in cl_cand if r["start_in_box"]])),
        no_beleza=dict(candidate=clear_agg([r for r in cl_cand if not r["beleze"]]),
                       none=clear_agg([r for r in cl_none if not r["beleze"]])))

    out = dict(
        definitions="nightly-gates-t04-t09-2026-12-10.py docstring参照",
        matches=sorted(diags, key=lambda d: d["date"]),
        denominator_checks=checks,
        definition_audit=dict(
            clears_old_kept_by_possession_at_kick={
                str(k): dict(n=len(v), old_kept_n=sum(r["kept_by_clearing_team"] for r in v),
                             candidate_n=sum(r["exit_candidate"] for r in v))
                for k in ("ノジマ", "相手", None)
                for v in [[r for r in clears if r["possession_at_kick"] == k]]},
            clears_comp_eq_tick_n=sum(r["comp_minus_tick"] == 0 for r in clears),
            clears_n=len(clears),
            gk_type24_comp_eq_tick_n=sum(r["comp_minus_tick"] == 0 for r in gk if r["type"] == 24),
            gk_type24_n=sum(r["type"] == 24 for r in gk),
            box_regain_no_distribution_15s=dict(
                n=sum(1 for r in box if r["regain"] and not r.get("first_distribution")),
                candidate_n=sum(1 for r in box if r["regain"] and r["exit_candidate"]
                                and not r.get("first_distribution")),
                first_event_any_type=dict(collections.Counter(
                    str(r.get("first_event_any_type")) for r in box
                    if r["regain"] and not r.get("first_distribution")))),
            box_seq_xg_old_total=round(sum(r["seq_xg"] for r in old["box_seqs"]), 4),
            box_seq_xg_shot_unit_total=round(sum(r["seq_xg_shot_unit"] for r in box), 4)),
        landing_estimator_check=dict(
            n=len(landing_diag),
            note="15m超のパス類（種別7・8・10・11、完了時刻正常）で推定着地とcompletionTickを比較",
            diff_sec_median=med([d["diff_sec"] for d in landing_diag]),
            abs_diff_le_0_5s_n=sum(abs(d["diff_sec"]) <= 0.5 for d in landing_diag),
            abs_diff_le_1s_n=sum(abs(d["diff_sec"]) <= 1 for d in landing_diag),
            diff_sec_dist=dict(collections.Counter(str(d["diff_sec"]) for d in landing_diag)),
            ball_dist_m_median=med([d["ball_dist_m"] for d in landing_diag])),
        **{"T-09（旧U-09）": t09, "T-04（旧U-04）_box_seqs": t04_box,
           "T-04（旧U-04）_clears": t04_clears},
        detail=dict(gk_opp_long=opp_long, box_seqs=box, clears_nojima=clears))
    (BASE / "bundle-a-t09-new3-2026-12-18.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CHECKS", json.dumps(checks, ensure_ascii=False))
    print("T09", json.dumps(t09, ensure_ascii=False)[:9000])
    print("T04BOX", json.dumps(t04_box, ensure_ascii=False)[:6000])
    print("T04CL", json.dumps(t04_clears, ensure_ascii=False)[:9000])


if __name__ == "__main__":
    main()
