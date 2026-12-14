#!/usr/bin/env python3
"""Q-038 定点観測11行の現行値と「1試合で累計が動く幅」(2026-12-11夜, ノエル)

正本: fixed-observation-backlog-2026-12-11.md 末尾「5. 定点観測」11行。
既存明細からの切り出しのみ(新規の大集計・定義変更なし)。決定C維持。
幅の作り方(事前の読み方の目安であり承認済み閾値ではない):
  既存9試合の各試合を「10試合目がその試合と全く同じ分子・分母だった」
  シナリオとして現在の9試合累計へ足し直し、累計値の9通りの範囲を取る。
  分布の仮定もブートストラップも使わない。相手・展開の違いは含まない
  ため、実際の次戦がこの範囲の外へ出ることは普通にありうる。
  中央値指標はその試合の行を明細へ足して中央値を取り直す。
出力: fixed-observation-current-2026-12-11.json (試合×行×指標) と図1点。
索引・キュー・work-time-estimates は触らない。
"""
import json, statistics as st
from pathlib import Path
B = Path(__file__).parent
J = lambda f: json.loads((B/f).read_text())
DATES = ['2029-08-26','2029-09-01','2029-09-16','2029-09-22','2029-09-26',
         '2029-10-07','2029-10-13','2029-10-20','2029-10-24']
BELEZA = {'2029-09-16','2029-10-20'}  # 明細の beleza フラグで検算する
FF='走って（4.5m/s超）・前向き'; FNF='走って（4.5m/s超）・前向きでない'
SF='走らず（4.5m/s以下）・前向き'; SNF='走らず（4.5m/s以下）・前向きでない'
G4=[FF,FNF,SF,SNF]; GSHORT={FF:'走って前向き',FNF:'走って前向きでない',SF:'走らず前向き',SNF:'走らず前向きでない'}

e261 = J('t20-261-entries-canonical-2026-12-11.json')['records']
cc   = J('t20-cross-conditions-f13-subs-2026-12-11.json')
cross, f13 = cc['T-20D']['rows'], cc['F-13C']['rows']
opp  = J('t20-opponent-contrast-2026-12-11.json')['teams']
t18p = J('t18-otake-not-chosen-2026-12-11.json')['rows']
t18s = J('daytime-f15-t18-2026-12-11.json')['t18']['shots']['detail']
mate = J('t20-origin-denominator-2026-12-11.json')['mate_27pct']['ledger']
assert {r['date'] for r in e261 if r['beleza']} == BELEZA
assert len(e261)==261 and len(cross)==174 and len(f13)==942 and len(t18p)==1553

def summ(per, kind='rate'):
    """per: {date:(num,den)} -> 現在値・試合間ばらつき・10試合目シナリオ範囲"""
    N=sum(v[0] for v in per.values()); D=sum(v[1] for v in per.values())
    cur = N/D if D else None
    vals={d:(n/dd if dd else None) for d,(n,dd) in per.items()}
    obs=[v for v in vals.values() if v is not None]
    scen={d:((N+n)/(D+dd) if D+dd else None) for d,(n,dd) in per.items()}
    sv=list(scen.values())
    return dict(kind=kind, num=round(N,4), den=D, current=cur,
      per_match={d:dict(num=round(per[d][0],4),den=per[d][1],value=vals[d]) for d in DATES},
      match_value_range=[min(obs),max(obs)] if obs else None,
      match_value_median=st.median(obs) if obs else None,
      match_den_range=[min(v[1] for v in per.values()),max(v[1] for v in per.values())],
      match_den_median=st.median([v[1] for v in per.values()]),
      matches_with_zero_den=[d for d in DATES if per[d][1]==0],
      add_one_match_scenarios=scen,
      cumulative_after_one_match_range=[min(sv),max(sv)],
      cumulative_move_range=[min(sv)-cur, max(sv)-cur],
      cumulative_after_one_match_range_nonbeleza=
        [min(scen[d] for d in DATES if d not in BELEZA),
         max(scen[d] for d in DATES if d not in BELEZA)])

def rate(rows, den_f, num_f):
    return summ({d:(sum(1 for r in rows if r['date']==d and den_f(r) and num_f(r)),
                     sum(1 for r in rows if r['date']==d and den_f(r))) for d in DATES})
def mean(rows, den_f, val_f):
    return summ({d:(sum(val_f(r) for r in rows if r['date']==d and den_f(r)),
                     sum(1 for r in rows if r['date']==d and den_f(r))) for d in DATES}, 'mean')
