#!/usr/bin/env python3
"""Q-111 既存項目再検証2: T-04 / T-18。

選定: 未解決17件のうち2026-12-11夜に触れていない5件
(T-01/T-04/F-05/T-18/F-22)。F-22は約束で出さない。T-01は
「シーズン中は保留、途中で数字をのぞかない」(analysis-data-index)
ため対象外。残り3件で測定ファイルの古い順に T-04 (2026-12-10 22:20)
と T-18 (2026-12-11 01:19)。F-05 は同日11:58測定済みで次点。

定義は各項目の現行定義のまま。新規定義は作らない。足すのは
今夜の教訓の感度だけ: (a) 窓を固定した読み (局面全体は長い局面ほど
到達・シュートが付きやすい), (b) 試合を1つ抜く/ベレーザ除外,
(c) 判断点を局面単位に畳む (回数!=局面数), (d) セットプレー区間内
を分ける, (e) 小母数の正確区間・Poisson-binomial。
既存明細JSONのみ。新規抽出なし。判定は動かさない。
"""
import json, math, statistics as st
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
def load(f): return json.loads((HERE/f).read_text())
def med(x): return round(st.median(x),2) if x else None
def wilson(k,n,z=1.959964):
    if not n: return None
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [round(max(0,c-h)*100,1), round(min(1,c+h)*100,1)]
def fisher2(a,b,c,d):
    # two-sided exact, small tables
    n=a+b+c+d; r1=a+b; c1=a+c
    def prob(x):
        return math.comb(c1,x)*math.comb(n-c1,r1-x)/math.comb(n,r1)
    lo=max(0,r1-(n-c1)); hi=min(r1,c1); p0=prob(a)
    return round(sum(prob(x) for x in range(lo,hi+1) if prob(x)<=p0+1e-12),4)

out={}
# ---------- T-04 ----------
rows=load('downstream-t09-t04-f13-2026-12-11.json')['T-04']['rows']
assert len(rows)==37
sec=[r for r in rows if r['group'].startswith('確保')]
direct=[r for r in rows if r['group']=='候補へ・つながった']
assert (len(sec),len(direct))==(20,7)
def t04summ(rs):
    return dict(n=len(rs), reach=sum(r['reach_final'] for r in rs),
      box=sum(r['box'] for r in rs), shots=sum(r['shots'] for r in rs),
      xg=round(sum(r['xg'] for r in rs),4),
      remain_med=med([r['remain_sec'] for r in rs]),
      sec_to_final_med=med([r['sec_to_final'] for r in rs if r['sec_to_final'] is not None]),
      reach_15s=sum(1 for r in rs if r['sec_to_final'] is not None and r['sec_to_final']<=15),
      reach_30s=sum(1 for r in rs if r['sec_to_final'] is not None and r['sec_to_final']<=30),
      shots_15s=sum(sum(1 for s in r['shot_secs'] if s<=15) for r in rs),
      shots_30s=sum(sum(1 for s in r['shot_secs'] if s<=30) for r in rs),
      setpiece_after=sum(r['setpiece_after'] for r in rs),
      gk_actor=sum(1 for r in rs if r['actor'] in ('Uruha Iwasaki','Momoka Ikeda')),
      dates=sorted(Counter(r['date'] for r in rs).items()))
t04={'secure':t04summ(sec),'direct':t04summ(direct),
 'secure_no_beleza':t04summ([r for r in sec if not r['beleza']]),
 'direct_no_beleza':t04summ([r for r in direct if not r['beleza']]),
 'secure_fp_only':t04summ([r for r in sec if r['actor'] not in ('Uruha Iwasaki','Momoka Ikeda')]),
 'direct_fp_only':t04summ([r for r in direct if r['actor'] not in ('Uruha Iwasaki','Momoka Ikeda')]),
 'shot_secs_secure':[s for r in sec for s in r['shot_secs']],
 'wilson_box_secure':wilson(sum(r['box'] for r in sec),20),
 'wilson_box_direct':wilson(sum(r['box'] for r in direct),7),
 'fisher_box':fisher2(sum(r['box'] for r in sec),20-sum(r['box'] for r in sec),
                      sum(r['box'] for r in direct),7-sum(r['box'] for r in direct)),
 'fisher_reach':fisher2(sum(r['reach_final'] for r in sec),20-sum(r['reach_final'] for r in sec),
                      sum(r['reach_final'] for r in direct),7-sum(r['reach_final'] for r in direct)),
 'lomo_secure_box':{d:[sum(r['box'] for r in sec if r['date']!=d),sum(1 for r in sec if r['date']!=d)]
                   for d in sorted({r['date'] for r in sec})},
 'remain_over_30s':[sum(r['remain_sec']>30 for r in sec),sum(r['remain_sec']>30 for r in direct)],
 'candidate_touched_secure':sum(r['candidate_touched_later'] for r in sec)}
out['T-04']=t04

# ---------- T-18 ----------
d=load('daytime-f15-t18-2026-12-11.json')['t18']
shots=d['shots']['detail']; rec=d['reception_records']
assert (len(shots),len(rec))==(15,205)
# Poisson-binomial P(goals>=6) with each xg as p
dist=[1.0]
for s in shots:
    p=min(1,s['xg']); nd=[0.0]*(len(dist)+1)
    for i,v in enumerate(dist): nd[i]+=v*(1-p); nd[i+1]+=v*p
    dist=nd
op=[s for s in shots if not s['in_setpiece_interval']]
dist_op=[1.0]
for s in op:
    p=min(1,s['xg']); nd=[0.0]*(len(dist_op)+1)
    for i,v in enumerate(dist_op): nd[i]+=v*(1-p); nd[i+1]+=v*p
    dist_op=nd
