#!/usr/bin/env python3
"""Q-1406 PoC: fmlensリプレイからイベント（パス・キャリー・保持区間）を導出し、
FM27未集計の高度項目が集計できるか実証する。対象はINAC戦（2029-11-21）。"""
import json, sys
import numpy as np

FPS = 4.0
src = sys.argv[1]
d = json.load(open(src))
meta, players, fr = d['meta'], d['players'], d['frames']
L, W = meta['halfL'], meta['halfW']
focus = meta['focusSide']
n = len(fr['dt'])
poss = np.array(fr['poss']); holder = np.array(fr['holder']); per = np.array(fr['per'])
idxs = fr['idx']
team_of = {i: p['team'] for i, p in enumerate(players)}
gk_of = {i: bool(p.get('isGK')) for i, p in enumerate(players)}

POS = np.full((n, 22, 2), np.nan); PID = np.full((n, 22), -1, dtype=int)
BALL = np.full((n, 2), np.nan)
for i in range(n):
    idx = idxs[i]
    if len(idx) < 20: continue
    dirc = meta['dirP1'] if per[i] == 1 else -meta['dirP1']
    raw = np.array(fr['pos'][i], dtype=float)
    POS[i, :len(idx), 0] = raw[:len(idx), 1] * dirc / 100.0
    POS[i, :len(idx), 1] = -raw[:len(idx), 0] * dirc / 100.0
    PID[i, :len(idx)] = idx[:len(idx)]
    b = fr['ball'][i]
    BALL[i] = [b[1] * dirc / 100.0, -b[0] * dirc / 100.0]
holder_pid = np.full(n, -1, dtype=int)
if set(np.unique(holder).tolist()) <= set(range(-1, 22)):
    for i in range(n):
        if 0 <= holder[i] < 22: holder_pid[i] = PID[i, holder[i]]
else:
    holder_pid = holder.copy()

def team_poss(t): return 'home' if t == 0 else ('away' if t == 1 else None)

# 保持区間（チーム単位）
segs = []
i = 0
while i < n:
    t = team_poss(poss[i])
    if t is None: i += 1; continue
    j = i
    while j + 1 < n and poss[j+1] == poss[i]: j += 1
    segs.append((i, j, t)); i = j + 1

# ホルダー区間
holds = []
i = 0
while i < n:
    h = holder_pid[i]
    if h < 0: i += 1; continue
    j = i
    while j + 1 < n and holder_pid[j+1] == h: j += 1
    holds.append((i, j, h)); i = j + 1

def atk_xy(team, p):
    """攻撃方向座標: ax=+L が相手ゴール、dist=ゴール中心までの直線距離"""
    d = 1.0 if team == focus else -1.0
    ax, y = p[0] * d, p[1] * d
    return ax, y, np.hypot(L - ax, y)

passes = []   # (team, start_xy, end_xy)
carries = []  # (team, start_xy, end_xy)
for k in range(len(holds) - 1):
    a0, a1, ha = holds[k]; b0, b1, hb = holds[k + 1]
    ta, tb = team_of.get(ha), team_of.get(hb)
    pa = BALL[a1]; pb = BALL[b0]
    if np.isnan(pa).any() or np.isnan(pb).any(): continue
    if ta is not None and ta == tb and ha != hb:
        passes.append((ta, pa, pb))
for (a0, a1, h) in holds:
    t = team_of.get(h)
    if t is None or gk_of.get(h): continue
    pa, pb = BALL[a0], BALL[a1]
    if np.isnan(pa).any() or np.isnan(pb).any(): continue
    if a1 - a0 >= 2: carries.append((t, pa, pb))

def in_box(team, p):
    ax, y, _ = atk_xy(team, p)
    return ax >= L - 16.5 and abs(y) <= 20.16

for team in ('home', 'away'):
    label = 'ノジマ' if team == focus else '相手'
    ps = [p for p in passes if p[0] == team]
    into_box = sum(1 for _, s, e in ps if in_box(team, e))
    prog = 0
    for _, s, e in ps:
        sax, _, sd = atk_xy(team, s); eax, _, ed = atk_xy(team, e)
        if sax < -0.2 * L: continue
        if sd - ed >= 9.15 or in_box(team, e): prog += 1
    pc = 0
    for _, s, e in carries:
        if carries and False: pass
        sax, _, sd = atk_xy(team, s); eax, _, ed = atk_xy(team, e)
        if eax < 0: continue
        if sd - ed >= 9.15: pc += 1
    ft = sum(1 for _, s, e in ps if atk_xy(team, e)[0] >= L / 3)
    ht = 0
    prev_end = -1
    for (s0, s1, t) in segs:
        if t != team: continue
        hp = holder_pid[s0]
        if hp < 0: continue
        ax, _, _ = atk_xy(team, BALL[s0])
        if ax >= L - 40: ht += 1
    print(f"{label}: 完成パス {len(ps)} | ボックスへのパス {into_box} | プログレッシブパス(近似) {prog} | プログレッシブキャリー(近似) {pc} | 自陣最終3分の1到達パス {ft} | ハイターンノーバー(40m以内奪取) {ht}")

ft_h = sum(1 for _, s, e in passes if _ == 'home' and atk_xy('home', e)[0] >= L / 3)
ft_a = sum(1 for _, s, e in passes if _ == 'away' and atk_xy('away', e)[0] >= L / 3)
if ft_h + ft_a:
    fh = 'ノジマ' if focus == 'home' else '相手'
    print(f"フィールドティルト: {fh} {ft_h/(ft_h+ft_a)*100:.1f}% / もう一方 {ft_a/(ft_h+ft_a)*100:.1f}%")