def median_m(rows, den_f, val_f):
    by={d:[val_f(r) for r in rows if r['date']==d and den_f(r) and val_f(r) is not None] for d in DATES}
    allv=[v for vs in by.values() for v in vs]; cur=st.median(allv)
    scen={d:st.median(allv+by[d]) for d in DATES}; sv=list(scen.values())
    obs=[st.median(by[d]) for d in DATES if by[d]]
    return dict(kind='median', num=None, den=len(allv), current=cur,
      per_match={d:dict(num=None,den=len(by[d]),value=st.median(by[d]) if by[d] else None) for d in DATES},
      match_value_range=[min(obs),max(obs)], match_value_median=st.median(obs),
      match_den_range=[min(len(by[d]) for d in DATES),max(len(by[d]) for d in DATES)],
      match_den_median=st.median([len(by[d]) for d in DATES]),
      matches_with_zero_den=[d for d in DATES if not by[d]],
      add_one_match_scenarios=scen, cumulative_after_one_match_range=[min(sv),max(sv)],
      cumulative_move_range=[min(sv)-cur,max(sv)-cur],
      cumulative_after_one_match_range_nonbeleza=
        [min(scen[d] for d in DATES if d not in BELEZA),max(scen[d] for d in DATES if d not in BELEZA)])

ROWS=[]
def add(rid,title,source,note,metrics,headline,extra=None):
    ROWS.append(dict(row=rid,title=title,source=source,note=note,headline=headline,
                     metrics=metrics,extra=extra or {}))

# 1 クロス (定義は原典スクリプトの _M/_C/_S そのまま)
M=lambda c:(c['land_margin_m'] or -99)>0; C=lambda c:c['forward_m']<0
S=lambda c:c['seq_sec'] is not None and c['seq_sec']<=15
add(1,'T-20 クロス','t20-cross-conditions-f13-subs-2026-12-11.json T-20D.rows 174本',
 'ノジマのオープンプレー全クロス。蹴ったレーン別・3つの形は指標側に全部ある。',
 {'通った割合(全クロス)':rate(cross,lambda c:True,lambda c:c['completed']),
  '通った割合(ワイドから)':rate(cross,lambda c:c['kick_lane']=='ワイド',lambda c:c['completed']),
  '通った割合(ハーフスペースから)':rate(cross,lambda c:c['kick_lane']=='ハーフスペース',lambda c:c['completed']),
  '遅い保持で前向き: 全クロス中の割合':rate(cross,lambda c:True,lambda c:not S(c) and not C(c)),
  '遅い保持で前向きのうち通った割合':rate(cross,lambda c:not S(c) and not C(c),lambda c:c['completed']),
  '近さも折り返し向きもないうち通った割合':rate(cross,lambda c:not M(c) and not C(c),lambda c:c['completed']),
  '速い攻撃(保持15秒以内)のうち通った割合':rate(cross,S,lambda c:c['completed'])},
 '遅い保持で前向きのうち通った割合')

# 2 F-13
w=lambda lo,hi: (lambda r: lo<=r['minute']<hi)
add(2,'F-13 終盤の被シュート','同上 F-13C.rows 942局面(セットプレー除外後)',
 '分は相手保持局面の開始分。除外前の行明細は無く、除外前後の併記はこの明細では作れない(無いと明記)。交代時刻は extra。',
 {'75〜84分 被シュート局面率':rate(f13,w(75,84),lambda r:bool(r['shot'])),
  '84分以降 被シュート局面率':rate(f13,w(84,999),lambda r:bool(r['shot'])),
  '75〜84分 xG/局面':mean(f13,w(75,84),lambda r:r['xg']),
  '84分以降 xG/局面':mean(f13,w(84,999),lambda r:r['xg']),
  '75〜84分 被シュート本数/局面':mean(f13,w(75,84),lambda r:len(r['shots'])),
  '84分以降 被シュート本数/局面':mean(f13,w(84,999),lambda r:len(r['shots']))},
 '84分以降 被シュート局面率',
 {'substitution_windows':{d:dict(nojima=[x['minute'] for x in cc['F-13C']['subs'][d]['nojima_windows']],
                                 opponent=[x['minute'] for x in cc['F-13C']['subs'][d]['opp_windows']]) for d in DATES}})

