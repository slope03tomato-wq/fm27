#!/usr/bin/env python3
"""Q-049 布陣枠の同定（2026-12-11夜）。

目的: oi-effect-pilot-2026-12-11.md の判別不能DM/MC 917回を、布陣上の枠
（DMC / DMCL・DMCR / MFC / MFCL・MFCR 等）へ振り分けられるか試す。
記録と検証のみ。戦術・OI変更の提案は含めない（決定C維持）。

方法（結果を見る前に固定した形を、点検で1か所だけ変えた。変更は下記*）:
- 9試合 .fmlens 全フレーム（period<3、保持チームが付いているフレームのみ。
  保持None=中断・再開前後は平均位置を歪めるので除く）。座標は FORMAT.md
  第9節18項（build_cross_ledger.norm、試合・ピリオドごとにホームGKで方向
  判定）を各チーム基準へ鏡像: ay+=攻撃方向、lx+=自チームの左。
- 平均位置は保持時／非保持時を分ける。主判定は「保持時」: 非保持時は
  ブロックが縦に圧縮され、DM線とMC線の段差が消えてMC3/MC2側へ系統的に
  寄ることを実測で確認した（自チーム既知4-1-2-3が非保持時だけでは
  9試合中4試合で4-3-3(MC3)に化ける。保持時では9/9）。全体平均・非保持時
  の順位もJSONに残し、食い違い自体を確からしさの材料にする。
- 時間帯: 55分で切る。主同定は0-55分に最も長く出た11人（交代の大半は
  55分以降。2.5分で退いたViklund等は自然に入れ替わる）。55分以降も同じ
  手順で別に同定し、途中変更の検出に使うが、交代が混ざる分だけ粗いと明記。
- 候補布陣18形のテンプレート（枠ごとの典型平均位置、下記SLOTS）へ、
  選手の平均位置を最適割当（Hungarian）する。縦位置はチーム平均で中心化
  （押し込まれたチームの全体の沈みを消す。ただし縦の「圧縮」までは
  消えない——浦和戦の誤り方の主因）。費用=位置距離（縦1.2倍重み）
  ＋適性ペナルティ (20-適性)*0.35+max(0,16-適性)*0.9（WB/FBは互換）。
  *適性ペナルティは当初「16未満のみ」だったが、登録DM20/MC17-18の
  2枚組でDM2とMC2が同点近くになったため、適性の段差を連続で効かせる形に
  変えた。既知布陣の検算は変更後の形で行っており、完全な盲検ではない。
- 異常レコード（PA>200）は登録・適性とも壊れている（適性に255等が入る）
  ので、適性ペナルティなし＝位置だけで割り当てる。
- GKは平均縦位置が最も深い選手（登録を信じない。異常レコードのKakiuchi
  登録AMCがGK、Otake登録GKがSTとして正しく出ることの検算を兼ねる）。
- 交代選手の枠: その時間帯の主11人に入れば割当そのもの、入らなければ
  保持時平均位置に最も近い主11人の枠（出場15分未満は確からしさ低）。

既知布陣（検算用、出典は .md）: 自チーム全9試合 4-1-2-3（2029-10-24画面、
決定Cで現行維持）／新潟3-4-3・長野5-1-2-2・ちふれ5-1-2-2・4バック系5試合
（teams/nojima-stella.md:424、画像由来）／浦和3-4-2-1・3CB+2DM
（teams/urawa-reds.md 予想布陣。予想11人は実際の先発11人と完全一致）。
仙台（3CB+2DM）は .fmlens 無しで検算に使えない。

出力: 同名 .json（試合×チーム×選手の枠・確からしさ・平均位置・候補順位・
OI 917回の振り分け）と図1点 .png（保持時平均位置の小パネル18）。
"""
import collections, json, math, pathlib, sys
from scipy.optimize import linear_sum_assignment

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "data/2029-30/angle-ledger"))
import build_cross_ledger as B          # noqa: E402
import fmlens_metadata as fm            # noqa: E402

