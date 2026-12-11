#!/usr/bin/env python3
"""Q-113 F-05再検証。現行定義そのまま、既存明細1031局面のみ。
足すのは今夜の感度だけ: 保持者一致/代替、試合除去・ベレーザ除外の標準化、
30秒窓境界と保持表示遅れ(Q-060/Q-066)、待ち時間、露出時間あたり(処置後・記述のみ)、
xG集中、正確区間。判定は動かさない。卒業は3試合追加後の条件のまま。"""
import json, math, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
H=Path(__file__).parent
d=json.loads((H/'f05-window-fixed-2026-12-11.json').read_text()); S=d['segments']
SEC='確保（後ろ・横）'; FWD='前'
main=[r for r in S if r['team']=='ノジマ' and r['bundle'] and r['regain_ay']<=0]
assert len(main)==581 and Counter(r['bundle'] for r in main)=={SEC:211,FWD:370}
def shots(r,w=30,origin=0): return [s for s in r['shots'] if s['sec']-origin<=w] if w else r['shots']
def summ(rs,w=30):
    if not rs: return {'n':0}
    k=sum(bool(shots(r,w)) for r in rs); x=sum(s['xg'] for r in rs for s in shots(r,w))
    z=1.959964;p=k/len(rs);dn=1+z*z/len(rs);c=(p+z*z/(2*len(rs)))/dn;h=z*math.sqrt(p*(1-p)/len(rs)+z*z/(4*len(rs)**2))/dn
    return {'n':len(rs),'shot_segments':k,'pct':round(100*p,1),'wilson':[round(100*max(0,c-h),1),round(100*min(1,c+h),1)],
      'shots':sum(len(shots(r,w)) for r in rs),'xg':round(x,4),'xg_per':round(x/len(rs),4),
      'dur_med':round(st.median([r['dur_poss_s'] for r in rs]),2)}
def std(rows,w=30):
    layers=defaultdict(list)
    for r in rows: layers[(r['ay_band'],r['winner_facing'],r['method_proxy2'])].append(r)
    cov={k:v for k,v in layers.items() if {r['bundle'] for r in v}>={SEC,FWD}}
    tot=sum(len(v) for v in cov.values()); out={'covered':tot,'target':len(rows),'layers':len(cov)}
    for b in (SEC,FWD):
        pct=xg=0
        for v in cov.values():
            rs=[r for r in v if r['bundle']==b]; wt=len(v)/tot
            pct+=wt*sum(bool(shots(r,w)) for r in rs)/len(rs)
            xg+=wt*sum(s['xg'] for r in rs for s in shots(r,w))/len(rs)
        out[b]={'pct':round(100*pct,1),'xg_per':round(xg,4),'n':sum(r['bundle']==b for r in rows)}
    out['diff_pt']=round(out[SEC]['pct']-out[FWD]['pct'],1); out['diff_xg']=round(out[SEC]['xg_per']-out[FWD]['xg_per'],4)
    return out
def both(rows,w=30): return {'raw':{b:summ([r for r in rows if r['bundle']==b],w) for b in (SEC,FWD)},'standardized':std(rows,w)}
out={}
out['reproduction']={'main_30s':both(main),'expected_std_diff_pt':-1.2}
assert out['reproduction']['main_30s']['standardized']['diff_pt']==-1.2
out['holder_match']=both([r for r in main if r['winner_from_holder']])
out['holder_substitute']=both([r for r in main if not r['winner_from_holder']])
out['holder_match_60s']=both([r for r in main if r['winner_from_holder']],60)
out['holder_match_all']=both([r for r in main if r['winner_from_holder']],None)
out['no_beleza']=both([r for r in main if not r['beleza_match']])
out['wait_le_10']=both([r for r in main if r['wait_to_first_ball_s']<=10])
out['wait_gt_10']=both([r for r in main if r['wait_to_first_ball_s']>10])
out['lomo']={}
for date in sorted({r['date'] for r in main}):
    rows=[r for r in main if r['date']!=date]
    out['lomo'][date]={'dropped':len(main)-len(rows),'std30':std(rows),'raw':{b:summ([r for r in rows if r['bundle']==b]) for b in (SEC,FWD)}}
# boundary: display lag means true elapsed can be longer; also symmetric
out['boundary']={}
for delta in (0.25,0.5,1.0,2.0):
    out['boundary'][str(delta)]={}
    for b in (SEC,FWD):
        rs=[r for r in main if r['bundle']==b]
        near=[r for r in rs if any(abs(s['sec']-30)<=delta for s in r['shots'])]
        out['boundary'][str(delta)][b]={'segments':len(near),'secs':sorted(s['sec'] for r in near for s in r['shots'] if abs(s['sec']-30)<=delta)}
out['shot_secs_20_40']={b:sorted(s['sec'] for r in main if r['bundle']==b for s in r['shots'] if 20<=s['sec']<=40) for b in (SEC,FWD)}
# exposure descriptive: minutes at risk in first 30s (censor at segment end; not causal)
out['exposure_30s']={}
for b in (SEC,FWD):
    rs=[r for r in main if r['bundle']==b]; mins=sum(min(r['dur_poss_s'],30) for r in rs)/60
    k=sum(bool(shots(r)) for r in rs); x=sum(s['xg'] for r in rs for s in shots(r))
    out['exposure_30s'][b]={'segment_minutes':round(mins,1),'shot_segments_per_100min':round(100*k/mins,2),'xg_per_100min':round(100*x/mins,3),
      'ended_before_30':sum(r['dur_poss_s']<30 for r in rs),'n':len(rs)}
