import json,os
OUT=os.path.expanduser("~/workspace/goals/fm27-tactics-and-recruitment/files/matches/2029-10-27-sendai")
def C(x,y): # fmlens (x width + = Nojima right/screen bottom, y length + = Nojima attack/right) -> pitch metres
    return [round(52.5+y*105/100.65,1), round(34+x*68/68.625,1)]
def P(num,name,x,y): return {"num":num,"name":name,"pos":C(x,y)}
# Candidate 1 base: JEF 2029-10-13 tick20851 (~87min) right-wide DT entry; home back4 depth stagger ~4m
N1=[P(1,"Iwasaki",3.3,-47.2),P(3,"Kitahara",-11.1,-20.7),P(2,"Tsutsui",3.9,-24.7),P(4,"Sokolowska",15.1,-23.9),P(17,"Shimabukuro",31.4,-21.3),
P(16,"Barreiros",-1.7,-14.7),P(15,"Hazekawa",-5.8,-6.2),P(12,"Sasai",26.6,-12.6),P(14,"Viklund",-14,-8),P(10,"Otake",16.2,-6.7),P(32,"Tomoe",24.4,-7.1)]
S1=[P(1,"Yokobori",8.3,43),P(2,"Osajima",-19.4,-2.1),P(3,"Henschen",-0.8,6),P(4,"Veefkind",19.3,9.3),P(5,"Kashimura",23.8,-10.2),
P(6,"Sato",-5.6,-13.7),P(7,"Imai",20.1,-1.7),P(8,"Briede",3.3,-2.5),P(9,"Salvador",-21.1,-18.2),P(10,"Endo",33.9,-20.8),P(11,"Tsujisawa",1.6,-17.7)]
# Candidate 2 base: Nagano 2029-08-26 tick16590 (~69min) Sasai FT right-HS reception, ball at Sasai
N2=[P(1,"Iwasaki",0.2,-42.9),P(3,"Kitahara",-20.2,32),P(2,"Tsutsui",-7.7,7),P(4,"Sokolowska",8.7,6.7),P(17,"Shimabukuro",15.4,29.1),
P(16,"Barreiros",1.3,23),P(15,"Hazekawa",-4.4,28.1),P(12,"Sasai",7.3,42.9),P(14,"Viklund",-6.9,39.5),P(10,"Otake",2.6,35.2),P(32,"Tomoe",26.5,35.5)]
S2=[P(1,"Yokobori",2.8,49.6),P(2,"Osajima",-1.7,42.1),P(3,"Henschen",2.4,38.3),P(4,"Veefkind",-5.2,42.4),P(5,"Kashimura",17.4,30.9),
P(6,"Sato",-21.9,35.2),P(7,"Imai",10.6,39.1),P(8,"Briede",4.4,38.6),P(9,"Salvador",-3.1,35.4),P(10,"Endo",0,27),P(11,"Tsujisawa",4.2,16.5)]
# Candidate 3 base: Beleza fourphase tick6565 (~27min), x mirrored so Shimabukuro is screen-bottom; Nojima compact block
N3=[P(1,"Iwasaki",-1.1,-43.9),P(3,"Kitahara",-15.9,-13),P(2,"Tsutsui",-1.5,-17.5),P(4,"Sokolowska",11.5,-15),P(17,"Shimabukuro",23.4,-12),
P(16,"Barreiros",1.1,15),P(15,"Hazekawa",4.9,4.6),P(12,"Sasai",12,27),P(14,"Viklund",-10.6,25.6),P(10,"Otake",8.6,14.9),P(32,"Tomoe",17.9,20.3)]
S3=[P(1,"Yokobori",5.5,39),P(2,"Osajima",-15.5,28.8),P(3,"Henschen",-5.3,32.2),P(4,"Veefkind",14.3,31.4),P(5,"Kashimura",-16.4,0),
P(6,"Sato",22.2,27.5),P(7,"Imai",12.7,17.3),P(8,"Briede",3,16.1),P(9,"Salvador",26.9,-1.6),P(10,"Endo",-11.8,-11.4),P(11,"Tsujisawa",2.1,-10.6)]
# moves/ball in fmlens coords, converted below. key = team+num
def conv_moves(m): return {k:[[t]+C(x,y) for t,x,y in v] for k,v in m.items()}
def conv_ball(b): return [[t]+C(x,y) for t,x,y in b]
# Slide is decided by ball position: the block moves only while the ball is travelling
# (2-3.5, 4.5-8, 11-12.5) and holds its shape while the ball is held (0-2, 3.5-4.5, 8-11).
# Fractions follow the ball's lateral travel: 33.9 -> 23.8 -> -5.6 -> -21.1.
SLIDE_T=[0,2,3.5,4.5,8,11,12.5,18]
SLIDE_F=[0,0,0.18,0.18,0.71,0.71,1,1]
def slide(start,end):
    return [[t,round(start[0]+(end[0]-start[0])*f,1),round(start[1]+(end[1]-start[1])*f,1)] for t,f in zip(SLIDE_T,SLIDE_F)]
