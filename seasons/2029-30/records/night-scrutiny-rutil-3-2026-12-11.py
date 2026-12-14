#!/usr/bin/env python3
"""Q-120 ルチル最終検算3: Q-084以降の芯数字を各束の明細行だけから再計算。
集計表・元スクリプトは使わない(表のみの3束は表内の分数→%算術と内訳合計のみ)。
実行: python3 night-scrutiny-rutil-3-2026-12-11.py (files/ 内、数秒)"""
import json, re, statistics as st
from collections import Counter
from pathlib import Path
H = Path(__file__).parent
L = lambda f: json.load(open(H / f))
checks = []
def ck(bundle, label, claimed, got):
    ok = claimed == got
    checks.append((bundle, label, claimed, got, ok))
med = lambda v: round(st.median([x for x in v if x is not None]), 2)
pct = lambda a, b: round(100 * a / b, 1)

# Q-084 クロス全件
r = L('cross-destination-census-2026-12-11.json')['rows']
ck('Q-084','母数274=174+100',(274,174,100),(len(r),sum(x['side']=='ノジマ' for x in r),sum(x['side']=='相手' for x in r)))
for s,exp in [('ノジマ',{'完了':31,'GK':24,'外':18,'種別24処理':39,'他処理・相手保持':59}),
              ('相手',{'完了':12,'GK':18,'外':10,'種別24処理':22,'他処理・相手保持':37})]:
    ck('Q-084',f'{s}行き先5区分',exp,{d:sum(x['side']==s and x['destination']==d for x in r) for d in exp})
ck('Q-084','処理率22.4/22.0',(22.4,22.0),(pct(39,174),pct(22,100)))
ck('Q-084','10秒シュート30/9・完了から25/8',(30,9,25,8),
   (sum(x['shots10_own']>0 for x in r if x['side']=='ノジマ'),sum(x['shots10_own']>0 for x in r if x['side']=='相手'),
    sum(x['shots10_own']>0 for x in r if x['side']=='ノジマ' and x['destination']=='完了'),
    sum(x['shots10_own']>0 for x in r if x['side']=='相手' and x['destination']=='完了')))
ck('Q-084','処理から1/0・他処理4/1',(1,0,4,1),
   tuple(sum(x['shots10_own']>0 for x in r if x['side']==s and x['destination']==d)
         for d in ('種別24処理','他処理・相手保持') for s in ('ノジマ','相手')) if False else
   (sum(x['shots10_own']>0 for x in r if x['side']=='ノジマ' and x['destination']=='種別24処理'),
    sum(x['shots10_own']>0 for x in r if x['side']=='相手' and x['destination']=='種別24処理'),
    sum(x['shots10_own']>0 for x in r if x['side']=='ノジマ' and x['destination']=='他処理・相手保持'),
    sum(x['shots10_own']>0 for x in r if x['side']=='相手' and x['destination']=='他処理・相手保持')))
ck('Q-084','GK+外42',42,sum(x['side']=='ノジマ' and x['destination'] in ('GK','外') for x in r))

# Q-085 シュート直後
r = L('shot-aftermath-census-2026-12-11.json')['rows']
ck('Q-085','149本・得点18・OP120/SP29',(149,18,120,29),(len(r),sum(x['category']=='得点' for x in r),
   sum(x['phase']=='オープンプレー' for x in r),sum(x['phase']=='セットプレー系' for x in r)))
ck('Q-085','得点13/5',(13,5),tuple(sum(x['category']=='得点' and x['side']==s for x in r) for s in ('ノジマ','相手')))
op=[x for x in r if x['phase']=='オープンプレー']
ck('Q-085','OP攻撃側が次2/71・2/49',(2,71,2,49),
   (sum(x['category']=='攻撃側が次' and x['side']=='ノジマ' for x in op),sum(x['side']=='ノジマ' for x in op),
    sum(x['category']=='攻撃側が次' and x['side']=='相手' for x in op),sum(x['side']=='相手' for x in op)))
