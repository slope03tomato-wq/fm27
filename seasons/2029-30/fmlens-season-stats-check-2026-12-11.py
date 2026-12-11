#!/usr/bin/env python3
"""Q-030 fmlensシーズンスタッツ枠の検算（2026-12-11夜）。

fmlens_metadata.py が読む profile.seasonStats（8枠 × 基本14項目＋詳細42項目）を、
  (1) 内部算術（clubTotal=league+cup か、unknown-clubTotal が不変か、項目間の不等式）
  (2) 試合間増分 vs fmlens自体のフレーム／イベント集計
      （単一試合だけを挟む「きれいな区間」6つ。選手単位の得点・シュート・パス・
        クロス・先発／途中出場・出場分・POM と、チーム合計との差）
  (3) 既知記録（今季シート記載、試合スタッツ台帳、昨季CSV）
で分母つきに照合し、明細を fmlens-season-stats-check-2026-12-11.json へ出す。

枠名・項目名は Q-020 で FMMatchLens 公式パーサのテキストから確認した形式の事実
（fmlens_metadata.py の SEASON_SLOT_NAMES 等）で、本スクリプトが推測で当てたもの
ではない。ただし「ラベル通りの意味か」はここで実測する（appearances と unknown は
ラベル通りでなかった。報告書参照）。

goalsPreventedTimes100 は符号なし16bitの巻き戻りで入っている（負値が 65536+値）。
本スクリプトの val() は 32767 超を -65536 してから比べる。生値も明細に残す。

再実行: python3 fmlens-season-stats-check-2026-12-11.py（フレーム解析6試合で数分）
"""
import collections
import csv
import glob
import importlib.util
import json
import pathlib
import statistics

import fmlens_metadata as fm

BASE = pathlib.Path(__file__).resolve().parent
PATHS = {p.name[:10]: p for p in (BASE / "data/2029-30/fmlens").glob("*.fmlens")}
SLOTS = fm.SEASON_SLOT_NAMES
F = fm.SEASON_SLOT_FIELDS
D = fm.SEASON_DETAILED_FIELDS
SHOT_TYPES, PASS_TYPES, CROSS_TYPES = (1, 2, 3, 4, 5), (7, 8, 10, 11), (12, 13, 15, 16)
THROW_BIT = 8  # fmlens_metrics.py の THROW_BIT


def val(ss, slot, key, det=False):
    """枠が無い／None は 0。goalsPrevented は16bit巻き戻りをほどく。"""
    x = (ss or {}).get(slot)
    if not x:
        return 0
    z = (x.get("detailed") or {}).get(key) if det else x.get(key)
    z = z or 0
    if key == "goalsPreventedTimes100" and z > 32767:
        z -= 65536
    return z


def ss_of(player):
    return (player.get("profile") or {}).get("seasonStats") or {}


def is_anomaly(player):
    return ((player.get("profile") or {}).get("potentialAbility") or 0) > 200


def nojima_side(meta):
    return "home" if ("Nojima" in meta["home"]["name"]
                      or "ノジマ" in meta["home"]["name"]) else "away"


