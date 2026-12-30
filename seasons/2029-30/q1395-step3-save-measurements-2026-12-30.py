#!/usr/bin/env python3
# Q-1395 Step 3 measurements from save-extract materials.
import csv, re, json
from statistics import mean, median

BASE = "/home/hatch/workspace/goals/fm27-tactics-and-recruitment/git-work/fm27-clone/seasons/2029-30"
ALL = f"{BASE}/data/save-extract/we-league-all-matches-2029-30.csv"
NOJ = f"{BASE}/data/save-extract/nojima-matches-enriched-2029-30.csv"
PLY = "/home/hatch/workspace/fm-saves/exports/we-total-player-stats-2029-30.csv"

CEREZO = "セレッソ大阪ヤンマーレディース"
OMIYA = "RB大宮アルディージャWOMEN"
NOJIMA = "ノジマステラ神奈川相模原"

rows = list(csv.DictReader(open(ALL)))
def f(x):
    return float(x) if x not in ("", None) else None

def team_rows(club):
    out = []
    for r in rows:
        if r["team_stats_available"] != "True":
            continue
        if r["home_club"] == club:
            out.append((r, "home"))
        elif r["away_club"] == club:
            out.append((r, "away"))
    return out

def tv(r, side, key):
    return f(r[f"{side}_{key}"])

# ---------- C-12 Cerezo ----------
print("=" * 20, "C-12 Cerezo (stats-available matches)")
cz = team_rows(CEREZO)
cz.sort(key=lambda t: t[0]["date"])
tot_xg = tot_sh = tot_g = 0.0
for r, s in cz:
    opp = r["away_club"] if s == "home" else r["home_club"]
    xg, sh, g = tv(r, s, "expected_goals"), tv(r, s, "shots"), tv(r, s, "goals" if False else "shots_on_target")
    goals = f(r["home_goals"] if s == "home" else r["away_goals"])
    print(f'{r["date"]} {r["competition"]} vs {opp} ({s}) xG={xg} shots={tv(r,s,"shots")} CCC={tv(r,s,"clear_cut_chances")} goals={goals}')
    tot_xg += xg; tot_sh += tv(r, s, "shots"); tot_g += goals
n = len(cz)
print(f"Cerezo n={n} xG total={tot_xg:.3f} xG/match={tot_xg/n:.3f} shots total={tot_sh:.0f} shots/match={tot_sh/n:.2f} goals={tot_g:.0f} goals/match={tot_g/n:.2f}")
for comp in ("WEリーグ", "クラシエカップ"):
    sub = [(r, s) for r, s in cz if r["competition"] == comp]
    if sub:
        sx = sum(tv(r, s, "expected_goals") for r, s in sub); ss = sum(tv(r, s, "shots") for r, s in sub)
        print(f"  {comp}: n={len(sub)} xG/match={sx/len(sub):.3f} shots/match={ss/len(sub):.2f}")
# vs Nojima only
vno = [(r, s) for r, s in cz if (r["home_club"] == NOJIMA or r["away_club"] == NOJIMA)]
print("vs Nojima matches in table:", [(r["date"], r["competition"]) for r, s in vno])

# ---------- C-20 Omiya crosses ----------
print("=" * 20, "C-20 Omiya crosses (FM definition)")
om = team_rows(OMIYA)
om.sort(key=lambda t: t[0]["date"])
ta = tc = 0
for r, s in om:
    opp = r["away_club"] if s == "home" else r["home_club"]
    a, c = tv(r, s, "crosses_attempted"), tv(r, s, "crosses_completed")
    ta += a; tc += c
    print(f'{r["date"]} {r["competition"]} vs {opp} ({s}) crosses {c:.0f}/{a:.0f} = {100*c/a:.1f}% goals={r["home_goals"] if s=="home" else r["away_goals"]}')
print(f"Omiya n={len(om)} crosses total {tc:.0f}/{ta:.0f} = {100*tc/ta:.1f}%")

# ---------- C-22 CCC=0 but scored ----------
print("=" * 20, "C-22 clear-cut chances = 0 but scored")
tm_total = 0; tm_hit = 0; hit_goals = 0; hit_list = []
for r in rows:
    if r["team_stats_available"] != "True":
        continue
    for s, club, gkey in (("home", r["home_club"], "home_goals"), ("away", r["away_club"], "away_goals")):
        tm_total += 1
        ccc = tv(r, s, "clear_cut_chances"); g = f(r[gkey])
        if ccc == 0 and g and g > 0:
            tm_hit += 1; hit_goals += g
            hit_list.append((r["date"], r["competition"], club, g, tv(r, s, "expected_goals")))
for h in hit_list:
    print(h)
print(f"team-matches with stats: {tm_total}; CCC=0 & goals>=1: {tm_hit} ({100*tm_hit/tm_total:.1f}%), goals in them: {hit_goals:.0f}")
# Omiya only
omh = [h for h in hit_list if h[2] == OMIYA]
print("Omiya among them:", omh)

