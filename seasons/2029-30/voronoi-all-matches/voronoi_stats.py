#!/usr/bin/env python3
"""再生JSONからボロノイ面積を集計する（映像と同じ幾何計算）。

使い方: python3 voronoi_stats.py <replay.json> <out.json>
サンプリング: 4フレームごと（=1秒）。局面は保持表示 poss の切り替わりを
起点に、切り替わりから7秒以内をトランジションとする（見た目の判定と
同じ窓。集計の定義15秒とは別レイヤーで、既存項目の分母とは混ぜない）。
座標は focus チーム（ノジマ）基準に統一: s = 縦方向（+が相手ゴール側）,
lat = 横方向。ボロノイセルはピッチ矩形で切り取る。
"""
import json, sys
import numpy as np
from scipy.spatial import Voronoi

def clip_poly(poly, L, W):
    # Sutherland-Hodgman で矩形 [-L,L]x[-W,W] に切り取る
    def clip(poly, axis, val, keep_below):
        if not poly: return poly
        out = []
        n = len(poly)
        for i in range(n):
            cur, prv = poly[i], poly[i-1]
            cc = cur[axis] <= val if keep_below else cur[axis] >= val
            pc = prv[axis] <= val if keep_below else prv[axis] >= val
            if cc != pc:
                t = (val - prv[axis]) / (cur[axis] - prv[axis])
                out.append([prv[0] + t*(cur[0]-prv[0]), prv[1] + t*(cur[1]-prv[1])])
            if cc: out.append(list(cur))
        return out
    for axis, val, kb in [(0, L, True), (0, -L, False), (1, W, True), (1, -W, False)]:
        poly = clip(poly, axis, val, kb)
    return poly

def poly_area(poly):
    if len(poly) < 3: return 0.0
    p = np.array(poly)
    return abs(np.dot(p[:,0], np.roll(p[:,1],1)) - np.dot(p[:,1], np.roll(p[:,0],1))) / 2

def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    meta, players, fr = d['meta'], d['players'], d['frames']
    L, W = meta['halfL'], meta['halfW']
    focus = meta['focusSide']  # 'home' or 'away'
    focus_poss = 0 if focus == 'home' else 1
    n = len(fr['dt'])
    # 局面ラベル: 0=自保持 1=相手保持 2=トランジション
    phase = np.full(n, -1, dtype=int)
    last_change = -10**9; last_known = -1
    for i in range(n):
        p = fr['poss'][i]
        if p in (0,1):
            if last_known != -1 and p != last_known:
                last_change = fr['dt'][i]
            last_known = p
        if last_known == -1:
            phase[i] = -1
        elif fr['dt'][i] - last_change <= 7*4:  # 7秒 = 28tick
            phase[i] = 2
        else:
            phase[i] = 0 if last_known == focus_poss else 1
    agg = {}   # (phase, third) -> [focus_area_sum, total, count]
    parea = {} # player idx -> [area_sum_by_phase(3), count_by_phase(3)]
    spread = {} # phase -> [width_sum, length_sum, count] focus outfield
    for i in range(0, n, 4):
        ph = phase[i]
        if ph == -1: continue
        idx = fr['idx'][i]; pos = fr['pos'][i]
        if len(idx) < 20: continue
        dirc = meta['dirP1'] if fr['per'][i] == 1 else -meta['dirP1']
        pts = np.array([[p[1]*dirc/100.0, -p[0]*dirc/100.0] for p in pos])  # (s, lat) m
        far = np.array([[1000,1000],[1000,-1000],[-1000,1000],[-1000,-1000],[0,1000],[0,-1000],[1000,0],[-1000,0]])
        vor = Voronoi(np.vstack([pts, far]))
        areas = np.zeros(len(idx))
        for k, reg_i in enumerate(vor.point_region[:len(idx)]):
            reg = vor.regions[reg_i]
            poly = clip_poly([list(vor.vertices[v]) for v in reg], L, W)
            areas[k] = poly_area(poly)
        ball_s = fr['ball'][i][1]*dirc/100.0
        third = 0 if ball_s < -L/3 else (1 if ball_s <= L/3 else 2)
        fmask = np.array([players[j]['team'] == focus for j in idx])
        key = (ph, third)
        a = agg.setdefault(key, [0.0, 0.0, 0])
        a[0] += areas[fmask].sum(); a[1] += areas.sum(); a[2] += 1
        for k, j in enumerate(idx):
            if players[j]['team'] != focus: continue
            e = parea.setdefault(j, [[0.0]*3, [0]*3])
            e[0][ph] += areas[k]; e[1][ph] += 1
        fp = pts[fmask]
        ofp = fp[[not players[j]['isGK'] for j in np.array(idx)[fmask]]]
        s = spread.setdefault(ph, [0.0, 0.0, 0])
        s[0] += ofp[:,1].max()-ofp[:,1].min(); s[1] += ofp[:,0].max()-ofp[:,0].min(); s[2] += 1
    res = {
        'file': meta['file'], 'date': meta['date'],
        'match': f"{meta['home']} {meta['homeGoals']}-{meta['awayGoals']} {meta['away']}",
        'pitch_area_m2': round(4*L*W, 1),
        'team_share': {f"phase{p}_third{t}": {'focus_share_pct': round(v[0]/v[1]*100,1), 'samples': v[2]}
                       for (p,t), v in sorted(agg.items())},
        'phase_share': {},
        'players': {}, 'spread_m': {}
    }
    for p in range(3):
        tot_f = sum(v[0] for (pp,t),v in agg.items() if pp==p)
        tot_a = sum(v[1] for (pp,t),v in agg.items() if pp==p)
        if tot_a: res['phase_share'][str(p)] = round(tot_f/tot_a*100,1)
    for j, (sums, cnts) in sorted(parea.items()):
        res['players'][players[j]['name']] = {
            'pos': players[j]['position'], 'isGK': players[j]['isGK'],
            'mean_area_by_phase': [round(sums[p]/cnts[p],1) if cnts[p] else None for p in range(3)],
            'samples': cnts}
    for p, (wsum, lsum, c) in spread.items():
        res['spread_m'][str(p)] = {'width': round(wsum/c,1), 'length': round(lsum/c,1), 'samples': c}
    json.dump(res, open(out,'w'), ensure_ascii=False, indent=1)
    print('wrote', out)

if __name__ == '__main__':
    main()