def frame_parser():
    spec = importlib.util.spec_from_file_location(
        "build_cross_ledger", BASE / "data/2029-30/cross-ledger/build_cross_ledger.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    timelines = {d: fm.read_metadata_timeline(p) for d, p in sorted(PATHS.items())}
    matches = [(d, [m for m in tl if m["players"]][-1]) for d, tl in timelines.items()]
    md = dict(matches)
    out = {"matches": {}, "checks": {}}

    # ---- (0) 枠の中身と時点（リビジョン間で不変か） ----
    for d, m in matches:
        filled = [x for x in timelines[d] if x["players"]]
        snaps = [json.dumps([(p["playerId"], ss_of(p)) for p in x["players"]],
                            sort_keys=True, ensure_ascii=False) for x in filled]
        out["matches"][d] = dict(
            competition=(m["competition"] or {}).get("name"),
            home=m["home"]["name"], away=m["away"]["name"], nojima=nojima_side(m),
            revisions=[(x["revision"], x["capturedTick"], len(x["players"]))
                       for x in timelines[d]],
            seasonStatsIdenticalAcrossRevisions=len(set(snaps)) == 1,
            pomUid=m.get("pomUid"),
            slotPresence={s: sum(1 for p in m["players"] if ss_of(p).get(s))
                          for s in SLOTS})
    records = [(d, p) for d, m in matches for p in m["players"]]
    out["checks"]["records"] = dict(
        playerMatchRecords=len(records),
        uniquePlayers=len({p["playerId"] for _, p in records}),
        slotPresenceTotal={s: sum(1 for _, p in records if ss_of(p).get(s))
                           for s in SLOTS},
        openPlayCrossesCompletedNone={
            s: [sum(1 for _, p in records if ss_of(p).get(s)
                    and (ss_of(p)[s].get("detailed") or {})
                    .get("openPlayCrossesCompleted") is None),
                sum(1 for _, p in records if ss_of(p).get(s))] for s in SLOTS},
        anomalyPlayers=sorted({p["displayName"] for _, p in records if is_anomaly(p)}),
        anomalyRecords=sum(1 for _, p in records if is_anomaly(p)),
        anomalyAllSlotsEmpty=all(not any(ss_of(p).values())
                                 for _, p in records if is_anomaly(p)),
        nonAnomalyAllSlotsEmpty=sum(1 for _, p in records
                                    if not is_anomaly(p) and not any(ss_of(p).values())))

    # ---- (1) 内部算術 ----
    arith = {}
    for parts in (("league", "cup"), ("league", "cup", "friendly")):
        bad = collections.Counter()
        n = 0
        for _, p in records:
            ss = ss_of(p)
            if not ss.get("clubTotal"):
                continue
            n += 1
            for k in F:
                if val(ss, "clubTotal", k) != sum(val(ss, q, k) for q in parts):
                    bad[k] += 1
            for k in D:
                if val(ss, "clubTotal", k, 1) != sum(val(ss, q, k, 1) for q in parts):
                    bad["det:" + k] += 1
        arith["clubTotal=" + "+".join(parts)] = dict(records=n, mismatches=dict(bad))
    # 生の goalsPrevented（巻き戻りの証拠）
    raw_gp = sorted({(ss_of(p)[s].get("detailed") or {}).get("goalsPreventedTimes100")
                     for _, p in records for s in SLOTS if ss_of(p).get(s)} - {None, 0})
    arith["goalsPreventedRawNonzero"] = raw_gp
    # unknown-clubTotal / internationalTotal-international の不変性（複数回出る選手）
    by_player = collections.defaultdict(list)
    for d, p in records:
        if ss_of(p).get("unknown"):
            by_player[p["playerId"]].append((d, p))
    rep = {k: v for k, v in by_player.items() if len(v) > 1}
    def base_vec(p, a, b):
        ss = ss_of(p)
        return (tuple(val(ss, a, k) - val(ss, b, k) for k in F)
                + tuple(val(ss, a, k, 1) - val(ss, b, k, 1) for k in D))
    arith["repeatPlayers"] = dict(
        n=len(rep),
        unknownMinusClubTotalConstant=sum(
            1 for v in rep.values()
            if len({base_vec(p, "unknown", "clubTotal") for _, p in v}) == 1),
        internationalTotalMinusInternationalConstant=sum(
            1 for v in rep.values()
            if len({base_vec(p, "internationalTotal", "international")
                    for _, p in v}) == 1))
    # 項目間の不等式（league/cup/clubTotal、出場分>0）
    ineq = [
        ("passesCompleted<=passesAttempted", lambda g: g("passesCompleted") <= g("passesAttempted")),
        ("tacklesWon<=tacklesAttempted", lambda g: g("tacklesWon") <= g("tacklesAttempted")),
        ("headersWon<=headersAttempted", lambda g: g("headersWon") <= g("headersAttempted")),
        ("headersLost=headersAttempted-headersWon",
         lambda g: g("headersLost") == g("headersAttempted") - g("headersWon")),
        ("shotsOnTarget<=shots", lambda g: g("shotsOnTarget") <= g("shots")),
        ("shotsOutsideBox<=shots", lambda g: g("shotsOutsideBox") <= g("shots")),
        ("openPlayCrossesAttempted<=crossesAttempted",
         lambda g: g("openPlayCrossesAttempted") <= g("crossesAttempted")),
        ("crossesCompleted<=crossesAttempted",
         lambda g: g("crossesCompleted") <= g("crossesAttempted")),
        ("openPlayKeyPasses<=keyPasses", lambda g: g("openPlayKeyPasses") <= g("keyPasses")),
        ("chancesCreated<=keyPasses", lambda g: g("chancesCreated") <= g("keyPasses")),
        ("keyTackles<=tacklesWon", lambda g: g("keyTackles") <= g("tacklesWon")),
        ("pressesWon<=pressesAttempted", lambda g: g("pressesWon") <= g("pressesAttempted")),
        ("nonPenaltyXG=xG", lambda g: g("nonPenaltyExpectedGoalsTimes100")
         == g("expectedGoalsTimes100")),
        ("progressivePasses<=passesCompleted",
         lambda g: g("progressivePasses") <= g("passesCompleted"))]
    arith["inequalities"] = {}
    for name, fn in ineq:
        n = ok = 0
        bad_pos = collections.Counter()
        for _, p in records:
            ss = ss_of(p)
            for s in ("league", "cup", "clubTotal"):
                if ss.get(s) and val(ss, s, "minutes") > 0:
                    n += 1
                    if fn(lambda k, ss=ss, s=s: val(ss, s, k, 1)):
                        ok += 1
                    else:
                        bad_pos[p["position"]] += 1
        arith["inequalities"][name] = dict(ok=ok, n=n, badByPosition=dict(bad_pos))
    arith["gkOnlyFields"] = {
        k: dict(collections.Counter(
            p["position"] for _, p in records if val(ss_of(p), "clubTotal", k, det)))
        for k, det in (("goalsConceded", 0), ("cleanSheets", 0),
                       ("goalsPreventedTimes100", 1))}
    arith["zeroThisSeason"] = {
        k: dict(clubTotalNonzero=sum(1 for _, p in records
                                     if val(ss_of(p), "clubTotal", k)),
                unknownNonzero=sum(1 for _, p in records
                                   if val(ss_of(p), "unknown", k)))
        for k in ("penaltyAttempts", "penaltiesScored", "redCards")}
    arith["appearancesGap"] = dict(sorted(collections.Counter(
        val(ss_of(p), "clubTotal", "starts")
        + val(ss_of(p), "clubTotal", "substituteAppearances")
        - val(ss_of(p), "clubTotal", "appearances")
        for _, p in records if ss_of(p).get("clubTotal")).items()))
    out["checks"]["internalArithmetic"] = arith

    # ---- (3a) 昨季CSV vs unknown の基底（unknown-clubTotal） ----
    first = {}
    for d, p in records:
        first.setdefault(p["playerId"], (d, p))
    csv_rows = {}
    for f in glob.glob(str(BASE / "data/2029-30/csv/fmsh_base_*.csv")):
        for r in csv.DictReader(open(f)):
            csv_rows[int(r["Player id"])] = r
    def num(s):
        try:
            return float(str(s).replace(",", "").replace("%", ""))
        except (TypeError, ValueError):
            return None
    csv_cmp = []
    for pid, r in csv_rows.items():
        if pid not in first:
            continue
        _, p = first[pid]
        ss = ss_of(p)
        if not ss.get("unknown"):
            continue
        apps, mpg, mins = (num(r.get("Total Appearances")),
                           num(r.get("Minutes per Game")), num(r.get("Minutes")))
        csv_min = mins if mins else (apps * mpg if apps and mpg else None)
        if not csv_min:
            continue
        base_min = val(ss, "unknown", "minutes") - val(ss, "clubTotal", "minutes")
        csv_cmp.append(dict(player=r["Player"], unknownBaseMinutes=base_min,
                            csvLastSeasonMinutes=round(csv_min),
                            ratio=round(base_min / csv_min, 3)))
    out["checks"]["unknownBaseVsLastSeasonCsv"] = dict(
        n=len(csv_cmp),
        exactWithin2Min=[r["player"] for r in csv_cmp
                         if abs(r["unknownBaseMinutes"] - r["csvLastSeasonMinutes"]) <= 2],
        ratioMedian=round(statistics.median(r["ratio"] for r in csv_cmp), 3),
        ratioRange=[min(r["ratio"] for r in csv_cmp), max(r["ratio"] for r in csv_cmp)],
        rows=csv_cmp)

    # ---- (2) 試合間区間の分類と、きれいな区間のイベント照合 ----
    intervals = []
    for (d1, m1), (d2, m2) in zip(matches, matches[1:]):
        slot = "league" if "WEリーグ" in ((m1["competition"] or {}).get("name") or "") else "cup"
        a = {p["playerId"]: p for p in m1["players"]}
        b = {p["playerId"]: p for p in m2["players"]}
        common = [pid for pid in set(a) & set(b) if ss_of(b[pid]).get("unknown")]
        incs = {s: [val(ss_of(b[pid]), s, "starts")
                    + val(ss_of(b[pid]), s, "substituteAppearances")
                    - val(ss_of(a[pid]), s, "starts")
                    - val(ss_of(a[pid]), s, "substituteAppearances")
                    for pid in common] for s in ("league", "cup", "friendly")}
        intervals.append(dict(
            fromDate=d1, toDate=d2, competitionSlot=slot, commonPlayers=len(common),
            maxAppearanceIncrement={s: max(v) if v else 0 for s, v in incs.items()},
            playedInSlot=sum(1 for v in incs[slot] if v > 0),
            clean=(max(incs[slot]) == 1
                   and all(max(incs[s]) == 0 for s in incs if s != slot))))
    out["checks"]["intervals"] = intervals

    bcl = frame_parser()
    clean_rows, team_cmp = [], []
    for iv in intervals:
        if not iv["clean"]:
            continue
        d1, d2, slot = iv["fromDate"], iv["toDate"], iv["competitionSlot"]
        m1, m2 = md[d1], md[d2]
        side = nojima_side(m1)
        opp = "away" if side == "home" else "home"
        frames, events = bcl.parse(str(PATHS[d1]))
        frames = [f for f in frames if f["period"] < 3]
        on_ticks = collections.defaultdict(list)
        for f in frames:
            for p in f["players"]:
                if p[4]:
                    on_ticks[p[0]].append(f["displayTick"])
        kickoff = {p[0]: bool(p[4]) for p in frames[0]["players"]}
        b = {p["playerId"]: p for p in m2["players"]}
        pom_name = next((p["displayName"] for p in m1["players"]
                         if p["uid"] == m1.get("pomUid")), None)
        rows = []
        for p in m1["players"]:
            if p["team"] != side or p["playerId"] not in b:
                continue
            internal = p["slot"] - (18 if side == "away" else 0)
            ev = [e for e in events if e["team"] == side and e["playerSlot"] == internal]
            tc = collections.Counter(e["eventType"] for e in ev)
            pass_ev = [e for e in ev if e["eventType"] in PASS_TYPES]
            ticks = on_ticks.get(p["slot"], [])
            row = dict(
                date=d1, slot=slot, player=p["displayName"], anomaly=is_anomaly(p),
                eventGoals=tc[1], eventShots=sum(tc[t] for t in SHOT_TYPES),
                eventShotsOnTarget=tc[1] + tc[4],
                eventPasses=len(pass_ev),
                eventPassesExclThrow=sum(1 for e in pass_ev if not e["flags"] & THROW_BIT),
                eventPassesCompleted=tc[7],
                eventPassesCompletedExclThrow=sum(
                    1 for e in pass_ev if e["eventType"] == 7 and not e["flags"] & THROW_BIT),
                eventCrosses=sum(tc[t] for t in CROSS_TYPES),
                onPitchAtKickoff=kickoff.get(p["slot"], False),
                firstDisplayTick=min(ticks) if ticks else None,
                lastDisplayTick=max(ticks) if ticks else None)
            if ss_of(b[p["playerId"]]).get("unknown"):
                ss1, ss2 = ss_of(p), ss_of(b[p["playerId"]])
                row["increment"] = {k: val(ss2, slot, k) - val(ss1, slot, k) for k in F}
                row["increment"].update(
                    {"det:" + k: val(ss2, slot, k, 1) - val(ss1, slot, k, 1) for k in D})
                # 出場分の時計推定: displayTick は240/分、90分=21600で頭打ち
                if ticks:
                    row["clockMinutesEstimate"] = round(
                        (min(max(ticks), 21600) - min(ticks)) / 240, 2)
            rows.append(row)
            clean_rows.append(row)
        got = [r for r in rows if "increment" in r]
        team = frames[-1][side]
        team_cmp.append(dict(
            date=d1, slot=slot, pomUidPlayer=pom_name,
            pomIncrementPlayers=[r["player"] for r in got
                                 if r["increment"]["playerOfMatchAwards"]],
            teamFinal={k: team[k] for k in
                       ("goals", "xg", "shots", "shotsOnTarget", "passes",
                        "passesCompleted", "crosses", "crossesCompleted", "aerials",
                        "aerialsWon", "progressivePasses", "tacklesAttempted",
                        "tacklesWon", "fouls", "offsides", "yellowCards", "redCards")},
            opponentGoals=frames[-1][opp]["goals"],
            incrementSums={k: sum(r["increment"][k] for r in got) for k in
                           ("goals", "assists", "yellowCards", "det:shots",
                            "det:shotsOnTarget", "det:passesAttempted",
                            "det:passesCompleted", "det:crossesAttempted",
                            "det:crossesCompleted", "det:tacklesAttempted",
                            "det:tacklesWon", "det:fouls", "det:offsides",
                            "det:headersAttempted", "det:headersWon",
                            "det:progressivePasses", "det:expectedGoalsTimes100")},
            missingPlayers=[dict(player=r["player"], eventGoals=r["eventGoals"],
                                 eventShots=r["eventShots"],
                                 eventPasses=r["eventPasses"],
                                 eventCrosses=r["eventCrosses"])
                            for r in rows if "increment" not in r]))
    out["checks"]["cleanIntervalTeamComparison"] = team_cmp
    out["cleanIntervalPlayerRows"] = clean_rows

    got = [r for r in clean_rows if "increment" in r]
    def exact(label, pairs):
        pairs = list(pairs)
        return dict(label=label, ok=sum(1 for a, b in pairs if a == b), n=len(pairs),
                    mismatches=[dict(date=r["date"], player=r["player"], season=a, event=b)
                                for r, (a, b) in zip(got, pairs) if a != b][:12])
    ev_checks = [
        exact("goals = 種別1", [(r["increment"]["goals"], r["eventGoals"]) for r in got]),
        exact("shots = 種別1-5", [(r["increment"]["det:shots"], r["eventShots"]) for r in got]),
        exact("shotsOnTarget = 種別1+4",
              [(r["increment"]["det:shotsOnTarget"], r["eventShotsOnTarget"]) for r in got]),
        exact("passesAttempted = 種別7/8/10/11",
              [(r["increment"]["det:passesAttempted"], r["eventPasses"]) for r in got]),
        exact("passesAttempted = 種別7/8/10/11 スローイン除外",
              [(r["increment"]["det:passesAttempted"], r["eventPassesExclThrow"]) for r in got]),
        exact("passesCompleted = 種別7",
              [(r["increment"]["det:passesCompleted"], r["eventPassesCompleted"]) for r in got]),
        exact("passesCompleted = 種別7 スローイン除外",
              [(r["increment"]["det:passesCompleted"],
                r["eventPassesCompletedExclThrow"]) for r in got]),
        exact("crossesAttempted = 種別12/13/15/16",
              [(r["increment"]["det:crossesAttempted"], r["eventCrosses"]) for r in got]),
        exact("starts = キックオフ時ピッチ上",
              [(r["increment"]["starts"], int(r["onPitchAtKickoff"])) for r in got]),
        exact("starts+subs = ピッチに立ったか",
              [(r["increment"]["starts"] + r["increment"]["substituteAppearances"],
                int(r["firstDisplayTick"] is not None)) for r in got])]
    played = [r for r in got if r["increment"]["minutes"] > 0]
    minute_diffs = [dict(date=r["date"], player=r["player"],
                         seasonMinutes=r["increment"]["minutes"],
                         clockEstimate=r.get("clockMinutesEstimate"),
                         diff=round(r["increment"]["minutes"]
                                    - (r.get("clockMinutesEstimate") or 0), 2))
                    for r in played]
    out["checks"]["eventComparison"] = dict(
        playerMatches=len(got), playedPlayerMatches=len(played), exact=ev_checks,
        minutesWithin1=sum(1 for x in minute_diffs if abs(x["diff"]) <= 1),
        minutesN=len(minute_diffs),
        minutesOutliers=[x for x in minute_diffs if abs(x["diff"]) > 1],
        ratingByMinutes=sorted(
            (r["increment"]["minutes"], r["increment"]["appearances"],
             r["increment"]["ratingSumTimes10"]) for r in played),
        maxMinutesWithoutRating=max((r["increment"]["minutes"] for r in played
                                     if not r["increment"]["appearances"]), default=None),
        minMinutesWithRating=min((r["increment"]["minutes"] for r in played
                                  if r["increment"]["appearances"]), default=None))

    # ---- (3b) 今季シート記載（2029-10-24 浦和戦前スナップショット） ----
    m24 = {p["displayName"]: p for p in md["2029-10-24"]["players"]}
    def snap(name, slot, *keys):
        ss = ss_of(m24[name])
        return {k: val(ss, slot, k[4:], 1) if k.startswith("det:") else val(ss, slot, k)
                for k in keys}
    out["checks"]["sheetClaims20291024"] = dict(
        note="出典は own-team-sheet.md / teams/urawa-reds.md / "
             "matches/2029-10-24-urawa/scouting-script.md（いずれも浦和戦前の記載）",
        sasaiLeague=dict(claim="リーグ3得点1アシスト、クロス21本/4試合",
                         decoded=snap("Yua Sasai", "league", "goals", "assists", "starts",
                                      "substituteAppearances", "det:crossesAttempted")),
        tomoeTotal=dict(claim="今季8(2)試合2得点2アシスト",
                        decoded=snap("Moe Tomoe", "clubTotal", "starts",
                                     "substituteAppearances", "goals", "assists")),
        hamadaTotal=dict(claim="今季2(7)試合0得点1アシスト",
                         decoded=snap("Yurara Hamada", "clubTotal", "starts",
                                      "substituteAppearances", "goals", "assists")),
        viklundTotal=dict(claim="今季3得点4アシスト・平均7.46",
                          decoded=snap("Emma Viklund", "clubTotal", "goals", "assists",
                                       "ratingSumTimes10", "appearances", "starts",
                                       "substituteAppearances")),
        sakuraiTotal=dict(claim="今季出場5試合",
                          decoded=snap("Madoka Sakurai", "clubTotal", "starts",
                                       "substituteAppearances", "minutes")),
        takaradaAssists=dict(claim="2アシストはリーグ1＋カップ1",
                             league=snap("Saori Takarada", "league", "assists"),
                             cup=snap("Saori Takarada", "cup", "assists")),
        smothersLeague=dict(claim="リーグ3試合無得点",
                            decoded=snap("Abby Smothers", "league", "starts",
                                         "substituteAppearances", "goals")),
        penaLeague=dict(claim="Peñaがリーグ戦で先発するかは未確認（カップのみ起用）",
                        leagueSlot=ss_of(m24["Amaia Peña"]).get("league"),
                        cup=snap("Amaia Peña", "cup", "starts", "minutes")),
        itoAnomaly=dict(claim="Itoの4得点はリーグ1＋カップ3",
                        decoded="異常レコードで全枠空（照合不能）"))

    # ---- (3c) 試合スタッツ台帳（浦和戦の確認済み行とフレーム最終値） ----
    ledger = list(csv.DictReader(
        open(BASE / "data/2029-30/match-stats-ledger/match-stats.csv")))
    out["checks"]["matchStatsLedger"] = dict(
        urawaRow=[r for r in ledger if r["date"] == "2029-10-24"],
        note="台帳の詳細確認済みは浦和戦のみ。その行自体が出典『fmlens解析』なので、"
             "独立検算にはならず、フレーム最終値が台帳と同値であることの確認に限る。"
             "他試合はスコアのみ（詳細未確認）で、スコアは区間増分の得点・失点と照合済み")

    # 全選手の現在値（各選手の最後のスナップショット、時点つき）
    latest = {}
    for d, p in records:
        latest[p["playerId"]] = dict(
            date=d, player=p["displayName"], position=p["position"],
            anomaly=is_anomaly(p), seasonStats=ss_of(p))
    out["latestSnapshotByPlayer"] = latest

    dest = BASE / "fmlens-season-stats-check-2026-12-11.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out["checks"], ensure_ascii=False, indent=1)[:12000])
    print("\nwrote", dest)


if __name__ == "__main__":
    main()
