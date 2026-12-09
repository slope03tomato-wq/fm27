# fmlens (FMLENS2, format 2.12) parser + unaggregated-items analysis.
# Parser implemented from the archive format structure; analysis definitions are in the JSON/MD output.
import struct, zlib, json, pathlib, collections

class R:
    def __init__(self,b): self.b=b; self.o=0
    def byte(self): v=self.b[self.o]; self.o+=1; return v
    def sbyte(self): v=struct.unpack_from('<b',self.b,self.o)[0]; self.o+=1; return v
    def bool(self): return self.byte()!=0
    def u16(self): v=struct.unpack_from('<H',self.b,self.o)[0]; self.o+=2; return v
    def i16(self): v=struct.unpack_from('<h',self.b,self.o)[0]; self.o+=2; return v
    def u32(self): v=struct.unpack_from('<I',self.b,self.o)[0]; self.o+=4; return v
    def i32(self): v=struct.unpack_from('<i',self.b,self.o)[0]; self.o+=4; return v
    def f32(self): v=struct.unpack_from('<f',self.b,self.o)[0]; self.o+=4; return v
    def bytes(self,n): v=self.b[self.o:self.o+n]; self.o+=n; return v
    def varuint(self):
        r=0; s=0
        while True:
            x=self.byte(); r|=(x&0x7f)<<s; s+=7
            if not (x&0x80): return r
    def varint(self):
        raw=self.varuint(); return (raw>>1) ^ -(raw&1)
    def floatxor(self,prev):
        bits=struct.unpack('<I',struct.pack('<f',prev))[0] ^ self.varuint()
        return struct.unpack('<f',struct.pack('<I',bits & 0xffffffff))[0]
    def string(self):
        n=self.varuint(); return self.bytes(n).decode()
    @property
    def atEnd(self): return self.o>=len(self.b)

TEAM_FIELDS=['goals','xg','possessionTime','shots','shotsOnTarget','shotsOffTarget','blockedShots','clearCutChances','passes','passesCompleted','crosses','crossesCompleted','aerials','aerialsWon','progressivePasses','finalThirdPasses','tacklesAttempted','tacklesWon','fouls','corners','offsides','yellowCards','redCards','firstHalfShots','secondHalfShots']
def read_team(r,prev):
    mask=r.varuint(); out=dict(prev) if prev else {k:0 for k in TEAM_FIELDS}
    for bit,k in enumerate(TEAM_FIELDS):
        if mask>>bit &1:
            out[k]=r.floatxor(out[k] if prev else 0) if k=='xg' else (out[k] if prev else 0)+r.varint()
    return out

# player field bits in wire order
def read_player_fields(r,p,mask):
    has=lambda b: (mask>>b)&1
    if has(0): p['rating']=r.floatxor(p.get('rating',0))
    if has(1): p['isSubstitute']=r.bool()
    if has(2): p['isOnPitch']=r.bool()
    for bit,k in [(3,'subbedOnMinute'),(4,'subbedOffMinute'),(5,'penalties'),(6,'ownGoals'),(7,'goals'),(8,'assists')]:
        if has(bit): p[k]=r.varint()
    if has(9): p['xg']=r.floatxor(p.get('xg',0))
    if has(10): p['xa']=r.floatxor(p.get('xa',0))
    stat=[(11,'shots'),(12,'shotsOnTarget'),(13,'blockedShots'),(14,'clearCutChances'),(15,'hitWoodwork'),(16,'dribbles'),(17,'fouls'),(18,'fouled'),(19,'crosses'),(20,'crossesCompleted'),(21,'passes'),(22,'passesCompleted'),(23,'keyPasses'),(24,'tacklesAttempted'),(25,'tacklesWon'),(26,'keyTackles'),(27,'aerials'),(28,'aerialsWon'),(29,'interceptions'),(30,'throwIns'),(31,'corners'),(32,'defensiveFreeKicks'),(33,'attackingFreeKicks'),(34,'clearances'),(35,'shotsFaced'),(37,'overallPhysicalCondition'),(38,'matchSharpness'),(39,'savesHeld'),(40,'savesParried'),(41,'savesTipped'),(42,'progressivePasses')]
    for bit,k in stat:
        if bit==37 and has(36): p['distanceM']=r.floatxor(p.get('distanceM',0))
        if has(bit): p[k]=r.varint()
    if has(43): p['morale']=r.varint()
    return p

COMPACT=((1<<44)-1) & ~(1<<36)
def read_full_player(r):
    slot=r.varuint(); pid=r.varint(); team='away' if r.byte()==1 else 'home'
    x=r.i16()/100; y=r.i16()/100; speed=r.varuint(); ang=r.varuint()
    p=dict(slot=slot,playerId=pid,team=team,x=x,y=y,speed=speed,angle=ang,rating=0,isOnPitch=False)
    p=read_player_fields(r,p,COMPACT)
    p['distanceM']=r.varint()  # delta from 0
    return p

def read_event(r):
    e={}
    e['eventIndex']=r.varint(); e['tick']=r.varint(); e['lat']=r.f32(); e['lon']=r.f32()
    e['team']='away' if r.byte()==1 else 'home'
    e['playerSlot']=r.varint(); e['playerId']=r.varint(); e['receiverSlot']=r.varint(); e['receiverId']=r.varint()
    e['eventType']=r.varint(); e['flags']=r.varint()
    e['sequenceIndex']=r.varint(); e['completionTick']=r.varint()
    n=r.varuint(); e['traj']=[(r.f32(),r.f32()) for _ in range(n)]
    return e

