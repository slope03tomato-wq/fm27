#!/usr/bin/env python3
"""ボロノイ第4弾の統合集計: fourth/*.json（試合別明細）から統合値を出す。

使い方: python3 voronoi_fourth_pool.py <fourth_dir> <out.json>
- 面積シェアは面積和ベースで統合する（丸めた%の平均は使わない）。
- 広がりはサンプル加重。
- グループ: all10（全10試合）/ beleza2（ベレーザ2試合）/ urawa1（浦和1試合）/
  strong3（ベレーザ2＋浦和1）/ others7（強豪3試合以外の7試合）。
  ※ 相手の判定はファイル名ではなく opponent 名で行う。ベレーザは
  2029-09-16（0-0）と2029-10-20（1-3）の2試合が対象。
- 仙台戦の複製（replay-sendai / sendai）は fourth/ に含まれない前提で、
  対象は10試合ちょうどであることをファイル数で確認する。
"""
import json, sys, glob, os

STATES = ['lead', 'tied', 'trail']
COARSE = ['poss', 'opp', 'trans']

def pool(matches):
    # matches: list of per-match dicts -> pooled cells using raw area sums
    def agg(getter):
        fa = sum(getter(m)['_focus_area'] for m in matches if getter(m))
        ta = sum(getter(m)['_total_area'] for m in matches if getter(m))
        rows = [getter(m) for m in matches if getter(m)]
        if not rows or ta == 0:
            return None
        c = sum(r['samples'] for r in rows)
        return {
            'focus_share_pct': round(fa / ta * 100, 1),
            'opp_share_pct': round((ta - fa) / ta * 100, 1),
            'samples': c,
            'matches': len(rows),
            'focus_width_m': round(sum(r['_f_w'] for r in rows) / c, 1),
            'focus_length_m': round(sum(r['_f_l'] for r in rows) / c, 1),
            'opp_width_m': round(sum(r['_o_w'] for r in rows) / c, 1),
            'opp_length_m': round(sum(r['_o_l'] for r in rows) / c, 1),
        }
    out = {'matches': len(matches), 'samples_total': sum(m['samples_total'] for m in matches)}
    out['score_x_phase'] = {}
    for s in STATES:
        for c in COARSE:
            v = agg(lambda m, k=f"{s}_{c}": m['score_x_phase'].get(k))
            if v:
                out['score_x_phase'][f"{s}_{c}"] = v
    out['score_only'] = {}
    for s in STATES:
        v = agg(lambda m, k=s: m['score_only'].get(k))
        if v:
            out['score_only'][s] = v
    out['phase_only'] = {}
    for c in COARSE:
        v = agg(lambda m, k=c: m['phase_only'].get(k))
        if v:
            out['phase_only'][c] = v
    out['overall'] = agg(lambda m: m['overall'])
    return out

def main():
    src_dir, out_path = sys.argv[1], sys.argv[2]
    files = sorted(glob.glob(os.path.join(src_dir, '*.json')))
    files = [f for f in files if not f.endswith('summary.json')]
    assert len(files) == 10, f'expected 10 match files, got {len(files)}'
    ms = [json.load(open(f)) for f in files]
    beleza = [m for m in ms if 'Beleza' in m['opponent'] or 'ベレーザ' in m['opponent']]
    urawa = [m for m in ms if 'Urawa' in m['opponent'] or '浦和' in m['opponent']]
    strong_ids = {id(m) for m in beleza + urawa}
    others = [m for m in ms if id(m) not in strong_ids]
    res = {
        'groups': {
            'all10': pool(ms),
            'beleza2': pool(beleza),
            'urawa1': pool(urawa),
            'strong3': pool(beleza + urawa),
            'others7': pool(others),
        },
        'group_members': {
            'beleza2': [m['match'] for m in beleza],
            'urawa1': [m['match'] for m in urawa],
            'others7': [m['match'] for m in others],
        },
        'per_match': [{'match': m['match'], 'opponent': m['opponent'],
                       'samples_total': m['samples_total'],
                       'score_x_phase': {k: {kk: v[kk] for kk in ('focus_share_pct', 'opp_share_pct', 'samples',
                                                                  'focus_width_m', 'focus_length_m', 'opp_width_m', 'opp_length_m')}
                                         for k, v in m['score_x_phase'].items()},
                       'phase_only': {k: {kk: v[kk] for kk in ('focus_share_pct', 'opp_share_pct', 'samples',
                                                               'focus_width_m', 'focus_length_m', 'opp_width_m', 'opp_length_m')}
                                      for k, v in m['phase_only'].items()},
                       'overall': {kk: m['overall'][kk] for kk in ('focus_share_pct', 'opp_share_pct', 'samples',
                                                                   'focus_width_m', 'focus_length_m', 'opp_width_m', 'opp_length_m')}}
                      for m in ms],
    }
    json.dump(res, open(out_path, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out_path, '| beleza', len(beleza), 'urawa', len(urawa), 'others', len(others))

if __name__ == '__main__':
    main()