ck('Q-085','OP GK17/15・なし31/21',(17,15,31,21),
   tuple(sum(x['category']==c and x['side']==s for x in op) for c in ('守備側GKが次','30秒内イベントなし') for s in ('ノジマ','相手')) if False else
   (sum(x['category']=='守備側GKが次' and x['side']=='ノジマ' for x in op),sum(x['category']=='守備側GKが次' and x['side']=='相手' for x in op),
    sum(x['category']=='30秒内イベントなし' and x['side']=='ノジマ' for x in op),sum(x['category']=='30秒内イベントなし' and x['side']=='相手' for x in op)))
ck('Q-085','守備10秒内シュート0',0,sum(x['shots10_def'] for x in op))

# Q-086 完了クロス条件(ノジマ174)
r = L('completed-cross-conditions-2026-12-11.json')['rows']; n=[x for x in r if x['side']=='ノジマ']
ck('Q-086','274・t20dはノジマ174のみ',(274,174,0),(len(r),sum('t20d' in x for x in n),sum('t20d' in x for x in r if x['side']=='相手')))
a=[x for x in n if x['destination']=='外']
ck('Q-086','外18・最高点0.46・距離45.55',(18,0.46,45.55),(len(a),med([x['t20d']['height_m'] for x in a]),med([x['t20d']['dist_m'] for x in a])))
ck('Q-086','ロー12/58外・ハイ2/90外',(12,58,2,90),
   (sum(x['t20d']['height_class']=='ローボール' and x['destination']=='外' for x in n),sum(x['t20d']['height_class']=='ローボール' for x in n),
    sum(x['t20d']['height_class']=='ハイボール' and x['destination']=='外' for x in n),sum(x['t20d']['height_class']=='ハイボール' for x in n)))
ck('Q-086','ポケット43・外9完了8',(43,9,8),(sum(x['t20d']['kick_pocket'] for x in n),
   sum(x['t20d']['kick_pocket'] and x['destination']=='外' for x in n),sum(x['t20d']['kick_pocket'] and x['destination']=='完了' for x in n)))
ck('Q-086','入口秒GK14.25/完了7.5',(14.25,7.5),tuple(med([x['t20d']['ft_sec'] for x in n if x['destination']==d]) for d in ('GK','完了')))
ck('Q-086','処理39深さ2.40',(39,2.4),(sum(x['destination']=='種別24処理' for x in n),med([x['depth_m'] for x in n if x['destination']=='種別24処理'])))

# Q-090 GK短→長
r = L('gk-short-then-long-2026-12-11.json')['rows']
ck('Q-090','288=128+160',(288,128,160),(len(r),sum(x['side']=='ノジマ' for x in r),sum(x['side']=='相手' for x in r)))
ck('Q-090','群73/21/34・59/63/38',(73,21,34,59,63,38),
   tuple(sum(x['side']==s and x['group']==g for x in r) for s in ('ノジマ','相手')
         for g in ('初球から30m以上','短い→結局30m以上','短い→長く蹴らなかった')))
ck('Q-090','到達13/21・17/34・15/73',(13,17,15),
   tuple(sum(x['own_event_final'] for x in r if x['side']=='ノジマ' and x['group']==g)
         for g in ('短い→結局30m以上','短い→長く蹴らなかった','初球から30m以上')))
ck('Q-090','初球長いシュート0/1',(0,1),tuple(sum(x['open_shots'] for x in r if x['side']==s and x['group']=='初球から30m以上') for s in ('ノジマ','相手')))
ck('Q-090','自陣40m以上60/128・77/160',(60,77),
   tuple(sum(any(e['dist']>=40 and e['start_third']=='自陣サード' for e in x['events']) for x in r if x['side']==s) for s in ('ノジマ','相手')))
ck('Q-090','46.9/48.1%',(46.9,48.1),(pct(60,128),pct(77,160)))

# Q-092 構成 / Q-094 深い守備
r = L('cross-composition-2026-12-11.json')['rows']
def std(rows,key,excl):
    a=[x for x in rows if not (excl and x['beleza'])]; ls=sorted(set(x[key] for x in a))
    w={l:sum(x[key]==l for x in a)/len(a) for l in ls}
    return tuple(round(100*sum(w[l]*sum(x['destination']=='完了' for x in a if x['side']==s and x[key]==l)/
           max(1,sum(x['side']==s and x[key]==l for x in a)) for l in ls),1) for s in ('ノジマ','相手'))