opp261=lambda r:r['team']=='相手'
add(3,'T-20 守備側(1) 相手の走って前向きの進入者','t20-261-entries-canonical-2026-12-11.json',
 '分母は相手の進入者あり94局面(到達243局面は指標側)。',
 {'走って前向き/進入者あり':rate(e261,opp261,lambda r:r['group']==FF),
  '走って前向き/エリア到達':summ({d:(sum(1 for r in e261 if r['date']==d and opp261(r) and r['group']==FF),
        sum(1 for r in opp['相手']['records'] if r['date']==d)) for d in DATES}),
  'その局面のxG/局面':mean(e261,lambda r:opp261(r) and r['group']==FF,lambda r:r['xg']),
  'その局面のシュート率':rate(e261,lambda r:opp261(r) and r['group']==FF,lambda r:r['shots']>0)},
 '走って前向き/進入者あり')

add(4,'T-20 守備側(2) 中央エリアで受けられた','同上',
 '受けた場所が中央レーンかつエリア内(where_reception_region=中央エリア、座標でも15局面で一致)。',
 {'中央エリア受領/進入者あり':rate(e261,opp261,lambda r:r['where_reception_region']=='中央エリア'),
  'その局面のxG/局面':mean(e261,lambda r:opp261(r) and r['where_reception_region']=='中央エリア',lambda r:r['xg']),
  'その局面のシュート率':rate(e261,lambda r:opp261(r) and r['where_reception_region']=='中央エリア',lambda r:r['shots']>0)},
 '中央エリア受領/進入者あり')

orec=opp['相手']['records']
add(5,'T-20 守備側(3) 手前側からの供給が通った割合','t20-opponent-contrast-2026-12-11.json 相手243局面',
 '運びは定義上「いた」側。運びの局面数は extra。',
 {'手前側: 受け手・保持者あり/進入':rate(orec,lambda r:r['entry_edge']=='手前側の線から',
        lambda r:r['controlled']=='受け手・保持者あり'),
  '側面: 受け手・保持者あり/進入':rate(orec,lambda r:r['entry_edge']=='側面の線から',
        lambda r:r['controlled']=='受け手・保持者あり')},
 '手前側: 受け手・保持者あり/進入',
 {'運び局面数(手前側)':{d:sum(1 for r in orec if r['date']==d and r['entry_edge']=='手前側の線から'
        and r['what_kick']=='運び') for d in DATES}})

add(6,'T-20 走って・前向きでない進入','t20-261-entries-canonical-2026-12-11.json',
 '両チーム合算を主、チーム別併記。',
 {'合算 走って前向きでない/進入者あり':rate(e261,lambda r:True,lambda r:r['group']==FNF),
  '合算 そのxG/局面':mean(e261,lambda r:r['group']==FNF,lambda r:r['xg']),
  '合算 対照 走って前向きのxG/局面':mean(e261,lambda r:r['group']==FF,lambda r:r['xg']),
  'ノジマ 走って前向きでない/進入者あり':rate(e261,lambda r:r['team']=='ノジマ',lambda r:r['group']==FNF),
  '相手 走って前向きでない/進入者あり':rate(e261,opp261,lambda r:r['group']==FNF)},
 '合算 そのxG/局面')

lead=lambda r:r['supply_lead_m'] is not None
add(7,'T-20 リード14m超の進入','同上(パス・クロス160局面、運び101は分母外)',
 '帯は事前固定のまま。帯別xGは指標側。',
 {'リード14m超/パス・クロス':rate(e261,lead,lambda r:r['supply_lead_m']>14),
  '3m以下 xG/局面':mean(e261,lambda r:lead(r) and r['supply_lead_m']<=3,lambda r:r['xg']),
  '3〜14m xG/局面':mean(e261,lambda r:lead(r) and 3<r['supply_lead_m']<=14,lambda r:r['xg']),
  '14m超 xG/局面':mean(e261,lambda r:lead(r) and r['supply_lead_m']>14,lambda r:r['xg']),
  '14m超 シュート率':rate(e261,lambda r:lead(r) and r['supply_lead_m']>14,lambda r:r['shots']>0)},
 '14m超 xG/局面')

add(8,'T-20 シュートの後のコーナー','同上',
 '切断はコーナー/FK。シュートなし側も併記。',
 {'シュートあり局面のコーナー切断率':rate(e261,lambda r:r['shots']>0,lambda r:r['cut_kind']=='コーナー'),
  'シュートなし局面の切断率(コーナー/FK)':rate(e261,lambda r:r['shots']==0,lambda r:bool(r['cut_kind']))},
 'シュートあり局面のコーナー切断率')

