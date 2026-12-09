#!/usr/bin/env python3
"""項目7・8 現象タイトル構成資料の再検証。
既存深掘りJSON（sasai-hazekawa-load / press-and-corner）の明細・集計から、
資料で使う派生値（占有率・順位・代替との差・層別・ベレーザ除外感度）を再計算する。
.fmlens生データの再集計は既存スクリプトが担い、本書はその出力の再検証である。
"""
import json, collections, statistics
from pathlib import Path
HERE = Path(__file__).parent
S = json.loads((HERE/'sasai-hazekawa-load-analysis.json').read_text())
P = json.loads((HERE/'press-and-corner-analysis.json').read_text())
out = {'scope': {'matches': 9, 'beleza_matches': 2, 'excl_beleza_matches': 7,
                 'note': '9試合 2029-08-26〜2029-10-24。ベレーザ除外は7試合の感度'}}

# ---------- 項目7 ----------
tot = S['team_totals']; roster = S['roster']
fns = {'receptions':'受け手','final_third_receptions':'ファイナルサード受け手',
       'shots':'シュート','corner_crosses':'コーナー','open_crosses':'オープンプレークロス',
       'progressive_passes_gain10':'前進10m以上完了パス'}
totmap = {'receptions':tot['receptions'],'final_third_receptions':tot['final_third_receptions'],
          'shots':tot['shots'],'corner_crosses':tot['corner_crosses'],'open_crosses':tot['open_crosses'],
          'progressive_passes_gain10':tot['progressive_passes_gain10']}
def rank_share(player):
    res={}
    for fn,label in fns.items():
        rows=sorted(((r['functions'].get(fn,0),n,r['minutes']) for n,r in roster.items()),reverse=True)
        rank=[n for _,n,_ in rows].index(player)+1
        n=roster[player]['functions'].get(fn,0); mins=roster[player]['minutes']
        nxt=[r for r in rows if r[1]!=player][0]
        res[fn]={'label':label,'n':n,'team_total':totmap[fn],'share_pct':round(100*n/totmap[fn],1),
                 'rank':rank,'per90':round(n/mins*90,2),'minutes':round(mins,1),
                 'next_player':nxt[1],'next_n':nxt[0],'next_minutes':round(nxt[2],1),
                 'next_per90':round(nxt[0]/nxt[2]*90,2) if nxt[2] else None}
    return res
sasai_min = roster['Sasai']['minutes']
minutes_rank = sorted(((r['minutes'],n) for n,r in roster.items()),reverse=True)
zones = S['targets']['Sasai']['reception_zones']; ztot=sum(zones.values())
right_hs = zones.get('ミドルサード右ハーフスペース',0)+zones.get('ファイナルサード右ハーフスペース',0)
bands = S['targets']['Sasai']['bands']; base=bands['0-30分']['receptions_per90']
out['item07']={
 'sasai_minutes':round(sasai_min,1),'minutes_rank':[n for _,n in minutes_rank].index('Sasai')+1,
 'minutes_top5':[{'player':n,'minutes':round(m,1)} for m,n in minutes_rank[:5]],
 'dist_km_per90':roster['Sasai']['dist_km_per90'],'fast_m_per90':roster['Sasai']['fast_m_per90'],
 'functions':rank_share('Sasai'),'hazekawa_functions':rank_share('Hazekawa'),
 'hazekawa_minutes':round(roster['Hazekawa']['minutes'],1),
 'hazekawa_dist_km_per90':roster['Hazekawa']['dist_km_per90'],
 'reception_zones':zones,'reception_zone_total':ztot,
 'right_halfspace_n':right_hs,'right_halfspace_pct':round(100*right_hs/ztot,1),
 'recv_nearest_opp_median_m':S['targets']['Sasai']['recv_nearest_opp_median_m'],
 'recv_nearest_opp_lt3_pct':S['targets']['Sasai']['recv_nearest_opp_lt3_pct'],
 'bands':{k:{**v,'receptions_index_vs_0_30':round(100*v['receptions_per90']/base)} for k,v in bands.items()},
 'hazekawa_bands':S['targets']['Hazekawa']['bands'],
 'per_match':S['targets']['Sasai']['per_match'],
 'full_matches':sum(1 for m in S['targets']['Sasai']['per_match'] if m['minutes']>=95),
 'absence':S['stratified']['Sasai']['off'],'presence':S['stratified']['Sasai']['on'],
 'presence_no_beleza':S['stratified']['Sasai']['on_no_beleza'],
 'sasai_by_score':S['stratified']['Sasai']['by_score'],
 'hazekawa_by_score':S['stratified']['Hazekawa']['by_score'],
 'hazekawa_presence':S['stratified']['Hazekawa']['on'],'hazekawa_absence':S['stratified']['Hazekawa']['off'],
 'both_presence':S['both_presence'],
 'minutes_no_beleza':S['targets']['Sasai']['minutes_no_beleza'],
 'functions_no_beleza_per90':S['targets']['Sasai']['functions_no_beleza_per90'],
 'hazekawa_minutes_no_beleza':S['targets']['Hazekawa']['minutes_no_beleza'],
 'hazekawa_functions_no_beleza_per90':S['targets']['Hazekawa']['functions_no_beleza_per90'],
 'alternatives':{n:{'minutes':round(roster[n]['minutes'],1),
    'receptions_per90':roster[n]['functions_per90'].get('receptions'),
    'final_third_receptions_per90':roster[n]['functions_per90'].get('final_third_receptions'),
    'shots_per90':roster[n]['functions_per90'].get('shots'),
    'corner_per90':roster[n]['functions_per90'].get('corner_crosses',0),
    'progressive_per90':roster[n]['functions_per90'].get('progressive_passes_gain10')}
   for n in ['Sasai','Hazekawa','Nakao','Kiryu','Hamada','Kamogawa','Kitahara'] if n in roster},
}
# 交代前後15分（Hazekawa 7試合）の単純平均を再計算
hw=S['substitution_windows']['Hazekawa']
out['item07']['hazekawa_sub_window']={'n_matches':len(hw),
 'before_shots_per90':round(statistics.mean(w['before15']['shots_per90'] for w in hw),1),
 'after_shots_per90':round(statistics.mean(w['after15']['shots_per90'] for w in hw),1),
 'increased_matches':sum(1 for w in hw if w['after15']['shots_per90']>w['before15']['shots_per90'])}