scenes=[
 dict(file="proposal-animation-candidate1.html",dur=18,clock=12*60,
  title="候補1 危険条件だけを閉じる相手指示",
  ref="参照シーン: fmlens 2029-10-13 JEF戦 tick20851（約87分、相手が自陣サード右ワイドへ進入）。実測では後衛4人の縦の段差約4m、チーム縦幅約20mとコンパクトで、ボール側へライン全体が寄っていた。その配置を土台に仙台の予想布陣へ置き換えた（遠い側のViklundは内側へ絞る位置に調整）。スライドするかどうかと行き先はボールの位置で決まる。ボールが動く前にはスライドせず、ボールが移動する間だけ守備ブロック全体が選手間距離を保ったまま横へ動き、ボールが止まればスライドも止まる。寄せもパスが出てから始める。",
  N=N1,S=S1,
  # ball: Endo holds 0-2, pass out 2-3.5, circulate centre, pass to Salvador 11-12.5, hold
  ball=conv_ball([[0,33.9,-20.8],[2,33.9,-20.8],[3.5,23.8,-10.2],[4.5,23.8,-10.2],[6,20.1,-1.7],[7,3.3,-2.5],[8,-5.6,-13.7],[9.5,-5.6,-13.7],[11,-5.6,-13.7],[12.5,-21.1,-18.2],[18,-21.1,-18.2]]),
  moves=conv_moves({
   # Sendai: passer stays put briefly after releasing (no instant acceleration)
   "S10":[[0,33.9,-20.8],[2,33.9,-20.8],[3.5,32,-19],[6,29,-15]],
   "S5":[[0,23.8,-10.2],[3.5,23.8,-10.2],[4.5,23.8,-10.2],[6,24,-8]],
   "S7":[[0,20.1,-1.7],[6,20.1,-1.7],[7,19,-3]],
   "S8":[[0,3.3,-2.5],[7,3.3,-2.5],[8,4,-5]],
   "S6":[[0,-5.6,-13.7],[8,-5.6,-13.7],[11,-5.6,-13.7],[13,-7,-11]],
   "S9":[[0,-21.1,-18.2],[12.5,-21.1,-18.2],[15,-23,-16],[18,-23,-16]],
   # Nojima: no slide before the ball moves; slide only during ball travel, hold while ball is held
   "N17":slide((31.4,-21.3),(19,-20.5)),
   "N12":slide((26.6,-12.6),(12,-14)),
   "N4":slide((15.1,-23.9),(4,-23.5)),
   "N2":slide((3.9,-24.7),(-7,-24.3)),
   # Kitahara slides with the line to (-17,-18.5) by ball arrival at 12.5, then presses Salvador (press, not slide)
   "N3":slide((-11.1,-20.7),(-17,-18.5))[:-1]+[[15,-21,-16.8],[18,-21,-16.8]],
   # Viklund slides with the block, then returns to shorten the second-man distance after arrival
   "N14":slide((-14,-8),(-16,-13))[:-1]+[[15,-17.5,-15],[18,-17.5,-15]],
   "N16":slide((-1.7,-14.7),(-9.5,-14.5)),
   "N15":slide((-5.8,-6.2),(-12,-9)),
   "N10":slide((16.2,-6.7),(4,-8.5)),
   "N32":slide((24.4,-7.1),(12,-9.5)),
   "N1":slide((3.3,-47.2),(-4,-46))}),
  notes=[[0,2,"画面下: Endo（仙台10）が保持。チャレンジアンドカバー: Shimabukuro（17）がチャレンジとして厳しくマークし逆足側へ誘導、Sasai（12）はカバーとして中央へのレーンを閉じる。2人とも保持者へはいかず、パスが出るまでは構えを保つ"],
         [2,7,"Endoのパスが出てボールが動き出してから、後衛ラインと中盤がボール側へブロック全体でスライドする。ボールの位置がスライドの行き先を決める"],
         [7,11,"ボールが中央を経由して画面上へ移る間だけ守備陣全体が同じ形のまま横へスライドし、Satoが保持する間はスライドを止めて構えを保つ。遠い側のShimabukuroとTomoe（32）も内側へ絞る"],
         [11,18,"チャレンジアンドカバー: SatoからSalvador（仙台9）へのパス到着後、Kitahara（3）だけがチャレンジとして寄せてプレスし、Viklund（14）はカバーとして寄せ切らず背後と中央へのコースを守る位置まで戻る。2人が同時にマークにいくのではない"]],
  rings=[[0,4,"S",10],[11,18,"S",9]],
  roles=[[0,2,"N",17,"チャレンジ"],[0,2,"N",12,"カバー"],[12.5,18,"N",3,"チャレンジ"],[12.5,18,"N",14,"カバー"]]),
 dict(file="proposal-animation-candidate2.html",dur=12,clock=38*60,
  title="候補2 到達後の分岐を変える個人指示",
  ref="参照シーン: fmlens 2029-08-26 長野戦 tick16590（約69分、Sasaiがファイナルサード右ハーフスペースで受領、ボールはSasaiの足元）。実測ではCB2枚がミドルサードで横並びに近く、SBは両側とも前進、Tomoeは大外、Viklundは内側、Otakeは中央やや後方。その配置を土台に相手を仙台の予想布陣へ置き換えた。",
  N=N2,S=S2,
  ball=conv_ball([[0,7.3,42.9],[2,7.3,42.9],[3.5,2.6,38],[5,2.6,38],[6.5,0,44],[8,0,44],[9,-1,48.5],[12,-1,48.5]]),
  moves=conv_moves({
   "N12":[[0,7.3,42.9],[2,7.3,42.9],[4,9,41]],
   "N10":[[0,2.6,35.2],[3.5,2.6,38],[5,2.6,38],[6.5,0,44],[9,-1,47]],
   "N32":[[0,26.5,35.5],[4,27,40],[8,24,43]],
   "N14":[[0,-6.9,39.5],[5,-8,43],[9,-6,46]],
   "N17":[[0,15.4,29.1],[6,17,34]],
   "N3":[[0,-20.2,32],[6,-19,36]],
   "S7":[[0,10.6,39.1],[4,7,40]],
   "S3":[[0,2.4,38.3],[6,1,41]]}),
  notes=[[0,3.5,"Sasai（12）は右ハーフスペース固定のまま受領。Tomoe（32）は大外で幅を保ち、静止正対のハイボールで終わらせない（クロス頻度を下げる）"],
         [3.5,12,"Sasaiから中央のOtake（10）へキーパス（キーパスを増やす）→中央からシュート。見るのは到達あたり中央受領とシュート率で、スコアでは判定しない"]],
  rings=[[0,4,"N",12],[3,9,"N",10],[0,4,"N",32]],roles=[]),
 dict(file="proposal-animation-candidate3.html",dur=14,clock=15*60,
  title="候補3 相手2DM片側だけへの常時プレス（条件付き）",
  ref="参照シーン: fmlens ベレーザ戦（fourphase）tick6565（約27分、相手保持でノジマがコンパクトなブロックを保つ場面、左右は画面向きに合わせて反転）。実測では中盤が中央に集まっており、後衛ラインは段差約6mまで詰めてコンパクトに調整し、相手後方保持者への最寄り距離は遠い。その配置を土台に相手を仙台の3CB+2DMへ置き換えた。",
  N=N3,S=S3,
  ball=conv_ball([[0,-5.3,32.2],[2,3,16.1],[4,12.7,17.3],[6,3,16.1],[8,-15.5,28.8],[10,3,16.1],[12,6,10],[14,6,10]]),
  moves=conv_moves({
   "S8":[[0,3,16.1],[2,3,16.1],[4,5,15],[6,3,16.1],[10,3,16.1],[12,6,10]],
   "N15":[[0,4.9,4.6],[8,4.9,6],[10,4,12.5],[12,6.5,11.5]],
   "N10":[[0,8.6,14.9],[6,9,13],[12,8,10]],
   "N16":[[0,1.1,15],[8,0,12],[12,-1,9]],
   "N12":[[0,12,27],[8,11,22],[12,10,18]],
   "S7":[[0,12.7,17.3],[4,12.7,17.3],[8,11,16]]}),
  notes=[[0,8,"条件確認: Briede（仙台8）が前向きに受け、次パスも前進する場面を数える。後方保持者への距離が遠くても誘導が機能している間は介入しない"],
         [8,14,"発動条件（15分で前向き近似6回以上かつ次パス前進）を満たしたときだけ、チャレンジアンドカバーでHazekawa（15）がチャレンジとしてBriedeだけに常時プレスし、Barreiros（16）はカバーとして寄せ切らず中央へのコースを守る。全体のプレス頻度は上げず、WBフリー受領と左ワイド深部到達の悪化をセットで見る"]],
  rings=[[0,14,"S",8]],
  roles=[[8,14,"N",15,"チャレンジ"],[8,14,"N",16,"カバー"]]),
]
TEMPLATE=r'''<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<title>リリ映像: __TITLE__</title>
<style>body{background:#0B2535;color:#E8EEF4;font-family:sans-serif;margin:24px;max-width:1160px}
h1{font-family:serif;color:#C49363;font-size:24px}canvas{background:#1E5C3A;border:2px solid #8597B2;max-width:100%}
.small{font-size:13px;line-height:1.7}</style></head>
<body>
<h1>__TITLE__</h1>
<p>ノジマ攻撃 → 右 ／ 画面上＝ノジマ左・仙台右 ／ 画面下＝ノジマ右・仙台左 ／ 再生 x1（リアルタイム）／ 全22人・全面ピッチ105×68m・背番号表示・90分制。__ROLELEGEND__</p>
<canvas id="c" width="1120" height="760"></canvas>
<p id="cap"></p>
<p class="small">__REF__</p>
<p class="small">番号対応: ノジマは実背番号（1 Iwasaki、3 Kitahara、2 Tsutsui、4 Sokolowska、17 Shimabukuro、16 Barreiros、15 Hazekawa、12 Sasai、14 Viklund、10 Otake、32 Tomoe）。
仙台は実背番号未確認のためポジション番号（1 Yokobori、2 Osajima、3 Henschen、4 Veefkind、5 Kashimura、6 Sato、7 Imai、8 Briede、9 Salvador、10 Endo、11 Tsujisawa）で、実背番号ではない。
提案箇所の補足アニメーションであり、新しい主張は増やさない。パス後の選手はすぐ加速せず、間を置いて動き出す。</p>
<script>
const DATA=__DATA__;
const cv=document.getElementById('c'),x=cv.getContext('2d');
const SX=1000/105,SY=640/68,OX=60,OY=60;
function P(mx,my){return[OX+mx*SX,OY+my*SY];}
function smooth(f){return f*f*(3-2*f);}
function interp(keys,t,base){if(!keys)return base;if(t<=keys[0][0])return[keys[0][1],keys[0][2]];
 for(let i=0;i<keys.length-1;i++){let a=keys[i],b=keys[i+1];
  if(t>=a[0]&&t<=b[0]){let f=smooth((t-a[0])/((b[0]-a[0])||1));return[a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f];}}
 let l=keys[keys.length-1];return[l[1],l[2]];}
function pitch(){x.fillStyle='#1E5C3A';x.fillRect(0,0,1120,760);x.strokeStyle='#fff';x.lineWidth=2;
 let[a,b]=P(0,0),[c,d]=P(105,68);x.strokeRect(a,b,c-a,d-b);
 let[m1,m2]=P(52.5,0),[m3,m4]=P(52.5,68);x.beginPath();x.moveTo(m1,m2);x.lineTo(m3,m4);x.stroke();
 let[cx,cy]=P(52.5,34);x.beginPath();x.arc(cx,cy,9.15*SX,0,7);x.stroke();
 for(let s of[0,1]){let gx=s?105:0,dir=s?-1:1;
  let[x1,y1]=P(gx,13.84),[x2,y2]=P(gx+dir*16.5,54.16);x.strokeRect(Math.min(x1,x2),y1,Math.abs(x2-x1),y2-y1);
  let[x3,y3]=P(gx,24.84),[x4,y4]=P(gx+dir*5.5,43.16);x.strokeRect(Math.min(x3,x4),y3,Math.abs(x4-x3),y4-y3);
  let[px,py]=P(gx+dir*11,34);x.beginPath();x.arc(px,py,2.5,0,7);x.fillStyle='#fff';x.fill();}
 x.fillStyle='#E8EEF4';x.font='15px sans-serif';
 x.fillText('画面上＝ノジマ左／仙台右',70,32);x.fillText('画面下＝ノジマ右／仙台左',70,742);
 x.fillText('ノジマ攻撃 →',955,32);}
function drawPlayer(p,team,t,bp){
 let pos=interp(DATA.moves[team+p.num],t,p.pos);
 // unkeyframed players shift as a compact block with the ball, preserving line stagger
 if(!DATA.moves[team+p.num]){pos=[pos[0]+(bp[0]-52.5)*0.05,pos[1]+(bp[1]-34)*0.06];}
 let[px,py]=P(pos[0],pos[1]);
 if(DATA.rings.some(r=>t>=r[0]&&t<=r[1]&&r[2]==team&&r[3]==p.num)){
  x.beginPath();x.arc(px,py,17,0,7);x.strokeStyle='#C49363';x.lineWidth=3;x.stroke();}
 let role=(DATA.roles||[]).find(r=>t>=r[0]&&t<=r[1]&&r[2]==team&&r[3]==p.num);
 if(role){let chal=role[4]=='チャレンジ';
  x.beginPath();x.arc(px,py,17,0,7);x.strokeStyle=chal?'#C49363':'#FFFFFF';x.lineWidth=3;
  x.setLineDash(chal?[]:[5,4]);x.stroke();x.setLineDash([]);
  x.font='bold 12px sans-serif';let w=x.measureText(role[4]).width+12;
  x.fillStyle=chal?'#C49363':'#0B2535';x.fillRect(px-w/2,py-38,w,18);
  x.strokeStyle='#FFFFFF';x.lineWidth=1;x.strokeRect(px-w/2,py-38,w,18);
  x.fillStyle=chal?'#0B2535':'#FFFFFF';x.textAlign='center';x.fillText(role[4],px,py-25);x.textAlign='left';}
 x.beginPath();x.arc(px,py,11,0,7);
 x.fillStyle=(p.num==1)?'#C49363':(team=='N'?'#8597B2':'#0B2535');x.fill();
 x.strokeStyle=team=='N'?'#0B2535':'#C49363';x.lineWidth=2;x.stroke();
 x.fillStyle='#fff';x.font='bold 11px sans-serif';x.textAlign='center';x.fillText(p.num,px,py+4);x.textAlign='left';}
let start=performance.now();
function frame(now){let t=((now-start)/1000)%(DATA.dur+2);if(t>DATA.dur)t=DATA.dur;
 pitch();let bp=interp(DATA.ball,t,[52.5,34]);
 DATA.S.forEach(p=>drawPlayer(p,'S',t,bp));DATA.N.forEach(p=>drawPlayer(p,'N',t,bp));
 let[bx,by]=P(bp[0],bp[1]);x.beginPath();x.arc(bx,by,9,0,7);x.fillStyle='#FFD400';x.fill();
 x.strokeStyle='#0B2535';x.lineWidth=2;x.stroke();
 let clock=DATA.clock+Math.floor(t);
 let mm=String(Math.floor(clock/60)).padStart(2,'0'),ss=String(clock%60).padStart(2,'0');
 x.fillStyle='#E8EEF4';x.font='bold 19px sans-serif';x.fillText(mm+':'+ss+'  再生 x1（リアルタイム）',70,58);
 let note=DATA.notes.find(n=>t>=n[0]&&t<=n[1]);
 document.getElementById('cap').textContent=DATA.title+'｜'+(note?note[2]:'');
 requestAnimationFrame(frame);}
requestAnimationFrame(frame);
</script></body></html>
'''
for sc in scenes:
    data={k:sc[k] for k in ("dur","clock","title","N","S","ball","moves","notes","rings","roles")}
    legend=('<br>チャレンジアンドカバーの表示: 金の実線リング＋「チャレンジ」＝保持者へ寄せる選手、白の破線リング＋「カバー」＝寄せ切らず背後・中央へのコースを守る選手。2人が同時にマークにいくのではない。' if sc["roles"] else '')
    html=TEMPLATE.replace("__TITLE__",sc["title"]).replace("__ROLELEGEND__",legend).replace("__REF__",sc["ref"]).replace("__DATA__",json.dumps(data,ensure_ascii=False))
    open(os.path.join(OUT,sc["file"]),"w").write(html)
    print(sc["file"],len(html),"players",len(sc["N"])+len(sc["S"]))