# concentration
out['concentration']={}
for w,label in ((30,'30s'),(None,'all')):
    out['concentration'][label]={}
    for b in (SEC,FWD):
        vals=sorted([(sum(s['xg'] for s in shots(r,w)),r['date']) for r in main if r['bundle']==b and shots(r,w)],reverse=True)
        tot=sum(v for v,_ in vals)
        out['concentration'][label][b]={'shot_segments':len(vals),'xg':round(tot,4),
          'top1_share_pct':round(100*vals[0][0]/tot,1) if tot else None,
          'top3_share_pct':round(100*sum(v for v,_ in vals[:3])/tot,1) if tot else None,
          'by_date':dict(Counter(dt for _,dt in vals))}
out['score_time_raw']={}
for key in ('score_diff','time_band'):
    out['score_time_raw'][key]={str(v):{b:summ([r for r in main if r['bundle']==b and r[key]==v]) for b in (SEC,FWD)} for v in sorted({r[key] for r in main},key=str)}

out['holder_diagnostics']={}
for h,label in ((True,'match'),(False,'substitute')):
 for b in (SEC,FWD):
  rs=[r for r in main if r['winner_from_holder']==h and r['bundle']==b]
  out['holder_diagnostics'][label+'/'+b]={'n':len(rs),'wait_med':round(st.median([r['wait_to_first_ball_s'] for r in rs]),2),
   'wait_gt10':sum(r['wait_to_first_ball_s']>10 for r in rs),'sec_to_first_med':round(st.median([r['sec_to_first'] for r in rs]),2),
   'sec_to_first_gt20':sum(r['sec_to_first']>20 for r in rs),'ay_med':round(st.median([r['regain_ay'] for r in rs]),1),
   'method':dict(Counter(r['method'] for r in rs))}
out['holder_match_wait_le10']=both([r for r in main if r['winner_from_holder'] and r['wait_to_first_ball_s']<=10])
# first-ball origin by holder (30s of actual play), raw only
def summ_origin(rs):
 k=sum(any(s['sec']-r['wait_to_first_ball_s']<=30 for s in r['shots']) for r in rs)
 x=sum(s['xg'] for r in rs for s in r['shots'] if s['sec']-r['wait_to_first_ball_s']<=30)
 return {'n':len(rs),'shot_segments':k,'pct':round(100*k/len(rs),1),'xg_per':round(x/len(rs),4)}
out['first_ball_origin_30s']={lab:{b:summ_origin([r for r in rows if r['bundle']==b]) for b in (SEC,FWD)}
 for lab,rows in (('all',main),('match',[r for r in main if r['winner_from_holder']]),('substitute',[r for r in main if not r['winner_from_holder']]))}

(H/'recheck-f05-2026-12-11-night.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))

import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if 'NotoSansCJK' in f or 'NotoSansJP' in f:
        plt.rcParams['font.family']=font_manager.FontProperties(fname=f).get_name(); break
fig,ax=plt.subplots(1,3,figsize=(15,4.6))
groups=['全体\n581','保持者一致\n316','代替\n265','待ち10秒以下\n403','ベレーザ除外\n452']
keys=[out['reproduction']['main_30s'],out['holder_match'],out['holder_substitute'],out['wait_le_10'],out['no_beleza']]
ax[0].bar([x-.2 for x in range(5)],[k['standardized'][SEC]['pct'] for k in keys],.4,label='確保',color='#2b6cb0')
ax[0].bar([x+.2 for x in range(5)],[k['standardized'][FWD]['pct'] for k in keys],.4,label='前',color='#c05621')
ax[0].set_xticks(range(5),groups,fontsize=8); ax[0].set_ylabel('30秒シュート率 %（標準化）'); ax[0].legend(); ax[0].set_title('同定経路で向きが割れる')
labs=['一致・確保','一致・前','代替・確保','代替・前']
vals=[out['holder_diagnostics'][k]['sec_to_first_med'] for k in ('match/'+SEC,'match/'+FWD,'substitute/'+SEC,'substitute/'+FWD)]
ax[1].barh(labs,vals,color='#2c7a7b'); ax[1].axvline(30,color='#c53030',ls='--')
for i,v in enumerate(vals): ax[1].text(v+.5,i,f'{v}秒',va='center')
ax[1].set_xlim(0,34); ax[1].set_xlabel('1本目までの中央値（秒）／赤=30秒窓'); ax[1].set_title('代替・確保は窓の大半が待ち時間')
dates=list(out['lomo']); ax[2].bar(range(len(dates)),[out['lomo'][d]['std30']['diff_pt'] for d in dates],color='#718096')
ax[2].axhline(0,color='k',lw=1); ax[2].axhline(-1.2,color='#c53030',ls='--',label='全体 -1.2pt')
ax[2].set_xticks(range(len(dates)),[d[5:] for d in dates],rotation=45,fontsize=8); ax[2].set_ylabel('確保−前（pt）'); ax[2].set_title('1試合抜き（30秒・標準化）'); ax[2].legend(fontsize=8)
fig.tight_layout(); fig.savefig(H/'recheck-f05-2026-12-11-night.png',dpi=160)
