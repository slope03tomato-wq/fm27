#!/usr/bin/env python3
"""Q-041 生フレーム再生3: 75〜84分の被シュート11本から代表4場面＋目視検算素材。

母数は recheck-2026-12-11-night-f13.json の shot_rows そのまま
（相手オープンプレー、打った時刻で75分以上84分未満、11本／81.0分・被xG1.078/90。
セットプレー除外区間方式、xGはシュート単位、座標はFORMAT.md第9節18項）。
明細の lx/ay は相手の攻撃方向基準なので、ノジマ基準へは符号反転する。
判定は今夜動かさない。交代タイミングを変える議論の根拠にはしない
（F-13: 時間・交代・疲労は分離不能、判定はシーズン終わり）。

場面の選び方（映像を見る前に機械的に固定。見栄えで選ばない）:
  1 xG最大    11本のxG最大
  2 中央値    11本をxG順に並べた6本目（中央値そのもの）
  3 xG最小    11本のxG最小
  4 交代直後  上3本を除き、直前の交代（両軍どちらでも。フレーム上の選手集合の
              変化で検出）からの経過が最も短い本。同点は時刻の早い方

各場面はシュート12秒前〜3秒後の生フレーム（fmlens実測、補間は描画時のみ）。
直前の保持の始まり方は保持表示の局面（seq_indices）で機械抽出し、
局面開始の時刻・ボール位置・ファイナルサードへの入口レーン・シュート前の
最後のパス／クロス・同一局面内の先行シュート（こぼれの手がかり）を要約に出す。
フォーマットは right-sb-scenes-2026-12-11.py の再生基盤を再利用
（全面ピッチ・全22人・小アイコン番号・黄色ボール・リアルタイム×1.0・90分制・
ノジマが画面右へ攻める向き＝相手は画面左へ攻め、画面下＝ノジマ右）。
mp4は作らず HTML＋本スクリプトが正。

出力: late-shots-scenes-2026-12-11.html（単体再生4場面）／
      late-shots-scenes-2026-12-11-check.png（シュート5秒前とシュートの瞬間）
検算メモ late-shots-scenes-2026-12-11.md は目視結果を含むため手書き。
再実行: python3 late-shots-scenes-2026-12-11.py
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


S = load("SCAN", "night-phenomena-scan-2026-12-11.py")   # Match・座標の正本
T12 = load("T12", "t12-gk-30-40m-scenes-2026-12-11.py")  # 実背番号表 KNOWN
B, FM = S.B, S.FM
STEM = "late-shots-scenes-2026-12-11"
SHORT = {"2029-08-26": "長野", "2029-09-01": "新潟", "2029-09-16": "ベレーザ（カップ）",
         "2029-09-22": "大宮", "2029-09-26": "セレッソ", "2029-10-07": "エルフェン",
         "2029-10-13": "ジェフ", "2029-10-20": "ベレーザ", "2029-10-24": "浦和"}
F13 = json.loads((BASE / "recheck-2026-12-11-night-f13.json").read_text(encoding="utf-8"))
ROWS = [r for r in F13["shot_rows"] if r["side"] == "opp"
        and not r["in_setpiece_interval"] and 75 <= r["minute"] < 84]
assert len(ROWS) == 11, len(ROWS)


def clock(dt):
    s = int(round(dt / 4)); return f"{s // 60}:{s % 60:02d}"


def zone(lx, ay, halfL):
    """ノジマ基準のゾーン名（5レーン×3分割）。相手の攻撃は ay 負の側。"""
    third = "ディフェンシブサード" if ay < -halfL / 3 else \
        "ファイナルサード" if ay > halfL / 3 else "ミドルサード"
    return third + S.lane5(lx)


# ---------------------------------------------------------------- 11本の機械要約
def summarise():
    matches = {m["date"]: m for m in B.collect_matches()}
    out, Ms = [], {}
    for date in sorted({r["date"] for r in ROWS}):
        M = S.Match(matches[date], {}); Ms[date] = M
        # 交代: フレーム上の選手集合が変わった時刻（チーム別、同一ピリオド内）
        subs = {"nojima": [], "opp": []}
        prev = None
        for f in M.frames:
            cur = (f["per"], frozenset((pid, p["team"]) for pid, p in f["pos"].items()))
            if prev and cur[0] == prev[0] and cur[1] != prev[1] and len(cur[1]) == 22:
                for pid, team in cur[1] - prev[1]:
                    subs["nojima" if team == M.noj else "opp"].append(f["dt"] / 240)
            if len(cur[1]) == 22:
                prev = cur
        for r in [x for x in ROWS if x["date"] == date]:
            ev = min((e for e in M.events if e["team"] == M.opp
                      and e["eventType"] in FM.SHOT_TYPES and e["playerId"] == r["pid"]),
                     key=lambda e: abs(M.frames[e["_i"]]["dt"] / 240 - r["minute"]))
            i = ev["_i"]; f = M.frames[i]
            assert abs(f["dt"] / 240 - r["minute"]) < 0.1, (date, r["minute"], f["dt"] / 240)
            seq = next(([a, b] for a, b in M.seqs[M.opp] if a <= i <= b), None)
            info = dict(row=r, date=date, i=i, dt=f["dt"], minute=round(f["dt"] / 240, 2),
                        halfL=M.halfL, ball=[round(f["blx"], 2), round(f["bay"], 2)],
                        poss=f["poss"])
            sp = f["pos"].get(r["pid"])
            info["shooter_pos"] = [round(sp["lx"], 2), round(sp["ay"], 2)] if sp else None
            # 明細座標（相手基準）をノジマ基準へ反転した値と、実フレームのボールとの差
            info["row_noj"] = [-r["lx"], -r["ay"]]
            info["ball_vs_row_m"] = round(math.hypot(f["blx"] + r["lx"], f["bay"] + r["ay"]), 2)
            defs = sorted((math.hypot(p["lx"] - f["blx"], p["ay"] - f["bay"]), pid, p)
                          for pid, p in f["pos"].items() if p["team"] == M.noj)
            info["nearest_nojima_m"] = round(defs[0][0], 2)
            info["nearest_nojima"] = (T12.KNOWN.get(defs[0][1], (None, None))[1] or "")
            info["nojima_goal_side"] = sum(1 for _, _, p in defs if p["ay"] < f["bay"])
            info["nojima_in_box"] = sum(1 for _, _, p in defs
                                        if abs(p["lx"]) <= 20.16 and p["ay"] < -(M.halfL - 16.5))
            info["opp_in_box"] = sum(1 for p in f["pos"].values() if p["team"] == M.opp
                                     and abs(p["lx"]) <= 20.16 and p["ay"] < -(M.halfL - 16.5))
            for side in ("nojima", "opp"):
                before = [t for t in subs[side] if t <= info["minute"]]
                info[f"min_since_{side}_sub"] = round(info["minute"] - max(before), 2) if before else None
                info[f"last_{side}_sub"] = round(max(before), 2) if before else None
            if seq:
                a, b = seq; fa = M.frames[a]
                info["seq"] = dict(start_min=round(fa["dt"] / 240, 2),
                                   sec_before_shot=round((M.clock[i] - M.clock[a]) / 4, 1),
                                   start_ball=[round(fa["blx"], 1), round(fa["bay"], 1)],
                                   start_zone=zone(fa["blx"], fa["bay"], M.halfL),
                                   prev_poss=M.frames[a - 1]["poss"] if a else None)
                # 相手がノジマのディフェンシブサード（相手のファイナルサード）へ入った瞬間
                ent = next((k for k in range(a, i + 1)
                            if M.frames[k]["bay"] < -M.halfL / 3), None)
                if ent is not None:
                    fe = M.frames[ent]
                    info["entry"] = dict(min=round(fe["dt"] / 240, 2),
                                         sec_before_shot=round((M.clock[i] - M.clock[ent]) / 4, 1),
                                         lane=S.lane5(fe["blx"]), lx=round(fe["blx"], 1),
                                         at_seq_start=(ent == a))
                evs = [e for e in M.events_in(a, i) if e["_i"] < i]
                mine = [e for e in evs if e["team"] == M.opp]
                info["seq_events"] = dict(
                    opp_passes=sum(e["eventType"] in FM.PASS_TYPES for e in mine),
                    opp_crosses=sum(e["eventType"] in FM.CROSS_TYPES for e in mine),
                    opp_shots_before=sum(e["eventType"] in FM.SHOT_TYPES for e in mine),
                    nojima_ball_events=sum(e["team"] == M.noj and e["eventType"] in FM.BALL_TYPES
                                           for e in evs))
                last = [e for e in mine if e["eventType"] in FM.PASS_TYPES + FM.CROSS_TYPES]
                if last:
                    e = last[-1]; fe = M.frames[e["_i"]]
                    info["last_supply"] = dict(
                        kind="クロス" if e["eventType"] in FM.CROSS_TYPES else "パス",
                        type=e["eventType"], sec_before_shot=round((M.clock[i] - M.clock[e["_i"]]) / 4, 1),
                        ball=[round(fe["blx"], 1), round(fe["bay"], 1)],
                        zone=zone(fe["blx"], fe["bay"], M.halfL),
                        same_player=(e["playerId"] == r["pid"]),
                        receiver_is_shooter=(e.get("receiverId") == r["pid"]))
            out.append(info)
        print(date, "subs", {k: [round(t, 1) for t in v] for k, v in subs.items()}, flush=True)
    return sorted(out, key=lambda x: x["row"]["xg"]), Ms


def pick(infos):
    by_xg = infos                                   # xG昇順11本
    chosen = [("xG最大", by_xg[-1], "11本のxG最大"),
              ("中央値", by_xg[5], "11本をxG順に並べた6本目（中央値そのもの）"),
              ("xG最小", by_xg[0], "11本のxG最小")]
    used = {(x["date"], x["dt"]) for _, x, _ in chosen}
    rest = [x for x in infos if (x["date"], x["dt"]) not in used]
    def gap(x):
        gs = [x[f"min_since_{s}_sub"] for s in ("nojima", "opp")
              if x[f"min_since_{s}_sub"] is not None]
        return (min(gs) if gs else 999, x["minute"])
    sub = min(rest, key=gap)
    chosen.append(("交代直後", sub,
                   f"上3本を除く8本の中で、直前の交代（両軍どちらでも）からの経過が"
                   f"最も短い本（{gap(sub)[0]}分）"))
    return chosen


# ---------------------------------------------------------------- 生フレーム
def build_scenes(picked, Ms):
    matches = {m["date"]: m for m in B.collect_matches()}
    out = []
    for num, (label, info, why) in enumerate(picked, 1):
        date, M, r = info["date"], Ms[info["date"]], info["row"]
        raw, _ = B.parse(matches[date]["path"])
        zmap = {f["tick"]: f["ballZ"] / 100 for f in raw}
        acc = collections.defaultdict(list)         # 左右の機械検算（第9節18項）
        for f in M.frames[::20]:
            for pid in (T12.KITAHARA, 2000231621):
                if pid in f["pos"]:
                    acc[pid].append(f["pos"][pid]["lx"])
        assert st.mean(acc[T12.KITAHARA]) > 0 and st.mean(acc[2000231621]) < 0, date
        i = info["i"]; a, b = M.frame_before(i, 12), M.frame_after(i, 3)
        frames = []
        for f in M.frames[a:b + 1]:
            players = []
            for pid, p in f["pos"].items():
                internal = p["slot"] - 18 if p["team"] == "away" else p["slot"]
                shirt, name = T12.KNOWN.get(pid, (None, None))
                players.append(dict(slot=p["slot"], team=p["team"], pid=pid,
                                    gk=internal == 0, lx=round(p["lx"], 2),
                                    ay=round(p["ay"], 2), num=shirt or internal + 1,
                                    real=bool(shirt), name=name or ""))
            frames.append(dict(dt=f["dt"], players=sorted(players, key=lambda p: p["slot"]),
                               ball=[round(f["blx"], 2), round(f["bay"], 2),
                                     round(zmap.get(f["tick"], 0), 2)]))
        assert all(len(f["players"]) == 22 for f in frames), (date, info["dt"])
        shooter = next(p for p in frames[-1]["players"] if p["pid"] == r["pid"])
        seq = info.get("seq", {})
        verdict = (f"集計判定: {info['minute']}分（75〜84分帯）・"
                   f"{'エリア内' if r['in_box'] else 'エリア外'}・{r['lane']}・"
                   f"ゴールまで{r['dist_goal_m']}m・xG{r['xg']:.4f}・オープンプレー")
        start = (f"直前の保持: {seq['start_min']}分に{seq['start_zone']}で始まり"
                 f"シュートまで{seq['sec_before_shot']}秒" if seq else "直前の保持: 局面の外")
        out.append(dict(num=num, label=label, why=why, date=date, short=SHORT[date],
                        opponent=r["opponent"], nojima_side=M.noj, clock=clock(info["dt"]),
                        shot_dt=info["dt"], halfL=round(M.halfL, 3), halfW=34.3125,
                        shooter_slot=shooter["slot"], verdict=verdict, start=start,
                        row=r, info={k: v for k, v in info.items() if k != "row"},
                        unknown=any(not p["real"] for p in frames[0]["players"]
                                    if p["team"] != M.noj),
                        frames=frames))
    return out


# ---------------------------------------------------------------- HTML
TEMPLATE = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>75〜84分の被シュート11本から4場面（Q-041目視検算）</title>
<style>body{margin:0;background:#0B2535;color:#E8EEF4;font-family:"Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans JP",sans-serif}
.wrap{max-width:1320px;margin:0 auto;padding:18px}h1{font-size:23px;margin:4px 0 10px}
button,select{border:1.5px solid #8597B2;background:rgba(133,151,178,.15);color:#E8EEF4;border-radius:999px;padding:8px 14px;font-weight:800;cursor:pointer}
select option{color:#111}canvas{width:100%;height:auto;display:block;margin-top:12px}
p{color:#B9C6D4;line-height:1.7}</style></head><body><div class="wrap">
<h1>75〜84分の被シュート11本から4場面 — 集計判定と映像の目視検算</h1>
<div><button id="play">一時停止</button> <select id="scene"></select>
<button id="jshot">シュートの瞬間へ</button>
<label><input type="checkbox" id="all" checked> 全場面連続再生</label></div>
<canvas id="c" width="1280" height="900"></canvas>
<p id="why"></p>
<p>fmlens実測再生（F-13再検証「75〜84分は11本／81.0分・12.22本/90・被xG1.078/90で
時間あたり最重、ただし1本はxG0.088と軽い」の検算。判定はシーズン終わりで、
交代タイミングを変える議論の根拠にはしません）。ノジマが画面右へ攻める向きに統一し、
相手は画面左のゴールへ攻めます。画面下＝ノジマ右です（生成時に Kitahara左・
Shimabukuro右を機械検算）。金の輪＝シュートを打った相手選手、赤い×＝集計明細の
シュート位置。リアルタイム×1.0、静止区間スキップOFF、90分制、シュート12秒前から
3秒後まで。実背番号が未確認の相手選手は布陣順番号です。
場面の選び方と目視結果は late-shots-scenes-2026-12-11.md。</p>
</div><script>
const D=__DATA__, cv=document.getElementById('c'), x=cv.getContext('2d');
const W=1280,H=900,TOP=162; let si=0,t=null,playing=true,last=null;
const sel=document.getElementById('scene');
D.forEach((s,i)=>{const o=document.createElement('option');o.value=i;
 o.textContent=`${s.num}. ${s.label} ${s.date} ${s.short}戦 ${s.clock} xG${s.row.xg}`;sel.appendChild(o)});
function clock(dt){const s=Math.round(dt/4);return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}
function geom(s){return [Math.min((W-90)/(2*s.halfL),(H-TOP-46)/(2*s.halfW)),W/2,TOP+(H-TOP-20)/2]}
function XY(s,lx,ay){const [k,cx,cy]=geom(s);return [cx+ay*k,cy-lx*k]} // lx+(左)=画面上
function interp(s,dt){const f=s.frames; if(dt<=f[0].dt)return f[0]; if(dt>=f.at(-1).dt)return f.at(-1);
 let j=f.findIndex(v=>v.dt>=dt); const a=f[j-1],b=f[j],u=(dt-a.dt)/(b.dt-a.dt||1),m={};
 b.players.forEach(p=>m[p.slot]=p);
 return {players:a.players.map(p=>m[p.slot]?{...p,lx:p.lx+(m[p.slot].lx-p.lx)*u,ay:p.ay+(m[p.slot].ay-p.ay)*u}:p),
         ball:a.ball.map((v,i)=>v+(b.ball[i]-v)*u)}}
function rect(s,a,b,c,d){const p=XY(s,a,b),q=XY(s,c,d);x.strokeRect(Math.min(p[0],q[0]),Math.min(p[1],q[1]),Math.abs(q[0]-p[0]),Math.abs(q[1]-p[1]))}
function draw(s,dt){
 x.fillStyle='#0B2535';x.fillRect(0,0,W,H);x.textBaseline='alphabetic';
 x.fillStyle='#fff';x.font='bold 29px sans-serif';x.textAlign='left';
 x.fillText(`${s.num}/4  ${s.label}｜${s.date} ${s.short}戦  シュート ${s.clock}`,24,38);
 x.font='19px sans-serif';x.fillStyle='#DCE4EE';x.fillText(s.start,24,72);
 x.fillStyle='#FFE096';x.font='bold 19px sans-serif';x.fillText(s.verdict,24,102);
 x.textAlign='right';x.fillStyle='#C49363';x.font='bold 29px sans-serif';
 x.fillText(clock(dt)+'　×1.0',W-24,38);
 x.font='bold 16px sans-serif';x.fillStyle='#8597B2';
 const rel=(dt-s.shot_dt)/4;
 x.fillText((rel>=0?'シュートから +':'シュートまで ')+rel.toFixed(1)+'秒'+(s.unknown?'　相手＝布陣順番号':''),W-24,72);
 x.strokeStyle='#C49363';x.lineWidth=3;x.beginPath();x.moveTo(0,122);x.lineTo(W,122);x.stroke();
 const hl=s.halfL,hw=s.halfW,[k,cx,cy]=geom(s),a=XY(s,hw,-hl),b=XY(s,-hw,hl);
 x.fillStyle='#174A2A';x.fillRect(a[0]-14,a[1]-14,b[0]-a[0]+28,b[1]-a[1]+28);
 x.fillStyle='#1B522F';for(let i=1;i<10;i+=2){const p=XY(s,0,-hl+2*hl*i/10),q=XY(s,0,-hl+2*hl*(i+1)/10);x.fillRect(p[0],a[1],q[0]-p[0],b[1]-a[1])}
 x.strokeStyle='#EBF0EB';x.lineWidth=2;rect(s,hw,-hl,-hw,hl);
 x.beginPath();x.moveTo(...XY(s,hw,0));x.lineTo(...XY(s,-hw,0));x.stroke();
 x.beginPath();x.arc(cx,cy,9.15*k,0,7);x.stroke();
 [-1,1].forEach(g=>{rect(s,20.16,g*hl,-20.16,g*(hl-16.5));rect(s,9.16,g*hl,-9.16,g*(hl-5.5));
  x.lineWidth=3;rect(s,3.66,g*hl,-3.66,g*(hl+1.2));x.lineWidth=2;
  const p=XY(s,0,g*(hl-11)),an=Math.acos(5.5/9.15);
  x.beginPath();x.arc(p[0],p[1],9.15*k,g>0?Math.PI-an:-an,g>0?Math.PI+an:an);x.stroke()});
 x.fillStyle='#FFE096';x.font='bold 17px sans-serif';x.textAlign='center';
 x.fillText(`画面上 ＝ ノジマの左（${s.short}の右）`,W/2-300,148);
 x.fillText(`画面下 ＝ ノジマの右（${s.short}の左）　　　← 相手の攻撃　ノジマ攻撃 →`,W/2,H-8);
 const f=interp(s,dt);
 if(Math.abs(dt-s.shot_dt)<=2){x.fillStyle='#FFD400';x.font='bold 20px sans-serif';x.textAlign='right';
  x.fillText('▶ シュートの瞬間',W-24,148)}
 const [mx,my]=XY(s,s.info.row_noj[0],s.info.row_noj[1]);
 x.strokeStyle='#FF5A5A';x.lineWidth=3;x.beginPath();
 x.moveTo(mx-9,my-9);x.lineTo(mx+9,my+9);x.moveTo(mx+9,my-9);x.lineTo(mx-9,my+9);x.stroke();
 f.players.forEach(p=>{const [px,py]=XY(s,p.lx,p.ay);
  if(p.slot===s.shooter_slot){x.strokeStyle='#FFD400';x.lineWidth=3;
   x.beginPath();x.arc(px,py,18,0,7);x.stroke()}
  x.fillStyle=p.gk?'#F0BE46':p.team===s.nojima_side?'#8597B2':'#102D44';
  x.strokeStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#C49363';x.lineWidth=2;
  x.beginPath();x.arc(px,py,12,0,7);x.fill();x.stroke();
  x.fillStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#fff';x.font='bold 14px sans-serif';
  x.textAlign='center';x.textBaseline='middle';x.fillText(p.num,px,py+1);
  x.textBaseline='alphabetic'});
 const [bx,by]=XY(s,f.ball[0],f.ball[1]),lift=Math.min(f.ball[2],6)*4;
 x.fillStyle='#0A2816';x.beginPath();x.ellipse(bx,by,7,3,0,0,7);x.fill();
 x.fillStyle='#FFD400';x.strokeStyle='#1E1E1E';x.beginPath();x.arc(bx,by-lift,9,0,7);x.fill();x.stroke();
 x.fillStyle='#1E1E1E';x.beginPath();x.arc(bx,by-lift,3,0,7);x.fill();
 x.fillStyle='#8597B2';x.font='bold 17px sans-serif';x.textAlign='left';
 x.fillText('水色=ノジマ 紺=相手 金=GK 赤×=集計のシュート位置',24,H-8)}
function start(i){si=i;sel.value=i;t=D[i].frames[0].dt;
 document.getElementById('why').textContent='選び方: '+D[i].why+'。'}
sel.onchange=()=>start(+sel.value);
document.getElementById('play').onclick=e=>{playing=!playing;e.target.textContent=playing?'一時停止':'再生'};
document.getElementById('jshot').onclick=()=>{t=D[si].shot_dt;playing=false;document.getElementById('play').textContent='再生'};
function loop(ts){requestAnimationFrame(loop);const s=D[si];
 if(last===null)last=ts; const el=(ts-last)/1000; last=ts;
 if(playing){t+=el*4;
  if(t>=s.frames.at(-1).dt){if(document.getElementById('all').checked&&si<D.length-1)start(si+1);
    else {t=s.frames.at(-1).dt;playing=false;document.getElementById('play').textContent='再生'}}}
 draw(D[si],t)}
start(0);requestAnimationFrame(loop);
</script></body></html>
"""

