#!/usr/bin/env python3
"""Q-051 生フレーム再生4: プレス（2026-12-11夜）。

母数は Q-027 night-zone-scan-2026-12-11.py の pass_rows 定義そのまま
（オープンプレー完了パス、起点=イベント座標の自陣サード、受け手=完了+1実位置、
10秒以内喪失=受領フレームから10秒以内に保持表示が相手へ移る。時刻は蹴った
瞬間の分）。Q-047 press-asymmetry-time-2026-12-11.json の自陣サード行と
日付・分・出し手・起点座標・判定が一致することを assert し、判定は動かさない。
スコア状態はQ-047と同じ substitutions-canonical の得点時刻結合。

場面の選び方（映像を見る前に機械的に固定。見栄えで選ばない）:
  1 典型A: 相手自陣起点・75分より前・10秒以内喪失428本の中で、起点縦位置・
    パス長・受け手の最寄り相手距離・喪失までの秒数の4量が中央値に最も近い本
    （各量を四分位範囲で割った距離の最小）
  2 典型B: 同じ順位で典型Aと違う試合の最初の本
  3 対照: 相手自陣起点・75分より前・喪失なし946本の中で、起点縦位置・パス長・
    最寄り相手距離の3量が中央値に最も近い本
  4 終盤の自軍: ノジマ自陣起点・75分以降・10秒以内喪失56本の中で、典型Aと
    同じ4量が中央値に最も近い本
10秒窓は同じ保持局面のパス同士で重なるため、本数は独立な観測数ではない。
代表場面は判定と絵の一致を見るためのもので、率の証拠ではない。

フォーマットは right-sb-scenes-2026-12-11.py（assets/animation-format.md準拠）
を踏襲: 全面ピッチ実寸・全22人・小アイコン番号（未確認の相手は布陣順番号）・
大きい黄色ボール・線形補間・×1.0・90分制・攻撃方向と左右ラベル。
座標はFORMAT.md第9節18項（lx+=ノジマ左=画面上、ay+=ノジマ攻撃=画面右。
相手自陣は画面右側）。各場面は蹴る3秒前〜受領12秒後。静止区間スキップOFF。
プレス／守備ラインの数字は記述用の補助で判定には使わない:
ノジマフィールドプレーヤーを縦位置順に並べ、最前3人の平均=プレス側、
最後4人の平均=守備ライン側、その差と、隣り合う選手間の最大の縦の空きを出す。

出力: press-scenes-2026-12-11.html（単体再生4場面）／
      press-scenes-2026-12-11-check.png（蹴った瞬間・受領・喪失／10秒後の静止画）
検算メモ .md は目視結果を含むため手書き。再実行: python3 press-scenes-2026-12-11.py
"""
import collections, csv, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


RS = load("RS", "right-sb-scenes-2026-12-11.py")   # 再生基盤・名前表・背番号
S, T12, NAME, SHORT = RS.S, RS.T12, RS.NAME, RS.SHORT
B, FM = S.B, S.FM
STEM = "press-scenes-2026-12-11"
PRESS = json.loads((BASE / "press-asymmetry-time-2026-12-11.json").read_text(encoding="utf-8"))
SUBS = json.loads((BASE / "substitutions-canonical-2026-12-11.json").read_text(encoding="utf-8"))
EV = {1: "シュート", 2: "シュート", 3: "シュート", 4: "シュート", 5: "シュート",
      7: "完了パス", 8: "未完了パス", 10: "未完了パス", 11: "未完了パス",
      12: "クロス", 13: "クロス", 15: "クロス", 16: "クロス", 24: "クリア等"}


def clock(dt):
    s = int(round(dt / 4)); return f"{s // 60}:{s % 60:02d}"