# ---------- C-46 passes per possession ----------
print("=" * 20, "C-46 passes per possession point")
all_vals = []
noj_matches = []
for r in rows:
    if r["team_stats_available"] != "True":
        continue
    vals = {}
    for s in ("home", "away"):
        poss = tv(r, s, "possession_percent"); pa = tv(r, s, "passes_attempted")
        vals[s] = pa / poss
        all_vals.append((r["home_club"] if s == "home" else r["away_club"], vals[s]))
    if r["home_club"] == NOJIMA or r["away_club"] == NOJIMA:
        ns = "home" if r["home_club"] == NOJIMA else "away"
        os_ = "away" if ns == "home" else "home"
        opp = r["away_club"] if ns == "home" else r["home_club"]
        noj_matches.append((r["date"], r["competition"], opp, vals[ns], vals[os_]))
below = sum(1 for d in noj_matches if d[3] < d[4])
for d in noj_matches:
    print(f"{d[0]} {d[1]} vs {d[2]}: Nojima {d[3]:.2f} vs opp {d[4]:.2f} {'BELOW' if d[3]<d[4] else ''}")
nv = [d[3] for d in noj_matches]; ov = [d[4] for d in noj_matches]
print(f"Nojima matches n={len(noj_matches)} below-opp={below}; Nojima mean={mean(nv):.2f} opp mean={mean(ov):.2f}")
vals_only = sorted(v for _, v in all_vals)
print(f"League team-matches n={len(vals_only)} median={median(vals_only):.2f} mean={mean(vals_only):.2f} min={vals_only[0]:.2f} max={vals_only[-1]:.2f}")
team_avg = {}
for club, v in all_vals:
    team_avg.setdefault(club, []).append(v)
ranked = sorted(((mean(v), c, len(v)) for c, v in team_avg.items()), reverse=True)
for i, (m, c, cnt) in enumerate(ranked, 1):
    print(f"  {i}. {c}: {m:.2f} (n={cnt})")

# ---------- Nojima enriched parsing ----------
print("=" * 20, "Enriched table parsing (C-17, T-02, T-17)")
nrows = list(csv.DictReader(open(NOJ)))
def parse_players(text, kind):
    out = {}
    if not text:
        return out
    for part in text.split("、"):
        m = re.match(r"^(.+?)\((.*)\)$", part.strip())
        if not m:
            continue
        name, inside = m.group(1).strip(), m.group(2)
        if kind == "start":
            mm = re.search(r"(\d+)分", inside)
            if mm: out[name] = int(mm.group(1))
        else:
            mm = re.search(r"(\d+)分〜,(\d+)分", inside)
            if mm: out[name] = int(mm.group(2))
    return out

def parse_scorers(text):
    out = []
    if not text:
        return out
    for part in text.split("、"):
        part = part.strip()
        m = re.match(r"^(.+?)×(\d+)$", part)
        if m:
            out += [m.group(1).strip()] * int(m.group(2))
        elif part:
            out.append(part)
    return out

# C-17 goals starter/sub
tot_g = st_g = sub_g = unknown_g = 0
matches_with_scorers = 0
detail = []
for r in nrows:
    sc = parse_scorers(r["scorers"])
    if not sc:
        continue
    matches_with_scorers += 1
    starters = parse_players(r["starters"], "start")
    subs = parse_players(r["substitutes"], "sub")
    s_cnt = sum(1 for p in sc if p in starters)
    b_cnt = sum(1 for p in sc if p in subs)
    u_cnt = len(sc) - s_cnt - b_cnt
    detail.append((r["date"], r["competition"], r["opponent"], len(sc), s_cnt, b_cnt, u_cnt, int(r["goals_for"])))
    tot_g += len(sc); st_g += s_cnt; sub_g += b_cnt; unknown_g += u_cnt
for d in detail:
    flag = "" if d[3] == d[7] else f"  <-- scorers {d[3]} vs goals_for {d[7]}"
    print(d, flag)
print(f"C-17: matches with scorer records={matches_with_scorers}/21; classified goals={tot_g} (starters {st_g}, subs {sub_g}, unknown {unknown_g}); sum goals_for over those matches={sum(d[7] for d in detail)}")

# T-02 / T-17 absence (official matches only: league + cup)
print("-" * 10, "absence per official match (match length = max minutes in that match)")
for target in ("Yua Sasai", "Yuna Hazekawa"):
    tot_abs = 0; played_matches = 0
    print(f"## {target}")
    for r in nrows:
        if r["competition"] == "親善試合":
            continue
        starters = parse_players(r["starters"], "start")
        subs = parse_players(r["substitutes"], "sub")
        everyone = {**starters, **subs}
        mlen = max(everyone.values()) if everyone else 0
        mins = everyone.get(target, 0)
        absence = mlen - mins
        tot_abs += absence
        if mins > 0: played_matches += 1
        print(f'  {r["date"]} {r["competition"]} vs {r["opponent"]}: matchlen={mlen} played={mins} absence={absence}')
    print(f"  TOTAL absence (official, enriched-table basis) = {tot_abs} min over 16 matches; appeared in {played_matches}")

# ---------- Player stats T-18 / T-19 ----------
print("=" * 20, "Player stats")
prows = list(csv.DictReader(open(PLY)))
for name in ("Mayu Otake", "Aki Kiryu"):
    hit = [p for p in prows if p["player_name"] == name]
    for p in hit:
        print(name, p["club_name"], "total_minutes=", p["total_minutes"], "appearances=", p["total_appearances"],
              "starts=", p["starts"], "sub_apps=", p["substitute_appearances"], "shots=", p["shots"], "goals=", p["goals"],
              "kinds=", p["kinds_included"])
