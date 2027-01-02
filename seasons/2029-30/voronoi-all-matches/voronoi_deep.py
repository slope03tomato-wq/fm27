#!/usr/bin/env python3
"""ボロノイ第2弾集計: トランジション方向別・局面経過時間別・スコア状態別。

使い方: python3 voronoi_deep.py <replay.json> <out.json>
サンプリングは voronoi_stats.py と同じ1秒ごと・同じ座標系・同じ局面定義
（保持切り替わりから7秒以内＝トランジション）。ここでは追加で:
- トランジションを「奪回直後（自チームが取り返した）」「喪失直後」に分ける
- 確立局面を経過時間で 7-15秒 / 15-30秒 / 30秒超 に分ける
- スコア状態（リード/同点/ビハインド）別のシェア
- 奪回/喪失直後のチームの広がり（幅・縦）の推移
を出す。既存未解決項目の分母とは混ぜない別レイヤー。
"""
import json, sys
import numpy as np
from scipy.spatial import Voronoi
from voronoi_stats import clip_poly, poly_area

def bucket(dt_since_change, poss_is_focus, direction):
    # direction: 'regain' (focus gained), 'loss' (focus lost), None
    if dt_since_change <= 7:
        return 'trans_regain' if direction == 'regain' else 'trans_loss'
    base = 'poss' if poss_is_focus else 'opp'
    if dt_since_change <= 15: return base + '_7_15'
    if dt_since_change <= 30: return base + '_15_30'
    return base + '_30plus'

def main():
    src, out = sys.argv[1], sys.argv[2]
    d = json.load(open(src))
    meta, players, fr = d['meta'], d['players'], d['frames']
    L, W = meta['halfL'], meta['halfW']
    focus = meta['focusSide']
    focus_poss = 0 if focus == 'home' else 1
    focus_home = (focus == 'home')
    n = len(fr['dt'])
    # 局面メタ: 各フレームの (保持が自チームか, 切替からの秒, 切替方向)
    info = [None]*n
    last_change_t = None; last_known = -1; direction = None
    for i in range(n):
        p = fr['poss'][i]
        if p in (0, 1):
            if last_known != -1 and p != last_known:
                last_change_t = fr['dt'][i]
                direction = 'regain' if p == focus_poss else 'loss'
            last_known = p
        if last_known == -1:
            info[i] = None
        else:
            since = (fr['dt'][i] - last_change_t)/4.0 if last_change_t is not None else 999.0
            info[i] = (last_known == focus_poss, since, direction)
    cats = ['trans_regain','trans_loss','poss_7_15','poss_15_30','poss_30plus','opp_7_15','opp_15_30','opp_30plus']
    share = {c: [0.0, 0.0, 0] for c in cats}          # focus area, total, samples
    spread = {c: [0.0, 0.0, 0] for c in cats}
    score_share = {}                                   # (state, phase粗) -> [f, t, n]
    watch = {'Sasai': {}, 'Barreiros': {}, 'Hazekawa': {}}
    for i in range(0, n, 4):
        inf = info[i]
        if inf is None: continue
        is_f, since, direction = inf
        cat = bucket(since, is_f, direction)
        idx = fr['idx'][i]; pos = fr['pos'][i]
        if len(idx) < 20: continue
        dirc = meta['dirP1'] if fr['per'][i] == 1 else -meta['dirP1']
        pts = np.array([[p[1]*dirc/100.0, -p[0]*dirc/100.0] for p in pos])
        far = np.array([[1000,1000],[1000,-1000],[-1000,1000],[-1000,-1000],[0,1000],[0,-1000],[1000,0],[-1000,0]])
        vor = Voronoi(np.vstack([pts, far]))
        areas = np.zeros(len(idx))
        for k, reg_i in enumerate(vor.point_region[:len(idx)]):
            reg = vor.regions[reg_i]
            poly = clip_poly([list(vor.vertices[v]) for v in reg], L, W)
            areas[k] = poly_area(poly)
        fmask = np.array([players[j]['team'] == focus for j in idx])
        s = share[cat]; s[0] += areas[fmask].sum(); s[1] += areas.sum(); s[2] += 1
        fp = pts[fmask]
        ofp = fp[[not players[j]['isGK'] for j in np.array(idx)[fmask]]]
        sp = spread[cat]; sp[0] += ofp[:,1].max()-ofp[:,1].min(); sp[1] += ofp[:,0].max()-ofp[:,0].min(); sp[2] += 1
        # スコア状態
        sc = fr['score'][i]
        fg, ag = (sc[0], sc[1]) if focus_home else (sc[1], sc[0])
        state = 'lead' if fg > ag else ('trail' if fg < ag else 'tied')
        coarse = 'poss' if cat.startswith('poss') else ('opp' if cat.startswith('opp') else 'trans')
        k2 = (state, coarse)
        e = score_share.setdefault(k2, [0.0, 0.0, 0]); e[0] += areas[fmask].sum(); e[1] += areas.sum(); e[2] += 1
        # 注目選手
        for k, j in enumerate(idx):
            nm = players[j]['name']
            for wname, wd in watch.items():
                if wname in nm and players[j]['team'] == focus:
                    e2 = wd.setdefault(cat, [0.0, 0]); e2[0] += areas[k]; e2[1] += 1
    res = {
        'file': meta['file'], 'date': meta['date'],
        'match': f"{meta['home']} {meta['homeGoals']}-{meta['awayGoals']} {meta['away']}",
        'share_by_category': {c: {'focus_share_pct': round(v[0]/v[1]*100, 1), 'samples': v[2]} for c, v in share.items() if v[2]},
        'spread_by_category': {c: {'width': round(v[0]/v[2], 1), 'length': round(v[1]/v[2], 1), 'samples': v[2]} for c, v in spread.items() if v[2]},
        'score_state_share': {f"{k[0]}_{k[1]}": {'focus_share_pct': round(v[0]/v[1]*100, 1), 'samples': v[2]} for k, v in sorted(score_share.items()) if v[2]},
        'watch_players': {w: {c: round(v[0]/v[1], 1) for c, v in wd.items() if v[1] >= 20} for w, wd in watch.items()},
    }
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out)

if __name__ == '__main__':
    main()