# 枠テンプレート: (lx 自チーム左+, ay 攻撃+, 適性キー)。平均位置の典型値で、
# 布陣画面の名目位置ではない（FBは保持時に上がり、STは下がって受ける）。
SLOTS = dict(
    DFR=(-16, -10, 'DR'), DFL=(16, -10, 'DL'), DFCR=(-6, -17, 'DC'),
    DFCL=(6, -17, 'DC'), DFC=(0, -17, 'DC'), DFCR3=(-10, -17, 'DC'),
    DFCL3=(10, -17, 'DC'), WBR=(-19, -7, 'WBR'), WBL=(19, -7, 'WBL'),
    DMC=(0, -8, 'DM'), DMCR=(-6, -8, 'DM'), DMCL=(6, -8, 'DM'),
    MFC=(0, -1, 'MC'), MFCR=(-7, -1, 'MC'), MFCL=(7, -1, 'MC'),
    MFR=(-18, -1, 'MR'), MFL=(18, -1, 'ML'), AMR=(-17, 5, 'AMR'),
    AML=(17, 5, 'AML'), AMC=(0, 4, 'AMC'), AMCR=(-8, 5, 'AMC'),
    AMCL=(8, 5, 'AMC'), STC=(0, 11, 'ST'), STCR=(-6, 11, 'ST'),
    STCL=(6, 11, 'ST'), WR=(-17, 8, 'AMR'), WL=(15, 8, 'AML'))
B4 = ['DFR', 'DFCR', 'DFCL', 'DFL']; B3 = ['DFCR3', 'DFC', 'DFCL3', 'WBR', 'WBL']
FORMATIONS = {
    '4-1-2-3': B4 + ['DMC', 'MFCR', 'MFCL', 'WR', 'WL', 'STC'],
    '4-2-3-1(DM2)': B4 + ['DMCR', 'DMCL', 'AMR', 'AMC', 'AML', 'STC'],
    '4-2-3-1(MC2)': B4 + ['MFCR', 'MFCL', 'AMR', 'AMC', 'AML', 'STC'],
    '4-2-2-2(DM2)': B4 + ['DMCR', 'DMCL', 'AMR', 'AML', 'STCR', 'STCL'],
    '4-2-2-2(MC2)': B4 + ['MFCR', 'MFCL', 'AMR', 'AML', 'STCR', 'STCL'],
    '4-4-2': B4 + ['MFR', 'MFCR', 'MFCL', 'MFL', 'STCR', 'STCL'],
    '4-1-4-1': B4 + ['DMC', 'MFR', 'MFCR', 'MFCL', 'MFL', 'STC'],
    '4-1-2-1-2': B4 + ['DMC', 'MFCR', 'MFCL', 'AMC', 'STCR', 'STCL'],
    '4-3-3(MC3)': B4 + ['MFCR', 'MFC', 'MFCL', 'WR', 'WL', 'STC'],
    '4-2-1-3(DM2)': B4 + ['DMCR', 'DMCL', 'AMC', 'WR', 'WL', 'STC'],
    '3-4-3(DM2)': B3 + ['DMCR', 'DMCL', 'WR', 'WL', 'STC'],
    '3-4-3(MC2)': B3 + ['MFCR', 'MFCL', 'WR', 'WL', 'STC'],
    '3-4-2-1(DM2)': B3 + ['DMCR', 'DMCL', 'AMCR', 'AMCL', 'STC'],
    '3-4-2-1(MC2)': B3 + ['MFCR', 'MFCL', 'AMCR', 'AMCL', 'STC'],
    '5-1-2-2': B3 + ['DMC', 'MFCR', 'MFCL', 'STCR', 'STCL'],
    '5-2-1-2(DM2)': B3 + ['DMCR', 'DMCL', 'AMC', 'STCR', 'STCL'],
    '5-3-2(MC3)': B3 + ['MFCR', 'MFC', 'MFCL', 'STCR', 'STCL'],
    '5-1-3-1': B3 + ['DMC', 'MFCR', 'MFCL', 'AMC', 'STC'],
}
SLOT_LABEL = {'DFCR3': 'DFCR', 'DFCL3': 'DFCL', 'WR': 'AMR', 'WL': 'AML'}
# OI監査（tactic-engine-audit-2026-12-11.md）の指定: プレス常に14・マーク厳しく11
OI_PRESS = {'DFR', 'DFL', 'WBR', 'WBL', 'MFR', 'MFL', 'AMR', 'AML', 'AMC',
            'AMCL', 'AMCR', 'STC', 'STCL', 'STCR'}
OI_MARK = {'DMC', 'MFCL', 'MFCR', 'AMR', 'AML', 'AMC', 'AMCL', 'AMCR',
           'STC', 'STCL', 'STCR'}