# ---------------------------------------------------------------- 検算静止画
def check_png(scenes):
    from PIL import Image, ImageDraw, ImageFont
    sans = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    bold = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    if not pathlib.Path(bold).exists():
        bold = sans
    F = {n: ImageFont.truetype(bold if b else sans, s)
         for n, s, b in [("t", 21, 1), ("s", 16, 0), ("n", 12, 1), ("tag", 14, 1)]}
    PW, PH, HEAD = 760, 470, 64
    img = Image.new("RGB", (PW * 2 + 24, (PH + HEAD) * len(scenes) + 16), (11, 37, 53))
    d = ImageDraw.Draw(img)
    for row_i, s in enumerate(scenes):
        y0 = 8 + row_i * (PH + HEAD)
        d.text((16, y0), f"{s['num']}/4 {s['label']}｜{s['date']} {s['short']}戦 シュート{s['clock']}",
               font=F["t"], fill=(255, 255, 255))
        d.text((16, y0 + 30), s["verdict"] + "　（相手は画面左へ攻撃、画面下＝ノジマ右、赤×＝集計位置）",
               font=F["s"], fill=(255, 224, 150))
        for col, (dt, cap) in enumerate([(s["shot_dt"] - 20, "シュート5秒前"),
                                         (s["shot_dt"], "シュートの瞬間")]):
            ox, oy = 8 + col * (PW + 8), y0 + HEAD
            hl, hw = s["halfL"], s["halfW"]
            k = min((PW - 40) / (2 * hl), (PH - 44) / (2 * hw))
            cx, cy = ox + PW / 2, oy + PH / 2 + 8
            XY = lambda lx, ay: (cx + ay * k, cy - lx * k)  # noqa: E731
            d.text((ox + 8, oy), f"{cap}  {clock(dt)}", font=F["tag"], fill=(220, 228, 238))
            a, b = XY(hw, -hl), XY(-hw, hl)
            d.rectangle([a[0] - 8, a[1] - 8, b[0] + 8, b[1] + 8], fill=(23, 74, 42))
            d.rectangle([a, b], outline=(235, 240, 235), width=2)
            d.line([XY(hw, 0), XY(-hw, 0)], fill=(235, 240, 235), width=1)
            d.ellipse([cx - 9.15 * k, cy - 9.15 * k, cx + 9.15 * k, cy + 9.15 * k],
                      outline=(235, 240, 235), width=1)
            for g in (-1, 1):
                for w_, dep in ((20.16, 16.5), (9.16, 5.5)):
                    p, q = XY(w_, g * hl), XY(-w_, g * (hl - dep))
                    d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])],
                                outline=(235, 240, 235), width=1)
            mx, my = XY(*s["info"]["row_noj"])
            d.line([(mx - 8, my - 8), (mx + 8, my + 8)], fill=(255, 90, 90), width=3)
            d.line([(mx + 8, my - 8), (mx - 8, my + 8)], fill=(255, 90, 90), width=3)
            f = min(s["frames"], key=lambda f: abs(f["dt"] - dt))
            for pl in f["players"]:
                px, py = XY(pl["lx"], pl["ay"]); rr = 9
                if pl["slot"] == s["shooter_slot"]:
                    d.ellipse([px - rr - 5, py - rr - 5, px + rr + 5, py + rr + 5],
                              outline=(255, 212, 0), width=3)
                fill = (240, 190, 70) if pl["gk"] else (133, 151, 178) \
                    if pl["team"] == s["nojima_side"] else (16, 45, 68)
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=fill,
                          outline=(196, 147, 99) if pl["team"] != s["nojima_side"] else (11, 37, 53), width=1)
                d.text((px, py), str(pl["num"]), font=F["n"], anchor="mm",
                       fill=(255, 255, 255) if pl["team"] != s["nojima_side"] and not pl["gk"] else (11, 37, 53))
            bx, by = XY(f["ball"][0], f["ball"][1])
            d.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=(255, 212, 0), outline=(20, 20, 20), width=2)
            d.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=(20, 20, 20))
    img.save(BASE / f"{STEM}-check.png")


