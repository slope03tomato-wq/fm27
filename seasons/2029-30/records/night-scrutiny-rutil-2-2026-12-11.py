"""Q-075 ルチル独立検算2 (2026-12-11夜後半)。
各束の明細行(rows/detail/交代明細等)だけから再計算し、集計表・元スクリプトは使わない。
主張値は各束の報告/06:00束に載る芯の数字。明細に無いものは検算不能として分ける。
決定C: 判定は動かさない。再実行: python3 night-scrutiny-rutil-2-2026-12-11.py
"""
import json, os, collections, statistics as st
B = os.path.dirname(os.path.abspath(__file__)) + "/"
L = lambda n: json.load(open(B + n + "-2026-12-11.json"))
C = collections.Counter
checks = []  # (束, 項目, 主張, 再計算, 許容)
def ck(b, label, claimed, got, tol=0): checks.append((b, label, claimed, got, tol))
def pct(k, n): return round(100*k/n, 1)

# Q-058 loss-endings
d = L("loss-endings"); r = d['rows']
for s, n, k in [('ノジマ',1171,229),('相手',1699,509)]:
    x=[a for a in r if a['side']==s]
    ck('Q-058',f'{s}分母/喪失',(n,k),(len(x),sum(a['loss_10s'] for a in x)))
for s,e,k in [('ノジマ','未完了パス',130),('相手','未完了パス',260),('ノジマ','クリア等',18),('相手','クリア等',81)]:
    ck('Q-058',f'{s} {e}',k,sum(a['side']==s and a.get('ending')==e for a in r))
ck('Q-058','非対称pp',10.4,round(100*509/1699-100*229/1171,1))
ck('Q-058','未完了寄与pp',4.20,round(100*260/1699-100*130/1171,2))
ck('Q-058','クリア寄与pp',3.23,round(100*81/1699-100*18/1171,2))
ck('Q-058','記録なし系寄与pp',2.78,round(100*(87+72)/1699-100*(44+33)/1171,2))
ck('Q-058','寄与合計=非対称(丸め内)',10.4,round(4.20+3.23+2.78+100*9/1699-100*4/1171,1))
ck('Q-058','局面 ノジマ/相手',(137,277),tuple(sum(a['side']==s for a in d['episodes']) for s in ['ノジマ','相手']))
ck('Q-058','局面クリア 12/45',(12,45),tuple(sum(a['side']==s and a.get('ending')=='クリア等' for a in d['episodes']) for s in ['ノジマ','相手']))
ck('Q-058','自陣で失った 11/43',(11,43),tuple(sum(a['side']==s and a.get('loss_third')=='自陣サード' for a in r) for s in ['ノジマ','相手']))
ck('Q-058','75〜84分分母(75<=m<84) 121/159',(121,159),tuple(sum(a['side']==s and 75<=a['minute']<84 for a in r) for s in ['ノジマ','相手']))

# Q-060 window-boundary (境界明細+分母から)
w = L("window-boundary-sensitivity"); b=[a for a in w['境界行明細']['パス_喪失9から11秒'] if a['third0']=='自陣サード']
for dl,k in [(0.25,39),(0.5,86)]:
    ck('Q-060',f'自陣境界±{dl}秒 (10-δ,10+δ]',k,sum(10-dl < a['loss_sec'] <= 10+dl for a in b))
# 敵対的上限: 内側(10-δ,10]を外へ/外側(10,10+δ]を内へ、差が最小になる向き
for dl,claim in [(0.25,8.9),(0.5,7.3),(1.0,4.5)]:
    inn={s:sum(a['side']==s and 10-dl<a['loss_sec']<=10 for a in b) for s in ['ノジマ','相手']}
    out={s:sum(a['side']==s and 10<a['loss_sec']<=10+dl for a in b) for s in ['ノジマ','相手']}
    got=round(100*(509-inn['相手'])/1699-100*(229+out['ノジマ'])/1171,1)
    ck('Q-060',f'±{dl}敵対的でも差>=',claim,got,0.15)

# Q-059 tactic-bytes 件数
d=L("tactic-bytes")
ck('Q-059','試合数',9,len(d)); ck('Q-059','総フレーム',216151,sum(x['frames'] for x in d))
ck('Q-059','スナップショット',639,sum(x['tacticalSnapshots'] for x in d))
ck('Q-059','布陣・枠変化',72,sum(len(x['shapeChanges']) for x in d))
ck('Q-059','1試合スナップショット範囲',(47,92),(min(x['tacticalSnapshots'] for x in d),max(x['tacticalSnapshots'] for x in d)))
ck('Q-059','変化記録のstatus全complete',True,all(c[s]['status']=='complete' for x in d for c in x['shapeChanges'] for s in ('home','away')))
ck('Q-059','両フェーズ11枠',True,all(len(c[s]['processing'][p])==11 for x in d for c in x['shapeChanges'] for s in ('home','away') for p in ('inPossession','outOfPossession')))

