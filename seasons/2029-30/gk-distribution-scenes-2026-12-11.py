#!/usr/bin/env python3
"""Q-034 生フレーム再生2: GK長い配球とセカンドボール（4場面の目視検算）。

母数は t12-remaining-2026-12-11.json の明細288行（Q-005）をそのまま使い、
判定（距離=軌跡の弦・宛先レーン=軌跡終点・フリー受領=完了+1で相手4m超・
保持を続けた側=完了から10秒で先に2本連続のボールイベントを記録した側の代理）は
今夜動かさない。再生の基盤は Q-028 right-sb-scenes-2026-12-11.py を import して
再利用する（S.Match の座標変換、T12.KNOWN 実背番号表、SHORT/NAME/clock、
全面ピッチ・全22人・リアルタイム×1.0・静止区間スキップOFF・90分制の作り）。
決定C維持（記録と検証のみ）。

場面の選び方（映像を見る前に機械的に固定。見栄えで選ばない）:
  1 50m以上・中央／保持継続: ノジマ50m以上・中央29本のうち10秒代理が
    「蹴った側」10本の中で、距離・軌跡終点の縦位置・接触点への最寄り相手距離の
    3量が中央値に最も近い回（各量を四分位範囲で割った距離の最小。Q-028と同じ物差し）
  2 50m以上・中央／相手へ: 同じ29本のうち10秒代理が「相手側」18本の中で同じ3量
  3 30〜40m SBへの斜め球: ノジマ30〜40m・宛先ワイド・フリー受領で、受け手が
    SB（Kitahara/Shimabukuro、t12-30-40m-audit 明細で同定）11本の中で、
    距離・前進成分・接触点への最寄り相手距離の3量が中央値に最も近い回
  4 セカンドボールの境界: ノジマ競り合い・こぼれ層（30m以上、フリー受領と
    ピッチ外を除く）56本の中で、2本連続が初めて成立する時刻（完了後30秒までの
    イベント列で測る）が10秒窓の端に最も近い回。窓を少し動かすと判定が変わる回

座標は FORMAT.md 第9節18項（lx+＝ノジマ左＝画面上、ay+＝攻撃方向＝画面右）。
接触は完了+1フレーム（第9節19項: ボール表示遅れ約1フレーム、+2は競り合いの後）。
未完了の軌跡終点は未実現の行き先・投影が混ざる（第9節17項）ため、再生では
「軌跡終点（宛先レーンの判定点）」と実際の接触点を分けて描く。
mp4は作らず HTML＋本スクリプトが正。

出力: gk-distribution-scenes-2026-12-11.html（単体再生4場面）／
      gk-distribution-scenes-2026-12-11-check.png
      （各場面 蹴った瞬間・接触（完了+1）・2本連続成立 の全面3枚＋
        完了／+1／+2／+3フレームの接触点ズーム4枚）
検算メモ gk-distribution-scenes-2026-12-11.md は目視結果を含むため手書き。
再実行: python3 gk-distribution-scenes-2026-12-11.py
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("RSB", BASE / "right-sb-scenes-2026-12-11.py")
R = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R)   # Q-028基盤
S, T12, B, FM, SHORT, NAME, clock = R.S, R.T12, R.B, R.FM, R.SHORT, R.NAME, R.clock
STEM = "gk-distribution-scenes-2026-12-11"
TYPE_JA = {7: "パス完了", 8: "パス未完了", 10: "パス未完了", 11: "パス未完了",
           24: "クリア等", 12: "クロス", 13: "クロス", 15: "クロス", 16: "クロス"}


def ev_label(e):
    t = TYPE_JA.get(e["type"], "シュート" if e["type"] <= 5 else f"種別{e['type']}")
    return f"{e['sec']:+.2f}秒 {'ノジマ' if e['own'] else '相手'}{t}"


def est_of(r, win=None):
    """2本連続が初めて成立する (時刻, 側)。win指定時は窓内だけ（既存 after10 の再現）。"""
    ev = [e for e in r["events_after"] if win is None or e["sec"] <= win]
    for a, b in zip(ev, ev[1:]):
        if a["own"] == b["own"]:
            return b["sec"], "蹴った側" if b["own"] else "相手側"
    return None, "どちらも2本連続なし"


def nearest_median(rs, ks):
    med = {k: st.median([r[k] for r in rs]) for k in ks}
    iqr = {}
    for k in ks:
        q = st.quantiles([r[k] for r in rs], n=4); iqr[k] = q[2] - q[0] or 1
    return min(rs, key=lambda r: math.sqrt(sum(((r[k] - med[k]) / iqr[k]) ** 2 for k in ks))), med


def pick():
    rows = json.loads((BASE / "t12-remaining-2026-12-11.json").read_text(encoding="utf-8"))["rows"]
    assert len(rows) == 288
    N = [r for r in rows if r["side"] == "ノジマ"]
    for r in rows:      # 10秒代理をイベント列から再現（明細と不一致なら止める）
        assert est_of(r, 10)[1] == r["after10"]["established"], (r["date"], r["tick"])
    c = [r for r in N if r["central50"]]
    kept = [r for r in c if r["after10"]["established"] == "蹴った側"]
    lost = [r for r in c if r["after10"]["established"] == "相手側"]
    assert (len(c), len(kept), len(lost)) == (29, 10, 18), (len(c), len(kept), len(lost))
    audit = {(r["date"], r["tick"]): r for r in json.loads(
        (BASE / "t12-30-40m-audit-2026-12-11.json").read_text(encoding="utf-8"))["target_rows"]}
    sb = []
    for r in N:
        if r["band"] == "30〜40m" and r["end_lane"] == "ワイド" and r["free_reception"]:
            name = (audit.get((r["date"], r["tick"])) or {}).get("receiver_name") or ""
            if "Kitahara" in name or "Shimabukuro" in name:
                sb.append(r)
    layer = [r for r in N if r["dist"] >= 30 and not r["free_reception"]
             and r["contact_reason"] != "ピッチ外"]
    assert (len(sb), len(layer)) == (11, 56), (len(sb), len(layer))
    k3 = ["dist", "end_ay", "d_opp_at_contact"]
    r1, m1 = nearest_median(kept, k3); r2, m2 = nearest_median(lost, k3)
    r3, m3 = nearest_median(sb, ["dist", "fwd", "d_opp_at_contact"])
    bound = min((r for r in layer if est_of(r)[0] is not None),
                key=lambda r: abs(est_of(r)[0] - 10))
    t, who = est_of(bound)
    scenes = [
        ("50m以上・中央／保持を続けた回", r1,
         f"50m以上・中央29本のうち10秒代理が蹴った側の{len(kept)}本で、中央値"
         f"（距離{m1['dist']:.1f}m・軌跡終点の縦位置{m1['end_ay']:.1f}m・"
         f"接触点への最寄り相手{m1['d_opp_at_contact']:.1f}m）に最も近い回"),
        ("50m以上・中央／相手に渡った回", r2,
         f"同じ29本のうち10秒代理が相手側の{len(lost)}本で、中央値"
         f"（距離{m2['dist']:.1f}m・軌跡終点の縦位置{m2['end_ay']:.1f}m・"
         f"接触点への最寄り相手{m2['d_opp_at_contact']:.1f}m）に最も近い回"),
        ("30〜40m SBへの斜め球（残す球）", r3,
         f"30〜40m・宛先ワイド・フリー受領・受け手SBの{len(sb)}本で、中央値"
         f"（距離{m3['dist']:.1f}m・前進成分{m3['fwd']:.1f}m・"
         f"接触点への最寄り相手{m3['d_opp_at_contact']:.1f}m）に最も近い回"),
        ("セカンドボールの境界（10秒代理）", bound,
         f"競り合い・こぼれ層{len(layer)}本の中で、2本連続の成立時刻"
         f"（完了{t:+.2f}秒後・{who}）が10秒窓の端に最も近い回"),
    ]
    assert len({(r["date"], r["tick"]) for _, r, _ in scenes}) == 4
    return scenes


# ---------------------------------------------------------------- 生フレーム
def build_scenes(picked):
    matches = {m["date"]: m for m in B.collect_matches()}
    out = []
    for date in sorted({r["date"] for _, r, _ in picked}):
        m = matches[date]; M = S.Match(m, {})
        raw, _ = B.parse(m["path"])
        zmap = {f["tick"]: (f["ballZ"] / 100, f["halfW"]) for f in raw}
        acc = collections.defaultdict(list)     # 左右の機械検算（第9節18項）
        for f in M.frames[::20]:
            for pid in (T12.KITAHARA, R.SHIMA):
                if pid in f["pos"]:
                    acc[pid].append(f["pos"][pid]["lx"])
        assert st.mean(acc[T12.KITAHARA]) > 0 and st.mean(acc[R.SHIMA]) < 0, date
        for num, (label, r, why) in enumerate(picked, 1):
            if r["date"] != date:
                continue
            ev = next(e for e in M.events if e["tick"] == r["tick"] and e["team"] == M.noj)
            ki, ci = ev["_i"], M.by_tick[r["completion_tick"]]
            ti = min(ci + 1, len(M.frames) - 1)              # 接触=完了+1（第9節19項）
            a, b = M.frame_before(ki, 2), M.frame_after(ci, 12.5)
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
            assert all(len(f["players"]) == 22 for f in frames), (date, r["tick"], "22人でない")

            # ---- 集計判定の機械照合（映像の前に数値で）
            contact_f = M.frames[ti]
            assert abs(math.hypot(r["end_lx"] - r["start_lx"], r["end_ay"] - r["start_ay"])
                       - r["dist"]) < 0.05, "距離=軌跡の弦でない"
            lane = ("中央" if abs(r["end_lx"]) <= 9.16 else
                    "ハーフスペース" if abs(r["end_lx"]) <= 20.16 else "ワイド")
            assert lane == r["end_lane"]
            ball1 = [round(contact_f["blx"], 2), round(contact_f["bay"], 2)]
            d_opp = min(math.hypot(p["lx"] - ball1[0], p["ay"] - ball1[1])
                        for p in contact_f["pos"].values() if p["team"] == M.opp)
            t_est, who = est_of(r)
            lag = []        # 第9節19項: 完了-1〜+3のボールと最寄り選手
            for off in (-1, 0, 1, 2, 3):
                f = M.frames[ci + off]
                near = sorted((math.hypot(p["lx"] - f["blx"], p["ay"] - f["bay"]), pid, p["team"])
                              for pid, p in f["pos"].items())
                lag.append(dict(off=off, dt=f["dt"], ball=[round(f["blx"], 2), round(f["bay"], 2)],
                                z=round(zmap.get(f["tick"], (0, 0))[0], 2),
                                nearest=round(near[0][0], 2), nearest_team=near[0][2],
                                nearest_name=(T12.KNOWN.get(near[0][1], (None, None))[1]
                                              or NAME.get(near[0][1], "")),
                                nearest_pid=near[0][1]))
            recv_id = ev.get("receiverId") if r["receiver_recorded"] else None
            own_near = min(((math.hypot(p["lx"] - ball1[0], p["ay"] - ball1[1]), pid)
                            for pid, p in contact_f["pos"].items() if p["team"] == M.noj))
            focus_pid = recv_id if recv_id in contact_f["pos"] else own_near[1]
            focus = next(p for p in frames[0]["players"] if p["pid"] == focus_pid)
            gk = next(p for p in frames[0]["players"] if p["pid"] == ev["playerId"])
            check = dict(
                contact_ball_plus1=ball1, contact_in_json=r["contact"],
                d_opp_recomputed=round(d_opp, 2), d_opp_in_json=r["d_opp_at_contact"],
                endpoint_to_contact=round(math.hypot(r["end_lx"] - ball1[0],
                                                     r["end_ay"] - ball1[1]), 2),
                kick_ball=[round(M.frames[ki]["blx"], 2), round(M.frames[ki]["bay"], 2)],
                start_in_json=[r["start_lx"], r["start_ay"]],
                receiver=(T12.KNOWN.get(recv_id, (None, None))[1] or NAME.get(recv_id, ""))
                if recv_id else None,
                nearest_own_at_contact=[round(own_near[0], 2),
                                        T12.KNOWN.get(own_near[1], (None, None))[1]
                                        or NAME.get(own_near[1], "")],
                t_est=t_est, est_who=who, lag=lag,
                poss_at=[M.frames[j]["poss"] for j in (ki, ci, ti, min(ci + 2, len(M.frames) - 1))])
            comp_dt = M.frames[ci]["dt"]
            free = "フリー受領＝はい" if r["free_reception"] else "フリー受領＝いいえ"
            verdict = (f"集計判定: {r['dist']}m（前進{r['fwd']}m・横{r['lat']}m）宛先{r['end_lane']}／"
                       f"{r['contact_reason']}／{free}／10秒代理＝{r['after10']['established']}"
                       + (f"（2本連続は完了{t_est:+.2f}秒後）" if t_est is not None else ""))
            detail = (f"GK {gk['name'] or 'GK'} から　接触点への最寄り相手 {r['d_opp_at_contact']}m　"
                      f"受け手の記録 {'あり（' + (check['receiver'] or '?') + '）' if r['receiver_recorded'] else 'なし'}　"
                      f"スコア {r['score_state']}　×＝軌跡終点（宛先レーンの判定点）　○＝接触点（完了+1の実ボール）")
            out.append(dict(num=num, label=label, why=why, date=date, short=SHORT[date],
                            opponent=r["opponent"], nojima_side=M.noj,
                            clock=clock(M.frames[ki]["dt"]), kick_dt=M.frames[ki]["dt"],
                            comp_dt=comp_dt, contact_dt=M.frames[ti]["dt"],
                            est_dt=comp_dt + t_est * 4 if t_est is not None else comp_dt + 40,
                            est_label="2本連続が成立した瞬間" if t_est is not None else "完了+10秒",
                            ten_dt=comp_dt + 40, halfL=round(M.halfL, 3), halfW=34.3125,
                            gk_slot=gk["slot"], focus_slot=focus["slot"],
                            focus_name=focus["name"] or "最寄りの味方",
                            verdict=verdict, detail=detail,
                            events_text=" → ".join(ev_label(e) for e in r["events_after"]
                                                    if e["sec"] <= 12.5),
                            start=[r["start_lx"], r["start_ay"]], end=[r["end_lx"], r["end_ay"]],
                            contact=ball1, row={k: r[k] for k in (
                                "dist", "fwd", "lat", "band", "end_lane", "end_third",
                                "contact_reason", "free_reception", "d_opp_at_contact",
                                "receiver_recorded", "score_state", "tick", "completion_tick")},
                            after10=r["after10"], check=check,
                            lag_dts={str(x["off"]): x["dt"] for x in lag},
                            unknown=any(not p["real"] for p in frames[0]["players"]
                                        if p["team"] != M.noj),
                            frames=frames))
        print(date, "frames done", flush=True)
    return sorted(out, key=lambda s: s["num"])


# ---------------------------------------------------------------- HTML（Q-028の描画作法）
TEMPLATE = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GK長い配球とセカンドボール 4場面（Q-034目視検算）</title>
<style>body{margin:0;background:#0B2535;color:#E8EEF4;font-family:"Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans JP",sans-serif}
.wrap{max-width:1320px;margin:0 auto;padding:18px}h1{font-size:23px;margin:4px 0 10px}
button,select{border:1.5px solid #8597B2;background:rgba(133,151,178,.15);color:#E8EEF4;border-radius:999px;padding:8px 14px;font-weight:800;cursor:pointer}
select option{color:#111}canvas{width:100%;height:auto;display:block;margin-top:12px}
p{color:#B9C6D4;line-height:1.7}</style></head><body><div class="wrap">
<h1>GKの長い配球とセカンドボール — 集計判定と映像の目視検算（4場面）</h1>
<div><button id="play">一時停止</button> <select id="scene"></select>
<button id="jkick">蹴った瞬間へ</button> <button id="jcontact">接触（完了+1）へ</button>
<button id="jest">2本連続成立へ</button> <button id="jten">完了+10秒へ</button>
<label><input type="checkbox" id="all" checked> 全場面連続再生</label></div>
<canvas id="c" width="1280" height="900"></canvas>
<p id="why"></p><p id="evs"></p>
<p>fmlens実測再生（T-12残り Q-005 の288本明細の検算。TI-07は候補のままで決定ではない）。
ノジマが画面右へ攻める向きに統一し、画面下＝ノジマ右です（生成時に Kitahara左・
Shimabukuro右を機械検算）。薄い破線＝レーンの境界（中央は中央線から9.16m以内、
ハーフスペースは20.16mまで）。距離は軌跡の弦、宛先レーンは軌跡終点（×）で判定し、
未完了の終点は未実現の行き先・投影が混ざるため、実際の接触点（○、完了+1フレームの
実ボール）と分けて描いています。「保持を続けた側」は完了から10秒で先に2本連続の
ボールイベントを記録した側という代理で、競り合いで触っただけではイベントに
ならないことがあります。リアルタイム×1.0、静止区間スキップOFF、90分制、
蹴る2秒前から完了12.5秒後まで。実背番号が未確認の相手選手は布陣順番号です。
場面の選び方と目視結果は gk-distribution-scenes-2026-12-11.md。</p>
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
 x.fillStyle='#fff';x.font='bold 27px sans-serif';x.textAlign='left';
 x.fillText(`${s.num}/4  ${s.label}｜${s.date} ${s.short}戦  蹴った時刻 ${s.clock}`,24,38);
 x.font='17px sans-serif';x.fillStyle='#DCE4EE';x.fillText(s.detail,24,72);
 x.fillStyle='#FFE096';x.font='bold 18px sans-serif';x.fillText(s.verdict,24,102);
 x.textAlign='right';x.fillStyle='#C49363';x.font='bold 29px sans-serif';
 x.fillText(clock(dt)+'　×1.0',W-24,38);
 x.font='bold 16px sans-serif';x.fillStyle='#8597B2';
 const rel=(dt-s.comp_dt)/4;
 x.fillText((dt<s.kick_dt?'蹴るまで '+((s.kick_dt-dt)/4).toFixed(1)+'秒':
   dt<s.comp_dt?'球の飛行中（完了まで '+(-rel).toFixed(1)+'秒）':'完了から +'+rel.toFixed(1)+'秒')
   +(s.unknown?'　相手＝布陣順番号':''),W-24,72);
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
 x.strokeStyle='rgba(255,212,0,.45)';x.lineWidth=1.5;x.setLineDash([6,7]);
 [-20.16,-9.16,9.16,20.16].forEach(lx=>{x.beginPath();x.moveTo(...XY(s,lx,-hl));x.lineTo(...XY(s,lx,hl));x.stroke()});
 x.setLineDash([]);
 x.fillStyle='#FFE096';x.font='bold 15px sans-serif';x.textAlign='center';
 x.fillText('中央',XY(s,0,0)[0]+150,XY(s,0,0)[1]+5);
 x.fillStyle='#FFE096';x.font='bold 17px sans-serif';
 x.fillText(`画面上 ＝ ノジマの左（${s.short}の右）`,W/2-300,148);
 x.fillText(`画面下 ＝ ノジマの右（${s.short}の左）　　　ノジマ攻撃 →`,W/2,H-8);
 // 軌跡の弦・終点×・接触点○
 x.strokeStyle='rgba(255,255,255,.55)';x.lineWidth=2;x.setLineDash([4,5]);
 x.beginPath();x.moveTo(...XY(s,s.start[0],s.start[1]));x.lineTo(...XY(s,s.end[0],s.end[1]));x.stroke();x.setLineDash([]);
 const [ex,ey]=XY(s,s.end[0],s.end[1]);
 x.strokeStyle='#FF7AD9';x.lineWidth=3;
 x.beginPath();x.moveTo(ex-9,ey-9);x.lineTo(ex+9,ey+9);x.moveTo(ex+9,ey-9);x.lineTo(ex-9,ey+9);x.stroke();
 x.fillStyle='#FF7AD9';x.font='bold 14px sans-serif';x.fillText('軌跡終点',ex,ey-16);
 const [ox,oy]=XY(s,s.contact[0],s.contact[1]);
 x.strokeStyle='#fff';x.lineWidth=2.5;x.beginPath();x.arc(ox,oy,13,0,7);x.stroke();
 x.fillStyle='#fff';x.fillText('接触点',ox,oy+30);
 const marks=[[s.kick_dt,'蹴った瞬間'],[s.contact_dt,'接触（完了+1）'],[s.est_dt,s.est_label],[s.ten_dt,'完了+10秒']];
 const hit=marks.find(m=>Math.abs(dt-m[0])<=2);
 if(hit){x.fillStyle='#FFD400';x.font='bold 20px sans-serif';x.textAlign='right';
  x.fillText('▶ '+hit[1],W-24,148)}
 const f=interp(s,dt);
 [...f.players].sort((p,q)=>((p.slot===s.focus_slot||p.slot===s.gk_slot)?1:0)-((q.slot===s.focus_slot||q.slot===s.gk_slot)?1:0)).forEach(p=>{const [px,py]=XY(s,p.lx,p.ay);
  if(p.slot===s.focus_slot||p.slot===s.gk_slot){x.strokeStyle='#FFD400';x.lineWidth=3;
   x.beginPath();x.arc(px,py,18,0,7);x.stroke()}
  x.fillStyle=p.gk?'#F0BE46':p.team===s.nojima_side?'#8597B2':'#102D44';
  x.strokeStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#C49363';x.lineWidth=2;
  x.beginPath();x.arc(px,py,12,0,7);x.fill();x.stroke();
  x.fillStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#fff';x.font='bold 14px sans-serif';
  x.textAlign='center';x.textBaseline='middle';x.fillText(p.num,px,py+1);
  x.fillStyle='#FFE096';x.font='bold 15px sans-serif';
  if(p.slot===s.focus_slot)x.fillText(s.focus_name,px,py>H-70?py-26:py+28);
  x.textBaseline='alphabetic'});
 const [bx,by]=XY(s,f.ball[0],f.ball[1]),lift=Math.min(f.ball[2],6)*4;
 x.fillStyle='#0A2816';x.beginPath();x.ellipse(bx,by,7,3,0,0,7);x.fill();
 x.fillStyle='#FFD400';x.strokeStyle='#1E1E1E';x.beginPath();x.arc(bx,by-lift,9,0,7);x.fill();x.stroke();
 x.fillStyle='#1E1E1E';x.beginPath();x.arc(bx,by-lift,3,0,7);x.fill();
 x.fillStyle='#8597B2';x.font='bold 17px sans-serif';x.textAlign='left';
 x.fillText('水色=ノジマ 紺=相手 金=GK',24,H-8)}
function start(i){si=i;sel.value=i;t=D[i].frames[0].dt;
 document.getElementById('why').textContent='選び方: '+D[i].why+'。';
 document.getElementById('evs').textContent='完了後のボールイベント列（代理の中身）: '+D[i].events_text}
sel.onchange=()=>start(+sel.value);
const pb=document.getElementById('play');
pb.onclick=()=>{playing=!playing;pb.textContent=playing?'一時停止':'再生'};
function jump(dt){t=dt;playing=false;pb.textContent='再生'}
document.getElementById('jkick').onclick=()=>jump(D[si].kick_dt);
document.getElementById('jcontact').onclick=()=>jump(D[si].contact_dt);
document.getElementById('jest').onclick=()=>jump(D[si].est_dt);
document.getElementById('jten').onclick=()=>jump(D[si].ten_dt);
function loop(ts){requestAnimationFrame(loop);const s=D[si];
 if(last===null)last=ts; const el=(ts-last)/1000; last=ts;
 if(playing){t+=el*4;
  if(t>=s.frames.at(-1).dt){if(document.getElementById('all').checked&&si<D.length-1)start(si+1);
    else {t=s.frames.at(-1).dt;playing=false;pb.textContent='再生'}}}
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
         for n, s, b in [("t", 22, 1), ("s", 16, 0), ("n", 12, 1), ("tag", 15, 1), ("z", 13, 1)]}

    def panel(s, dt, w, h, view=None, marks=True):
        """view=(ay0,ay1,lx0,lx1)。Noneなら全面。lx+(左)=画面上。"""
        img = Image.new("RGB", (w, h), (23, 74, 42)); d = ImageDraw.Draw(img)
        hl, hw = s["halfL"], s["halfW"]
        ay0, ay1, lx0, lx1 = view or (-hl - 3, hl + 3, -hw - 3, hw + 3)
        k = min(w / (ay1 - ay0), h / (lx1 - lx0))
        ox, oy = (w - (ay1 - ay0) * k) / 2, (h - (lx1 - lx0) * k) / 2
        XY = lambda lx, ay: (ox + (ay - ay0) * k, oy + (lx1 - lx) * k)  # noqa: E731
        a, b = XY(hw, -hl), XY(-hw, hl)
        d.rectangle([a, b], outline=(235, 240, 235), width=2)
        d.line([XY(hw, 0), XY(-hw, 0)], fill=(235, 240, 235), width=1)
        cx, cy = XY(0, 0)
        d.ellipse([cx - 9.15 * k, cy - 9.15 * k, cx + 9.15 * k, cy + 9.15 * k],
                  outline=(235, 240, 235), width=1)
        for g in (-1, 1):
            for lx_, dep in ((20.16, 16.5), (9.16, 5.5)):
                p, q = XY(lx_, g * hl), XY(-lx_, g * (hl - dep))
                d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])],
                            outline=(235, 240, 235), width=1)
        for lx_ in (-20.16, -9.16, 9.16, 20.16):     # レーン境界
            p, q = XY(lx_, -hl), XY(lx_, hl)
            for t0 in range(0, max(int(q[0] - p[0]), 1), 12):
                d.line([(p[0] + t0, p[1]), (min(p[0] + t0 + 6, q[0]), p[1])],
                       fill=(190, 170, 80), width=1)
        if marks:
            d.line([XY(*s["start"]), XY(*s["end"])], fill=(210, 220, 210), width=1)
            ex, ey = XY(*s["end"])
            d.line([(ex - 8, ey - 8), (ex + 8, ey + 8)], fill=(255, 122, 217), width=3)
            d.line([(ex + 8, ey - 8), (ex - 8, ey + 8)], fill=(255, 122, 217), width=3)
            ox_, oy_ = XY(*s["contact"])
            d.ellipse([ox_ - 12, oy_ - 12, ox_ + 12, oy_ + 12], outline=(255, 255, 255), width=2)
        f = min(s["frames"], key=lambda f: abs(f["dt"] - dt))
        rr = 9 if view is None else 12
        for pl in sorted(f["players"], key=lambda p: p["slot"] in (s["focus_slot"], s["gk_slot"])):
            px, py = XY(pl["lx"], pl["ay"])
            if not (-20 < px < w + 20 and -20 < py < h + 20):
                continue
            if pl["slot"] in (s["focus_slot"], s["gk_slot"]):
                d.ellipse([px - rr - 5, py - rr - 5, px + rr + 5, py + rr + 5],
                          outline=(255, 212, 0), width=3)
            fill = (240, 190, 70) if pl["gk"] else (133, 151, 178) \
                if pl["team"] == s["nojima_side"] else (16, 45, 68)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=fill,
                      outline=(196, 147, 99) if pl["team"] != s["nojima_side"] else (11, 37, 53), width=1)
            d.text((px, py), str(pl["num"]), font=F["n"], anchor="mm",
                   fill=(255, 255, 255) if pl["team"] != s["nojima_side"] and not pl["gk"] else (11, 37, 53))
            if pl["slot"] == s["focus_slot"] and view is None:
                d.text((px, py - 20), s["focus_name"], font=F["tag"], anchor="mm", fill=(255, 224, 150))
        bx, by = XY(f["ball"][0], f["ball"][1])
        br = 7 if view is None else 8
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=(255, 212, 0), outline=(20, 20, 20), width=2)
        d.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=(20, 20, 20))
        return img

    PW, PH, HEAD, ZH = 606, 408, 92, 252
    W = PW * 3 + 24
    img = Image.new("RGB", (W, (HEAD + PH + 26 + ZH + 14) * 4 + 12), (11, 37, 53))
    d = ImageDraw.Draw(img)
    for i, s in enumerate(scenes):
        y0 = 8 + i * (HEAD + PH + 26 + ZH + 14)
        d.text((16, y0), f"{s['num']}/4 {s['label']}｜{s['date']} {s['short']}戦 蹴った時刻{s['clock']}",
               font=F["t"], fill=(255, 255, 255))
        d.text((16, y0 + 30), s["verdict"], font=F["s"], fill=(255, 224, 150))
        d.text((16, y0 + 56), s["detail"] + "　画面上＝ノジマ左、攻撃→", font=F["s"], fill=(185, 198, 212))
        caps = [(s["kick_dt"], "蹴った瞬間"), (s["contact_dt"], "接触（完了+1フレーム）"),
                (s["est_dt"], s["est_label"])]
        for col, (dt, cap) in enumerate(caps):
            ox = 8 + col * (PW + 4)
            d.text((ox + 4, y0 + HEAD - 14), f"{cap}  {clock(dt)}", font=F["tag"], fill=(220, 228, 238))
            img.paste(panel(s, dt, PW, PH), (ox, y0 + HEAD + 8))
        zy = y0 + HEAD + 8 + PH + 26
        d.text((16, zy - 22), "接触点ズーム（第9節19項: ボール表示遅れ約1フレーム。完了／+1／+2／+3、"
                              "接触点を中心に縦±19m・横±13m、白○＝+1の実ボール、桃×＝軌跡終点）",
               font=F["tag"], fill=(220, 228, 238))
        clx, cay = s["contact"]
        view = (cay - 19, cay + 19, clx - 13, clx + 13)
        zw = (W - 24) // 4
        for col, off in enumerate((0, 1, 2, 3)):
            ox = 8 + col * (zw + 4)
            lag = next(x for x in s["check"]["lag"] if x["off"] == off)
            img.paste(panel(s, s["lag_dts"][str(off)], zw, ZH - 24, view=view), (ox, zy + 22))
            who = "ノジマ" if lag["nearest_team"] == s["nojima_side"] else "相手"
            d.text((ox + 4, zy), f"完了{off:+d}  ボール高さ{lag['z']}m  最寄り選手{lag['nearest']}m"
                                 f"（{who}{(' ' + lag['nearest_name']) if lag['nearest_name'] else ''}）",
                   font=F["z"], fill=(255, 224, 150) if off == 1 else (185, 198, 212))
    img.save(BASE / f"{STEM}-check.png")


if __name__ == "__main__":
    scenes = build_scenes(pick())
    (BASE / f"{STEM}.html").write_text(
        TEMPLATE.replace("__DATA__", json.dumps(scenes, ensure_ascii=False)), encoding="utf-8")
    check_png(scenes)
    for s in scenes:
        c = s["check"]
        print("\n", s["num"], s["label"], s["date"], s["short"], s["clock"], "|", s["why"])
        print(" ", s["verdict"]); print(" ", s["detail"]); print("  イベント列:", s["events_text"])
        print("  始点", s["start"], "蹴ったフレームの実ボール", c["kick_ball"],
              "軌跡終点", s["end"], "接触+1実ボール", c["contact_ball_plus1"],
              "JSON接触", c["contact_in_json"], "終点と接触の距離", c["endpoint_to_contact"], "m")
        print("  最寄り相手 再計算", c["d_opp_recomputed"], "JSON", c["d_opp_in_json"],
              "受け手", c["receiver"], "接触点への最寄り味方", c["nearest_own_at_contact"],
              "保持表示(蹴/完了/+1/+2)", c["poss_at"], "ノジマ=", s["nojima_side"])
        for x in c["lag"]:
            print(f"   完了{x['off']:+d} ボール{x['ball']} 高さ{x['z']}m 最寄り{x['nearest']}m "
                  f"{x['nearest_team']} {x['nearest_name']}")
        print("  フレーム", len(s["frames"]), "秒", (s["frames"][-1]["dt"] - s["frames"][0]["dt"]) / 4)
