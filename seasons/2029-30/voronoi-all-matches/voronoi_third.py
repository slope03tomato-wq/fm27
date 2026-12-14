#!/usr/bin/env python3
"""ボロノイ第3弾集計: 時間帯別・交代前後の支配面積の変化。

使い方: python3 voronoi_third.py <replay.json> <out.json>
サンプリング・座標系・局面定義は voronoi_stats.py / voronoi_deep.py と同一
（4フレームごと=1秒サンプリング、保持表示の切り替わりから7秒以内=
トランジション。既存未解決項目の分母とは混ぜない別レイヤー）。
追加する切り口:
- 時間帯別: 試合時計（frames.dt / 240 = 分。dtはtick=1/4秒で、第2ピリオド
  開始時に45分へ戻る仕様のため dt そのものが試合時計になる）を
  0-15 / 15-30 / 30-45 / 45-60 / 60-75 / 75-90 / 90分超 の7帯に割り、
  チーム面積シェア（全体＋局面別）・広がり・選手別面積を出す。
  90分制の時計表現のみを使い、ピリオドの呼び名では帯を表さない。
- 交代前後: ノジマ側の選手交代（サンプリング点での idx 集合の変化）を
  イベントとし、交代の前後それぞれ最大600サンプル（約10分相当）の窓で
  チームシェア（全体＋局面別）・広がり、交代アウト選手の窓前面積と
  交代イン選手の窓後面積（枠ペア）、継続出場選手の前後変化を出す。
  ペア付けは (1) ポジショングループ（GK/DF/MF/FW）の一致を優先し、
  (2) アウト選手の窓前平均位置とイン選手の窓後平均位置の近さで決める。
面積は空間の広さであって良し悪しではなく、面積から疲労への因果は扱わない。
"""
import json, sys
import numpy as np
from scipy.spatial import Voronoi
from voronoi_stats import clip_poly, poly_area

BANDS = [(0, 15), (15, 30), (30, 45), (45, 60), (60, 75), (75, 90), (90, 10**9)]
BAND_LABELS = ['0-15', '15-30', '30-45', '45-60', '60-75', '75-90', '90+']
WIN = 600  # 交代前後の窓（サンプル数。約10分相当）

def band_of(minute):
    for i, (lo, hi) in enumerate(BANDS):
        if lo <= minute < hi:
            return i
    return len(BANDS) - 1

def pos_group(pos):
    if pos == 'GK':
        return 'GK'
    if pos == 'DM' or pos.startswith('M') or pos.startswith('AM'):
        return 'MF'
    if pos.startswith('D') or pos.startswith('WB'):
        return 'DF'
    if pos.startswith('ST') or pos in ('SS',):
        return 'FW'
    return 'MF'

def short(name):
    return name.split()[-1]