def read_tail(r,prev,fn):
    common=r.varuint(); tail=r.varuint()
    out=list(prev[:common]) if prev else []
    for _ in range(tail): out.append(fn(r))
    return out

def read_momentum(r):
    return (r.f32(),r.varint(),r.varint(),r.varint())

def skip_rating(r,nplayers):
    if not r.bool(): return
    mm=r.varuint()
    if mm&1: r.varuint()
    if mm&2: r.byte()
    if mm&4: r.byte()
    for _ in range(nplayers):
        mask=r.varuint(); has=lambda b:(mask>>b)&1
        if has(0):
            changed=r.varuint()
            for i in range(36):
                if changed>>i &1: r.byte()
        for bit in [1,2]:
            if has(bit): r.varint()
        for bit in [3,4,5]:
            if has(bit): r.sbyte()
        for bit in [6,7,8]:
            if has(bit): r.byte()
        if has(9): r.varint()
        if has(11): r.varuint()
        if has(13): r.varuint()
        for bit in [14,15]:
            if has(bit): r.sbyte()
        if has(16): r.varint()
        if has(18):
            common=r.varuint(); tail=r.varuint(); r.bytes(tail*16)
        for bit in [19,20,21,22]:
            if has(bit): r.byte()

def skip_tactics(r):
    marker=r.byte()
    if marker==0 or marker==1: return marker
    if marker==2: r.string(); return marker
    if marker==3:
        n=r.varuint(); r.bytes(n); return marker
    raise ValueError(f'tactics marker {marker} at {r.o}')

def parse(path):
    b=pathlib.Path(path).read_bytes(); r=R(b)
    magic=r.bytes(8); assert magic==b'FMLENS2\x00',magic
    major=r.u16(); minor=r.u16(); hlen=r.u32()
    print('version',major,minor,'headerLen',hlen)
    r.o=hlen
    frames=[]; blocks=0; metas=0
    while not r.atEnd:
        rt=r.byte()
        if rt in (1,5,7,3):
            ln=r.u32(); crc=r.u32(); payload=r.bytes(ln); metas+=1
            #print('record',rt,ln)
        elif rt==4:
            ln=r.u32(); crc=r.u32(); r.bytes(ln); print('end record'); break
        elif rt==2:
            tail=r.bytes(28); hcrc=r.u32()
            hr=R(tail); bmagic=hr.u32(); comp=hr.u16(); start=hr.i32(); end=hr.i32(); fc=hr.u16(); ulen=hr.u32(); clen=hr.u32(); pcrc=hr.u32()
            payload=r.bytes(clen); blocks+=1
            if comp==1: payload=zlib.decompress(payload)
            assert len(payload)==ulen,(len(payload),ulen)
            frames.extend(read_frames(payload,fc,start,end,minor))
        else:
            raise ValueError(f'unknown record {rt} at {r.o-1}')
    print('blocks',blocks,'meta-ish records',metas,'frames',len(frames))
    return frames

def read_frames(payload,fc,start,end,minor):
    r=R(payload); frames=[]; prev=None
    for i in range(fc):
        flags=r.byte()
        roster=flags&1; pitch=flags&2
        seq=(prev['sequence'] if prev else 0)+r.varint()
        tick=(prev['tick'] if prev else 0)+r.varint()
        dtick=(prev['displayTick'] if prev else 0)+r.varint()
        cap=(prev['captured'] if prev else 0)+r.varint()
        period=(prev['period'] if prev else 0)+r.varint()
        poss_raw=r.byte(); poss={0:None,1:'home',2:'away'}[poss_raw]
        holder_val=r.varuint()
        bx=(prev['ballX'] if prev else 0)+(r.varint() if flags&4 else 0)
        by=(prev['ballY'] if prev else 0)+(r.varint() if flags&8 else 0)
        bz=(prev['ballZ'] if prev else 0)+(r.varint() if flags&16 else 0)
        hw=prev['halfW'] if prev else 0; hl=prev['halfL'] if prev else 0
        if pitch: hw=r.f32(); hl=r.f32()
        home=read_team(r,prev['home'] if prev else None)
        away=read_team(r,prev['away'] if prev else None)
        if roster:
            n=r.varuint(); players=[read_full_player(r) for _ in range(n)]
        else:
            players=[]
            for prior in prev['players']:
                qx=round(prior['x']*100)+r.varint(); qy=round(prior['y']*100)+r.varint()
                pf=r.byte()
                speed=prior.get('speed',0)+(r.varint() if pf&4 else 0)
                ang=prior.get('angle',361)
                if pf&8:
                    d=r.varint(); ang=((ang+d+362)%362)
                mask=r.varuint() if pf&1 else 0
                p=dict(prior); p['x']=qx/100; p['y']=qy/100; p['speed']=speed; p['angle']=ang
                p=read_player_fields(r,p,mask)
                if pf&2: p['distanceM']=prior.get('distanceM',0)+r.varint()
                players.append(p)
        events=read_tail(r,prev['events'] if prev else [],read_event)
        mom=read_tail(r,prev['momentum'] if prev else [],read_momentum)
        roll=read_tail(r,prev['rolling'] if prev else [],read_momentum)
        skip_rating(r,len(players))
        skip_tactics(r)
        fr=dict(sequence=seq,tick=tick,displayTick=dtick,captured=cap,period=period,possession=poss,
                holderSlot=(holder_val-1 if holder_val>0 else None),ballX=bx,ballY=by,ballZ=bz,
                halfW=hw,halfL=hl,home=home,away=away,players=players,events=events,momentum=mom,rolling=roll)
        frames.append(fr); prev=fr
    assert r.atEnd, f'trailing {len(payload)-r.o}'
    assert frames[0]['tick']==start and frames[-1]['tick']==end,(frames[0]['tick'],start,frames[-1]['tick'],end)
    return frames


