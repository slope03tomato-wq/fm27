#!/usr/bin/env python3
"""Q-1379: Build season match tables from Kobe Masa.fm via fmsave.
Table A: all WE-club first-team fixtures (league + cup league phase), season 2029-30,
         with team_match_stats joined for both sides.
Table B: Nojima first-team matches only, enriched with player_match_stats
         (scorers / starters / subs) and team stats for both sides.
Names are written exactly as stored in the save (UTF-8). Joins use uids/ids, never name matching.
"""
import fmsave, csv, sys
from collections import Counter, defaultdict

SAVE = '/home/hatch/workspace/fm-saves/Kobe-Masa.fm'
OUT = '/home/hatch/workspace/fm-saves/exports'

s = fmsave.open(SAVE)
fx = list(s.fixtures())
tm = list(s.team_match_stats())
pms = list(s.player_match_stats())

WE_KEYS = ['ベレーザ', 'INAC', 'ジェフ', 'ノジマ', '大宮', 'マイナビ', '広島', 'セレッソ', 'ちふれ', '長野', '浦和', '新潟']
def is_we(name): return name and any(k in name for k in WE_KEYS)
we_uids = set()
for f in fx:
    if is_we(f.home_club_name): we_uids.add(f.home_club_uid)
    if is_we(f.away_club_name): we_uids.add(f.away_club_uid)

def first_team(f):
    return (f.home_team_slot or 0) == 0 and (f.away_team_slot or 0) == 0

# --- diagnostics: Nojima first-team played per competition, season 2029-30 window
noj_uid = None
for f in fx:
    if 'ノジマ' in (f.home_club_name or ''): noj_uid = f.home_club_uid
    if 'ノジマ' in (f.away_club_name or ''): noj_uid = f.away_club_uid
print('NOJIMA UID:', noj_uid)
from datetime import date
SEASON_FROM = date(2029, 7, 1)
diag = Counter()
for f in fx:
    if f.home_club_uid == noj_uid or f.away_club_uid == noj_uid:
        if f.played and first_team(f) and f.date and f.date >= SEASON_FROM:
            diag[f.competition_id] += 1
print('NOJIMA first-team played by comp (2029-30 window):', dict(diag))
comp_counts = Counter()
for f in fx:
    if f.home_club_uid in we_uids and f.away_club_uid in we_uids and first_team(f) and f.date and f.date >= SEASON_FROM:
        comp_counts[(f.competition_id, f.played)] += 1
print('WE-vs-WE first-team fixtures by comp:', dict(comp_counts))

# competition labels, verified 2026-12-30 against fmsave league_tables():
# 7000 = WE League (Nojima 4th, 18 pts, exact match with recomputed fixtures)
# 7000 also hosts the Clasie Cup league-phase table as a second stage
# (Nojima 2nd, P6 W3 D2 L0, GF8 GA2, 14 pts) whose fixtures live under 7068.
# The 14 pts vs 3W+2D=11 means one drawn fixture was a penalty-shootout win
# worth 3 pts; the shootout result is not in the fixture record, so scores
# stay as drawn in these tables. 7233 = friendlies. 8104 = reserve-team
# competition (team_slot 1), out of scope for the first-team tables.
COMP_LABELS = {7000: 'WEリーグ', 7068: 'クラシエカップ', 7233: '親善試合'}
for cid, cnt in diag.items():
    if cid not in COMP_LABELS:
        COMP_LABELS[cid] = f'competition_{cid}'

# --- team_match_stats index: (date, competition_id, team_id) -> row
tm_idx = {}
for t in tm:
    tm_idx[(t.date, t.competition_id, t.team_id)] = t

TM_FIELDS = ['possession_percent', 'shots', 'shots_on_target', 'expected_goals',
             'non_penalty_expected_goals', 'passes_attempted', 'passes_completed',
             'progressive_passes', 'crosses_attempted', 'crosses_completed', 'corners',
             'final_third_passes', 'clear_cut_chances', 'fouls_made', 'yellow_cards',
             'red_cards', 'distance_km', 'tackles_attempted', 'tackles_completed',
             'headers_won', 'aerial_challenges_attempted', 'blocked_shots',
             'shots_outside_box', 'woodwork', 'offsides', 'ball_distribution_percent']