# Q-057 physical
d=L("physical-load"); pm=d['player_matches']
ck('Q-057','明細行数 帯/選手試合/分',(1268,282,9467),(len(d['band_rows']),len(pm),len(d['nojima_minute_rows'])))
v=d['validation']['season_increment']['rows']
ck('Q-057','照合90件中±100m以内75',(90,75),(len(v),sum(abs(a['frame_dist_fm_m']-a['season_dist_m'])<=100 for a in v)))
x=[a for a in d['band_rows'] if a['team']=='ノジマ' and a['group'] in('DM','CM') and a['starter'] and a['band']=='0-15分']
ck('Q-057','DM/CM先発0-15分 n/m分/高速',(27,142.4,33.7),(len(x),round(st.mean(a['m_per_min'] for a in x),1),round(st.mean(a['hsr_m_per_min'] for a in x),1)))
for nm,k in [('Patrícia Barreiros',6),('Yuna Hazekawa',7),('Shuka Kitahara',9),('Yua Sasai',1)]:
    ck('Q-057',f'{nm}交代回数/9',k,sum(a['sub_off_minute'] is not None for a in pm if a['name']==nm))
s=[a for a in pm if a['name']=='Yua Sasai']
ck('Q-057','Sasai分/km',(838,111.7),(round(sum(a['minutes'] for a in s)),round(sum(a['dist_fm_m'] for a in s)/1000,1)))
ck('Q-057','Shimabukuro分(実数778.5)',778.5,round(sum(a['minutes'] for a in pm if a['name']=='Namie Shimabukuro'),1))

# Q-054 t10-opponent
d=L("t10-opponent-sb"); r=d['detail']
ck('Q-054','母数',316,len(r))
ck('Q-054','異常 最寄り54/枠62',(54,62),tuple(sum(a[k]['player']['anomalous'] for a in r) for k in ('nearest','slot')))
ck('Q-054','最寄り=枠本人',208,sum(a['nearest_is_slot'] for a in r))
ck('Q-054','内側進入48中欠け25/取れた23of254',(48,25,23,254),(sum(a['inner_entry'] for a in r),sum(a['inner_entry'] and a['slot']['player']['anomalous'] for a in r),sum(a['inner_entry'] and not a['slot']['player']['anomalous'] for a in r),sum(not a['slot']['player']['anomalous'] for a in r)))
x=[a for a in r if not a['slot']['player']['anomalous']]
ck('Q-054','速度差範囲',(-6.5,13.0),(min(a['slot']['indicators']['速度差'] for a in x),max(a['slot']['indicators']['速度差'] for a in x)))
ck('Q-054','速度不利層(≤-10)0回',0,sum(a['slot']['indicators']['速度差']<=-10 for a in x))
ck('Q-054','戻し124/運び167',(124,167),(sum(a['return_attempt'] for a in r),sum(a['carry_ge5'] for a in r)))

# Q-063 oi-frame
d=L("oi-frame-reassignment"); r=d['rows']
ck('Q-063','917/917・区間72',(917,72),(len(r),len(d['segments'])))
ck('Q-063','保持時束',{'DMC（マーク指定）':70,'DMCL・DMCR（無指定）':606,'MFCL・MFCR（マーク指定）':142,'その他':99},dict(C(a['in_bundle'] for a in r)))
ck('Q-063','非保持時束',{'DMC（マーク指定）':71,'DMCL・DMCR（無指定）':589,'MFCL・MFCR（マーク指定）':132,'その他':125},dict(C(a['out_bundle'] for a in r)))
ck('Q-063','束が変わる145',145,sum(a['in_bundle']!=a['out_bundle'] for a in r))
ck('Q-063','両枠DMC42',42,sum(a['in_bundle']=='DMC（マーク指定）' and a['out_bundle']=='DMC（マーク指定）' for a in r))
ck('Q-063','MFC 0回',0,sum('MFC（' in a['in_bundle'] or 'MFC（' in a['out_bundle'] for a in r))
ck('Q-063','境界1分以内78',78,sum(a['near_boundary_1min'] for a in r))