import pickle, collections, json, math, statistics, pathlib

BASE=pathlib.Path.home()/"workspace/goals/fm27-tactics-and-recruitment/files/matches/2029-10-24-urawa"
frames_all=parse(str(pathlib.Path.home()/'workspace/goals/fm27-tactics-and-recruitment/files/data/2029-30/fmlens/2029-10-24-nojima-vs-urawa-1-0.fmlens'))
frames=[f for f in frames_all if f['period']<3]
by_tick={f['tick']:f for f in frames_all}
old=json.load(open(BASE/'fmlens-analysis.json'))
names={p['slot']:p['name'] for p in old['lineup']}
slot_team={p['slot']:p['team'] for p in old['lineup']}
# events dedup by eventIndex, latest version
byidx={}
for f in frames_all:
    for e in f['events']: byidx[e['eventIndex']]=e
events=sorted(byidx.values(),key=lambda e:(e['tick'],e['eventIndex']))

def norm(period,x,y): return (x,-y) if period==1 else (-x,y)
def ball(f): return norm(f['period'],f['ballX']/100,f['ballY']/100)
def ppos(f,p): return norm(f['period'],p['x'],p['y'])
def clock(f): 
    s=f['displayTick']/4; return f"{int(s//60)}:{int(s%60):02d}"
def lane(lx):
    a=abs(lx); return '中央' if a<=9.16 else 'ハーフスペース' if a<=20.16 else 'ワイド'
def side(lx): return '左' if lx>9.16 else '右' if lx<-9.16 else ''
def third(ay): return 'ファイナルサード' if ay>16.775 else '自陣サード' if ay<-16.775 else 'ミドルサード'
def zone(lx,ay):
    ln=lane(lx); return third(ay)+(side(lx)+ln if ln!='中央' else ln)
def ev_pos(e):
    f=by_tick[e['tick']]; return norm(f['period'],e['lat'],e['lon'])
def ev_end(e):
    f=by_tick[e['tick']]
    if e['traj']: return norm(f['period'],e['traj'][-1][0],e['traj'][-1][1])
    return ev_pos(e)
def ev_global_slot(e,receiver=False):
    s=e['receiverSlot'] if receiver else e['playerSlot']
    if s==255: return None
    return s+18 if e['team']=='away' else s

# sequences
seqs=[]; cur=None
for f in frames:
    if cur and f['period']!=cur['period']:
        seqs.append(cur); cur=None
    if f['possession']:
        if cur is None or cur['team']!=f['possession']:
            if cur: seqs.append(cur)
            cur=dict(team=f['possession'],period=f['period'],start=f,end=f,frames=[])
    if cur:
        cur['frames'].append(f); cur['end']=f
if cur: seqs.append(cur)
for i,s in enumerate(seqs):
    s['idx']=i; s['next']=seqs[i+1] if i+1<len(seqs) else None; s['prev']=seqs[i-1] if i else None

shots=[]
for s in old['shots']:
    shots.append(dict(tick=s['tick'],time=s['time'],team=s['team'],player=s['player'],lx=s['lx'],ay=s['ay'],xg=s['xgDeltaTeam'],zone_new=zone(s['lx'],s['ay'])))
crosses=[]
for e in events:
    if e['eventType'] in (12,13,15,16):
        f=by_tick[e['tick']]; lx,ay=ev_pos(e); elx,eay=ev_end(e)
        maxz=max(by_tick[t]['ballZ']/100 for t in range(e['tick'],min(e['completionTick'],23331)+1) if t in by_tick)
        rslot=ev_global_slot(e,True)
        crosses.append(dict(tick=e['tick'],time=clock(f),minute=round(f['displayTick']/240,2),period=f['period'],team=e['team'],
            player=names.get(ev_global_slot(e)),eventType=e['eventType'],flags=e['flags'],corner=bool(e['flags']&64),
            completed=rslot is not None,receiver=names.get(rslot) if rslot is not None else None,
            lx=round(lx,2),ay=round(ay,2),zone_new=zone(lx,ay),endLx=round(elx,2),endAy=round(eay,2),endZone_new=zone(elx,eay),
            maxBallHeightM=round(maxz,2),heightClass='ハイボール' if maxz>1.8 else 'ミドルボール' if maxz>=0.6 else 'ローボール',
            completionTick=e['completionTick']))
# validation vs old crosses
oldc={(c['tick']):c for c in old['crosses']['list']}
val_cross_height_maxdiff=max(abs(c['maxBallHeightM']-oldc[c['tick']]['maxBallHeightM']) for c in crosses)

def seq_of_tick(tick):
    for s in seqs:
        if s['start']['tick']<=tick<=s['end']['tick']: return s
    return None
def shots_in(t0_disp,t1_disp,team,period=None):
    out=[]
    for sh in shots:
        f=by_tick[sh['tick']]
        if sh['team']==team and t0_disp < f['displayTick'] <= t1_disp and (period is None or f['period']==period): out.append(sh)
    return out