def tm_vals(row, prefix):
    if row is None:
        return {f'{prefix}_{k}': '' for k in TM_FIELDS}
    out = {}
    for k in TM_FIELDS:
        v = getattr(row, k, None)
        out[f'{prefix}_{k}'] = '' if v is None else (round(v, 3) if isinstance(v, float) else v)
    return out

# ============ Table A: all WE-vs-WE first-team fixtures (league + cup comps) ============
A_COMPS = {7000}
for cid, cnt in diag.items():
    if cnt >= 3 and cid != 7233:  # cup comp(s) Nojima first team plays; 7233 = friendlies
        A_COMPS.add(cid)
print('Table A competitions:', A_COMPS)

a_rows = []
for f in sorted(fx, key=lambda x: (x.date or date.min, x.kick_off_time or '')):
    if f.competition_id not in A_COMPS: continue
    if not (f.home_club_uid in we_uids and f.away_club_uid in we_uids): continue
    if not first_team(f): continue
    if not f.date or f.date < SEASON_FROM: continue
    row = {
        'date': f.date.isoformat(), 'competition': COMP_LABELS.get(f.competition_id, f.competition_id),
        'competition_id': f.competition_id, 'round': f.round or '', 'round_index': f.round_index if f.round_index is not None else '',
        'home_club': f.home_club_name, 'away_club': f.away_club_name,
        'home_goals': f.home_goals if f.played else '', 'away_goals': f.away_goals if f.played else '',
        'played': f.played, 'stadium': f.stadium_name or '',
        'kick_off': f.kick_off_time.isoformat() if f.kick_off_time else '',
    }
    h = tm_idx.get((f.date, f.competition_id, f.home_team_id))
    a = tm_idx.get((f.date, f.competition_id, f.away_team_id))
    row.update(tm_vals(h, 'home'))
    row.update(tm_vals(a, 'away'))
    row['team_stats_available'] = bool(h) and bool(a)
    a_rows.append(row)

fields_a = list(a_rows[0].keys())
with open(f'{OUT}/we-league-all-matches-2029-30.csv', 'w', newline='', encoding='utf-8') as fp:
    w = csv.DictWriter(fp, fieldnames=fields_a); w.writeheader(); w.writerows(a_rows)
print('Table A rows:', len(a_rows), 'with team stats:', sum(1 for r in a_rows if r['team_stats_available']))

# verification: recompute league table from fixtures (comp 7000, played)
pts = Counter(); gf = Counter(); ga = Counter(); played_c = Counter()
for f in fx:
    if f.competition_id == 7000 and f.played and first_team(f) and f.date and f.date >= SEASON_FROM:
        hn, an = f.home_club_short_name, f.away_club_short_name
        played_c[hn] += 1; played_c[an] += 1
        gf[hn] += f.home_goals; ga[hn] += f.away_goals
        gf[an] += f.away_goals; ga[an] += f.home_goals
        if f.home_goals > f.away_goals: pts[hn] += 3
        elif f.home_goals < f.away_goals: pts[an] += 3
        else: pts[hn] += 1; pts[an] += 1
print('LEAGUE RECOMPUTED (club: pts, played, GF, GA):')
for club in sorted(pts, key=lambda c: -pts[c]):
    print(' ', club, pts[club], played_c[club], gf[club], ga[club])

# ============ Table B: Nojima enriched ============
# player_match_stats index for Nojima players: (date, competition_id, opponent_club_uid) -> rows
noj_players = defaultdict(list)
for r in pms:
    if not r.has_stats: continue
    noj_players[(r.date, r.competition_id, r.opponent_club_uid)].append(r)
# Nojima player uids (from season stats, any row with Nojima club)
noj_puids = set()
for r in s.player_season_stats():
    if r.club_name and 'ノジマ' in r.club_name:
        noj_puids.add(r.player_uid)
print('Nojima player uids:', len(noj_puids))