def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    meta, players, fr = d['meta'], d['players'], d['frames']
    L, W = meta['halfL'], meta['halfW']
    focus = meta['focusSide']
    focus_poss = 0 if focus == 'home' else 1
    n = len(fr['dt'])
    # 局面ラベル: 0=自保持 1=相手保持 2=トランジション（voronoi_stats.pyと同一）
    phase = np.full(n, -1, dtype=int)
    last_change = -10**9; last_known = -1
    for i in range(n):
        p = fr['poss'][i]
        if p in (0, 1):
            if last_known != -1 and p != last_known:
                last_change = fr['dt'][i]
            last_known = p
        if last_known == -1:
            phase[i] = -1
        elif fr['dt'][i] - last_change <= 7 * 4:
            phase[i] = 2
        else:
            phase[i] = 0 if last_known == focus_poss else 1
    # サンプル単位の明細（第1弾・第2弾と同じサンプル点）
    S = []  # dict: minute, phase, share, width, length, areas{name:area}, pos{name:(s,lat)}, focus_idx frozenset
    for i in range(0, n, 4):
        ph = int(phase[i])
        if ph == -1:
            continue
        idx = fr['idx'][i]; pos = fr['pos'][i]
        if len(idx) < 20:
            continue
        dirc = meta['dirP1'] if fr['per'][i] == 1 else -meta['dirP1']
        pts = np.array([[p[1] * dirc / 100.0, -p[0] * dirc / 100.0] for p in pos])
        far = np.array([[1000, 1000], [1000, -1000], [-1000, 1000], [-1000, -1000],
                        [0, 1000], [0, -1000], [1000, 0], [-1000, 0]])
        vor = Voronoi(np.vstack([pts, far]))
        areas = np.zeros(len(idx))
        for k, reg_i in enumerate(vor.point_region[:len(idx)]):
            reg = vor.regions[reg_i]
            poly = clip_poly([list(vor.vertices[v]) for v in reg], L, W)
            areas[k] = poly_area(poly)
        fmask = np.array([players[j]['team'] == focus for j in idx])
        areas_d = {}; pos_d = {}
        for k, j in enumerate(idx):
            if players[j]['team'] != focus:
                continue
            nm = short(players[j]['name'])
            areas_d[nm] = float(areas[k]); pos_d[nm] = (float(pts[k][0]), float(pts[k][1]))
        fp = pts[fmask]
        ofp = fp[[not players[j]['isGK'] for j in np.array(idx)[fmask]]]
        S.append({
            'minute': fr['dt'][i] / 240.0, 'phase': ph,
            'share': float(areas[fmask].sum() / areas.sum() * 100),
            'width': float(ofp[:, 1].max() - ofp[:, 1].min()),
            'length': float(ofp[:, 0].max() - ofp[:, 0].min()),
            'areas': areas_d, 'pos': pos_d,
            'fset': frozenset(areas_d.keys()),
        })
    ns = len(S)
    # ---- (a) 時間帯別 ----
    tb = {}
    for b, lab in enumerate(BAND_LABELS):
        sel = [s for s in S if band_of(s['minute']) == b]
        if not sel:
            continue
        e = {'samples': len(sel),
             'share_pct': round(float(np.mean([s['share'] for s in sel])), 1),
             'width_m': round(float(np.mean([s['width'] for s in sel])), 1),
             'length_m': round(float(np.mean([s['length'] for s in sel])), 1),
             'share_by_phase': {}}
        for p in range(3):
            sp = [s['share'] for s in sel if s['phase'] == p]
            if sp:
                e['share_by_phase'][str(p)] = {'share_pct': round(float(np.mean(sp)), 1), 'samples': len(sp)}
        tb[lab] = e
    # 選手×時間帯（全体面積）
    pb = {}
    names = sorted({nm for s in S for nm in s['areas']})
    for nm in names:
        row = {}
        for b, lab in enumerate(BAND_LABELS):
            vals = [s['areas'][nm] for s in S if band_of(s['minute']) == b and nm in s['areas']]
            if vals:
                row[lab] = {'mean_area_m2': round(float(np.mean(vals)), 1), 'samples': len(vals)}
        if row:
            pb[nm] = row
    # ---- (b) 交代前後 ----
    name2pos = {}
    for p in players:
        if p['team'] == focus:
            name2pos[short(p['name'])] = p['position']
    events = []
    prev = S[0]['fset'] if S else frozenset()
    for si in range(1, ns):
        cur = S[si]['fset']
        if cur != prev:
            out_n = sorted(prev - cur); in_n = sorted(cur - prev)
            if out_n:  # ノジマ側の交代が含まれる変化点のみイベントにする
                pre = S[max(0, si - WIN):si]; post = S[si:si + WIN]
                def agg(win):
                    if not win:
                        return None
                    e = {'samples': len(win),
                         'share_pct': round(float(np.mean([s['share'] for s in win])), 1),
                         'width_m': round(float(np.mean([s['width'] for s in win])), 1),
                         'length_m': round(float(np.mean([s['length'] for s in win])), 1),
                         'share_by_phase': {}}
                    for p in range(3):
                        sp = [s['share'] for s in win if s['phase'] == p]
                        if sp:
                            e['share_by_phase'][str(p)] = {'share_pct': round(float(np.mean(sp)), 1), 'samples': len(sp)}
                    return e
                def pmean(win, nm, p=None):
                    vals = [s['areas'][nm] for s in win if nm in s['areas'] and (p is None or s['phase'] == p)]
                    return (round(float(np.mean(vals)), 1), len(vals)) if vals else (None, 0)
                def meanpos(win, nm):
                    pts = [s['pos'][nm] for s in win if nm in s['pos']]
                    return np.mean(pts, axis=0) if pts else None
                # ペア付け: グループ一致優先→平均位置の近さで貪欲に
                pairs = []
                rem_in = list(in_n)
                for o in out_n:
                    if not rem_in:
                        break
                    og = pos_group(name2pos.get(o, ''))
                    cand = [x for x in rem_in if pos_group(name2pos.get(x, '')) == og] or list(rem_in)
                    op = meanpos(pre, o)
                    def dist(x):
                        ip = meanpos(post, x)
                        return float(np.linalg.norm(op - ip)) if (op is not None and ip is not None) else 1e9
                    best = min(cand, key=dist)
                    rem_in.remove(best)
                    pa_pre = {str(p): pmean(pre, o, p) for p in range(3)}
                    pa_post = {str(p): pmean(post, best, p) for p in range(3)}
                    pairs.append({
                        'out': o, 'in': best,
                        'out_pos': name2pos.get(o), 'in_pos': name2pos.get(best),
                        'pair_dist_m': round(dist(best), 1),
                        'out_area_pre': {'all': pmean(pre, o),
                                         **{p: v for p, v in pa_pre.items()}},
                        'in_area_post': {'all': pmean(post, best),
                                         **{p: v for p, v in pa_post.items()}},
                    })
                # 継続出場選手（前後両方の窓にいる選手）の面積変化
                cont = {}
                for nm in sorted(prev & cur):
                    a_pre = pmean(pre, nm); a_post = pmean(post, nm)
                    if a_pre[0] is not None and a_post[0] is not None:
                        cont[nm] = {'pre_m2': a_pre[0], 'pre_samples': a_pre[1],
                                    'post_m2': a_post[0], 'post_samples': a_post[1]}
                events.append({
                    'sample_index': si, 'minute': round(S[si]['minute'], 1),
                    'out': out_n, 'in': in_n,
                    'team_pre': agg(pre), 'team_post': agg(post),
                    'pairs': pairs, 'continuing': cont,
                })
            prev = cur
    res = {
        'file': meta['file'], 'date': meta['date'],
        'match': f"{meta['home']} {meta['homeGoals']}-{meta['awayGoals']} {meta['away']}",
        'samples_total': ns,
        'window_samples': WIN,
        'time_bands': tb,
        'player_bands': pb,
        'sub_events': events,
    }
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out, 'samples', ns, 'sub_events', len(events))

if __name__ == '__main__':
    main()