for _f in (BASE / "data/2029-30/csv").glob("*.csv"):   # 相手選手名の補完（Player id結合）
    try:
        for _r in csv.DictReader(_f.open(encoding="utf-8-sig")):
            if _r.get("Player id", "").isdigit() and _r.get("Player"):
                NAME.setdefault(int(_r["Player id"]), _r["Player"])
    except (UnicodeDecodeError, csv.Error):
        pass


def pname(pid):
    n = T12.KNOWN.get(pid, (None, None))[1] or NAME.get(pid, "") or f"名前未確認(id{pid})"
    return n.replace("ł", "l")   # 静止画フォントに無い字形


# ---------------------------------------------------------------- 母数の再抽出
def extract_rows():
    rows = []
    for m in B.collect_matches():
        M = S.Match(m, {})
        for e in M.events:  # Q-027 pass_rows と同じ門（完了・遷移先あり・自陣起点だけ明細化）
            if e["eventType"] not in FM.PASS_TYPES:
                continue
            if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
                continue
            team = e["team"]; other = "away" if team == "home" else "home"
            i = e["_i"]
            if M.in_sp(team, i) or e["eventType"] != 7:
                continue
            s = M.s_of(team); per = M.frames[i]["per"]
            lx0, ay0 = M.conv(per, e["lat"], e["lon"]); lx0, ay0 = s * lx0, s * ay0
            if FM.third_of(ay0, M.halfL) != "自陣サード":
                continue
            ci = M.by_tick.get(e.get("completionTick"))
            if ci is None or ci < i or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
                continue
            j = min(ci + 1, len(M.frames) - 1)
            if M.frames[j]["per"] != per:
                continue
            f = M.frames[j]; rp = f["pos"].get(e["receiverId"])
            if rp is None:
                continue
            lx1, ay1 = s * rp["lx"], s * rp["ay"]
            nearest = min(math.hypot(p["lx"] - rp["lx"], p["ay"] - rp["ay"])
                          for p in f["pos"].values() if p["team"] == other)
            end = M.frame_after(j, 10); loss = None
            for k in range(j, end + 1):
                if M.frames[k]["poss"] == other:
                    loss = k; break
            minute = round(M.frames[i]["dt"] / 240, 1)
            diff = sum(1 if g["team"] == "ノジマ" else -1
                       for g in SUBS["matches"][m["date"]]["goals"] if g["minute"] <= minute)
            sec = lambda k: round((M.clock[k] - M.clock[j]) / 4, 2) if k is not None else None
            rows.append(dict(
                date=m["date"], opponent=m["opponent"], side="ノジマ" if team == M.noj else "相手",
                team=team, i=i, j=j, minute=minute, passer_id=e["playerId"],
                receiver_id=e["receiverId"], lx0=round(lx0, 2), ay0=round(ay0, 2),
                lane0=S.lane5(lx0), lx1=round(lx1, 2), ay1=round(ay1, 2),
                third1=FM.third_of(ay1, M.halfL), lane1=S.lane5(lx1),
                pass_m=round(math.hypot(lx1 - lx0, ay1 - ay0), 2),
                nearest_def_m=round(nearest, 2), loss_10s=loss is not None,
                loss_i=loss, loss_sec=sec(loss), end_i=end, halfL=M.halfL,
                score_diff_nojima=diff,
                score_nojima="リード" if diff > 0 else "ビハインド" if diff < 0 else "同点"))
        print(m["date"], "累計", len(rows), flush=True)
    jr = [r for r in PRESS["rows"] if r["third0"] == "自陣サード"]
    key = lambda r: (r["date"], r["side"], r["minute"], r["passer_id"], r["lx0"], r["ay0"],
                     r["loss_10s"], r["score_nojima"])
    a, b = collections.Counter(map(key, rows)), collections.Counter(map(key, jr))
    assert a == b, ("Q-047明細と不一致", list((a - b).items())[:3], list((b - a).items())[:3])
    return rows