cells={}
for band in ['角度10度未満','角度10〜20度','角度20度以上']:
    for g in G4:
        f=lambda r,b=band,g=g:r['angle_band3']==b and r['group']==g
        cells[f'{band}×{GSHORT[g]}']=dict(
          n=sum(1 for r in e261 if f(r)),
          xg_per=mean(e261,f,lambda r:r['xg']) if any(f(r) for r in e261) else None,
          shot_rate=rate(e261,f,lambda r:r['shots']>0),
          entrant_shoots=sum(1 for r in e261 if f(r) and r['down_entrant_shoots']),
          goals=sum(r['goals'] for r in e261 if f(r)),
          per_match_n={d:sum(1 for r in e261 if r['date']==d and f(r)) for d in DATES})
add(9,'T-20 進入者の横位置・ゴール角度(12セル+距離)','同上',
 '12セル全部は extra.cells。チーム別×12セルは基準値を置かない約束どおり作っていない。',
 {'角度20度以上/進入者あり':rate(e261,lambda r:True,lambda r:r['angle_band3']=='角度20度以上'),
  '20度以上×走って前向きでない のxG/局面(小仮説2のセル)':
     mean(e261,lambda r:r['angle_band3']=='角度20度以上' and r['group']==FNF,lambda r:r['xg']),
  '進入角度 中央値(度)':median_m(e261,lambda r:True,lambda r:r['entry_angle_deg']),
  '進入時点のゴール中央までの距離 中央値(m)':median_m(e261,lambda r:True,lambda r:r['entrant_goal_dist_m']),
  '|lx| 中央値(m)':median_m(e261,lambda r:True,lambda r:r['entry_abs_lx'])},
 '20度以上×走って前向きでない のxG/局面(小仮説2のセル)', {'cells':cells})

add(10,'T-18 Otakeの中央・エリア内の供給',
 't18-otake-not-chosen-2026-12-11.json 判断点1,553回 + daytime-f15-t18-2026-12-11.json シュート15本',
 'シュートは1試合0〜6本で、率より本数の方が実体に近い。',
 {'フリー+コース非遮断で選ばれた割合':rate(t18p,lambda r:r['free'] and r['course_open'],lambda r:r['chosen']),
  '判断点全体で選ばれた割合':rate(t18p,lambda r:True,lambda r:r['chosen']),
  'フリー+コース非遮断/判断点':rate(t18p,lambda r:True,lambda r:r['free'] and r['course_open']),
  '中央かつエリア内のシュート/全シュート':rate(t18s,lambda r:True,lambda r:r['lane']=='中央' and r['in_box']),
  'シュートxG/本':mean(t18s,lambda r:True,lambda r:r['xg'])},
 'フリー+コース非遮断で選ばれた割合',
 {'shots_per_match':{d:sum(1 for r in t18s if r['date']==d) for d in DATES}})

# 11 味方分: 台帳は主対照2群の味方シュート20局面のみ(4群基準値は約束どおり無し)
def mate_metric(gshort, glong, who, kind):
    per={}
    for d in DATES:
        den=sum(1 for r in e261 if r['date']==d and r['group']==glong)
        sel=[r for r in mate if r['date']==d and r['group']==gshort and r['prev_supplier']==who]
        per[d]=(len(sel) if kind=='rate' else sum(r['segment_xg'] for r in sel), den)
    return summ(per, kind)
add(11,'T-20 味方分: 進入者本人が供給した味方シュート',
 't20-origin-denominator-2026-12-11.json mate_27pct.ledger 20局面',
 '既存明細は主対照2群だけ。走らず2群の基準値は明細に無い(事前設計の外で作らない約束)。'
 'シュート距離・角度・秒数は台帳行にあるが6対5局面のため中央値の幅は出さず本数とxGだけ。',
 {'走って前向き: 本人供給の味方シュート/進入':mate_metric('走って前向き',FF,'進入者本人','rate'),
  '走って前向きでない: 本人供給の味方シュート/進入':mate_metric('走って前向きでない',FNF,'進入者本人','rate'),
  '走って前向き: 本人供給分xG/進入':mate_metric('走って前向き',FF,'進入者本人','mean'),
  '走って前向きでない: 本人供給分xG/進入':mate_metric('走って前向きでない',FNF,'進入者本人','mean'),
  '走って前向き: 第三者供給/進入':mate_metric('走って前向き',FF,'第三者','rate'),
  '走って前向きでない: 第三者供給/進入':mate_metric('走って前向きでない',FNF,'第三者','rate')},
 '走って前向き: 本人供給分xG/進入')