ck('Q-092','完了31/174・12/100、6m内18/96・3/49',(31,12,18,96,3,49),
   (sum(x['destination']=='完了' and x['side']=='ノジマ' for x in r),sum(x['destination']=='完了' and x['side']=='相手' for x in r),
    sum(x['destination']=='完了' and x['side']=='ノジマ' and x['band4']=='6m以内' for x in r),sum(x['side']=='ノジマ' and x['band4']=='6m以内' for x in r),
    sum(x['destination']=='完了' and x['side']=='相手' and x['band4']=='6m以内' for x in r),sum(x['side']=='相手' and x['band4']=='6m以内' for x in r)))
ck('Q-092','除外28/140・6/73、ベレーザ3/34・6/27',(28,140,6,73,3,34,6,27),
   tuple(v for excl in (True,False) for s in ('ノジマ','相手') for v in
         (sum(x['destination']=='完了' and x['side']==s and (not x['beleza'] if excl else x['beleza']) for x in r),
          sum(x['side']==s and (not x['beleza'] if excl else x['beleza']) for x in r))))
ck('Q-092','6m超13/78・9/51',(13,78,9,51),
   tuple(v for s in ('ノジマ','相手') for v in (sum(x['destination']=='完了' and x['side']==s and x['band4']!='6m以内' for x in r),
         sum(x['side']==s and x['band4']!='6m以内' for x in r))))
ck('Q-092','深さ標準化17.3/11.7・除外19.7/8.4',((17.3,11.7),(19.7,8.4)),(std(r,'band4',False),std(r,'band4',True)))
d = L('deep-cross-defense-2026-12-11.json')['rows_deep']
ck('Q-094','深い145・相手GK14/49他19処理11',(145,14,19,11),(len(d),
   *[sum(x['side']=='相手' and x['destination']==c for x in d) for c in ('GK','他処理・相手保持','種別24処理')]))
ck('Q-094','相手GK除外13/37',(13,37),(sum(x['side']=='相手' and x['destination']=='GK' and not x['beleza'] for x in d),
   sum(x['side']=='相手' and not x['beleza'] for x in d)))
ck('Q-094','10秒シュート17/96・4/49',(17,4),tuple(sum(x['shots10_own']>0 for x in d if x['side']==s) for s in ('ノジマ','相手')))

# Q-097 深いフレーム / Q-099 人数 / Q-101 GK前進
r = L('deep-cross-frames-2026-12-11.json')['rows']
ck('Q-097','145・攻撃中央値4/3・守備6/6',(145,4.0,3,6.0,6),(len(r),
   *[st.median([x[k] for x in r if x['side']==s]) for k in ('kick_att_box','kick_def_box') for s in ('ノジマ','相手')] ) if False else
   (len(r),st.median([x['kick_att_box'] for x in r if x['side']=='ノジマ']),st.median([x['kick_att_box'] for x in r if x['side']=='相手']),
    st.median([x['kick_def_box'] for x in r if x['side']=='ノジマ']),st.median([x['kick_def_box'] for x in r if x['side']=='相手'])))
g=[x for x in r if x['side']=='相手' and x['destination']=='GK']
ck('Q-097','相手GK14ハイ9・最高点3.18・最寄り9.58',(14,9,3.18,9.58),
   (len(g),sum(x['height_class']=='ハイボール' for x in g),med([x['height_m'] for x in g]),med([x['land_near_att'] for x in g])))
g=[x for x in r if x['side']=='ノジマ' and x['destination']=='GK']
ck('Q-097','ノジマGK11ロー7・0.35m',(11,7,0.35),(len(g),sum(x['height_class']=='ローボール' for x in g),med([x['height_m'] for x in g])))
r = L('cross-box-numbers-2026-12-11.json')['rows']
ck('Q-099','人数層完了ノジマ4/5/7/15・相手3/2/3/4',((4,5,7,15),(3,2,3,4)),
   tuple(tuple(sum(x['destination']=='完了' for x in r if x['side']==s and x['att_layer']==l)
         for l in ('1人以下','2人','3人','4人以上')) for s in ('ノジマ','相手')))
