#!/usr/bin/env python3
"""Q-028 右SB Shimabukuro ミドルサード受領181回の生フレーム短場面再生＋目視検算素材。

母数は night-phenomena-scan-2026-12-11.py（Q-012）の定義そのまま
（オープンプレー受領、受領瞬間=完了フレーム+1、ミドルサードは受け手位置、
到達=10秒以内・保持表示が相手へ移る前にボールがファイナルサード線
ay>halfL/3 へ）。同スクリプトの Match を import して再抽出し、JSON明細の
181行（到達143行）と日付・時刻・位置・判定が一致することを assert する。
判定は今夜動かさない（合わない場面は定義事故として検算メモに報告）。

場面の選び方（映像を見る前に機械的に固定。見栄えで選ばない）:
  1 典型A: 到達143回の中で、受領の縦位置・最寄り相手距離・到達までの秒数の
    3量が中央値に最も近い回（各量を四分位範囲で割った距離の最小）
  2 典型B: 同じ順位で、典型Aと違う試合の最初の回
  3 境界・到達: 到達143回の中で、10秒窓のボール最高到達点が
    ファイナルサード線を最も僅差で越えた回（線からの余りの最小）
  4 対照・典型: 未到達38回の中で、受領の縦位置・最寄り相手距離・
    ボール最高到達点の3量が中央値に最も近い回
  5 対照・境界: 未到達38回の中で、ボールが線に最も近づいて届かなかった回

フォーマットは assets/animation-format.md 準拠: 全面ピッチ（fmlens実寸）・
全22人・小アイコンに番号（実背番号が確認できる選手は実番号、未確認の
相手選手は布陣順番号と明記）・大きい黄色ボール・線形補間・
リアルタイム×1.0・90分制・攻撃方向矢印と左右ラベル。静止区間スキップは
同フォーマット第4節どおり既定OFF（各場面は受領3秒前〜11秒後の実プレー内
14秒で、止まった区間を含まない）。座標は FORMAT.md 第9節18項
（lx+＝ノジマ左＝画面上、ay+＝攻撃方向＝画面右。右SBは画面下）。
mp4は作らず HTML＋本スクリプトが正。

出力: right-sb-scenes-2026-12-11.html（単体再生5場面）／
      right-sb-scenes-2026-12-11-check.png（受領瞬間と線越え・最高到達点の静止画）
検算メモ right-sb-scenes-2026-12-11.md は目視結果を含むため手書き。
再実行: python3 right-sb-scenes-2026-12-11.py （9試合再抽出で約2〜3分）
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


S = load("SCAN", "night-phenomena-scan-2026-12-11.py")   # Q-012定義の正本
T12 = load("T12", "t12-gk-30-40m-scenes-2026-12-11.py")  # 実背番号表 KNOWN
B, FM = S.B, S.FM
SHIMA = 2000231621
STEM = "right-sb-scenes-2026-12-11"
SHORT = {"2029-08-26": "長野", "2029-09-01": "新潟", "2029-09-16": "ベレーザ",
         "2029-09-22": "大宮", "2029-09-26": "セレッソ", "2029-10-07": "エルフェン",
         "2029-10-13": "ジェフ", "2029-10-20": "ベレーザ", "2029-10-24": "浦和"}
SCAN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
NAME = {}
for r in SCAN["receptions"]:
    for a, b in (("receiver_id", "receiver"), ("passer_id", "passer"), ("defender_id", "defender")):
        if r.get(a) and r.get(b):
            NAME[r[a]] = r[b]


def clock(dt):
    s = int(round(dt / 4)); return f"{s // 60}:{s % 60:02d}"


# ---------------------------------------------------------------- 母数の再抽出
def extract_rows():
    id2name, rows = {}, []
    for m in B.collect_matches():
        M = S.Match(m, id2name)
        for e in M.events:  # Q-012 receptions() と同じ門。Shimabukuro分だけ明細を厚く取る
            if e["eventType"] not in (7, 12) or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
                continue
            if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
                continue
            ci = M.by_tick.get(e.get("completionTick"))
            if ci is None or ci < e["_i"]:
                continue
            i = min(ci + 1, len(M.frames) - 1)          # 第9節19項: 接触は完了+1
            if M.frames[i]["per"] != M.frames[e["_i"]]["per"]:
                continue
            if e["team"] != M.noj or e["receiverId"] != SHIMA or M.in_sp(M.noj, i):
                continue
            f = M.frames[i]; rp = f["pos"].get(SHIMA)
            if rp is None or FM.third_of(rp["ay"], M.halfL) != "ミドルサード":
                continue
            lx, ay, line = rp["lx"], rp["ay"], M.halfL / 3
            defs = sorted((math.hypot(p["lx"] - lx, p["ay"] - ay), pid)
                          for pid, p in f["pos"].items() if p["team"] == M.opp)
            j = M.frame_after(i, 10); loss, coords = None, []
            for k in range(i, j + 1):
                if M.frames[k]["poss"] == M.opp:
                    loss = k; break
                coords.append((k, M.frames[k]["blx"], M.frames[k]["bay"]))
            cross = next((c for c in coords if c[2] > line), None)
            mx = max(coords, key=lambda c: c[2]) if coords else None
            sec = lambda k: round((M.clock[k] - M.clock[i]) / 4, 2) if k is not None else None
            rows.append(dict(
                date=m["date"], opponent=m["opponent"], nojima=M.noj, i=i, dt=f["dt"],
                minute=round(f["dt"] / 240, 1), type=e["eventType"],
                passer=NAME.get(e["playerId"], ""), kick_dt=M.frames[e["_i"]]["dt"],
                lx=round(lx, 2), ay=round(ay, 2), lane=S.lane5(lx),
                nearest=round(defs[0][0], 2), nearest_name=NAME.get(defs[0][1], ""),
                facing=S.facing3(M.facing_deg(f["per"], rp["ang"], M.noj)),
                ball=[round(f["blx"], 2), round(f["bay"], 2)],
                ball_dist=round(math.hypot(f["blx"] - lx, f["bay"] - ay), 2),
                final=cross is not None, cross_sec=sec(cross[0]) if cross else None,
                cross_dt=M.frames[cross[0]]["dt"] if cross else None,
                cross_ball=[round(cross[1], 2), round(cross[2], 2)] if cross else None,
                max_ay=round(mx[2], 2) if mx else None, max_sec=sec(mx[0]) if mx else None,
                max_dt=M.frames[mx[0]]["dt"] if mx else None,
                max_ball=[round(mx[1], 2), round(mx[2], 2)] if mx else None,
                margin=round(mx[2] - line, 2) if mx else None, line=round(line, 3),
                halfL=M.halfL, loss_sec=sec(loss)))
        print(m["date"], "累計", len(rows), flush=True)
    jr = [r for r in SCAN["receptions"] if r["receiver_id"] == SHIMA
          and r["side"] == "ノジマ" and r["third"] == "ミドルサード"]
    a = collections.Counter((r["date"], r["minute"], r["lx"], r["ay"], r["final"]) for r in rows)
    b = collections.Counter((r["date"], r["minute"], r["lx"], r["ay"], r["final_10s"]) for r in jr)
    assert a == b and len(rows) == 181, ("Q-012明細と不一致", list((a - b).items())[:3])
    return rows


def pick(rows):
    def rank(rs, ks):
        med = {k: st.median([r[k] for r in rs]) for k in ks}
        iqr = {}
        for k in ks:
            q = st.quantiles([r[k] for r in rs], n=4); iqr[k] = q[2] - q[0] or 1
        return sorted(rs, key=lambda r: math.sqrt(sum(((r[k] - med[k]) / iqr[k]) ** 2 for k in ks))), med
    R = [r for r in rows if r["final"]]; N = [r for r in rows if not r["final"]]
    rr, rmed = rank(R, ["ay", "nearest", "cross_sec"])
    nr, nmed = rank(N, ["ay", "nearest", "max_ay"])
    scenes = [
        ("典型A・到達", rr[0], f"到達{len(R)}回の中央値（縦位置{rmed['ay']:.1f}m・最寄り相手{rmed['nearest']:.1f}m・到達まで{rmed['cross_sec']:.1f}秒）に最も近い回"),
        ("典型B・到達", next(r for r in rr[1:] if r["date"] != rr[0]["date"]), "同じ中央値への近さの順位で、典型Aと違う試合の最初の回"),
        ("境界・到達", min(R, key=lambda r: r["margin"]), f"到達{len(R)}回の中でボールの最高到達点がファイナルサード線を最も僅差で越えた回"),
        ("対照・典型（未到達）", nr[0], f"未到達{len(N)}回の中央値（縦位置{nmed['ay']:.1f}m・最寄り相手{nmed['nearest']:.1f}m・最高到達点{nmed['max_ay']:.1f}m）に最も近い回"),
        ("対照・境界（未到達）", max(N, key=lambda r: r["margin"]), f"未到達{len(N)}回の中でボールが線に最も近づいて届かなかった回"),
    ]
    assert len({(r["date"], r["dt"]) for _, r, _ in scenes}) == 5
    return scenes


# ---------------------------------------------------------------- 生フレーム
def build_scenes(picked):
    matches = {m["date"]: m for m in B.collect_matches()}
    out = []
    for date in sorted({r["date"] for _, r, _ in picked}):
        m = matches[date]; M = S.Match(m, {})
        raw, _ = B.parse(m["path"])
        zmap = {f["tick"]: (f["ballZ"] / 100, f["halfW"]) for f in raw}
        # 左右の機械検算（第9節18項）: 試合平均で Kitahara lx>0 / Shimabukuro lx<0
        acc = collections.defaultdict(list)
        for f in M.frames[::20]:
            for pid in (T12.KITAHARA, SHIMA):
                if pid in f["pos"]:
                    acc[pid].append(f["pos"][pid]["lx"])
        assert st.mean(acc[T12.KITAHARA]) > 0 and st.mean(acc[SHIMA]) < 0, date
        for num, (label, r, why) in enumerate(picked, 1):
            if r["date"] != date:
                continue
            i = r["i"]; a, b = M.frame_before(i, 3), M.frame_after(i, 11)
            frames = []
            for f in M.frames[a:b + 1]:
                players = []
                for pid, p in f["pos"].items():
                    internal = p["slot"] - 18 if p["team"] == "away" else p["slot"]
                    shirt, name = T12.KNOWN.get(pid, (None, None))
                    players.append(dict(slot=p["slot"], team=p["team"], pid=pid,
                                        gk=internal == 0, lx=round(p["lx"], 2),
                                        ay=round(p["ay"], 2), num=shirt or internal + 1,
                                        real=bool(shirt), name=name or NAME.get(pid, "")))
                z, hw = zmap.get(f["tick"], (0, 34.3125))
                frames.append(dict(dt=f["dt"], players=sorted(players, key=lambda p: p["slot"]),
                                   ball=[round(f["blx"], 2), round(f["bay"], 2), round(z, 2)]))
            assert all(len(f["players"]) == 22 for f in frames), (date, r["dt"], "22人でない")
            shima = next(p for p in frames[0]["players"] if p["pid"] == SHIMA)
            verdict = (f"集計判定: 10秒以内到達＝はい（受領{r['cross_sec']:.2f}秒後に線越え、"
                       f"最高到達点は線の{r['margin']:+.2f}m先）" if r["final"] else
                       f"集計判定: 10秒以内到達＝いいえ（最高到達点は線の{r['margin']:+.2f}m、"
                       f"受領{r['max_sec']:.2f}秒後）")
            if r["loss_sec"] is not None:
                verdict += f"／保持表示は{r['loss_sec']:.2f}秒後に相手へ"
            out.append(dict(num=num, label=label, why=why, date=date, short=SHORT[date],
                            opponent=r["opponent"], nojima_side=M.noj, clock=clock(r["dt"]),
                            recv_dt=r["dt"], kick_dt=r["kick_dt"],
                            mark_dt=r["cross_dt"] if r["final"] else r["max_dt"],
                            mark_label="線を越えた瞬間" if r["final"] else "最高到達点",
                            line=r["line"], halfL=round(r["halfL"], 3), halfW=34.3125,
                            shima_slot=shima["slot"], verdict=verdict, row=r,
                            unknown=any(not p["real"] for p in frames[0]["players"]
                                        if p["team"] != M.noj),
                            frames=frames))
        print(date, "frames done", flush=True)
    return sorted(out, key=lambda s: s["num"])


# ---------------------------------------------------------------- HTML
TEMPLATE = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>右SB Shimabukuro ミドルサード受領181回から5場面（Q-028目視検算）</title>
<style>body{margin:0;background:#0B2535;color:#E8EEF4;font-family:"Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans JP",sans-serif}
.wrap{max-width:1320px;margin:0 auto;padding:18px}h1{font-size:23px;margin:4px 0 10px}
button,select{border:1.5px solid #8597B2;background:rgba(133,151,178,.15);color:#E8EEF4;border-radius:999px;padding:8px 14px;font-weight:800;cursor:pointer}
select option{color:#111}canvas{width:100%;height:auto;display:block;margin-top:12px}
p{color:#B9C6D4;line-height:1.7}</style></head><body><div class="wrap">
<h1>右SB Shimabukuroがミドルサードで受けた181回から5場面 — 集計判定と映像の目視検算</h1>
<div><button id="play">一時停止</button> <select id="scene"></select>
<button id="jrecv">受領の瞬間へ</button> <button id="jmark">線越え／最高到達点へ</button>
<label><input type="checkbox" id="all" checked> 全場面連続再生</label></div>
<canvas id="c" width="1280" height="900"></canvas>
<p id="why"></p>
<p>fmlens実測再生（Q-012候補「右SBがミドルサードで受けると10秒以内にファイナルサードへ
143/181回・79.0%」の検算。承認候補であり決定ではない）。ノジマが画面右へ攻める向きに統一し、
画面下＝ノジマ右です（集計座標 lx+＝左を画面上へ描画。生成時に Kitahara左・Shimabukuro右を
機械検算）。金の破線＝ファイナルサードの線（中央から16.775m）。受領は受け手の位置、
到達はボールの位置で判定しています。リアルタイム×1.0、静止区間スキップOFF、90分制、
受領3秒前から11秒後まで。実背番号が未確認の相手選手は布陣順番号です。
場面の選び方と目視結果は right-sb-scenes-2026-12-11.md。</p>
</div><script>
const D=__DATA__, cv=document.getElementById('c'), x=cv.getContext('2d');
const W=1280,H=900,TOP=162; let si=0,t=null,playing=true,last=null;
const sel=document.getElementById('scene');
D.forEach((s,i)=>{const o=document.createElement('option');o.value=i;
 o.textContent=`${s.num}. ${s.label} ${s.date} ${s.short}戦 ${s.clock}`;sel.appendChild(o)});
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
 const r=s.row;
 x.fillStyle='#fff';x.font='bold 29px sans-serif';x.textAlign='left';
 x.fillText(`${s.num}/5  ${s.label}｜${s.date} ${s.short}戦  受領 ${s.clock}`,24,38);
 x.font='19px sans-serif';x.fillStyle='#DCE4EE';
 x.fillText(`受領: ミドルサード${r.lane}（縦${r.ay}m・横${r.lx}m）${r.facing}　最寄り相手 ${r.nearest}m　出し手 ${r.passer||'—'}`,24,72);
 x.fillStyle='#FFE096';x.font='bold 19px sans-serif';x.fillText(s.verdict,24,102);
 x.textAlign='right';x.fillStyle='#C49363';x.font='bold 29px sans-serif';
 x.fillText(clock(dt)+'　×1.0',W-24,38);
 x.font='bold 16px sans-serif';x.fillStyle='#8597B2';
 const rel=(dt-s.recv_dt)/4;
 x.fillText((rel>=0?'受領から +':'受領まで ')+rel.toFixed(1)+'秒'+(s.unknown?'　相手＝布陣順番号':''),W-24,72);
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
 x.strokeStyle='#FFD400';x.lineWidth=3;x.setLineDash([10,7]);
 x.beginPath();x.moveTo(...XY(s,hw,s.line));x.lineTo(...XY(s,-hw,s.line));x.stroke();x.setLineDash([]);
 x.fillStyle='#FFD400';x.font='bold 16px sans-serif';x.textAlign='center';
 x.fillText('ファイナルサードの線',XY(s,0,s.line)[0],a[1]-20);
 x.fillStyle='#FFE096';x.font='bold 17px sans-serif';
 x.fillText(`画面上 ＝ ノジマの左（${s.short}の右）`,W/2-300,148);
 x.fillText(`画面下 ＝ ノジマの右（${s.short}の左）　　　ノジマ攻撃 →`,W/2,H-8);
 const f=interp(s,dt);
 if(Math.abs(dt-s.recv_dt)<=2||Math.abs(dt-s.mark_dt)<=2){
  x.fillStyle='#FFD400';x.font='bold 20px sans-serif';x.textAlign='right';
  x.fillText(Math.abs(dt-s.recv_dt)<=2?'▶ 受領の瞬間':'▶ '+s.mark_label,W-24,148)}
 f.players.forEach(p=>{const [px,py]=XY(s,p.lx,p.ay);
  if(p.slot===s.shima_slot){x.strokeStyle='#FFD400';x.lineWidth=3;
   x.beginPath();x.arc(px,py,18,0,7);x.stroke()}
  x.fillStyle=p.gk?'#F0BE46':p.team===s.nojima_side?'#8597B2':'#102D44';
  x.strokeStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#C49363';x.lineWidth=2;
  x.beginPath();x.arc(px,py,12,0,7);x.fill();x.stroke();
  x.fillStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#fff';x.font='bold 14px sans-serif';
  x.textAlign='center';x.textBaseline='middle';x.fillText(p.num,px,py+1);
  x.fillStyle='#FFE096';x.font='bold 15px sans-serif';
  if(p.slot===s.shima_slot)x.fillText('Shimabukuro',px,py>H-70?py-26:py+28);
  x.textBaseline='alphabetic'});
 const [bx,by]=XY(s,f.ball[0],f.ball[1]),lift=Math.min(f.ball[2],6)*4;
 x.fillStyle='#0A2816';x.beginPath();x.ellipse(bx,by,7,3,0,0,7);x.fill();
 x.fillStyle='#FFD400';x.strokeStyle='#1E1E1E';x.beginPath();x.arc(bx,by-lift,9,0,7);x.fill();x.stroke();
 x.fillStyle='#1E1E1E';x.beginPath();x.arc(bx,by-lift,3,0,7);x.fill();
 x.fillStyle='#8597B2';x.font='bold 17px sans-serif';x.textAlign='left';
 x.fillText('水色=ノジマ 紺=相手 金=GK',24,H-8)}
function start(i){si=i;sel.value=i;t=D[i].frames[0].dt;
 document.getElementById('why').textContent='選び方: '+D[i].why+'。'}
sel.onchange=()=>start(+sel.value);
document.getElementById('play').onclick=e=>{playing=!playing;e.target.textContent=playing?'一時停止':'再生'};
document.getElementById('jrecv').onclick=()=>{t=D[si].recv_dt;playing=false;document.getElementById('play').textContent='再生'};
document.getElementById('jmark').onclick=()=>{t=D[si].mark_dt;playing=false;document.getElementById('play').textContent='再生'};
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
    img = Image.new("RGB", (PW * 2 + 24, (PH + HEAD) * 5 + 16), (11, 37, 53))
    d = ImageDraw.Draw(img)
    for row_i, s in enumerate(scenes):
        r = s["row"]; y0 = 8 + row_i * (PH + HEAD)
        d.text((16, y0), f"{s['num']}/5 {s['label']}｜{s['date']} {s['short']}戦 受領{s['clock']}　"
                         f"ミドルサード{r['lane']} 縦{r['ay']}m 最寄り相手{r['nearest']}m",
               font=F["t"], fill=(255, 255, 255))
        d.text((16, y0 + 30), s["verdict"] + "　（金の破線＝ファイナルサードの線、画面下＝ノジマ右、攻撃→）",
               font=F["s"], fill=(255, 224, 150))
        for col, (dt, cap) in enumerate([(s["recv_dt"], "受領の瞬間"), (s["mark_dt"], s["mark_label"])]):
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
                p, q = XY(20.16, g * hl), XY(-20.16, g * (hl - 16.5))
                d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])],
                            outline=(235, 240, 235), width=1)
            p, q = XY(hw, s["line"]), XY(-hw, s["line"])   # ファイナルサードの線
            for t0 in range(0, int(q[1] - p[1]), 14):
                d.line([(p[0], p[1] + t0), (p[0], min(p[1] + t0 + 8, q[1]))], fill=(255, 212, 0), width=3)
            f = min(s["frames"], key=lambda f: abs(f["dt"] - dt))
            for pl in f["players"]:
                px, py = XY(pl["lx"], pl["ay"]); rr = 9
                if pl["slot"] == s["shima_slot"]:
                    d.ellipse([px - rr - 5, py - rr - 5, px + rr + 5, py + rr + 5],
                              outline=(255, 212, 0), width=3)
                fill = (240, 190, 70) if pl["gk"] else (133, 151, 178) \
                    if pl["team"] == s["nojima_side"] else (16, 45, 68)
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=fill,
                          outline=(196, 147, 99) if pl["team"] != s["nojima_side"] else (11, 37, 53), width=1)
                d.text((px, py), str(pl["num"]), font=F["n"], anchor="mm",
                       fill=(255, 255, 255) if pl["team"] != s["nojima_side"] and not pl["gk"] else (11, 37, 53))
                if pl["slot"] == s["shima_slot"]:
                    d.text((px, py - 20), "Shimabukuro", font=F["tag"], anchor="mm", fill=(255, 224, 150))
            bx, by = XY(f["ball"][0], f["ball"][1])
            d.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=(255, 212, 0), outline=(20, 20, 20), width=2)
            d.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=(20, 20, 20))
    img.save(BASE / f"{STEM}-check.png")


if __name__ == "__main__":
    rows = extract_rows()
    scenes = build_scenes(pick(rows))
    (BASE / f"{STEM}.html").write_text(
        TEMPLATE.replace("__DATA__", json.dumps(scenes, ensure_ascii=False)), encoding="utf-8")
    check_png(scenes)
    line = rows[0]["line"]; R = [r for r in rows if r["final"]]
    print("母数", len(rows), "到達", len(R), "線", line)
    print("受領瞬間にボールが既に線の向こう", sum(r["ball"][1] > line for r in rows),
          "／到達のうち0秒", sum(r["cross_sec"] == 0 for r in R),
          "1秒以内", sum(r["cross_sec"] <= 1 for r in R),
          "余り1m未満", sum(r["margin"] < 1 for r in R),
          "／受領瞬間のボールと受け手の距離3m超", sum(r["ball_dist"] > 3 for r in rows),
          "5m超", sum(r["ball_dist"] > 5 for r in rows))
    for s in scenes:
        r = s["row"]
        print(s["num"], s["label"], s["date"], s["short"], s["clock"], r["lane"],
              "縦", r["ay"], "横", r["lx"], r["facing"], "最寄り", r["nearest"], r["nearest_name"],
              "出し手", r["passer"], "ボール距離", r["ball_dist"], "受領時ボール", r["ball"],
              "到達", r["final"], "線越え秒", r["cross_sec"], "線越え時ボール", r["cross_ball"],
              "最高", r["max_ay"], "余り", r["margin"], "最高秒", r["max_sec"],
              "最高時ボール", r["max_ball"], "喪失秒", r["loss_sec"],
              "フレーム", len(s["frames"]), "秒", (s["frames"][-1]["dt"] - s["frames"][0]["dt"]) / 4)
        print("   ", s["why"])