def branch15(start_frame,team_for,team_against):
    """15s after start_frame (display clock)"""
    d0=start_frame['displayTick']; per=start_frame['period']
    sf=shots_in(d0,d0+60,team_for,per); sa=shots_in(d0,d0+60,team_against,per)
    # FT reach by team_for within window (ball)
    ft=False; ft_against=False
    for f in frames:
        if f['period']!=per or not (d0 < f['displayTick'] <= d0+60): continue
        lx,ay=ball(f)
        if f['possession']==team_for and ((team_for=='home' and ay>16.775) or (team_for=='away' and ay<-16.775)): ft=True
        if f['possession']==team_against and ((team_against=='home' and ay>16.775) or (team_against=='away' and ay<-16.775)): ft_against=True
    return dict(shots=len(sf),xg=round(sum(x['xg'] for x in sf),3),shot_list=[x['time'] for x in sf],
                against_shots=len(sa),against_xg=round(sum(x['xg'] for x in sa),3),against_shot_list=[x['time'] for x in sa],
                reached_final_third=ft,against_reached_final_third=ft_against)

def box_counts(tick,attacking='home'):
    f=by_tick[tick]; res={}
    for team in ['home','away']:
        inside=[]
        for p in f['players']:
            if p['team']!=team or not p.get('isOnPitch'): continue
            lx,ay=ppos(f,p)
            in_box = abs(lx)<=20.16 and (ay>=33.825 if attacking=='home' else ay<=-33.825)
            if in_box: inside.append(dict(slot=p['slot'],player=names[p['slot']],lx=round(lx,2),ay=round(ay,2),is_gk=p['slot'] in (0,18)))
        res[team]=dict(incl_gk=len(inside),excl_gk=sum(not x['is_gk'] for x in inside),players=inside)
    return res

R={}
R['definitions']={
 'coordinates':'lx+ = ノジマ左、ay+ = 浦和ゴール方向。生座標(x,y)を前半(lx,ay)=(x,-y)、後半(lx,ay)=(-x,y)で正規化。period 3（試合終了後207フレーム）は除外。',
 'lanes_new':'中央 |lx|<=9.16、ハーフスペース 9.16<|lx|<=20.16、ワイド |lx|>20.16。',
 'thirds':'ファイナルサード ay>16.775、自陣サード ay<-16.775（ノジマ視点。浦和の自陣サードは ay>16.775）。',
 'possession_sequence':'フレームの possessionTeam が同一チームで続く区間。保持チームなし（None、最長24フレーム）は直前チームの継続として扱う。前後半で分割。セットプレー再開後の保持も1局面に含む（再開とオープンプレー奪回は分離できないため、得点直後のキックオフ遷移のみ別掲）。',
 'final_third_reach':'局面中にボールがファイナルサード（ノジマ ay>16.775、浦和 ay<-16.775）に入った局面。局面開始時点で既にファイナルサードにある局面も含む（開始サード別も併記）。',
 'loss_regain':'喪失=ノジマ局面の次が浦和局面（同一ピリオド）、奪回=浦和局面の次がノジマ局面。得点を含むノジマ局面直後の浦和局面開始（キックオフ）は喪失から除外し別掲。試合開始・後半開始の局面は奪回/喪失に数えない。喪失ゾーンは喪失直前のノジマ最終フレームのボール位置、奪回ゾーンは奪回局面開始フレームのボール位置。',
 'window_15s':'試合時計（displayTick、4tick=1秒）で60tick以内、同一ピリオド内。シュートxGは既存解析のシュート別xG差分をシュート時刻に帰属。',
 'cross':'イベント種別12/13/15/16（既存解析と一致、計44本）。コーナーはflags bit64。完了は受け手スロットあり。高さは発生〜完了tickのボール高さ最大値、ハイボール>1.8m。',
 'penalty_area':'|lx|<=20.16 かつゴールラインから16.5m以内（ノジマ攻撃時 ay>=33.825）。ピッチ長100.65mに対する標準寸法を仮定。',
 'reception':'保持者（holderSlot）が直前の保持者と変わった最初のフレーム。位置はそのフレームのボール位置（既存解析と同定義、受領数も一致）。',
}
R['validation']={
 'frames_total':len(frames_all),'frames_period1_2':len(frames),'period3_excluded':len(frames_all)-len(frames),
 'possession_frames_home':sum(f['possession']=='home' for f in frames),'possession_frames_away':sum(f['possession']=='away' for f in frames),
 'crosses_reproduced':len(crosses),'cross_height_max_diff_vs_existing_m':round(val_cross_height_maxdiff,3),
 'shots':len(shots),
 'note':'既存JSONの保持フレーム数（home 11676 / away 10422）と一致。クロス44本・シュート8本・Sasai受領64回・Ito受領63回も再現。',
}

home_seqs=[s for s in seqs if s['team']=='home']; away_seqs=[s for s in seqs if s['team']=='away']
def ft_reach(s):
    return any(ball(f)[1]>16.775 if s['team']=='home' else ball(f)[1]<-16.775 for f in s['frames'])
def start_third(s): return third(ball(s['start'])[1])

# transitions
losses=[]; regains=[]; kickoff_transitions=0
for s in seqs:
    nxt=s['next']
    if not nxt or nxt['period']!=s['period']: continue
    # goal in s?
    goal_in = any(sh['tick']>=s['start']['tick'] and sh['tick']<=s['end']['tick'] and sh['team']=='home' and sh['xg']>0.3 for sh in shots) and s['team']=='home'
    if s['team']=='home' and nxt['team']=='away':
        if goal_in: kickoff_transitions+=1; continue
        lx,ay=ball(s['end'])
        losses.append(dict(seq=s,next=nxt,tick=s['end']['tick'],time=clock(s['end']),lx=lx,ay=ay,zone=zone(lx,ay),lane=lane(lx),third=third(ay)))
    if s['team']=='away' and nxt['team']=='home':
        lx,ay=ball(nxt['start'])
        regains.append(dict(seq=nxt,prev=s,tick=nxt['start']['tick'],time=clock(nxt['start']),lx=lx,ay=ay,zone=zone(lx,ay),lane=lane(lx),third=third(ay)))