ck('Q-099','人数標準化17.7/12.5・除外19.8/9.5',((17.7,12.5),(19.8,9.5)),(std(r,'att_layer',False),std(r,'att_layer',True)))
r = L('gk-cross-movement-2026-12-11.json')['rows']
ck('Q-101','帯別前進中央値(相手クロス/ノジマクロス)',
   {'6m以内':(0.42,0.01),'6〜11m':(0.05,0.06),'11〜16.5m':(-0.64,-0.55),'16.5m以上':(-0.66,-1.16)},
   {b:tuple(med([x['gk_advance_m'] for x in r if x['side']==s and x['band4']==b]) for s in ('相手','ノジマ'))
    for b in ('6m以内','6〜11m','11〜16.5m','16.5m以上')})
ck('Q-101','全件+0.09/-0.06',(0.09,-0.06),tuple(med([x['gk_advance_m'] for x in r if x['side']==s]) for s in ('相手','ノジマ')))

# 表のみ3束: 分数→%と内訳合計の算術のみ
def walk(d):
    if isinstance(d,dict):
        for v in d.values(): yield from walk(v)
    elif isinstance(d,list):
        for v in d: yield from walk(v)
    elif isinstance(d,str): yield d
w=L('wait-time-audit-2026-12-11.json'); bad=0; n=0
for s in walk(w):
    for m in re.finditer(r'(\d+)/(\d+) \((\d+\.\d)%\)',s):
        n+=1; bad += abs(round(100*int(m[1])/int(m[2]),1)-float(m[3]))>0.05
ck('Q-115','表内 分数→% 73件すべて一致',(73,0),(n,bad))
ck('Q-115','待ち10秒超233/958・284/960の%',(24.3,29.6),(pct(233,958),pct(284,960)))
t=L('recheck-2-2026-12-11-night.json')
ck('Q-111','T-04日付内訳合計20/7',(20,7),(sum(v for _,v in t['T-04']['secure']['dates']),sum(v for _,v in t['T-04']['direct']['dates'])))
ck('Q-111','T-04 15秒到達55.0/71.4%',(55.0,71.4),(pct(11,20),pct(5,7)))
ck('Q-111','T-18日付内訳15・局面89/418=21.3%',(15,21.3),(sum(v for _,v in t['T-18']['shots_by_date']),pct(89,418)))
f=L('recheck-f05-2026-12-11-night.json')
ck('Q-113','F-05分割が主母数に戻る(104+107=211,212+158=370,シュート9+0/10+7)',(211,370,9,17),
   (f['holder_match']['raw']['確保（後ろ・横）']['n']+f['holder_substitute']['raw']['確保（後ろ・横）']['n'],
    f['holder_match']['raw']['前']['n']+f['holder_substitute']['raw']['前']['n'],
    f['holder_match']['raw']['確保（後ろ・横）']['shot_segments']+f['holder_substitute']['raw']['確保（後ろ・横）']['shot_segments'],
    f['holder_match']['raw']['前']['shot_segments']+f['holder_substitute']['raw']['前']['shot_segments']))
ck('Q-113','F-05標準化差の算術(-1.2/+2.6/-0.6)',(-1.2,2.6,-0.6),
   tuple(round(f[k]['standardized']['確保（後ろ・横）']['pct']-f[k]['standardized']['前']['pct'],1)
         if 'standardized' in f[k] else round(f[k]['main_30s']['standardized']['確保（後ろ・横）']['pct']-f[k]['main_30s']['standardized']['前']['pct'],1)
         for k in ('reproduction','holder_match','wait_le_10')))

if __name__=='__main__':
    for b,label,claimed,got,ok in checks:
        print(('OK ' if ok else 'NG '),b,label,'| 主張',claimed,'| 再計算',got)
    print(f"\n{sum(c[4] for c in checks)}/{len(checks)} 一致")
    for b in sorted(set(c[0] for c in checks)):
        c=[x for x in checks if x[0]==b]; print(b,f"{sum(x[4] for x in c)}/{len(c)}")