# ---------- 項目8（プレス部分のみ。コーナーは扱わない） ----------
def agg_gk(rows):
    n=len(rows); long=[r for r in rows if r['dist_class']=='ロング']
    return {'n':n,'long_n':len(long),'long_pct':round(100*len(long)/n,1) if n else None,
            'short_n':sum(1 for r in rows if r['dist_class']=='ショート'),
            'middle_n':sum(1 for r in rows if r['dist_class']=='ミドル')}
gk=P['detail']['gk']
item08={}
for scope,pred in [('all9',lambda r:True),('excl_beleza',lambda r:not r['beleze']),('beleza_only',lambda r:r['beleze'])]:
    item08[scope]={}
    for team in ['相手','ノジマ']:
        rows=[r for r in gk if r['team']==team and pred(r)]
        d=agg_gk(rows)
        # 種別24（クリア等とみられる配球）を除いた感度
        d['excl_type24']=agg_gk([r for r in rows if r['type']!=24])
        d['type24_n']=sum(1 for r in rows if r['type']==24)
        # プレス距離帯別ロング割合（相手GKのみ意味を持つが両方計算）
        bins={}
        for lo,hi,label in [(0,5,'5m未満'),(5,10,'5-10m'),(10,15,'10-15m'),(15,999,'15m以上')]:
            br=[r for r in rows if lo<=r['press_m']<hi]; bins[label]=agg_gk(br)
        d['by_press_distance']=bins
        d['press_m_median']=round(statistics.median([r['press_m'] for r in rows]),1) if rows else None
        # ロング着地レーン×回収
        lanes={}
        for lane in ['中央','ハーフスペース','ワイド']:
            lr=[r for r in rows if r['dist_class']=='ロング' and r['land_lane']==lane]
            lanes[lane]={'n':len(lr),'recovery_nojima':sum(1 for r in lr if r['recovery']=='ノジマ'),
                         'recovery_opp':sum(1 for r in lr if r['recovery']=='相手'),
                         'recovery_unknown':sum(1 for r in lr if r['recovery'] not in ('ノジマ','相手')),
                         'nojima_xg15':round(sum(r['nojima_xg15'] for r in lr),3),
                         'opp_xg15':round(sum(r['opp_xg15'] for r in lr),3)}
            lanes[lane]['recovery_nojima_pct']=round(100*lanes[lane]['recovery_nojima']/len(lr),1) if lr else None
        d['long_landing_lane']=lanes
        item08[scope][team]=d