def pick(rows):
    def rank(rs, ks):
        med = {k: st.median([r[k] for r in rs]) for k in ks}; iqr = {}
        for k in ks:
            q = st.quantiles([r[k] for r in rs], n=4); iqr[k] = q[2] - q[0] or 1
        return sorted(rs, key=lambda r: math.sqrt(
            sum(((r[k] - med[k]) / iqr[k]) ** 2 for k in ks))), med
    L = [r for r in rows if r["side"] == "相手" and r["minute"] < 75 and r["loss_10s"]]
    N = [r for r in rows if r["side"] == "相手" and r["minute"] < 75 and not r["loss_10s"]]
    O = [r for r in rows if r["side"] == "ノジマ" and r["minute"] >= 75 and r["loss_10s"]]
    assert (len(L), len(N), len(O)) == (428, 946, 56), (len(L), len(N), len(O))
    k4, k3 = ["ay0", "pass_m", "nearest_def_m", "loss_sec"], ["ay0", "pass_m", "nearest_def_m"]
    lr, lm = rank(L, k4); nr, nm = rank(N, k3); orr, om = rank(O, k4)
    f4 = lambda d: (f"起点縦{d['ay0']:.1f}m・パス長{d['pass_m']:.1f}m・最寄り相手"
                    f"{d['nearest_def_m']:.1f}m・喪失まで{d['loss_sec']:.1f}秒")
    scenes = [
        ("典型A・相手が10秒以内に失う", lr[0],
         f"相手自陣起点・75分より前・喪失{len(L)}本の中央値（{f4(lm)}）に最も近い本"),
        ("典型B・相手が10秒以内に失う", next(r for r in lr[1:] if r["date"] != lr[0]["date"]),
         "同じ中央値への近さの順位で、典型Aと違う試合の最初の本"),
        ("対照・相手が失わない", nr[0],
         f"相手自陣起点・75分より前・喪失なし{len(N)}本の中央値（起点縦{nm['ay0']:.1f}m・"
         f"パス長{nm['pass_m']:.1f}m・最寄り相手{nm['nearest_def_m']:.1f}m）に最も近い本"),
        ("終盤・ノジマ自身が後方で失う", orr[0],
         f"ノジマ自陣起点・75分以降・喪失{len(O)}本の中央値（{f4(om)}）に最も近い本"),
    ]
    assert len({(r["date"], r["i"]) for _, r, _ in scenes}) == 4
    return scenes


# ---------------------------------------------------------------- 生フレームと記述数字
def shape(M, f):
    """ノジマの縦の形（記述用）。ayはノジマ基準（+=攻撃方向）。"""
    fp = sorted((p["ay"], pid) for pid, p in f["pos"].items()
                if p["team"] == M.noj and p["slot"] != FM.frame_gk_slot(p["team"]))
    ays = [a for a, _ in fp]
    gaps = [(ays[k + 1] - ays[k], k) for k in range(len(ays) - 1)]
    g, k = max(gaps)
    near = sorted((math.hypot(p["lx"] - f["blx"], p["ay"] - f["bay"]), pid)
                  for pid, p in f["pos"].items() if p["team"] == M.noj
                  and p["slot"] != FM.frame_gk_slot(p["team"]))
    return dict(back4=round(st.mean(ays[:4]), 1), front3=round(st.mean(ays[-3:]), 1),
                length=round(ays[-1] - ays[0], 1),
                span=round(st.mean(ays[-3:]) - st.mean(ays[:4]), 1),
                max_gap=round(g, 1), gap_between=[pname(fp[k][1]), pname(fp[k + 1][1])],
                gap_ay=[round(ays[k], 1), round(ays[k + 1], 1)],
                back=[f"{pname(pid)}{a:+.0f}" for a, pid in fp[:4]],
                front=[f"{pname(pid)}{a:+.0f}" for a, pid in fp[-3:]],
                mid=[f"{pname(pid)}{a:+.0f}" for a, pid in fp[4:-3]],
                near_ball=[[pname(pid), round(d, 1)] for d, pid in near[:4]],
                n12=sum(d <= 12 for d, _ in near), n20=sum(d <= 20 for d, _ in near),
                ball=[round(f["blx"], 1), round(f["bay"], 1)], poss=f["poss"])


