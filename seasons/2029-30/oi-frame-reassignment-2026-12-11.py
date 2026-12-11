#!/usr/bin/env python3
"""Q-063: OI判別不能917回の、Q-059設定枠（processing）での再振り分け。

記録と母数確定のみ。OIが効いている／いないの判定はせず、戦術・OI変更の
提案も含めない（決定C維持）。指示・OI表の中身は読まない・出力しない。
入力は既存3束のJSONだけ:
  - formation-identification-2026-12-11.json の oi_917.rows（Q-049、917回）
  - tactic-bytes-2026-12-11.json（Q-059、布陣・枠・選手対応・時刻のみ）
  - oi-effect-pilot-2026-12-11.json（Q-043、917回が相手受領4,185回の
    判別不能DM/MCであることの照合にだけ使う）

定義（集計前に固定）:
  - 設定は processing（実効らしい側。相手の試合中変更が出るのはこちらだけ。
    名前からの読みで上流定義文の確定ではない、はQ-059の留保のまま）。
    command は選手対応 tacticSlot がチーム単位で1つしか無く、布陣変更後の
    対応が保証できないため数字にしない。
  - 時刻は displayTick/240=分（917回の minute と同じ物差し。Q-059の
    長野51.3分等と一致）。各回は「その分以前で最後の shapeChange」を使う。
    shapeChange は交代（選手対応の変化）も含む。スナップショットは観測時刻
    なので、変更直後の数十秒は古い対応の可能性がある（境界件数を出す）。
    917回の minute は0.1分刻み（丸め最大±3秒）も同じ境界件数に含めて見る。
  - 保持時枠 = inPossessionMasks[tacticSlot]。非保持時枠 =
    outOfPossessionMasks[phaseSlotMapping[tacticSlot]]（255=そのまま）。
    対応の向きは自チーム9試合の既知形（ST->AMC、DM/MC2/AMRが自分に戻る）で
    機械検算する。OIの「ポジション指定」がどちらの枠に当たるかは未特定の
    まま（Q-059の線引き）なので、両方を並べて出し、どちらかを正にしない。
    受領の瞬間は相手が保持しているが、それはOIの当て先の証拠ではない。
  - 枠名はマスクからOI監査（tactic-engine-audit-2026-12-11.md）の呼び名へ:
    DR=DFR, DL=DFL, DC系=DFC系, DM=DMC, DM右寄り=DMCR, DM左寄り=DMCL,
    MC=MFC, MC右寄り=MFCR, MC左寄り=MFCL, MR=MFR, ML=MFL, AMC系そのまま,
    ST=STC, ST右寄り=STCR, ST左寄り=STCL。文字列でなくマスクで分ける
    （Q-059の表示名は ST右寄りと直接STRがどちらも "STR" になるため）。
  - OI指定は監査の記録: プレス常に14枠・マーク厳しく11枠・
    DFC系/DMCL・DMCR/MFCは無指定。逆足誘導は全枠なので対照なし・対象外。
  - 対照の束はQ-049と同じ5つ（DMC / DMCL・DMCR / MFCL・MFCR / MFC / その他）。
    母数は回数だけでなく試合数・選手×試合・選手×試合×区間（同じ選手が
    途中で束を移る場合を分ける）で出す。defender_m 等の結果側は
    「母数確定まで」の約束どおり集計しない（明細には元の列を残す）。

使い方: python3 oi-frame-reassignment-2026-12-11.py  # 数秒、JSON+図を再生成
"""
import bisect
import collections
import json
import pathlib

BASE = pathlib.Path(__file__).resolve().parent
OI_PRESS = {'DFR', 'DFL', 'WBR', 'WBL', 'MFR', 'MFL', 'AMR', 'AML', 'AMC',
            'AMCL', 'AMCR', 'STC', 'STCL', 'STCR'}
OI_MARK = {'DMC', 'MFCL', 'MFCR', 'AMR', 'AML', 'AMC', 'AMCL', 'AMCR',
           'STC', 'STCL', 'STCR'}
BUNDLES = [('DMC（マーク指定）', {'DMC'}),
           ('DMCL・DMCR（無指定）', {'DMCL', 'DMCR'}),
           ('MFCL・MFCR（マーク指定）', {'MFCL', 'MFCR'}),
           ('MFC（無指定）', {'MFC'})]


