#!/usr/bin/env python3
"""ボロノイ第4弾集計: スコア状態別（リード/同点/ビハインド）の支配面積と局面別シェア、
および相手側の鏡像集計（Q-196 / Q-201 共用）。

使い方: python3 voronoi_fourth.py <replay.json> <out.json>
サンプリング・座標系・局面定義は voronoi_stats.py / voronoi_deep.py と同一
（4フレームごと=1秒サンプリング、保持表示の切り替わりから7秒以内=
トランジション。既存未解決項目の分母とは混ぜない別レイヤー）。

追加する切り口:
- スコア状態（ノジマ視点で lead/tied/trail）× 局面粗分類（poss=自保持 /
  opp=相手保持 / trans=トランジション）のセルごとに、ノジマ面積シェア・
  相手面積シェア（=100−ノジマ、ピッチ全面積で割るため厳密に相補）・
  両チームの広がり（GK除く外野の幅×縦）・サンプル数を出す。
- スコア状態のみ／局面のみの周辺集計も同定義で出す。
- 相手の識別子（相手チーム名）を meta から記録し、鏡像集計（Q-201）が
  相手ごとに切り分けられるようにする。
面積は空間の広さであって良し悪しではなく、面積から因果は扱わない。
スコア状態は事後の層別である（状態はプレーの結果でもあるため、
状態→形の因果は主張しない）。
"""
import json, sys
import numpy as np
from scipy.spatial import Voronoi
from voronoi_stats import clip_poly, poly_area

STATES = ['lead', 'tied', 'trail']
COARSE = ['poss', 'opp', 'trans']

def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    meta, players, fr = d['meta'], d['players'], d['frames']
    L, W = meta['halfL'], meta['halfW']
    focus = meta['focusSide']
    focus_poss = 0 if focus == 'home' else 1
    focus_home = (focus == 'home')
    opp_name = meta['away'] if focus_home else meta['home']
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
    COARSE_OF = {0: 'poss', 1: 'opp', 2: 'trans'}
    # 集計器: key -> [focus_area, total_area, samples, f_w, f_l, o_w, o_l]
    cells = {}
    def add(key, fa, ta, fw, fl, ow, ol):
        e = cells.setdefault(key, [0.0, 0.0, 0, 0.0, 0.0, 0.0, 0.0])
        e[0] += fa; e[1] += ta; e[2] += 1
        e[3] += fw; e[4] += fl; e[5] += ow; e[6] += ol
    ns = 0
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
        fa = float(areas[fmask].sum()); ta = float(areas.sum())
        idxa = np.array(idx)
        fp = pts[fmask]; op = pts[~fmask]
        fof = fp[[not players[j]['isGK'] for j in idxa[fmask]]]
        oof = op[[not players[j]['isGK'] for j in idxa[~fmask]]]
        fw = float(fof[:, 1].max() - fof[:, 1].min()); fl = float(fof[:, 0].max() - fof[:, 0].min())
        ow = float(oof[:, 1].max() - oof[:, 1].min()); ol = float(oof[:, 0].max() - oof[:, 0].min())
        sc = fr['score'][i]
        fg, ag = (sc[0], sc[1]) if focus_home else (sc[1], sc[0])
        state = 'lead' if fg > ag else ('trail' if fg < ag else 'tied')
        coarse = COARSE_OF[ph]
        add((state, coarse), fa, ta, fw, fl, ow, ol)
        add((state, 'all'), fa, ta, fw, fl, ow, ol)
        add(('all', coarse), fa, ta, fw, fl, ow, ol)
        add(('all', 'all'), fa, ta, fw, fl, ow, ol)
        ns += 1
    def emit(key):
        fa, ta, c, fw, fl, ow, ol = cells[key]
        return {
            'focus_share_pct': round(fa / ta * 100, 1),
            'opp_share_pct': round((ta - fa) / ta * 100, 1),
            'samples': c,
            'focus_width_m': round(fw / c, 1), 'focus_length_m': round(fl / c, 1),
            'opp_width_m': round(ow / c, 1), 'opp_length_m': round(ol / c, 1),
            '_focus_area': fa, '_total_area': ta,
            '_f_w': fw, '_f_l': fl, '_o_w': ow, '_o_l': ol,
        }
    res = {
        'file': meta['file'], 'date': meta['date'],
        'match': f"{meta['home']} {meta['homeGoals']}-{meta['awayGoals']} {meta['away']}",
        'opponent': opp_name, 'focus_side': focus,
        'samples_total': ns,
        'score_x_phase': {f"{s}_{c}": emit((s, c)) for s in STATES for c in COARSE if (s, c) in cells},
        'score_only': {s: emit((s, 'all')) for s in STATES if (s, 'all') in cells},
        'phase_only': {c: emit(('all', c)) for c in COARSE if ('all', c) in cells},
        'overall': emit(('all', 'all')),
    }
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out, 'samples', ns, 'opp', opp_name)

if __name__ == '__main__':
    main()