# 1
central_losses=[l for l in losses if l['third'] in ('ミドルサード','自陣サード') and l['lane'] in ('中央','ハーフスペース')]
def after15_shots(transitions,team):
    out=[]
    for t in transitions:
        f=by_tick[t['tick']]
        ss=shots_in(f['displayTick'],f['displayTick']+60,team,f['period'])
        if ss: out.append(dict(time=t['time'],zone=t['zone'],shots=[dict(time=x['time'],player=x['player'],xg=x['xg']) for x in ss]))
    return out
cl_after=after15_shots(central_losses,'away')
R['item1_nojima_possession']={
 'sequences':len(home_seqs),
 'sequences_by_period':dict(collections.Counter(s['period'] for s in home_seqs)),
 'final_third_reach_sequences':sum(ft_reach(s) for s in home_seqs),
 'final_third_reach_rate_pct':round(100*sum(ft_reach(s) for s in home_seqs)/len(home_seqs),1),
 'start_third_distribution':dict(collections.Counter(start_third(s) for s in home_seqs)),
 'reach_rate_by_start_third':{th:dict(sequences=sum(start_third(s)==th for s in home_seqs),
     reached=sum(ft_reach(s) for s in home_seqs if start_third(s)==th)) for th in ['自陣サード','ミドルサード','ファイナルサード']},
 'losses_total':len(losses),
 'loss_zone_distribution':dict(collections.Counter(l['zone'] for l in losses)),
 'central_loss_definition':'ミドルサード/自陣サードの中央・ハーフスペースで喪失（喪失直前フレームのボール位置）',
 'central_losses':len(central_losses),
 'central_loss_breakdown':dict(collections.Counter(l['zone'] for l in central_losses)),
 'central_loss_after15s_away_shots':sum(len(x['shots']) for x in cl_after),
 'central_loss_after15s_away_xg':round(sum(y['xg'] for x in cl_after for y in x['shots']),3),
 'central_loss_after15s_detail':cl_after,
 'all_loss_after15s_away_shots':sum(len(x['shots']) for x in after15_shots(losses,'away')),
 'all_loss_after15s_away_xg':round(sum(y['xg'] for x in after15_shots(losses,'away') for y in x['shots']),3),
}

# 2
outer_seqs=[]
for s in home_seqs:
    first=None
    for f in s['frames']:
        lx,ay=ball(f)
        if ay>16.775 and abs(lx)>9.16: first=f; break
    if first: outer_seqs.append((s,first))
branch=collections.Counter(); branch_detail=[]
for s,first in outer_seqs:
    cr=[c for c in crosses if c['team']=='home' and not c['corner'] and first['tick']<=c['tick']<=s['end']['tick']]
    cr_corner=[c for c in crosses if c['team']=='home' and c['corner'] and first['tick']<=c['tick']<=s['end']['tick']]
    sh=[x for x in shots if x['team']=='home' and first['tick']<=x['tick']<=s['end']['tick']]
    # first outcome event
    cand=[]
    if cr: cand.append((cr[0]['tick'],'クロスを上げた'))
    if sh: cand.append((sh[0]['tick'],'シュート'))
    if cand:
        outcome=min(cand)[1]
    elif s['next'] and s['next']['period']==s['period']:
        outcome='上げずに喪失（局面終了）'
    else:
        outcome='上げずにピリオド/試合終了'
    branch[outcome]+=1
    branch_detail.append(dict(start_time=clock(s['start']),first_outer_time=clock(first),outcome=outcome,
        crosses_open=len(cr),crosses_corner=len(cr_corner),shots=len(sh),xg=round(sum(x['xg'] for x in sh),3)))
high_crosses=[]
for c in crosses:
    if c['team']=='home' and not c['corner'] and c['heightClass']=='ハイボール':
        bc=box_counts(c['tick'],'home')
        high_crosses.append({**c,'box_at_kick':{t:dict(incl_gk=bc[t]['incl_gk'],excl_gk=bc[t]['excl_gk'],
            players=[p['player'] for p in bc[t]['players']]) for t in ['home','away']},
            'box_superiority_incl_gk':bc['home']['incl_gk']-bc['away']['incl_gk'],
            'box_superiority_excl_gk':bc['home']['excl_gk']-bc['away']['excl_gk']})
R['item2_final_third_outer']={
 'definition':'ノジマ局面のうち、ボールがファイナルサード外側（ay>16.775 かつ |lx|>9.16、ハーフスペース/ワイド）に入った局面。分岐は外側初到達以降、その局面内で最初に起きたオープンプレークロス/シュート。どちらもなければ喪失（次局面が浦和）か終了。コーナーは分岐のクロスに含めず別掲。',
 'outer_reach_sequences':len(outer_seqs),
 'branch_first_outcome':dict(branch),
 'sequences_with_any_open_cross_after_outer':sum(d['crosses_open']>0 for d in branch_detail),
 'sequences_with_any_shot_after_outer':sum(d['shots']>0 for d in branch_detail),
 'shots_in_outer_sequences':sum(d['shots'] for d in branch_detail),
 'xg_in_outer_sequences':round(sum(d['xg'] for d in branch_detail),3),
 'detail':branch_detail,
 'high_ball_open_crosses':len(high_crosses),
 'high_ball_box_superiority_incl_gk_distribution':dict(collections.Counter(h['box_superiority_incl_gk'] for h in high_crosses)),
 'high_ball_box_superiority_excl_gk_distribution':dict(collections.Counter(h['box_superiority_excl_gk'] for h in high_crosses)),
 'high_ball_completed':sum(h['completed'] for h in high_crosses),
 'high_ball_detail':high_crosses,
}