def oi_name(mask):
    base = mask & 0x1FFFF
    side = 'L' if mask & 0x100000 else 'R' if mask & 0x200000 else ''
    direct = {1: 'GK', 4: 'DFR', 8: 'DFL', 32: 'WBR', 64: 'WBL', 256: 'MFR',
              512: 'MFL', 2048: 'AMR', 4096: 'AML', 32768: 'STR', 65536: 'STL'}
    if base in direct:
        return direct[base]
    centre = {16: 'DFC', 128: 'DMC', 1024: 'MFC', 8192: 'AMC', 16384: 'STC'}
    assert base in centre, hex(mask)
    return centre[base] + side


def bundle(slot):
    for name, s in BUNDLES:
        if slot in s:
            return name
    return 'その他'


def oi_category(slot):
    p, m = slot in OI_PRESS, slot in OI_MARK
    return ('プレス+マーク' if p and m else 'マークのみ' if m
            else 'プレスのみ' if p else '無指定')


def frames_of(cfg):
    """保持時スロット順に (保持時枠, 非保持時枠) を11個。"""
    mp = cfg['phaseSlotMapping']
    out = []
    for i in range(11):
        j = mp[i] if mp and mp[i] != 255 else i
        out.append((oi_name(cfg['inPossessionMasks'][i]),
                    oi_name(cfg['outOfPossessionMasks'][j])))
    return out