# Q-066 lag
d=L("possession-display-lag"); r=d['交代明細']; y=[a for a in r if a['支配_遅れ下限_sec'] is not None]
ck('Q-066','交代1704/下限あり566',(1704,566),(len(r),len(y)))
ck('Q-066','0.25以下469/0.5ちょうど0/0.75以上97',(469,0,97),(sum(a['支配_遅れ下限_sec']<=0.25 for a in y),sum(a['支配_遅れ下限_sec']==0.5 for a in y),sum(a['支配_遅れ下限_sec']>=0.75 for a in y)))
ck('Q-066','1.0超78/2.0超24/最大9.0',(78,24,9.0),(sum(a['支配_遅れ下限_sec']>1 for a in y),sum(a['支配_遅れ下限_sec']>2 for a in y),max(a['支配_遅れ下限_sec'] for a in y)))
ck('Q-066','型3反例50/型2 1003',(50,1003),(sum(a['支配_型'].startswith('型3') for a in r),sum(a['支配_型'].startswith('型2') for a in r)))
ck('Q-066','97/1704=5.7%',5.7,pct(97,1704))

# Q-064 clearance
d=L("clearance-recovery"); r=[a for a in d['rows'] if a['main']]
ck('Q-064','主母数267=91+176',(267,91,176),(len(r),sum(a['side']=='ノジマ' for a in r),sum(a['side']=='相手' for a in r)))
for s,own,opp,gk in [('ノジマ',15,51,7),('相手',29,101,43)]:
    x=[a for a in r if a['side']==s]
    ck('Q-064',f'{s} 自軍/反対回収/GK',(own,opp,gk),(sum(a['recovery']=='自軍回収' for a in x),sum(a['recovery']=='相手回収' for a in x),sum(a['kicker_gk'] for a in x)))
ck('Q-064','自軍回収率両軍16.5%',(16.5,16.5),(pct(15,91),pct(29,176)))
x=[a for a in r if a['side']=='相手']
ck('Q-064','相手クリア落下 自陣56/ミドル109',(56,109),(sum(a['land_third']=='自陣サード' for a in x),sum(a['land_third']=='ミドルサード' for a in x)))
ck('Q-064','10秒シュート 相手分4(ミドル落下0)/ノジマ分1',(4,0,1),(sum(a['shots10_opp'] for a in x),sum(a['shots10_opp'] for a in x if a['land_third']=='ミドルサード'),sum(a['shots10_opp'] for a in r if a['side']=='ノジマ')))
ck('Q-064','30秒内なし30',30,sum(a['recovery']=='30秒内イベントなし' for a in r))

# Q-065 ball-loss
d=L("player-ball-loss"); e=d['event_rows']
ck('Q-065','イベント4993/局面764',(4993,764),(len(e),len(d['episode_rows'])))
for nm,n,k in [('Yuna Hazekawa',475,43),('Yua Sasai',414,59),('Patrícia Barreiros',420,51)]:
    x=[a for a in e if a['name']==nm and a['kind'] in('完了パス','未完了パス')]
    ck('Q-065',f'{nm}試行/未完了',(n,k),(len(x),sum(a['kind']=='未完了パス' for a in x)))
ck('Q-065','Sasai種別11 20本',20,sum(a['name']=='Yua Sasai' and a['type']==11 for a in e))
ck('Q-065','未完了511中局面終了378',(511,378),(sum(a['kind']=='未完了パス' for a in e),sum(a['category']=='未完了パス' for a in d['episode_rows'])))
ck('Q-065','記録なし系202/764=26.5%',(202,26.5),(sum(a['category'] in('イベント記録なし','完了後の記録なし喪失') for a in d['episode_rows']),pct(202,764)))

# Q-067 incomplete
d=L("incomplete-pass-destination"); r=[a for a in d['rows'] if a['main']]
ck('Q-067','1011=501+510',(1011,501,510),(len(r),sum(a['side']=='ノジマ' for a in r),sum(a['side']=='相手' for a in r)))
for s,opp,t8,t11,own3,fin in [('ノジマ',366,183,121,100,166),('相手',386,220,97,125,144)]:
    x=[a for a in r if a['side']==s]
    ck('Q-067',f'{s} 反対回収/種別8/11/自陣発/ファイナル発',(opp,t8,t11,own3,fin),(sum(a['recovery']=='相手回収' for a in x),sum(a['type']==8 for a in x),sum(a['type']==11 for a in x),sum(a['third0']=='自陣サード' for a in x),sum(a['third0']=='ファイナルサード' for a in x)))
ck('Q-067','10秒シュート8対9/ファイナル発310から0',(8,9,310,0),(sum(a['shots10_opp'] for a in r if a['side']=='ノジマ'),sum(a['shots10_opp'] for a in r if a['side']=='相手'),sum(a['third0']=='ファイナルサード' for a in r),sum(a['shots10_opp'] for a in r if a['third0']=='ファイナルサード')))
ck('Q-067','Q-058部分集合225',225,sum(a['q058_loss_ending'] for a in r))

