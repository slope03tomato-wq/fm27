#!/usr/bin/env python3
"""Q-115 待ち時間の横断点検 (2026-12-11夜)。

問い: Q-113(F-05)で、保持表示開始から30秒という固定窓の大半が
最初のボールイベントまでの待ち時間だった局面が、確保側に極端に寄っていた
(代替・確保107局面で1本目まで中央値25.0秒)。同型の「窓汚染」が
今夜の他の窓指標(10秒喪失・10秒到達・着地/蹴り出し後10秒シュート等)に
あるか。

点検の枠組み (結果を見る前に固定):
- 汚染を2種類に分ける。①起点待ち = 窓の起点から最初のボールイベントまで。
  起点自体がボールイベント(受領・蹴った瞬間・着地直前の飛行)なら構成上0で、
  F-05型は起きえない。起点が保持表示の開始の束だけが候補。
  ②窓内の空白 = 起点後に記録イベントが無い時間(GK保持・外・再開待ち)。
  こちらは事件起点でも起き、群で偏れば「10秒内シュート」等の読みを歪める。
  ただし空白は結果の一部(GKに収められたから静か)でもあるので、汚染と
  即断せず、偏りの大きさと主結果への含意を分けて書く。
- 明細にある列だけで測る(生フレーム再抽出なし)。測れない束は「明細では
  測れない」と明記し、構成上の議論と分ける。
- 判定は動かさない。決定C維持。同じ9試合の切り直し。
出力: .json。.mdは手書き。
"""
import collections, json, pathlib, statistics as st
B=pathlib.Path(__file__).resolve().parent
def L(n): return json.load(open(B/n))
def med(xs): xs=[x for x in xs if x is not None]; return round(st.median(xs),2) if xs else None
def q(xs,p):
 xs=sorted(x for x in xs if x is not None)
 return round(xs[min(len(xs)-1,int(p*len(xs)))],2) if xs else None
def frac(k,n): return f"{k}/{n}" + (f" ({100*k/n:.1f}%)" if n else "")
out={}

# --- 0. 表示開始が起点の束: 全局面の待ち分布と no-shot ---
seq=L('sequence-start-and-duration-2026-12-11.json')['rows']
out['all_sequences']={}
for side in sorted({r['possessing'] for r in seq}):
 rr=[r for r in seq if r['possessing']==side]; w=[r['open_wait_to_first_ball_event_sec'] for r in rr]
 out['all_sequences'][side]=dict(n=len(rr),wait_none=sum(x is None for x in w),wait_med=med(w),wait_p90=q(w,.9),
   wait_gt10=frac(sum((x or 0)>10 for x in w),len(rr)),wait_gt20=frac(sum((x or 0)>20 for x in w),len(rr)))
ns=L('no-shot-rate-pilot-2026-12-11.json')['rows']
wait={r['seq_id']:r['open_wait_to_first_ball_event_sec'] for r in seq}
out['no_shot']={}
for start in sorted({r['start'] for r in ns}):
 for side in sorted({r['possessing'] for r in ns}):
  rr=[r for r in ns if r['start']==start and r['possessing']==side]
  if not rr: continue
  w=[wait.get(r['seq_id']) for r in rr]
  clean=[r for r in rr if (wait.get(r['seq_id']) or 0)<=10]
  out['no_shot'][f"{start}|{side}"]=dict(n=len(rr),wait_med=med(w),wait_p90=q(w,.9),
    wait_gt10=frac(sum((x or 0)>10 for x in w),len(rr)),
    shot=frac(sum(r['shot'] for r in rr),len(rr)),
    shot_wait_le10=frac(sum(r['shot'] for r in clean),len(clean)))

# --- 1. 10秒喪失 (受領起点): 喪失行の窓内イベントと末尾の空白 ---
rows=L('loss-endings-2026-12-11.json')['rows']; out['loss10']={}
for side in ('ノジマ','相手'):
 rr=[r for r in rows if r['side']==side]; lo=[r for r in rr if r['loss_10s']]
 gaps=[r['loss_sec']-r['last_event_sec'] for r in lo if r.get('last_event_sec') is not None]
 out['loss10'][side]=dict(n=len(rr),loss=len(lo),
  no_own_event_in_window=frac(sum(r.get('n_own_events_in_window')==0 for r in lo),len(lo)),
  own_events_med=med([r.get('n_own_events_in_window') for r in lo]),
  tail_gap_med=med(gaps),tail_gap_p90=q(gaps,.9),tail_gap_gt5=frac(sum(g>5 for g in gaps),len(gaps)),
  loss_sec_med=med([r['loss_sec'] for r in lo]),
  note='非喪失行には窓内イベント列が無い(明細の欠け)。喪失行のみ')