def main():
    form = json.loads((BASE / 'formation-identification-2026-12-11.json').read_text())
    tactic = json.loads((BASE / 'tactic-bytes-2026-12-11.json').read_text())
    pilot = json.loads((BASE / 'oi-effect-pilot-2026-12-11.json').read_text())
    rows917 = form['oi_917']['rows']
    assert len(rows917) == 917
    # Q-043との照合: 判別不能DM/MC・相手側が917回
    pilot917 = [r for r in pilot['rows'] if r['side'] == '相手'
                and '判別不能' in r['category']]
    assert len(pilot917) == 917, len(pilot917)
    assert collections.Counter((r['date'], r['receiver_id']) for r in pilot917) == \
        collections.Counter((r['date'], r['receiver_id']) for r in rows917)

    matches = {}
    for m in tactic:
        date = m['file'][:10]
        home_nojima = 'Nojima' in m['home'] or 'ノジマ' in m['home']
        matches[date] = dict(m=m, opp='away' if home_nojima else 'home',
                             own='home' if home_nojima else 'away',
                             opponent=m['away'] if home_nojima else m['home'])
    assert set(matches) == {r['date'] for r in rows917}

    # 対応の向きの検算: 自チーム開始時は STC->AMC で、DM/MC2/両AMは自分に戻る
    checks = []
    for date, info in sorted(matches.items()):
        c0 = info['m']['shapeChanges'][0]
        pairs = dict(frames_of(c0[info['own']]['processing']))
        ok = (pairs.get('STC') == 'AMC' and pairs.get('DMC') == 'DMC'
              and pairs.get('MFCL') == 'MFCL' and pairs.get('MFCR') == 'MFCR'
              and pairs.get('AMR') == 'AMR' and pairs.get('AML') == 'AML')
        checks.append(dict(date=date, own_start_pairs=pairs, ok=ok))
    assert all(c['ok'] for c in checks), checks

    # 相手の区間（布陣・対応が同じ間）。shapeChange全部を区間として残す
    segments = {}
    for date, info in matches.items():
        segs = []
        changes = info['m']['shapeChanges']
        for k, c in enumerate(changes):
            e = c[info['opp']]
            segs.append(dict(
                start_min=round(c['displayTick'] / 240, 3),
                end_min=(round(changes[k + 1]['displayTick'] / 240, 3)
                         if k + 1 < len(changes) else None),
                frames=frames_of(e['processing']),
                players={p['playerId']: p for p in e['players']}))
        segments[date] = segs

    rows, unmatched = [], []
    for r in rows917:
        segs = segments[r['date']]
        starts = [s['start_min'] for s in segs]
        i = max(bisect.bisect_right(starts, r['minute'] + 1e-9) - 1, 0)
        s = segs[i]
        p = s['players'].get(r['receiver_id'])
        if p is None or p['tacticSlot'] < 0:
            unmatched.append(dict(r, segment_start=s['start_min']))
            continue
        inp, outp = s['frames'][p['tacticSlot']]
        # 境界: 直近の区間開始から1分以内／次の区間開始まで1分以内
        near = (r['minute'] - s['start_min'] <= 1.0 and i > 0) or \
               (s['end_min'] is not None and s['end_min'] - r['minute'] <= 1.0)
        rows.append(dict(
            r, receiver_name=p['name'], q049_slot=r['slot'], segment_index=i,
            segment_start=s['start_min'], segment_end=s['end_min'],
            in_slot=inp, out_slot=outp,
            in_bundle=bundle(inp), out_bundle=bundle(outp),
            in_oi=oi_category(inp), out_oi=oi_category(outp),
            near_boundary_1min=bool(near)))
        rows[-1].pop('slot'); rows[-1].pop('oi_mark', None)

    def summarise(rs):
        return dict(
            n=len(rs),
            matches=len({r['date'] for r in rs}),
            match_dates=sorted({r['date'] for r in rs}),
            player_matches=len({(r['date'], r['receiver_id']) for r in rs}),
            player_match_segments=len({(r['date'], r['receiver_id'],
                                        r['segment_index']) for r in rs}),
            by_match=dict(sorted(collections.Counter(r['date'] for r in rs).items())),
            by_zone=dict(sorted(collections.Counter(
                f"{r['third']}×{r['lane3']}" for r in rs).items())),
            minute_range=([min(r['minute'] for r in rs), max(r['minute'] for r in rs)]
                          if rs else None))

    names = [b for b, _ in BUNDLES] + ['その他']
    phases = {}
    for phase, key, bkey, okey in (('保持時枠', 'in_slot', 'in_bundle', 'in_oi'),
                                   ('非保持時枠', 'out_slot', 'out_bundle', 'out_oi')):
        phases[phase] = dict(
            by_slot=dict(collections.Counter(r[key] for r in rows).most_common()),
            bundles={b: summarise([r for r in rows if r[bkey] == b]) for b in names},
            oi_categories={c: summarise([r for r in rows if r[okey] == c])
                           for c in ('無指定', 'マークのみ', 'プレスのみ', 'プレス+マーク')},
            other_slots=dict(collections.Counter(
                r[key] for r in rows if r[bkey] == 'その他').most_common()))

    # 両枠で束が変わる回（当て先が未特定なことの実害の大きさ）
    moved = [r for r in rows if r['in_bundle'] != r['out_bundle']]
    slot_moved = [r for r in rows if r['in_slot'] != r['out_slot']]
    # Q-049平均位置同定との差（保持時枠で比べる。Q-049主判定が保持時平均位置のため）
    q049_diff = [r for r in rows if r['q049_slot'] != r['in_slot']]
    # 同じ選手×試合で束を移る単位
    units = collections.defaultdict(list)
    for r in rows:
        units[(r['date'], r['receiver_id'], r['receiver_name'])].append(r)
    movers = []
    for (date, pid, name), rs in sorted(units.items()):
        for phase, bkey in (('保持時', 'in_bundle'), ('非保持時', 'out_bundle')):
            bs = collections.Counter(r[bkey] for r in rs)
            if len(bs) > 1:
                movers.append(dict(date=date, receiver=name, phase=phase,
                                   bundles=dict(bs),
                                   segments=sorted({(r['segment_start'], r[bkey])
                                                    for r in rs})))

    # 束が存在する区間（試合×区間、枠の有無。回数でなく時間の話にするため）
    seg_table = []
    for date in sorted(segments):
        for i, s in enumerate(segments[date]):
            seg_table.append(dict(
                date=date, opponent=matches[date]['opponent'], index=i,
                start_min=s['start_min'], end_min=s['end_min'],
                in_frames=[a for a, _ in s['frames']],
                out_frames=[b for _, b in s['frames']],
                n917=sum(1 for r in rows if r['date'] == date
                         and r['segment_index'] == i)))

    # 両枠で同じ束に残る回（件数が近くても中身が入れ替わるか）
    overlap = {b: dict(
        in_n=sum(1 for r in rows if r['in_bundle'] == b),
        out_n=sum(1 for r in rows if r['out_bundle'] == b),
        both=sum(1 for r in rows if r['in_bundle'] == b and r['out_bundle'] == b))
        for b in names}
    # 境界の実害: 区間開始の前後1分以内で、隣の区間を使うと束が変わる回だけ
    def assign(date, pid, i):
        segs = segments[date]
        if not 0 <= i < len(segs):
            return None
        p = segs[i]['players'].get(pid)
        if p is None or p['tacticSlot'] < 0:
            return '枠なし'
        a, b = segs[i]['frames'][p['tacticSlot']]
        return bundle(a), bundle(b)
    boundary_relevant = []
    for r in rows:
        if not r['near_boundary_1min']:
            continue
        cur = (r['in_bundle'], r['out_bundle'])
        cand = []
        if r['segment_index'] > 0 and r['minute'] - r['segment_start'] <= 1.0:
            cand.append(r['segment_index'] - 1)
        if r['segment_end'] is not None and r['segment_end'] - r['minute'] <= 1.0:
            cand.append(r['segment_index'] + 1)
        for j in cand:
            alt = assign(r['date'], r['receiver_id'], j)
            if alt is not None and alt != cur:
                boundary_relevant.append(dict(
                    date=r['date'], minute=r['minute'], receiver=r['receiver_name'],
                    current=cur, adjacent_segment=j, adjacent=alt))
                break
    # 記録どおりだが怪しい区間: 保持時と非保持時の枠集合が同じなのに
    # 対応が中央を回している区間（2029-09-16 84.35-90.35分）
    odd = []
    for date in sorted(segments):
        for i, s in enumerate(segments[date]):
            if sorted(a for a, _ in s['frames']) == sorted(b for _, b in s['frames']) \
                    and any(a != b and a in ('DMC', 'MFCL', 'MFCR', 'DMCL', 'DMCR')
                            for a, b in s['frames']):
                rs = [r for r in rows if r['date'] == date and r['segment_index'] == i]
                odd.append(dict(date=date, index=i, start_min=s['start_min'],
                                end_min=s['end_min'], pairs=s['frames'],
                                n917=len(rs),
                                rows_moved=sum(1 for r in rs
                                               if r['in_slot'] != r['out_slot'])))
    result = dict(
        definition='冒頭docstring参照。processing、displayTick/240、両枠並記、母数まで。',
        n_input=917, n_assigned=len(rows), unmatched=unmatched,
        direction_checks=checks, phases=phases,
        phase_movement=dict(
            slot_changed=len(slot_moved), bundle_changed=len(moved),
            bundle_pairs=dict(collections.Counter(
                f"{r['in_bundle']} → {r['out_bundle']}" for r in moved).most_common()),
            slot_pairs=dict(collections.Counter(
                f"{r['in_slot']} → {r['out_slot']}" for r in slot_moved).most_common()),
            by_match=dict(sorted(collections.Counter(r['date'] for r in moved).items()))),
        q049_comparison=dict(
            slot_diff=len(q049_diff),
            pairs=dict(collections.Counter(
                f"Q-049 {r['q049_slot']} → 設定 {r['in_slot']}"
                for r in q049_diff).most_common()),
            q049_bundles={b: sum(1 for r in rows if bundle(r['q049_slot']) == b)
                          for b in names}),
        bundle_overlap=overlap,
        boundary=dict(near_1min=sum(1 for r in rows if r['near_boundary_1min']),
                      relevant=boundary_relevant,
                      note='nearは交代含む全区間開始の前後1分。relevantは隣区間で束が変わる回だけ'),
        odd_mapping_segments=odd,
        player_match_movers=movers,
        segments=seg_table, rows=rows)
    (BASE / 'oi-frame-reassignment-2026-12-11.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')

    print('assigned', len(rows), '/917 unmatched', len(unmatched),
          'near_boundary', result['boundary']['near_1min'])
    for phase, d in phases.items():
        print('\n==', phase, d['by_slot'])
        for b, s in d['bundles'].items():
            print(f"  {b}: {s['n']}回 {s['matches']}試合 選手×試合{s['player_matches']} "
                  f"×区間{s['player_match_segments']} {s['by_match']} 分{s['minute_range']}")
        print('  OI:', {c: s['n'] for c, s in d['oi_categories'].items()},
              'その他内訳', d['other_slots'])
    print('\nphase movement', json.dumps(result['phase_movement'], ensure_ascii=False, indent=1))
    print('q049', json.dumps(result['q049_comparison'], ensure_ascii=False, indent=1))
    print('movers', json.dumps(movers, ensure_ascii=False, indent=1))
    for phase, d in phases.items():
        print('\nzones', phase)
        for b, s in d['bundles'].items():
            print(' ', b, s['by_zone'])
    print('overlap', overlap)
    print('boundary relevant', len(boundary_relevant), json.dumps(boundary_relevant, ensure_ascii=False))
    print('odd', json.dumps(odd, ensure_ascii=False))
    make_figure(result)