def build_scenes(picked):
    matches = {m["date"]: m for m in B.collect_matches()}; out = []
    for date in sorted({r["date"] for _, r, _ in picked}):
        m = matches[date]; M = S.Match(m, {})
        raw, _ = B.parse(m["path"])
        zmap = {f["tick"]: f["ballZ"] / 100 for f in raw}
        acc = collections.defaultdict(list)   # 左右の機械検算（第9節18項）
        for f in M.frames[::20]:
            for pid in (T12.KITAHARA, RS.SHIMA):
                if pid in f["pos"]:
                    acc[pid].append(f["pos"][pid]["lx"])
        assert st.mean(acc[T12.KITAHARA]) > 0 and st.mean(acc[RS.SHIMA]) < 0, date
        for num, (label, r, why) in enumerate(picked, 1):
            if r["date"] != date:
                continue
            a, b = M.frame_before(r["i"], 3), M.frame_after(r["j"], 12)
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
                frames.append(dict(dt=f["dt"], players=sorted(players, key=lambda p: p["slot"]),
                                   ball=[round(f["blx"], 2), round(f["bay"], 2),
                                         round(zmap.get(f["tick"], 0), 2)]))
            assert all(len(f["players"]) == 22 for f in frames), (date, num, "22人でない")
            mark = r["loss_i"] if r["loss_10s"] else r["end_i"]
            recv_f, kick_f = M.frames[r["j"]], M.frames[r["i"]]
            rp = recv_f["pos"][r["receiver_id"]]
            evs = [dict(sec=round((M.clock[e["_i"]] - M.clock[r["j"]]) / 4, 1),
                        type=EV.get(e["eventType"], f"種別{e['eventType']}"),
                        side="ノジマ" if e["team"] == M.noj else "相手",
                        who=pname(e["playerId"]),
                        flags=e["flags"])
                   for e in M.events_in(r["j"], min(mark + 8, len(M.frames) - 1))
                   if e["eventType"] in FM.BALL_TYPES]
            who = "相手" if r["side"] == "相手" else "ノジマ"
            verdict = (f"集計判定: {who}自陣サード起点の完了パス、10秒以内喪失＝"
                       + (f"はい（受領{r['loss_sec']:.2f}秒後に保持表示が交代）" if r["loss_10s"]
                          else "いいえ（10秒後も保持表示は相手のまま）")
                       + f"／スコアはノジマ{r['score_nojima']}（差{r['score_diff_nojima']:+d}）")
            out.append(dict(
                num=num, label=label, why=why, date=date, short=SHORT[date],
                opponent=r["opponent"], nojima_side=M.noj, clock=clock(kick_f["dt"]),
                kick_dt=kick_f["dt"], recv_dt=recv_f["dt"], mark_dt=M.frames[mark]["dt"],
                mark_label="保持表示が交代した瞬間" if r["loss_10s"] else "受領から10秒後",
                line=round((M.halfL / 3) if r["side"] == "相手" else -(M.halfL / 3), 3),
                line_label="相手自陣サードの境" if r["side"] == "相手" else "ノジマ自陣サードの境",
                halfL=round(M.halfL, 3), halfW=34.3125, recv_slot=rp["slot"],
                recv_name=pname(r["receiver_id"]), passer_name=pname(r["passer_id"]),
                verdict=verdict, row={k: v for k, v in r.items() if k not in ("i", "j", "loss_i", "end_i")},
                shape_kick=shape(M, kick_f), shape_recv=shape(M, recv_f),
                shape_mark=shape(M, M.frames[mark]), events=evs,
                ball_recv_dist=round(math.hypot(recv_f["blx"] - rp["lx"], recv_f["bay"] - rp["ay"]), 2),
                poss_recv=recv_f["poss"], poss_mark=M.frames[mark]["poss"],
                unknown=any(not p["real"] for p in frames[0]["players"] if p["team"] != M.noj),
                frames=frames))
        print(date, "frames done", flush=True)
    return sorted(out, key=lambda s: s["num"])