# --- 2. 右SB到達 (受領起点) ---
d=L('right-sb-downstream-2026-12-11.json'); out['right_sb']={}
for name,rr in [('Shimabukuro181',d['rows_shimabukuro181']),('ミドル全員',d['rows_middle_named'])]:
 out['right_sb'][name]=dict(n=len(rr),seq_relation=dict(collections.Counter(r['seq_relation'] for r in rr)),
  passes_fixed10_med=med([r['windows']['固定10秒']['passes'] for r in rr]),
  passes_fixed10_zero=frac(sum(r['windows']['固定10秒']['passes']==0 for r in rr),len(rr)),
  end10_med=med([r['windows']['固定10秒']['end_sec'] for r in rr]),
  reached=frac(sum(r['final_10s'] for r in rr),len(rr)),
  reached_passes_zero=frac(sum(r['final_10s'] for r in rr if r['windows']['固定10秒']['passes']==0),
                           sum(r['windows']['固定10秒']['passes']==0 for r in rr)))

# --- 3. 着地起点10秒 (クリア等・未完了): 次イベントまでの空白 ---
for key,fn in [('clearance','clearance-recovery-2026-12-11.json'),('incomplete','incomplete-pass-destination-2026-12-11.json')]:
 rr=[r for r in L(fn)['rows'] if r.get('main')]; out[key]={}
 for side in ('ノジマ','相手'):
  g=[r for r in rr if r['side']==side]
  # next_secは蹴った瞬間から。着地後の空白 = next_sec-flight_sec (負は着地推定より前に次イベント)
  gaps=[r['next_sec']-r['flight_sec'] for r in g if r.get('next_sec') is not None]
  out[key][side]=dict(n=len(g),next_none=frac(sum(r.get('next_sec') is None for r in g),len(g)),
   gap_after_landing_med=med(gaps),gap_p90=q(gaps,.9),
   gap_gt5=frac(sum(x>5 for x in gaps),len(g)),gap_gt10_or_none=frac(sum((r.get('next_sec') is None) or (r['next_sec']-r['flight_sec']>10) for r in g),len(g)),
   truncated=frac(sum(bool(r.get('window_truncated')) for r in g),len(g)),
   shots10_in_dead=sum(r['shots10_own']+r['shots10_opp'] for r in g if r.get('next_sec') is None or r['next_sec']-r['flight_sec']>10),
   shots10_in_alive=sum(r['shots10_own']+r['shots10_opp'] for r in g if r.get('next_sec') is not None and r['next_sec']-r['flight_sec']<=10))
 out[key]['by_recovery']={c:dict(n=len(g),gap_med=med([r['next_sec']-r['flight_sec'] for r in g if r.get('next_sec') is not None]))
   for c in sorted({r['recovery'] for r in rr}) for g in [[r for r in rr if r['recovery']==c]]}

# --- 4. クロス/シュート起点: 次イベントまでの空白を行き先別に ---
rr=L('cross-destination-census-2026-12-11.json')['rows']; out['cross']={}
for side in ('ノジマ','相手'):
 g=[r for r in rr if r['side']==side]
 out['cross'][side]=dict(n=len(g),next_med=med([r['next_sec'] for r in g]),
  next_gt10_or_none=frac(sum(r.get('next_sec') is None or r['next_sec']>10 for r in g),len(g)))
out['cross']['by_destination']={}
for c in sorted({r['destination'] for r in rr}):
 g=[r for r in rr if r['destination']==c]
 out['cross']['by_destination'][c]=dict(n=len(g),next_med=med([r['next_sec'] for r in g]),
  next_gt10_or_none=frac(sum(r.get('next_sec') is None or r['next_sec']>10 for r in g),len(g)),
  shots10_own=sum(r['shots10_own'] for r in g))
rr=[r for r in L('shot-aftermath-census-2026-12-11.json')['rows'] if r['phase']=='オープンプレー'] \
   or L('shot-aftermath-census-2026-12-11.json')['rows']
out['shot']={'phases':dict(collections.Counter(r['phase'] for r in L('shot-aftermath-census-2026-12-11.json')['rows']))}
for c in sorted({r['category'] for r in rr}):
 g=[r for r in rr if r['category']==c]
 out['shot'][c]=dict(n=len(g),next_med=med([r['next_sec'] for r in g]),
  next_gt10_or_none=frac(sum(r.get('next_sec') is None or r['next_sec']>10 for r in g),len(g)))

# --- 5. 局面全体 (CB回収・GK): 表示開始とのずれ ---
rr=L('cb-recovery-possessions-2026-12-11.json')['rows']
off=[r['seq_start_offset_sec'] for r in rr if r.get('seq_start_offset_sec') is not None]
out['cb_recovery']=dict(n=len(rr),seq_none=frac(sum(r.get('seq_start_offset_sec') is None for r in rr),len(rr)),
 offset_med=med(off),seq_started_before_recovery=frac(sum(x<0 for x in off),len(off)),
 seq_started_after_gt5=frac(sum(x>5 for x in off),len(off)),
 duration_from_recovery_med=med([r['duration_sec'] for r in rr]),
 note='duration_secは回収イベントから局面末まで(コード確認)。表示開始前の待ちは窓に入らない')
rr=L('gk-short-then-long-2026-12-11.json')['rows']
out['gk']=dict(n=len(rr),note='起点はGK初球イベント、結果は局面全体。固定窓は終了後15秒被シュートのみ',
 opp_shots_15s_after={s:sum(r['opp_shots_15s_after'] for r in rr if r['side']==s) for s in sorted({r['side'] for r in rr})})

json.dump(out,open(B/'wait-time-audit-2026-12-11.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(out,ensure_ascii=False,indent=1))