def make_figure(res):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if 'NotoSansCJK' in f or 'NotoSansJP' in f or 'IPAGothic' in f:
            plt.rcParams['font.family'] = font_manager.FontProperties(fname=f).get_name()
            break
    names = list(res['phases']['保持時枠']['bundles'])
    short = ['DMC\nマーク', 'DMCL・DMCR\n無指定', 'MFCL・MFCR\nマーク', 'MFC\n無指定', 'その他']
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6),
                             gridspec_kw=dict(width_ratios=[1.25, 1]))
    x = range(len(names)); w = 0.38
    for k, (phase, color) in enumerate((('保持時枠', '#2b6cb0'), ('非保持時枠', '#dd6b20'))):
        vals = [res['phases'][phase]['bundles'][b]['n'] for b in names]
        bars = axes[0].bar([i + (k - .5) * w for i in x], vals, w, label=phase, color=color)
        axes[0].bar_label(bars, fontsize=9)
    q = [res['q049_comparison']['q049_bundles'][b] for b in names]
    axes[0].scatter(list(x), q, marker='_', s=420, color='black', label='Q-049平均位置', zorder=5)
    axes[0].set_xticks(list(x)); axes[0].set_xticklabels(short, fontsize=9)
    axes[0].set_ylabel('受領回数（分母917回）'); axes[0].legend(fontsize=9)
    axes[0].set_title('917回の束別母数：設定枠（両枠）とQ-049推定', fontsize=11)
    axes[0].set_ylim(0, 700); axes[0].grid(axis='y', alpha=.25)
    # 右: 試合×時間でDMC枠がある区間（保持時）と917回の時刻
    dates = sorted({s['date'] for s in res['segments']})
    for yi, date in enumerate(dates):
        for s in res['segments']:
            if s['date'] != date:
                continue
            end = s['end_min'] if s['end_min'] is not None else 96
            if 'DMC' in s['in_frames']:
                axes[1].barh(yi + .18, end - s['start_min'], left=s['start_min'],
                             height=.3, color='#2b6cb0', alpha=.85)
            if 'DMC' in s['out_frames']:
                axes[1].barh(yi - .18, end - s['start_min'], left=s['start_min'],
                             height=.3, color='#dd6b20', alpha=.85)
        rs = [r for r in res['rows'] if r['date'] == date and r['in_bundle'].startswith('DMC')]
        axes[1].scatter([r['minute'] for r in rs], [yi + .18] * len(rs),
                        s=7, color='white', zorder=5)
    axes[1].set_yticks(range(len(dates)))
    axes[1].set_yticklabels([d[5:] for d in dates], fontsize=9)
    axes[1].invert_yaxis(); axes[1].set_xlabel('分（終了区間は96分まで描画）')
    axes[1].set_title('DMC枠がある時間（青=保持時 橙=非保持時、白点=DMC受領）', fontsize=10)
    axes[1].grid(axis='x', alpha=.25)
    fig.tight_layout()
    fig.savefig(BASE / 'oi-frame-reassignment-2026-12-11.png', dpi=170)
    print('figure done')


if __name__ == '__main__':
    main()