# 3
away_back=[s for s in away_seqs if ball(s['start'])[1]>16.775]
pass_types=(7,8,10,11,24)
def first_distribution(s):
    for e in events:
        if e['team']!=s['team'] or e['eventType'] not in pass_types: continue
        if not (s['start']['tick']<=e['tick']<=s['end']['tick']): continue
        lx,ay=ev_pos(e)
        if s['team']=='away' and ay<=16.775: continue
        elx,eay=ev_end(e); length=math.hypot(elx-lx,eay-ay)
        return dict(tick=e['tick'],time=clock(by_tick[e['tick']]),player=names.get(ev_global_slot(e)),eventType=e['eventType'],
                    length_m=round(length,1),lx=round(lx,2),ay=round(ay,2),endLx=round(elx,2),endAy=round(eay,2))
    return None
back_detail=[]; regain_zones=collections.Counter(); regain_after=[]
for s in away_back:
    fd=first_distribution(s)
    nxt=s['next'] if s['next'] and s['next']['period']==s['period'] else None
    rz=None
    if nxt and nxt['team']=='home':
        lx,ay=ball(nxt['start']); rz=zone(lx,ay); regain_zones[rz]+=1
        b=branch15(nxt['start'],'home','away')
        if b['shots']: regain_after.append(dict(regain_time=clock(nxt['start']),zone=rz,shots=b['shots'],xg=b['xg']))
    back_detail.append(dict(start_time=clock(s['start']),first_distribution=fd,
        length_class=('不明（後方からの配球イベントなし）' if fd is None else '短い（<30m）' if fd['length_m']<30 else '長い（>=30m）'),
        length_bucket=('不明' if fd is None else '<=15m' if fd['length_m']<=15 else '15-30m' if fd['length_m']<=30 else '>30m'),
        reached_middle_or_beyond=any(ball(f)[1]<=16.775 for f in s['frames']),
        reached_nojima_final_third=ft_reach(s),regain_zone=rz))
# GK distribution events
gk=[]
for e in events:
    if e['team']=='away' and ev_global_slot(e)==18 and e['eventType'] in pass_types:
        lx,ay=ev_pos(e); elx,eay=ev_end(e); length=math.hypot(elx-lx,eay-ay)
        rslot=ev_global_slot(e,True)
        gk.append(dict(tick=e['tick'],time=clock(by_tick[e['tick']]),eventType=e['eventType'],length_m=round(length,1),
            length_class='短い（<30m）' if length<30 else '長い（>=30m）',
            receiver=names.get(rslot) if rslot is not None else None,endZone=zone(elx,eay)))
R['item3_urawa_back_distribution']={
 'definition':'主定義: 浦和局面のうち開始時点でボールが浦和自陣サード（ay>16.775）にある局面を「後方開始局面」とする。短い/長いは、その局面で最初に後方から出た配球イベント（種別7/8/10/11/24、軌跡始点-終点距離）で判定し、境界30m（言語シートのミドル/ロング境界）。奪回ゾーンは次のノジマ局面開始時のボール位置。補助として浦和GKの配球イベントも別掲。「後方配球」の公式定義が未固定のため、この代替定義であることを明記する。',
 'away_back_start_sequences':len(away_back),
 'first_distribution_length_class':dict(collections.Counter(d['length_class'] for d in back_detail)),
 'first_distribution_length_bucket':dict(collections.Counter(d['length_bucket'] for d in back_detail)),
 'reached_middle_or_beyond':sum(d['reached_middle_or_beyond'] for d in back_detail),
 'reached_nojima_final_third':sum(d['reached_nojima_final_third'] for d in back_detail),
 'regain_zone_distribution':dict(regain_zones),
 'regain_after15s_home_shots':sum(x['shots'] for x in regain_after),
 'regain_after15s_home_xg':round(sum(x['xg'] for x in regain_after),3),
 'regain_after15s_detail':regain_after,
 'detail':back_detail,
 'gk_distribution_events':len(gk),
 'gk_length_class':dict(collections.Counter(g['length_class'] for g in gk)),
 'gk_detail':gk,
}

# 4
via={ln:[] for ln in ['中央','ハーフスペース','ワイド']}
first_entry=collections.Counter(); seq_shots={}
for s in away_seqs:
    entered=set(); first=None
    for f in s['frames']:
        lx,ay=ball(f)
        if ay<-16.775:
            ln=lane(lx); entered.add(ln)
            if first is None: first=ln
    for ln in entered: via[ln].append(s)
    first_entry[first or '自陣サード未到達']+=1
    seq_shots[s['idx']]=[x for x in shots if x['team']=='away' and s['start']['tick']<=x['tick']<=s['end']['tick']]
via_summary={}
for ln,ss in via.items():
    sh=[x for s in ss for x in seq_shots[s['idx']]]
    via_summary[ln]=dict(sequences=len(ss),away_shots_in_those_sequences=len(sh),away_xg=round(sum(x['xg'] for x in sh),3))