# ---------------------------------------------------------------- HTML（right-sb基盤の踏襲）
TEMPLATE = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>プレス4場面 — 自陣起点パスの10秒以内喪失（Q-051目視検算）</title>
<style>body{margin:0;background:#0B2535;color:#E8EEF4;font-family:"Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans JP",sans-serif}
.wrap{max-width:1320px;margin:0 auto;padding:18px}h1{font-size:23px;margin:4px 0 10px}
button,select{border:1.5px solid #8597B2;background:rgba(133,151,178,.15);color:#E8EEF4;border-radius:999px;padding:8px 14px;font-weight:800;cursor:pointer}
select option{color:#111}canvas{width:100%;height:auto;display:block;margin-top:12px}
p{color:#B9C6D4;line-height:1.7}</style></head><body><div class="wrap">
<h1>プレス4場面 — 自陣サード起点の完了パスが10秒以内に失われる／失われない絵</h1>
<div><button id="play">一時停止</button> <select id="scene"></select>
<button id="jkick">蹴った瞬間へ</button> <button id="jrecv">受領へ</button> <button id="jmark">喪失／10秒後へ</button>
<label><input type="checkbox" id="all" checked> 全場面連続再生</label></div>
<canvas id="c" width="1280" height="900"></canvas>
<p id="why"></p>
<p>fmlens実測再生（Q-027「自陣起点の10秒以内喪失 ノジマ229/1,171本19.6% 対
相手509/1,699本30.0%」とQ-047「終盤は合算で差が消える」の目視検算。判定は動かして
いない）。ノジマが画面右へ攻める向きに統一し、画面下＝ノジマ右です（生成時に
Kitahara左・Shimabukuro右を機械検算）。金の破線＝その場面でボールを回す側の
自陣サードの境。起点は蹴った位置、喪失は受領から10秒以内に保持表示が交代すること
（補助物差しで、誰が奪ったかそのものではない）。10秒窓は同じ保持局面のパス同士で
重なるため、本数は独立な観測数ではありません。リアルタイム×1.0、静止区間スキップOFF、
90分制、蹴る3秒前から受領12秒後まで。実背番号が未確認の相手選手は布陣順番号です。
選び方と目視結果は press-scenes-2026-12-11.md。</p>
</div><script>
const D=__DATA__, cv=document.getElementById('c'), x=cv.getContext('2d');
const W=1280,H=900,TOP=162; let si=0,t=null,playing=true,last=null;
const sel=document.getElementById('scene');
D.forEach((s,i)=>{const o=document.createElement('option');o.value=i;
 o.textContent=`${s.num}. ${s.label} ${s.date} ${s.short}戦 ${s.clock}`;sel.appendChild(o)});
function clock(dt){const s=Math.round(dt/4);return Math.floor(s/60)+':'+String(s%60).padStart(2,'0')}
function geom(s){return [Math.min((W-90)/(2*s.halfL),(H-TOP-46)/(2*s.halfW)),W/2,TOP+(H-TOP-20)/2]}
function XY(s,lx,ay){const [k,cx,cy]=geom(s);return [cx+ay*k,cy-lx*k]}
function interp(s,dt){const f=s.frames; if(dt<=f[0].dt)return f[0]; if(dt>=f.at(-1).dt)return f.at(-1);
 let j=f.findIndex(v=>v.dt>=dt); const a=f[j-1],b=f[j],u=(dt-a.dt)/(b.dt-a.dt||1),m={};
 b.players.forEach(p=>m[p.slot]=p);
 return {players:a.players.map(p=>m[p.slot]?{...p,lx:p.lx+(m[p.slot].lx-p.lx)*u,ay:p.ay+(m[p.slot].ay-p.ay)*u}:p),
         ball:a.ball.map((v,i)=>v+(b.ball[i]-v)*u)}}
function rect(s,a,b,c,d){const p=XY(s,a,b),q=XY(s,c,d);x.strokeRect(Math.min(p[0],q[0]),Math.min(p[1],q[1]),Math.abs(q[0]-p[0]),Math.abs(q[1]-p[1]))}
function draw(s,dt){
 x.fillStyle='#0B2535';x.fillRect(0,0,W,H);x.textBaseline='alphabetic';
 const r=s.row;
 x.fillStyle='#fff';x.font='bold 27px sans-serif';x.textAlign='left';
 x.fillText(`${s.num}/4  ${s.label}｜${s.date} ${s.short}戦  パス ${s.clock}`,24,38);
 x.font='18px sans-serif';x.fillStyle='#DCE4EE';
 x.fillText(`起点: 自陣サード${r.lane0}（自チーム基準 縦${r.ay0}m）→ ${r.third1}${r.lane1}　パス長${r.pass_m}m　受け手の最寄り相手${r.nearest_def_m}m　${s.passer_name}→${s.recv_name}`,24,72);
 x.fillStyle='#FFE096';x.font='bold 18px sans-serif';x.fillText(s.verdict,24,102);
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
 x.fillText(s.line_label,XY(s,0,s.line)[0],a[1]-20);
 x.fillStyle='#FFE096';x.font='bold 17px sans-serif';
 x.fillText(`画面上 ＝ ノジマの左（${s.short}の右）`,W/2-320,148);
 x.fillText(`画面下 ＝ ノジマの右（${s.short}の左）　　　ノジマ攻撃 →`,W/2,H-8);
 const f=interp(s,dt);
 const tags=[[s.kick_dt,'蹴った瞬間'],[s.recv_dt,'受領'],[s.mark_dt,s.mark_label]];
 const hit=tags.find(v=>Math.abs(dt-v[0])<=2);
 if(hit){x.fillStyle='#FFD400';x.font='bold 20px sans-serif';x.textAlign='right';
  x.fillText('▶ '+hit[1],W-24,148)}
 f.players.forEach(p=>{const [px,py]=XY(s,p.lx,p.ay);
  if(p.slot===s.recv_slot){x.strokeStyle='#FFD400';x.lineWidth=3;
   x.beginPath();x.arc(px,py,18,0,7);x.stroke()}
  x.fillStyle=p.gk?'#F0BE46':p.team===s.nojima_side?'#8597B2':'#102D44';
  x.strokeStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#C49363';x.lineWidth=2;
  x.beginPath();x.arc(px,py,12,0,7);x.fill();x.stroke();
  x.fillStyle=(p.gk||p.team===s.nojima_side)?'#0B2535':'#fff';x.font='bold 14px sans-serif';
  x.textAlign='center';x.textBaseline='middle';x.fillText(p.num,px,py+1);
  x.fillStyle='#FFE096';x.font='bold 15px sans-serif';
  if(p.slot===s.recv_slot)x.fillText(s.recv_name,px,py>H-70?py-26:py+28);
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
const jump=k=>()=>{t=D[si][k];playing=false;document.getElementById('play').textContent='再生'};
document.getElementById('jkick').onclick=jump('kick_dt');
document.getElementById('jrecv').onclick=jump('recv_dt');
document.getElementById('jmark').onclick=jump('mark_dt');
function loop(ts){requestAnimationFrame(loop);const s=D[si];
 if(last===null)last=ts; const el=(ts-last)/1000; last=ts;
 if(playing){t+=el*4;
  if(t>=s.frames.at(-1).dt){if(document.getElementById('all').checked&&si<D.length-1)start(si+1);
    else {t=s.frames.at(-1).dt;playing=false;document.getElementById('play').textContent='再生'}}}
 draw(D[si],t)}
start(0);requestAnimationFrame(loop);
</script></body></html>
"""


def check_png(scenes):
    from PIL import Image, ImageDraw, ImageFont
    sans = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    bold = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    if not pathlib.Path(bold).exists():
        bold = sans
    F = {n: ImageFont.truetype(bold if b else sans, s)
         for n, s, b in [("t", 18, 1), ("s", 16, 0), ("n", 11, 1), ("tag", 14, 1)]}
    PW, PH, HEAD = 560, 380, 64
    img = Image.new("RGB", (PW * 3 + 32, (PH + HEAD) * 4 + 16), (11, 37, 53))
    d = ImageDraw.Draw(img)
    for row_i, s in enumerate(scenes):
        r = s["row"]; y0 = 8 + row_i * (PH + HEAD)
        d.text((16, y0), f"{s['num']}/4 {s['label']}｜{s['date']} {s['short']}戦 パス{s['clock']}　"
                         f"自陣サード{r['lane0']} 縦{r['ay0']}m→{r['third1']}{r['lane1']} "
                         f"パス長{r['pass_m']}m 最寄り相手{r['nearest_def_m']}m {s['passer_name']}→{s['recv_name']}",
               font=F["t"], fill=(255, 255, 255))
        d.text((16, y0 + 30), s["verdict"] + f"　（金の破線＝{s['line_label']}、画面下＝ノジマ右、攻撃→、水色=ノジマ）",
               font=F["s"], fill=(255, 224, 150))
        cols = [(s["kick_dt"], "蹴った瞬間"), (s["recv_dt"], "受領"), (s["mark_dt"], s["mark_label"])]
        for col, (dt, cap) in enumerate(cols):
            ox, oy = 8 + col * (PW + 8), y0 + HEAD
            hl, hw = s["halfL"], s["halfW"]
            k = min((PW - 36) / (2 * hl), (PH - 44) / (2 * hw))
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
            p, q = XY(hw, s["line"]), XY(-hw, s["line"])
            for t0 in range(0, int(q[1] - p[1]), 14):
                d.line([(p[0], p[1] + t0), (p[0], min(p[1] + t0 + 8, q[1]))], fill=(255, 212, 0), width=3)
            f = min(s["frames"], key=lambda f: abs(f["dt"] - dt))
            for pl in f["players"]:
                px, py = XY(pl["lx"], pl["ay"]); rr = 8
                if pl["slot"] == s["recv_slot"]:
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
    rows = extract_rows()
    scenes = build_scenes(pick(rows))
    (BASE / f"{STEM}.html").write_text(
        TEMPLATE.replace("__DATA__", json.dumps(scenes, ensure_ascii=False)), encoding="utf-8")
    check_png(scenes)
    for s in scenes:
        r = s["row"]
        print("\n", s["num"], s["label"], s["date"], s["short"], s["clock"],
              "minute", r["minute"], "score", r["score_nojima"], r["score_diff_nojima"],
              r["lane0"], r["ay0"], r["lx0"], "->", r["third1"], r["lane1"], r["ay1"], r["lx1"],
              "pass", r["pass_m"], "near", r["nearest_def_m"], "loss", r["loss_10s"], r["loss_sec"],
              s["passer_name"], "->", s["recv_name"], "balldist", s["ball_recv_dist"],
              "poss", s["poss_recv"], "->", s["poss_mark"], "noj", s["nojima_side"],
              "frames", len(s["frames"]), "sec", (s["frames"][-1]["dt"] - s["frames"][0]["dt"]) / 4)
        print("  why:", s["why"])
        for k in ("shape_kick", "shape_recv", "shape_mark"):
            print(" ", k, json.dumps(s[k], ensure_ascii=False))
        print("  events:", json.dumps(s["events"], ensure_ascii=False))
