#!/usr/bin/env python3
"""ボロノイ第3弾の統合集計: third/*.json（試合別明細）から10試合統合値を出す。

使い方: python3 voronoi_third_pool.py <third_dir> <out.json>
- 時間帯別・選手別はサンプル加重で統合する。
- 交代前後はイベント窓のプール（窓同士が重なる試合では同じサンプルが
  複数イベントに数えられ得る。分母は窓サンプルの合計として明示する）。
- 仙台戦の複製（replay-sendai / sendai）は third/ に含まれない前提で、
  対象は10試合ちょうどであることをファイル数で確認する。
"""
import json, sys, glob, os
import numpy as np

def wavg(pairs):
    # pairs: [(value, samples)] -> sample-weighted mean
    pairs = [(v, n) for v, n in pairs if v is not None and n]
    if not pairs:
        return None, 0
    tot = sum(n for _, n in pairs)
    return round(sum(v * n for v, n in pairs) / tot, 1), tot

def main():
    src_dir, out = sys.argv[1], sys.argv[2]
    files = sorted(glob.glob(os.path.join(src_dir, '*.json')))
    files = [f for f in files if not f.endswith('summary.json')]
    assert len(files) == 10, f'expected 10 match files, got {len(files)}'
    ms = [json.load(open(f)) for f in files]
    labels = ['0-15', '15-30', '30-45', '45-60', '60-75', '75-90', '90+']
    # 時間帯別（チーム）
    bands = {}
    for lab in labels:
        rows = [m['time_bands'][lab] for m in ms if lab in m['time_bands']]
        if not rows:
            continue
        e = {'samples': sum(r['samples'] for r in rows)}
        e['share_pct'], _ = wavg([(r['share_pct'], r['samples']) for r in rows])
        e['width_m'], _ = wavg([(r['width_m'], r['samples']) for r in rows])
        e['length_m'], _ = wavg([(r['length_m'], r['samples']) for r in rows])
        e['share_by_phase'] = {}
        for p in ['0', '1', '2']:
            pr = [r['share_by_phase'][p] for r in rows if p in r['share_by_phase']]
            if pr:
                v, tot = wavg([(x['share_pct'], x['samples']) for x in pr])
                e['share_by_phase'][p] = {'share_pct': v, 'samples': tot}
        # 試合別のばらつき（帯シェアの最小〜最大）
        e['share_range_by_match'] = [min(r['share_pct'] for r in rows), max(r['share_pct'] for r in rows)]
        bands[lab] = e
    # 選手×時間帯
    players = {}
    names = sorted({nm for m in ms for nm in m['player_bands']})
    for nm in names:
        row = {}
        for lab in labels:
            cells = [m['player_bands'][nm][lab] for m in ms if nm in m['player_bands'] and lab in m['player_bands'][nm]]
            if cells:
                v, tot = wavg([(c['mean_area_m2'], c['samples']) for c in cells])
                row[lab] = {'mean_area_m2': v, 'samples': tot}
        if row:
            players[nm] = row
    # 交代イベント一覧とプール
    events = []
    for m in ms:
        for ev in m['sub_events']:
            events.append({'date': m['date'], 'match': m['match'], **ev})
    def pool_team(key):
        rows = [ev[key] for ev in events if ev.get(key)]
        e = {'events': len(rows), 'samples': sum(r['samples'] for r in rows)}
        e['share_pct'], _ = wavg([(r['share_pct'], r['samples']) for r in rows])
        e['width_m'], _ = wavg([(r['width_m'], r['samples']) for r in rows])
        e['length_m'], _ = wavg([(r['length_m'], r['samples']) for r in rows])
        e['share_by_phase'] = {}
        for p in ['0', '1', '2']:
            pr = [r['share_by_phase'][p] for r in rows if p in r['share_by_phase']]
            if pr:
                v, tot = wavg([(x['share_pct'], x['samples']) for x in pr])
                e['share_by_phase'][p] = {'share_pct': v, 'samples': tot}
        return e
    # 枠ペアのプール（アウト窓前 vs イン窓後、全体面積）
    pair_rows = []
    for ev in events:
        for pr in ev['pairs']:
            pair_rows.append({
                'date': ev['date'], 'minute': ev['minute'], 'out': pr['out'], 'in': pr['in'],
                'out_pos': pr['out_pos'], 'in_pos': pr['in_pos'],
                'out_area': pr['out_area_pre']['all'][0], 'out_samples': pr['out_area_pre']['all'][1],
                'in_area': pr['in_area_post']['all'][0], 'in_samples': pr['in_area_post']['all'][1],
            })
    out_pool, _ = wavg([(r['out_area'], r['out_samples']) for r in pair_rows])
    in_pool, _ = wavg([(r['in_area'], r['in_samples']) for r in pair_rows])
    # 継続選手のプール（選手ごとに前後を加重し、差を出す）
    cont = {}
    for ev in events:
        for nm, c in ev['continuing'].items():
            e = cont.setdefault(nm, {'pre': [], 'post': []})
            e['pre'].append((c['pre_m2'], c['pre_samples'])); e['post'].append((c['post_m2'], c['post_samples']))
    cont_pool = {}
    for nm, e in cont.items():
        pre, pn = wavg(e['pre']); post, qn = wavg(e['post'])
        if pre is not None and post is not None:
            cont_pool[nm] = {'pre_m2': pre, 'pre_samples': pn, 'post_m2': post, 'post_samples': qn,
                             'delta_m2': round(post - pre, 1), 'events': len(e['pre'])}
    res = {
        'matches': len(ms), 'samples_total': sum(m['samples_total'] for m in ms),
        'time_bands_pooled': bands,
        'player_bands_pooled': players,
        'sub_events_count': len(events),
        'sub_team_pre_pooled': pool_team('team_pre'),
        'sub_team_post_pooled': pool_team('team_post'),
        'sub_pairs': pair_rows,
        'sub_pair_pooled': {'out_area_m2': out_pool, 'in_area_m2': in_pool,
                            'pairs': len(pair_rows),
                            'out_samples': sum(r['out_samples'] for r in pair_rows),
                            'in_samples': sum(r['in_samples'] for r in pair_rows)},
        'continuing_pooled': cont_pool,
        'sub_events': events,
    }
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
    print('wrote', out, 'events', len(events), 'pairs', len(pair_rows))

if __name__ == '__main__':
    main()