if __name__ == "__main__":
    infos, Ms = summarise()
    print("=== 11本要約（xG昇順）===")
    for x in infos:
        r = x["row"]
        print(json.dumps(dict(date=x["date"], min=x["minute"], xg=r["xg"], in_box=r["in_box"],
                              lane=r["lane"], dist=r["dist_goal_m"], type=r["type"],
                              ball_vs_row_m=x["ball_vs_row_m"], ball=x["ball"],
                              shooter=x["shooter_pos"], nearest=x["nearest_nojima_m"],
                              nearest_name=x["nearest_nojima"], goal_side=x["nojima_goal_side"],
                              noj_box=x["nojima_in_box"], opp_box=x["opp_in_box"],
                              sub_noj=x["min_since_nojima_sub"], sub_opp=x["min_since_opp_sub"],
                              seq=x.get("seq"), entry=x.get("entry"),
                              ev=x.get("seq_events"), supply=x.get("last_supply")),
                         ensure_ascii=False))
    scenes = build_scenes(pick(infos), Ms)
    (BASE / f"{STEM}.html").write_text(
        TEMPLATE.replace("__DATA__", json.dumps(scenes, ensure_ascii=False)), encoding="utf-8")
    check_png(scenes)
    print("=== 選定4場面 ===")
    for s in scenes:
        print(s["num"], s["label"], s["date"], s["short"], s["clock"], s["verdict"],
              "|", s["start"], "| frames", len(s["frames"]), "|", s["why"])