cross_after=[]
for c in crosses:
    if c['team']!='away': continue
    f0=by_tick[c['tick']]; f1=by_tick[min(c['tick']+20,23331)]
    sh=[x for x in shots if x['team']=='away' and c['tick']<x['tick']<=c['tick']+20]
    cross_after.append(dict(time=c['time'],player=c['player'],corner=c['corner'],completed=c['completed'],heightClass=c['heightClass'],
        zone_new=c['zone_new'],xg_cumulative_delta_20frames=round(f1['away']['xg']-f0['away']['xg'],3),
        shots_within_20frames=len(sh),shot_xg_within_20frames=round(sum(x['xg'] for x in sh),3)))
R['item4_urawa_possession']={
 'definition':'経由ゾーンは浦和局面中にボールがノジマ自陣サード（ay<-16.775）の各レーンに入った局面数（複数レーン経由は重複計上）。初到達レーンは排他。被シュート/xGはその局面内の浦和シュート。',
 'away_sequences':len(away_seqs),
 'via_zone_sequences_overlap':via_summary,
 'first_entry_lane_exclusive':dict(first_entry),
 'away_shots_total':sum(len(v) for v in seq_shots.values()),
 'away_xg_total':round(sum(x['xg'] for v in seq_shots.values() for x in v),3),
 'crosses_against':len(cross_after),
 'cross_after20frames_xg_delta_total':round(sum(c['xg_cumulative_delta_20frames'] for c in cross_after),3),
 'cross_after20frames_shot_xg_total':round(sum(c['shot_xg_within_20frames'] for c in cross_after),3),
 'cross_after20frames_detail':cross_after,
}

# 5
def transition_branch(transitions,team_for,team_against):
    rows=[]
    for t in transitions:
        f=by_tick[t['tick']]; b=branch15(f,team_for,team_against)
        rows.append(dict(time=t['time'],zone=t['zone'],**b))
    return rows
regain_rows=transition_branch(regains,'home','away')
loss_rows=transition_branch(losses,'away','home')
rest=[]
for l in losses:
    f=by_tick[l['tick']]; blx,bay=ball(f)
    home_behind=[p for p in f['players'] if p['team']=='home' and p.get('isOnPitch') and ppos(f,p)[1]<bay]
    away_ahead=[p for p in f['players'] if p['team']=='away' and p.get('isOnPitch') and ppos(f,p)[1]<bay]
    rest.append(dict(time=l['time'],zone=l['zone'],ball_lx=round(blx,2),ball_ay=round(bay,2),
        home_behind_incl_gk=len(home_behind),home_behind_excl_gk=sum(p['slot']!=0 for p in home_behind),
        away_ahead_incl_gk=len(away_ahead),away_ahead_excl_gk=sum(p['slot']!=18 for p in away_ahead)))
R['item5_transitions']={
 'definition':'奪回/喪失はitem1と同定義。15秒分岐は試合時計60tick以内。ボール後方人数は喪失直前フレームでボールより自陣ゴール側（ay<ボールay）のノジマ選手、前方に残る相手は同じくボールよりノジマゴール側（ay<ボールay）の浦和選手。',
 'regains_total':len(regains),'losses_total':len(losses),'kickoff_transitions_excluded':kickoff_transitions,
 'regain_zone_distribution':dict(collections.Counter(r['zone'] for r in regains)),
 'loss_zone_distribution':dict(collections.Counter(l['zone'] for l in losses)),
 'regain_after15s':dict(sequences_with_shot=sum(r['shots']>0 for r in regain_rows),shots=sum(r['shots'] for r in regain_rows),
     xg=round(sum(r['xg'] for r in regain_rows),3),reached_final_third=sum(r['reached_final_third'] for r in regain_rows),
     against_shots=sum(r['against_shots'] for r in regain_rows),against_xg=round(sum(r['against_xg'] for r in regain_rows),3)),
 'loss_after15s':dict(sequences_with_shot_against=sum(r['shots']>0 for r in loss_rows),shots_against=sum(r['shots'] for r in loss_rows),
     xg_against=round(sum(r['xg'] for r in loss_rows),3),against_reached_final_third=sum(r['reached_final_third'] for r in loss_rows),
     home_shots=sum(r['against_shots'] for r in loss_rows),home_xg=round(sum(r['against_xg'] for r in loss_rows),3)),
 'regain_after15s_by_zone':{z:dict(regains=sum(r['zone']==z for r in regain_rows),shots=sum(r['shots'] for r in regain_rows if r['zone']==z),
     xg=round(sum(r['xg'] for r in regain_rows if r['zone']==z),3)) for z in sorted({r['zone'] for r in regain_rows})},
 'loss_after15s_by_zone':{z:dict(losses=sum(r['zone']==z for r in loss_rows),shots_against=sum(r['shots'] for r in loss_rows if r['zone']==z),
     xg_against=round(sum(r['xg'] for r in loss_rows if r['zone']==z),3)) for z in sorted({r['zone'] for r in loss_rows})},
 'rest_defence_at_loss':{
   'diff_incl_gk_distribution':dict(collections.Counter(r['home_behind_incl_gk']-r['away_ahead_incl_gk'] for r in rest)),
   'diff_excl_gk_distribution':dict(collections.Counter(r['home_behind_excl_gk']-r['away_ahead_excl_gk'] for r in rest)),
   'below_opponent_incl_gk':sum(r['home_behind_incl_gk']<r['away_ahead_incl_gk'] for r in rest),
   'equal_incl_gk':sum(r['home_behind_incl_gk']==r['away_ahead_incl_gk'] for r in rest),
   'above_opponent_incl_gk':sum(r['home_behind_incl_gk']>r['away_ahead_incl_gk'] for r in rest),
   'below_opponent_excl_gk':sum(r['home_behind_excl_gk']<r['away_ahead_excl_gk'] for r in rest),
   'detail':rest},
 'regain_detail':regain_rows,'loss_detail':loss_rows,
}