def load_match(p):
    m = fm.latest_metadata(p); meta = {q['playerId']: q for q in m['players']}
    frames, _ = B.parse(p); frames = [f for f in frames if f['period'] < 3]
    B.ORIENT.clear()
    for per in (1, 2):
        ys = [q[5] for f in frames[::200] if f['period'] == per
              for q in f['players'] if q[0] == 0 and q[4]]
        if ys: B.ORIENT[per] = -1 if sum(ys) / len(ys) > 0 else 1
    acc = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0, 0.0]))
    minutes = collections.defaultdict(list); subs = collections.defaultdict(list); prev = {}
    for f in frames:
        minute = f['displayTick'] / 240
        for t in ('home', 'away'):
            cur = tuple(sorted(q[1] for q in f['players'] if q[2] == t and q[4] and q[1]))
            if prev.get(t) and cur != prev[t] and len(cur) == 11:
                subs[t].append(dict(minute=round(minute, 1),
                    inn=[meta[i]['displayName'] for i in cur if i not in prev[t]],
                    out=[meta[i]['displayName'] for i in prev[t] if i not in cur]))
            if len(cur) == 11: prev[t] = cur
        if f['possession'] is None: continue
        for q in f['players']:
            if not q[4] or not q[1]: continue
            lx, ay = B.norm(f['period'], q[3], q[5])
            s = 1 if q[2] == 'home' else -1; lx, ay = s * lx, s * ay
            phase = 'in' if f['possession'] == q[2] else 'out'
            when = 'early' if minute < 55 else 'late'
            for key in ('all', phase, when, f'{phase}_{when}'):
                a = acc[q[1]][key]; a[0] += 1; a[1] += lx; a[2] += ay
            minutes[q[1]].append(minute)
    teams = {}
    for t in ('home', 'away'):
        rows = []
        for q in sorted(m['players'], key=lambda x: x['slot']):
            if q['team'] != t or q['playerId'] not in acc: continue
            pa = (q.get('profile') or {}).get('potentialAbility')
            r = dict(pid=q['playerId'], slot=q['slot'] % 18, name=q['displayName'],
                     shirt=q['shirtNumber'], registered=q['position'], pa=pa,
                     anomalous=bool((pa or 0) > 200),
                     familiarities=q.get('positionFamiliarities'),
                     min0=round(min(minutes[q['playerId']]), 1),
                     min1=round(max(minutes[q['playerId']]), 1), avg={})
            for k, a in acc[q['playerId']].items():
                if a[0]: r['avg'][k] = dict(frames=a[0], lx=round(a[1] / a[0], 2),
                                            ay=round(a[2] / a[0], 2))
            rows.append(r)
        teams[t] = dict(name=m[t]['name'], rows=rows, subs=subs[t])
    return teams


def fit(rows, key):
    """key の平均位置で主11人を選び、候補18形へ最適割当。順位つきで返す。"""
    pl = sorted((r for r in rows if key in r['avg']), key=lambda r: -r['avg'][key]['frames'])[:11]
    if len(pl) < 11: return None
    gk = min(pl, key=lambda r: r['avg'][key]['ay'])
    out = [r for r in pl if r is not gk]
    my = sum(r['avg'][key]['ay'] for r in out) / 10
    res = []
    for name, slots in FORMATIONS.items():
        ty = sum(SLOTS[s][1] for s in slots) / 10; C = []
        for r in out:
            row = []
            for s in slots:
                lx, ay, fk = SLOTS[s]
                c = math.hypot(r['avg'][key]['lx'] - lx,
                               1.2 * ((r['avg'][key]['ay'] - my) - (ay - ty)))
                if not r['anomalous']:
                    fam = (r['familiarities'] or {}).get(fk, 0)
                    alt = {'WBR': 'DR', 'WBL': 'DL', 'DR': 'WBR', 'DL': 'WBL'}.get(fk)
                    if alt: fam = max(fam, (r['familiarities'] or {}).get(alt, 0) - 1)
                    c += (20 - fam) * 0.35 + max(0, 16 - fam) * 0.9
                row.append(c)
            C.append(row)
        i, j = linear_sum_assignment(C)
        res.append(dict(formation=name, cost_per_player=round(sum(C[a][b] for a, b in zip(i, j)) / 10, 2),
                        assignment={out[a]['pid']: dict(slot=SLOT_LABEL.get(slots[b], slots[b]),
                                                        cost=round(C[a][b], 1)) for a, b in zip(i, j)}))
    res.sort(key=lambda x: x['cost_per_player'])
    return dict(gk_pid=gk['pid'], principal=[r['pid'] for r in pl], ranking=res)


def confidence(margin):
    return '高' if margin >= 0.5 else '中' if margin >= 0.2 else '低'