# Q-068 cb-recovery
d=L("cb-recovery-possessions"); r=d['rows']; x=[a for a in r if a['cohort']=='ノジマ回収']; m=[a for a in r if a['cohort']!='ノジマ回収']
ck('Q-068','101+鏡像51',(101,51),(len(x),len(m)))
ck('Q-068','到達62/エリア20/シュート8',(62,20,8),(sum(a['reached_final'] for a in x),sum(a['box_event'] for a in x),sum(a['shots_open'] for a in x)))
y=[a for a in x if a['land_third_kicker']=='ミドルサード']
ck('Q-068','ミドル落下78シュート0・到達43',(78,0,43),(len(y),sum(a['shots_open'] for a in y),sum(a['reached_final'] for a in y)))
ck('Q-068','浅い16から6/深い7から2',(16,6,7,2),(sum(a['land_third_kicker']=='自陣サード' for a in x),sum(a['shots_open'] for a in x if a['land_third_kicker']=='自陣サード'),sum(a['land_third_kicker']=='ファイナルサード' for a in x),sum(a['shots_open'] for a in x if a['land_third_kicker']=='ファイナルサード')))
ck('Q-068','CB2枚61/鏡像シュート1',(61,1),(sum(a['cb2'] for a in x),sum(a['shots_open'] for a in m)))
ck('Q-068','終わり 未完了パス56/クロス23',(56,23),(sum(a.get('ending')=='未完了パス' for a in x),sum(a.get('ending')=='未完了クロス' for a in x)))

# Q-072 last-ball
d=L("cb-recovery-last-ball"); x=[a for a in d['rows'] if a['cohort'].startswith('ミドル')]
ck('Q-072','43本シュート0/エリア11',(43,0,11),(len(x),sum(a['shots_open'] for a in x),sum(a['box_event'] for a in x)))
ck('Q-072','クロス17/パス21/記録なし4/SPシュート1',(17,21,4,1),tuple(sum(a['last_kind']==k for a in x) for k in ['未完了クロス','未完了パス','完了パス','シュート']))
c=[a for a in x if a['last_kind']=='未完了クロス']; p=[a for a in x if a['last_kind']=='未完了パス']
ck('Q-072','クロス深さ3.73/角度2.51/ワイド14/完了位置エリア17',(3.73,2.51,14,17),(st.median(a['last_depth_m'] for a in c),st.median(a['last_goal_angle'] for a in c),sum(a['last_lane']=='ワイド' for a in c),sum(a['comp_in_box'] for a in c)))
ck('Q-072','パス深さ24.41/エリア6',(24.41,6),(st.median(a['last_depth_m'] for a in p),sum(a['comp_in_box'] for a in p)))
ck('Q-072','入口中央10/最後ワイド26',(10,26),(sum(a['entry_lane']=='中央' for a in x),sum(a['last_lane']=='ワイド' for a in x)))
ck('Q-072','基準線157',157,len(d['baseline_rows']))

# Q-073 shallow
d=L("shallow-clearances"); r=d['rows']
ck('Q-073','267行',267,len(r))
for s,sh,inp in [('相手',56,38),('ノジマ',37,26)]:
    x=[a for a in r if a['side']==s]
    ck('Q-073',f'{s}浅い/うちピッチ内',(sh,inp),(sum(a['shallow'] for a in x),sum(a['shallow'] and a['land_in_pitch'] for a in x)))
    f=[a for a in x if not a['kicker_gk']]
    ck('Q-073',f'{s}FP境界20m未満の浅い/30m以上',(1 if s=='相手' else 0, 34 if s=='相手' else 19, 41 if s=='相手' else 23),
       (sum(a['shallow'] for a in f if a['need_m']<20),sum(a['shallow'] for a in f if a['need_m']>=30),sum(a['need_m']>=30 for a in f)))
    ck('Q-073',f'{s}FP寄せ6m未満',(126,133) if s=='相手' else (78,84),(sum(a['nearest_opp_m']<6 for a in f),len(f)))

def ok(c):
    b,l,claim,got,tol=c
    if tol and isinstance(claim,(int,float)): return abs(claim-got)<=tol
    return claim==got
if __name__=='__main__':
    for c in checks: print(('一致' if ok(c) else '不一致'),c[0],c[1],'主張',c[2],'再計算',c[3])
    print(f"\n{len(checks)}件中 一致{sum(ok(c) for c in checks)} 不一致{sum(not ok(c) for c in checks)}")