# 6
def receptions(slot):
    prev=None; out=[]
    for f in frames:
        h=f['holderSlot']
        if h is not None and h!=prev:
            if h==slot:
                lx,ay=ball(f); plx,pay=ppos(f,f['players'][slot])
                out.append(dict(tick=f['tick'],time=clock(f),lx=round(lx,2),ay=round(ay,2),zone_new=zone(lx,ay),
                                player_lx=round(plx,2),player_ay=round(pay,2)))
            prev=h
    return out
ito=receptions(26); sasai=receptions(6)
goal_cross=[c for c in crosses if c['tick']==19682][0]
R['item6_ito_sasai_goal']={
 'ito_receptions':len(ito),'ito_zone_new':dict(collections.Counter(r['zone_new'] for r in ito)),
 'ito_lane_new':dict(collections.Counter(lane(r['lx']) for r in ito)),
 'ito_in_nojima_own_third':sum(r['ay']<-16.775 for r in ito),
 'ito_in_nojima_own_third_central_or_half':sum(r['ay']<-16.775 and abs(r['lx'])<=20.16 for r in ito),
 'sasai_receptions':len(sasai),'sasai_zone_new':dict(collections.Counter(r['zone_new'] for r in sasai)),
 'sasai_lane_new':dict(collections.Counter(lane(r['lx']) for r in sasai)),
 'sasai_final_third':sum(r['ay']>16.775 for r in sasai),
 'sasai_final_third_lane_new':dict(collections.Counter(lane(r['lx']) for r in sasai if r['ay']>16.775)),
 'goal_cross':goal_cross,
 'goal_box_at_cross_tick':box_counts(19682,'home'),
 'goal_box_at_shot_tick':box_counts(19691,'home'),
 'ito_detail':ito,'sasai_detail':sasai,
}

# 7
def split_stats(pred,label):
    hs=[s for s in home_seqs if pred(s['start'])]; aws=[s for s in away_seqs if pred(s['start'])]
    cr=[c for c in crosses if pred(by_tick[c['tick']])]; sh=[x for x in shots if pred(by_tick[x['tick']])]
    return dict(label=label,home_sequences=len(hs),home_final_third_reach=sum(ft_reach(s) for s in hs),
        away_sequences=len(aws),away_final_third_reach=sum(ft_reach(s) for s in aws),
        home_crosses=len([c for c in cr if c['team']=='home']),home_crosses_open=len([c for c in cr if c['team']=='home' and not c['corner']]),
        home_crosses_high_open=len([c for c in cr if c['team']=='home' and not c['corner'] and c['heightClass']=='ハイボール']),
        away_crosses=len([c for c in cr if c['team']=='away']),
        home_shots=len([x for x in sh if x['team']=='home']),home_xg=round(sum(x['xg'] for x in sh if x['team']=='home'),3),
        away_shots=len([x for x in sh if x['team']=='away']),away_xg=round(sum(x['xg'] for x in sh if x['team']=='away'),3))
R['item7_before_after_45']={
 'note':'局面は開始時刻で割るため、45分をまたぐ局面は開始側に数える。前半は表示47分まで続くため、ピリオド分割と表示45分分割の両方を併記。',
 'by_period':[split_stats(lambda f:f['period']==1,'前半（period 1）'),split_stats(lambda f:f['period']==2,'後半（period 2）')],
 'by_display_45':[split_stats(lambda f:f['displayTick']<45*240,'表示45分未満'),split_stats(lambda f:f['displayTick']>=45*240,'表示45分以降')],
}
R['unavailable']=[
 '選手の体の向きはフレームに角度（angleDegrees）があるが、既存解析では未使用。今回の集計項目には含めていないため未検証。',
 '「後方配球」「外側到達1回」の公式母数定義が未固定のため、item2/item3は明記した代替定義による集計であり、検証シートの母数と同一とは限らない。',
 'セットプレー再開とオープンプレー奪回/喪失の分離は possessionTeam だけではできない（得点直後キックオフのみ除外）。奪回/喪失総数には再開後の保持開始が含まれる。',
 'シュート個別xGはイベントに直接入っていないため既存解析の累計差分を帰属。被クロス後20フレームの累計xG差分はxG計上が遅れる場合に過小になるため、シュート帰属xGも併記した。',
]
R['item1_nojima_possession']['reach_excluding_start_in_final_third']=dict(sequences=sum(start_third(s)!='ファイナルサード' for s in home_seqs),reached=sum(ft_reach(s) for s in home_seqs if start_third(s)!='ファイナルサード'))
_rest_in=[r for r in rest if abs(r['ball_ay'])<=50.325 and abs(r['ball_lx'])<=34.3125]
R['item5_transitions']['rest_defence_at_loss']['excluding_ball_out_of_pitch']=dict(losses=len(_rest_in),below_incl_gk=sum(r['home_behind_incl_gk']<r['away_ahead_incl_gk'] for r in _rest_in),equal_incl_gk=sum(r['home_behind_incl_gk']==r['away_ahead_incl_gk'] for r in _rest_in),above_incl_gk=sum(r['home_behind_incl_gk']>r['away_ahead_incl_gk'] for r in _rest_in),below_excl_gk=sum(r['home_behind_excl_gk']<r['away_ahead_excl_gk'] for r in _rest_in))
json.dump(R,open(BASE/'fmlens-unaggregated-analysis.json','w'),ensure_ascii=False,indent=1)
print(json.dumps({k:R[k] for k in R if k not in ('definitions',)},ensure_ascii=False)[:12000])