# 後方開始局面
back=P['detail']['back']
for scope,pred in [('all9',lambda r:True),('excl_beleza',lambda r:not r['beleze']),('beleza_only',lambda r:r['beleze'])]:
    item08.setdefault(scope,{})['back']={}
    for team in ['相手','ノジマ']:
        rows=[r for r in back if r['team']==team and pred(r)]
        by={}
        for dc in ['ショート','ミドル','ロング','配球なし']:
            br=[r for r in rows if r['first_dist_class']==dc]
            by[dc]={'n':len(br),'reached_final':sum(1 for r in br if r['reached_final']),
                    'reached_final_pct':round(100*sum(1 for r in br if r['reached_final'])/len(br),1) if br else None,
                    'regain_shot15':sum(r['regain_shot15'] for r in br),
                    'regain_xg15':round(sum(r['regain_xg15'] for r in br),3)}
        item08[scope]['back'][team]={'n':len(rows),
            'reached_final':sum(1 for r in rows if r['reached_final']),
            'reached_final_pct':round(100*sum(1 for r in rows if r['reached_final'])/len(rows),1) if rows else None,
            'regain_shot15':sum(r['regain_shot15'] for r in rows),
            'regain_xg15':round(sum(r['regain_xg15'] for r in rows),3),'by_first_dist':by}
# 奪回ゾーン・ワイド受領は既存集計をそのまま転記（明細から再計算して照合）
reg=P['detail']['regains']
item08['regains_by_third']={}
for th in ['ファイナルサード','ミドルサード','自陣サード']:
    rows=[r for r in reg if r['third']==th]
    item08['regains_by_third'][th]={'n':len(rows),'shot15':sum(r['shot15'] for r in rows),
        'xg15':round(sum(r['xg15'] for r in rows),3),
        'shot_rate_pct':round(100*sum(r['shot15'] for r in rows)/len(rows),1) if rows else None}
item08['regains_opp_half']={'n':sum(1 for r in reg if r['opp_half']),
    'shot15':sum(r['shot15'] for r in reg if r['opp_half']),
    'xg15':round(sum(r['xg15'] for r in reg if r['opp_half']),3)}
esc=P['detail']['escapes']
item08['escapes']={}
for key,rows in [('中央',[r for r in esc if r['recv_lane']=='中央']),
                 ('ハーフスペース',[r for r in esc if r['recv_lane']=='ハーフスペース']),
                 ('ワイド',[r for r in esc if r['recv_lane']=='ワイド']),
                 ('ワイド・自陣サード',[r for r in esc if r['recv_lane']=='ワイド' and r['recv_third']=='自陣サード']),
                 ('ワイド・lx+側',[r for r in esc if r['recv_lane']=='ワイド' and r['side']=='lx+側']),
                 ('ワイド・lx-側',[r for r in esc if r['recv_lane']=='ワイド' and r['side']=='lx-側'])]:
    item08['escapes'][key]={'n':len(rows),'cross_any':sum(1 for r in rows if r['cross15']>0),
        'cross_any_pct':round(100*sum(1 for r in rows if r['cross15']>0)/len(rows),1) if rows else None,
        'shot15':sum(r['shot15'] for r in rows),'xg15':round(sum(r['xg15'] for r in rows),3),
        'xg_per100':round(100*sum(r['xg15'] for r in rows)/len(rows),2) if rows else None}
# 相手別（母数小。順位付けには使わない）
opp={}
for name in sorted(set(r['opponent'] for r in gk)):
    rows=[r for r in gk if r['opponent']==name and r['team']=='相手']
    brows=[r for r in back if r['opponent']==name and r['team']=='相手']
    opp[name]={'opp_gk':agg_gk(rows),'opp_back_n':len(brows),
               'opp_back_reached_final_pct':round(100*sum(1 for r in brows if r['reached_final'])/len(brows),1) if brows else None}
item08['by_opponent']=opp
item08['fm_tackles_total']=P['fm_tackles_total']
out['item08']=item08
(HERE/'phenomenon-07-08-recheck.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
print('written', HERE/'phenomenon-07-08-recheck.json')
print(json.dumps(out['item07']['functions'],ensure_ascii=False,indent=1))
print(json.dumps({k:item08[k]['相手'] for k in ['all9','excl_beleza']},ensure_ascii=False)[:2000])
print(json.dumps(item08['all9']['back'],ensure_ascii=False))
print(json.dumps(item08['escapes'],ensure_ascii=False))