def identify(team):
    windows = {}
    for label, key in (('0-55分', 'in_early'), ('55分以降', 'in_late')):
        main = fit(team['rows'], key)
        if main is None: continue
        best, second = main['ranking'][0], main['ranking'][1]
        margin = round(second['cost_per_player'] - best['cost_per_player'], 2)
        by_pid = {r['pid']: r for r in team['rows']}
        slots = {main['gk_pid']: dict(slot='GK', cost=0.0, basis='最深平均位置')}
        for pid, a in best['assignment'].items():
            slots[pid] = dict(a, basis='主11人・最適割当')
        # 主11人外（交代・短時間）は保持時平均位置の最近傍枠
        phase = 'in_early' if label == '0-55分' else 'in_late'
        for r in team['rows']:
            if r['pid'] in slots or phase not in r['avg']: continue
            cand = [(math.hypot(r['avg'][phase]['lx'] - by_pid[p]['avg'][phase]['lx'],
                                r['avg'][phase]['ay'] - by_pid[p]['avg'][phase]['ay']), p)
                    for p in slots if phase in by_pid[p]['avg']]
            d, p = min(cand)
            slots[r['pid']] = dict(slot=slots[p]['slot'], cost=round(d, 1),
                                   basis=f"最近傍枠（{by_pid[p]['name']}の枠、距離{round(d,1)}m）")
        windows[label] = dict(formation=best['formation'], cost_per_player=best['cost_per_player'],
                              margin_to_second=margin, confidence=confidence(margin),
                              ranking=[{k: x[k] for k in ('formation', 'cost_per_player')}
                                       for x in main['ranking'][:5]],
                              slots={str(k): v for k, v in slots.items()})
    # 全体平均・非保持時での順位（食い違いの記録）
    checks = {}
    for label, key in (('全体平均0-55分', 'early'), ('非保持時0-55分', 'out_early')):
        f = fit(team['rows'], key)
        if f: checks[label] = [{k: x[k] for k in ('formation', 'cost_per_player')}
                               for x in f['ranking'][:3]]
    return windows, checks