b_rows = []
noj_fx = [f for f in fx if (f.home_club_uid == noj_uid or f.away_club_uid == noj_uid)
          and f.played and first_team(f) and f.date and f.date >= SEASON_FROM]
for f in sorted(noj_fx, key=lambda x: x.date):
    is_home = f.home_club_uid == noj_uid
    opp_uid = f.away_club_uid if is_home else f.home_club_uid
    opp_name = f.away_club_name if is_home else f.home_club_name
    gf_ = f.home_goals if is_home else f.away_goals
    ga_ = f.away_goals if is_home else f.home_goals
    res = 'W' if gf_ > ga_ else ('D' if gf_ == ga_ else 'L')
    prows = [r for r in noj_players.get((f.date, f.competition_id, opp_uid), []) if r.player_uid in noj_puids]
    scorers = []
    starters = []
    subs = []
    for r in prows:
        if r.goals:
            scorers.append(f"{r.player_name}×{r.goals}" if r.goals > 1 else r.player_name)
        pos = r.position
        if pos is not None:
            lab = getattr(pos, 'label', pos)
            pos = getattr(lab, 'name', str(lab))
        entry = f"{r.player_name}({pos or ''},{r.minutes if r.minutes is not None else ''}分,評価{r.rating if r.rating is not None else ''})"
        if r.entered_at_minute in (None, 0):
            starters.append(entry)
        else:
            subs.append(f"{r.player_name}({r.entered_at_minute}分〜,{r.minutes if r.minutes is not None else ''}分,評価{r.rating if r.rating is not None else ''})")
    row = {
        'date': f.date.isoformat(), 'competition': COMP_LABELS.get(f.competition_id, f.competition_id),
        'competition_id': f.competition_id, 'venue': 'H' if is_home else 'A',
        'opponent': opp_name, 'goals_for': gf_, 'goals_against': ga_, 'result': res,
        'stadium': f.stadium_name or '', 'kick_off': f.kick_off_time.isoformat() if f.kick_off_time else '',
        'scorers': '、'.join(scorers), 'starters': '、'.join(starters), 'substitutes': '、'.join(subs),
    }
    nt = tm_idx.get((f.date, f.competition_id, f.home_team_id if is_home else f.away_team_id))
    ot = tm_idx.get((f.date, f.competition_id, f.away_team_id if is_home else f.home_team_id))
    row.update(tm_vals(nt, 'nojima'))
    row.update(tm_vals(ot, 'opp'))
    row['team_stats_available'] = bool(nt) and bool(ot)
    b_rows.append(row)

# merge fmlens match-stats ledger (provenance: fmlens, may duplicate save columns by design)
LEDGER = '/home/hatch/workspace/goals/fm27-tactics-and-recruitment/files/data/2029-30/match-stats-ledger/match-stats.csv'
ledger_by_date = {}
try:
    with open(LEDGER, encoding='utf-8') as fp:
        for lr in csv.DictReader(fp):
            d = (lr.get('date') or '').strip()
            if d:
                ledger_by_date[d] = lr
except FileNotFoundError:
    print('ledger not found, skipping fmlens merge')
ledger_cols = []
if ledger_by_date:
    sample = next(iter(ledger_by_date.values()))
    ledger_cols = [k for k in sample.keys() if k not in ('date', 'competition', 'opponent', 'venue')]
for r in b_rows:
    lr = ledger_by_date.get(r['date'])
    for k in ledger_cols:
        r[f'fmlens_{k}'] = lr.get(k, '') if lr else ''
    r['fmlens_merged'] = bool(lr)

fields_b = list(b_rows[0].keys())
with open(f'{OUT}/nojima-matches-enriched-2029-30.csv', 'w', newline='', encoding='utf-8') as fp:
    w = csv.DictWriter(fp, fieldnames=fields_b); w.writeheader(); w.writerows(b_rows)
print('Table B rows:', len(b_rows))
for r in b_rows:
    print(' B:', r['date'], r['competition'], r['venue'], r['opponent'], r['goals_for'], '-', r['goals_against'], r['result'], '| scorers:', r['scorers'] or '-', '| stats:', r['team_stats_available'])
print('DONE')