out=dict(title='定点観測11行の現行値と1試合で累計が動く幅 (Q-038, 2026-12-11夜)',
  dates=DATES, beleza_dates=sorted(BELEZA),
  method='既存9試合の各試合を10試合目のシナリオとして累計へ足し直した9通りの範囲。'
         '承認済み閾値ではなく読み方の目安の提案。判定・卒業・支持度は動かさない。',
  rows=ROWS)
(B/'fixed-observation-current-2026-12-11.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))

if __name__=='__main__':
    for r in ROWS:
        m=r['metrics'][r['headline']]
        print(r['row'],r['title'][:28],'|',r['headline'],
              f"{m['num']}/{m['den']}={m['current']:.4f}",
              '試合値', [round(x,3) for x in m['match_value_range']], round(m['match_value_median'],3),
              '分母/試合',m['match_den_range'],m['match_den_median'],
              '累計後',[round(x,4) for x in m['cumulative_after_one_match_range']],
              '動き',[round(x,4) for x in m['cumulative_move_range']], m['matches_with_zero_den'])

def figure():
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        try: font_manager.fontManager.addfont(p); plt.rcParams["font.family"]="Noto Sans CJK JP"
        except Exception: pass
    plt.rcParams["axes.unicode_minus"]=False
    fig,axes=plt.subplots(1,2,figsize=(13,6.2),gridspec_kw=dict(width_ratios=[1.25,1]))
    labels=[]; 
    for i,r in enumerate(ROWS):
        m=r['metrics'][r['headline']]; y=len(ROWS)-1-i
        labels.append(f"{r['row']}. {r['title'].replace('T-20 ','')[:22]}\n  分母{m['den']}")
        lo,hi=m['cumulative_move_range']; cur=m['current']
        # left: relative move %
        axes[0].barh(y,100*hi/cur,left=0,color='#2a7f62',height=.55)
        axes[0].barh(y,100*lo/cur,left=0,color='#c0504d',height=.55)
        axes[0].text(100*hi/cur+2,y,f"+{100*hi/cur:.0f}%",va='center',fontsize=9)
        axes[0].text(100*lo/cur-2,y,f"{100*lo/cur:.0f}%",va='center',ha='right',fontsize=9)
        # right: per-match values (dots) scaled to current=1
        for d,v in m['per_match'].items():
            if v['value'] is not None:
                axes[1].plot(v['value']/cur if cur else 0,y,'o',ms=6,
                    color='#c0504d' if d in BELEZA else '#33546d',alpha=.8)
    for ax in axes:
        ax.set_yticks(range(len(ROWS))); ax.grid(axis='x',alpha=.25)
    axes[0].set_yticklabels(list(reversed(labels)),fontsize=9)
    axes[1].set_yticklabels([])
    axes[0].set_xlim(-38,85)
    axes[0].axvline(0,color='k',lw=1); axes[1].axvline(1,color='k',lw=1)
    axes[0].set_xlabel('10試合目を足したときの累計値の動き(現在値比、既存9試合を1つずつ足した範囲)')
    axes[0].set_title('累計は1試合でどれだけ動くか',fontsize=12,loc='left')
    axes[1].set_xlabel('試合ごとの値 ÷ 9試合累計値(赤=ベレーザ戦2試合)')
    axes[1].set_title('試合単体はこんなに荒い',fontsize=12,loc='left')
    fig.suptitle('定点観測11行: 試合単体のばらつきと、累計の動き幅(9試合、見出し指標のみ)',fontsize=14,x=.02,ha='left')
    fig.text(.02,.01,'幅は既存9試合の各試合を10試合目として足し直した範囲で、承認済み閾値ではない。相手・展開が違えば外へ出うる。'
             '小さい分母の行(9行目6局面・11行目58局面のxG)ほど1局面で跳ねる。',fontsize=9)
    fig.tight_layout(rect=[0,.05,1,.94])
    fig.savefig(B/'fixed-observation-current-2026-12-11.png',dpi=180)
if __name__=='__main__': figure()