def main():
    out = dict(definition='冒頭docstring参照。主判定=保持時平均位置、55分で切る、'
                          '候補18形へ最適割当、異常レコードは位置のみ。', matches=[])
    slot_of = {}   # (date, pid, window) -> slot
    for p in sorted((BASE / 'data/2029-30/fmlens').glob('*.fmlens')):
        date = p.name[:10]; teams = load_match(p); entry = dict(date=date, teams={})
        for t, team in teams.items():
            windows, checks = identify(team)
            for label, w in windows.items():
                for pid, a in w['slots'].items():
                    slot_of[(date, int(pid), label)] = a['slot']
            players = []
            for r in team['rows']:
                q = {k: r[k] for k in ('pid', 'slot', 'name', 'shirt', 'registered',
                                       'anomalous', 'min0', 'min1', 'avg')}
                q['identified'] = {}
                for label, w in windows.items():
                    a = w['slots'].get(str(r['pid']))
                    if a:
                        mins = r['min1'] - r['min0']
                        q['identified'][label] = dict(
                            a, oi_press=a['slot'] in OI_PRESS, oi_mark=a['slot'] in OI_MARK,
                            confidence='低' if mins < 15 or a['cost'] > 8 else
                                       '中' if a['cost'] > 5 or '最近傍' in a['basis'] else '高')
                players.append(q)
            entry['teams'][t] = dict(name=team['name'], subs=team['subs'],
                                     windows={k: {x: v[x] for x in v if x != 'slots'}
                                              for k, v in windows.items()},
                                     checks=checks, players=players)
            w = windows['0-55分']
            print(date, team['name'][:24], w['formation'], w['cost_per_player'],
                  '差', w['margin_to_second'], w['confidence'],
                  '| 55分以降', windows.get('55分以降', {}).get('formation'))
        out['matches'].append(entry)

    # OI判別不能917回の振り分け（相手受領、時刻で時間帯を選ぶ）
    oi = json.loads((BASE / 'oi-effect-pilot-2026-12-11.json').read_text())
    rows = [r for r in oi['rows'] if r['side'] == '相手' and r['category'] == '判別不能(DM/MC)']
    mapped = []
    for r in rows:
        label = '0-55分' if r['minute'] < 55 else '55分以降'
        slot = slot_of.get((r['date'], r['receiver_id'], label)) or \
            slot_of.get((r['date'], r['receiver_id'], '0-55分'))
        mapped.append(dict(date=r['date'], minute=r['minute'], receiver=r['receiver'],
                           receiver_id=r['receiver_id'], registered=r['registered'],
                           slot=slot, oi_mark=(slot in OI_MARK) if slot else None,
                           defender_m=r['defender_m'], third=r['third'], lane3=r['lane3']))
    cnt = collections.Counter(m['slot'] for m in mapped)
    by_match = {}
    for m in mapped:
        by_match.setdefault(m['date'], collections.Counter())[m['slot']] += 1
    import statistics as st
    def summ(sel):
        s = [m for m in mapped if sel(m)]
        return dict(n=len(s), player_matches=len({(m['date'], m['receiver_id']) for m in s}),
                    matches=len({m['date'] for m in s}),
                    defender_m_median=round(st.median(m['defender_m'] for m in s), 2) if s else None)
    out['oi_917'] = dict(
        n=len(rows), by_slot=dict(cnt), by_match={k: dict(v) for k, v in by_match.items()},
        contrasts=dict(
            DMC_マーク指定=summ(lambda m: m['slot'] == 'DMC'),
            DMCL_DMCR_無指定=summ(lambda m: m['slot'] in ('DMCL', 'DMCR')),
            MFCL_MFCR_マーク指定=summ(lambda m: m['slot'] in ('MFCL', 'MFCR')),
            MFC_無指定=summ(lambda m: m['slot'] == 'MFC'),
            その他=summ(lambda m: m['slot'] not in ('DMC', 'DMCL', 'DMCR', 'MFCL', 'MFCR', 'MFC'))),
        rows=mapped)
    print('OI917', len(rows), dict(cnt), out['oi_917']['contrasts'])
    (BASE / 'formation-identification-2026-12-11.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    figure(out)


def figure(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for f in font_manager.findSystemFonts():
        if 'NotoSansCJK' in f or 'NotoSerifCJK' in f:
            font_manager.fontManager.addfont(f)
    plt.rcParams['font.family'] = [f.name for f in font_manager.fontManager.ttflist
                                   if 'CJK' in f.name][:1] or ['DejaVu Sans']
    fig, axes = plt.subplots(6, 3, figsize=(15, 19))
    panels = [(m['date'], t) for m in out['matches'] for t in m['teams'].values()]
    for ax, (date, team) in zip(axes.flat, panels):
        # 共通座標: 横=ay（攻撃は右）、縦=lx（自チームの左が上）。実寸 halfL50.3/halfW34.3
        ax.set_xlim(-52, 52); ax.set_ylim(-36, 36); ax.set_aspect('equal'); ax.axis('off')
        ax.add_patch(plt.Rectangle((-50.3, -34.3), 100.6, 68.6, fc='#1e5c34', ec='w'))
        ax.plot([0, 0], [-34.3, 34.3], 'w', lw=.8)
        ax.add_patch(plt.Circle((0, 0), 9.15, fill=False, ec='w', lw=.8))
        for x0 in (-50.3, 33.8):
            ax.add_patch(plt.Rectangle((x0, -20.16), 16.5, 40.32, fill=False, ec='w', lw=.8))
        w = team['windows']['0-55分']
        for r in team['players']:
            a = r['identified'].get('0-55分'); avg = r['avg'].get('in_early')
            if not a or not avg or '最近傍' in a['basis']: continue
            c = '#ffd400' if a['slot'] in ('DMC', 'DMCL', 'DMCR') else \
                '#ff8c42' if a['slot'] in ('MFC', 'MFCL', 'MFCR') else 'white'
            ax.scatter(avg['ay'], avg['lx'], s=170, c=c, ec='#0b2535', zorder=3)
            ax.text(avg['ay'], avg['lx'], str(r['shirt'] or ''), ha='center', va='center',
                    fontsize=7, zorder=4, color='#0b2535', weight='bold')
            ax.text(avg['ay'], avg['lx'] - 4.6, a['slot'], ha='center', fontsize=6.5,
                    color='white', zorder=4)
        ax.set_title(f"{date} {team['name'][:20]}\n{w['formation']}  差{w['margin_to_second']} 確からしさ{w['confidence']}",
                     fontsize=10)
    fig.suptitle('保持時平均位置（0-55分、主11人）と同定した枠 — 黄=DM線 橙=MC線、攻撃は右・自チームの左が上\n'
                 '左右検算: 自チーム左WB Kitahara(#3)は全試合で上側、右のShimabukuro(#17)は下側。'
                 '浦和は3CB+両WBまで正しく、中央2枚の線と前線の幅で外した既知例', fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, .965))
    fig.savefig(BASE / 'formation-identification-2026-12-11.png', dpi=130)


if __name__ == '__main__':
    main()