g_op=sum(s['goal'] for s in op)
rows18=load('t18-otake-not-chosen-2026-12-11.json')['rows']
assert len(rows18)==1553
def tiers(rs):
    free=[r for r in rs if r['free'] and r['course_open']]
    return dict(n=len(rs),chosen=sum(r['chosen'] for r in rs),
      free_open=len(free),free_open_chosen=sum(r['chosen'] for r in free),
      seqs=len({(r['date'],tuple(r['seq']) if isinstance(r['seq'],list) else r['seq']) for r in rs}),
      free_open_seqs=len({(r['date'],tuple(r['seq']) if isinstance(r['seq'],list) else r['seq']) for r in free}))
# seq-level: seqs containing >=1 free+open point, was she chosen at any point in seq?
byseq=defaultdict(list)
for r in rows18: byseq[(r['date'],tuple(r['seq']) if isinstance(r['seq'],list) else r['seq'])].append(r)
fo_seqs={k:v for k,v in byseq.items() if any(r['free'] and r['course_open'] for r in v)}
near=[r for r in rows18 if r['dist_m']<15]
near_fo=[r for r in near if r['free'] and r['course_open']]
t18=dict(shots=len(shots),goals=sum(s['goal'] for s in shots),
 xg=round(sum(s['xg'] for s in shots),4),
 central_box=sum(1 for s in shots if s['lane']=='中央' and s['in_box']),
 p_goals_ge_6=round(sum(dist[6:]),4),
 op=dict(n=len(op),goals=g_op,xg=round(sum(s['xg'] for s in op),4),
         central_box=sum(1 for s in op if s['lane']=='中央' and s['in_box']),
         p_goals_ge_obs=round(sum(dist_op[g_op:]),4)),
 shots_by_date=sorted(Counter(s['date'] for s in shots).items()),
 xg_top3_share=round(sum(sorted((s['xg'] for s in shots),reverse=True)[:3])/sum(s['xg'] for s in shots)*100,1),
 lomo={dt:dict(n=sum(1 for s in shots if s['date']!=dt),
               goals=sum(s['goal'] for s in shots if s['date']!=dt),
               xg=round(sum(s['xg'] for s in shots if s['date']!=dt),3))
       for dt in sorted({s['date'] for s in shots})},
 no_beleza_shots=sum(1 for s in shots if not s['beleza']),
 judgment=tiers(rows18),
 judgment_no_beleza=tiers([r for r in rows18 if r['date'] not in ('2029-09-16','2029-10-20')]),
 seq_level=dict(seqs=len(byseq), free_open_seqs=len(fo_seqs),
   free_open_seq_chosen_any=sum(1 for v in fo_seqs.values() if any(r['chosen'] for r in v)),
   points_per_seq_med=med([len(v) for v in byseq.values()])),
 near15=dict(n=len(near),chosen=sum(r['chosen'] for r in near),
   free_open=len(near_fo),free_open_chosen=sum(r['chosen'] for r in near_fo)),
 in_box_fo=sum(1 for r in rows18 if r['in_box'] and r['free'] and r['course_open']),
 in_box=sum(1 for r in rows18 if r['in_box']))
out['T-18']=t18
(HERE/'recheck-2-2026-12-11-night.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
print(json.dumps(out,ensure_ascii=False,indent=1))

# figure
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if 'NotoSansCJK' in f or 'NotoSansJP' in f:
        plt.rcParams['font.family']=font_manager.FontProperties(fname=f).get_name(); break
fig,ax=plt.subplots(1,3,figsize=(15,4.6))
labels=['到達\n局面全体','到達\n15秒内','エリア','シュート\n局面全体','シュート\n15秒内']
s,dv=t04['secure'],t04['direct']
ax[0].bar([x-.2 for x in range(5)],[s['reach']/20*100,s['reach_15s']/20*100,s['box']/20*100,s['shots']/20*100,s['shots_15s']/20*100],.4,label='確保20局面',color='#2b6cb0')
ax[0].bar([x+.2 for x in range(5)],[dv['reach']/7*100,dv['reach_15s']/7*100,dv['box']/7*100,dv['shots']/7*100,dv['shots_15s']/7*100],.4,label='直行7局面',color='#c05621')
ax[0].set_xticks(range(5),labels,fontsize=8); ax[0].set_ylabel('% (シュートは本/局面)'); ax[0].legend(fontsize=8); ax[0].set_title('T-04 窓を固定すると',fontsize=11)
ax[1].bar(range(len(dist)),[x*100 for x in dist],color='#718096')
ax[1].bar(range(6,len(dist)),[x*100 for x in dist[6:]],color='#2b6cb0')
ax[1].set_xlabel('得点数 (xGを確率と置く)'); ax[1].set_ylabel('%'); ax[1].set_title(f"T-18 15本・xG{t18['xg']}で6得点以上 {t18['p_goals_ge_6']*100:.1f}%",fontsize=11)
j=t18['judgment']; sl=t18['seq_level']
ax[2].barh(['判断点','局面','フリー+非遮断の点','その局面','うち選ばれた局面'],
 [j['n'],sl['seqs'],j['free_open'],sl['free_open_seqs'],sl['free_open_seq_chosen_any']],color='#2c7a7b')
for i,v in enumerate([j['n'],sl['seqs'],j['free_open'],sl['free_open_seqs'],sl['free_open_seq_chosen_any']]):
    ax[2].text(v+20,i,str(v),va='center',fontsize=9)
ax[2].set_xlim(0,1800); ax[2].set_title('T-18 判断点→局面に畳む',fontsize=11); ax[2].tick_params(labelsize=8)
fig.tight_layout(); fig.savefig(HERE/'recheck-2-2026-12-11-night.png',dpi=160)
