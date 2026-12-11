#!/usr/bin/env python3
"""共通座標変換（pitch.py／pitch.js、FORMAT.md第9節18項）の機械検算。

2026-12-11承認束6（Q-011）。coordinate-left-right-audit-2026-12-11.json
の実測（試合×ハーフ×名指し選手の平均位置、生座標と正規化後が両方残って
いる）を共通関数で再現し、Kitahara（左WB）lx>0／Shimabukuro（右SB）lx<0
の符号と描画反転規則（攻撃↑で左が画面左、攻撃→で左が画面上・右が画面下、
深さ図でゴールが上）を全単位で確かめる。pitch.js は node で同じ入力を
回して pitch.py と完全一致を照合する。不一致が1件でもあれば停止する。

使い方: python3 assets/pitch_coords_check.py
"""
import json
import pathlib
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent
FILES = BASE.parent
sys.path.insert(0, str(BASE))
import pitch as P  # noqa: E402

AUDIT = json.loads((FILES / "coordinate-left-right-audit-2026-12-11.json")
                   .read_text(encoding="utf-8"))
KIT, SHI = "Shuka Kitahara", "Namie Shimabukuro"

bad = []
units = []          # (date, period, nojima, s, name, raw_x, raw_y, lx, ay)
s_checks = 0
for m in AUDIT["matches"]:
    for per, prec in m["periods"].items():
        s = P.attack_sign_home(prec["gk"]["home"]["mean_raw_y"])
        s_checks += 1
        if s != prec["s_home_attack"]:
            bad.append(f"s不一致 {m['date']} period{per}: {s} != {prec['s_home_attack']}")
        named = m["named"].get(per, {})
        for name, r in named.items():
            units.append((m["date"], int(per), m["nojima"], s, name,
                          r["raw_x"], r["raw_y"], r["lx"], r["ay"]))
            lx, ay = P.raw_to_team(r["raw_x"], r["raw_y"], s, m["nojima"])
            # 平均はどちらも小数2桁で、変換は符号反転だけなので完全一致する
            if round(lx, 2) != r["lx"] or round(ay, 2) != r["ay"]:
                bad.append(f"変換不一致 {m['date']} p{per} {name}: "
                           f"({lx},{ay}) != ({r['lx']},{r['ay']})")
            if P.team_to_raw(lx, ay, s, m["nojima"]) != (r["raw_x"], r["raw_y"]):
                bad.append(f"逆変換不一致 {m['date']} p{per} {name}")
            if P.flip_team_basis(lx, ay) != P.raw_to_team(
                    r["raw_x"], r["raw_y"], s,
                    "away" if m["nojima"] == "home" else "home"):
                bad.append(f"180度回転不一致 {m['date']} p{per} {name}")

# 既知選手の符号と描画反転（試合×ハーフ単位）
kit = [u for u in units if u[4] == KIT]
shi = [u for u in units if u[4] == SHI]
for u in kit:
    if not u[7] > 0:
        bad.append(f"Kitahara lx<=0 {u[:3]} lx={u[7]}")
for u in shi:
    if not u[7] < 0:
        bad.append(f"Shimabukuro lx>=0 {u[:3]} lx={u[7]}")
pairs = 0
by_unit = {}
for u in units:
    by_unit.setdefault(u[:2], {})[u[4]] = u
for key, d in sorted(by_unit.items()):
    if KIT not in d or SHI not in d:
        continue
    pairs += 1
    k, h = d[KIT], d[SHI]
    if P.check_known_sides({KIT: k[7], SHI: h[7]}):
        bad.append(f"check_known_sides不合格 {key}")
    cx, cy, ppm = 500.0, 400.0, 8.0
    kv, hv = (P.to_screen_vertical(k[7], k[8], cx, cy, ppm),
              P.to_screen_vertical(h[7], h[8], cx, cy, ppm))
    if not (kv[0] < cx < hv[0]):      # 攻撃↑: 左WBが画面左、右SBが画面右
        bad.append(f"縦ピッチ左右逆 {key}: {kv} {hv}")
    kh, hh = (P.to_screen_horizontal(k[7], k[8], cx, cy, ppm),
              P.to_screen_horizontal(h[7], h[8], cx, cy, ppm))
    if not (kh[1] < cy < hh[1]):      # 攻撃→・y下向き: 左が上、右が下
        bad.append(f"横ピッチ上下逆 {key}: {kh} {hh}")
    if not (P.to_matplotlib_vertical(k[7], k[8])[0] < 0
            < P.to_matplotlib_vertical(h[7], h[8])[0]):
        bad.append(f"matplotlib縦 左右逆 {key}")
    if not (P.to_matplotlib_horizontal(k[7], k[8])[1] > 0
            > P.to_matplotlib_horizontal(h[7], h[8])[1]):
        bad.append(f"matplotlib横 上下逆 {key}")
    # ストックメートル座標（攻撃→、yは上タッチライン0）でも左が上
    if not (P.to_pitch_m(k[7], k[8])[1] < P.FMLENS_HALF_W
            < P.to_pitch_m(h[7], h[8])[1]):
        bad.append(f"to_pitch_m 上下逆 {key}")

# 合成点: 攻撃方向・深さ図・ラベル・伸縮の端
assert P.to_screen_vertical(0, 50.325, 500, 400, 8)[1] < 400   # 攻撃が上
assert P.to_screen_horizontal(0, 50.325, 500, 400, 8)[0] > 500  # 攻撃が右
assert P.to_matplotlib_depth(10, 0) == (-10, 0)                  # ゴールが上・左が左
assert P.to_matplotlib_depth(-10, 16.5) == (10, -16.5)
assert (P.left_right(0.1), P.left_right(-0.1), P.left_right(0)) == ("左", "右", "中央線")
assert P.to_pitch_m(P.FMLENS_HALF_W, P.FMLENS_HALF_L) == (100.65, 0.0)
assert P.to_pitch_m(-P.FMLENS_HALF_W, -P.FMLENS_HALF_L, length=105, width=68) == (0.0, 68.0)
assert P.check_known_sides({KIT: -1.0}) and len(P.check_known_sides({})) == 2

# pitch.js との完全一致（監査の全単位＋描画変換を node で再計算）
vectors = [dict(x=u[5], y=u[6], s=u[3], team=u[2], lx=u[7], ay=u[8]) for u in units]
js = """
const P = require(process.argv[1]);
let buf = ""; process.stdin.on("data", d => buf += d).on("end", () => {
  const vs = JSON.parse(buf);
  console.log(JSON.stringify(vs.map(v => ({
    team: P.rawToTeam(v.x, v.y, v.s, v.team),
    raw: P.teamToRaw(v.lx, v.ay, v.s, v.team),
    flip: P.flipTeamBasis(v.lx, v.ay),
    label: P.leftRight(v.lx),
    pv: P.toPlotVertical(v.lx, v.ay), ph: P.toPlotHorizontal(v.lx, v.ay),
    pd: P.toPlotDepth(v.lx, 50.325 - v.ay),
    sv: P.toScreenVertical(v.lx, v.ay, 500, 400, 8),
    sh: P.toScreenHorizontal(v.lx, v.ay, 500, 400, 8),
    pm: P.toPitchM(v.lx, v.ay),
    pm105: P.toPitchM(v.lx, v.ay, {length: 105, width: 68}),
    s: P.attackSignHome(v.s === -1 ? 45.0 : -45.0),
  }))));
});
"""
proc = subprocess.run(["node", "-e", js, str(BASE / "pitch.js")],
                      input=json.dumps(vectors), capture_output=True, text=True)
if proc.returncode != 0:
    bad.append(f"node実行失敗: {proc.stderr.strip()[:400]}")
    js_out = []
else:
    js_out = json.loads(proc.stdout)
for v, o in zip(vectors, js_out):
    lx, ay = v["lx"], v["ay"]
    want = dict(
        team=dict(zip(("lx", "ay"), P.raw_to_team(v["x"], v["y"], v["s"], v["team"]))),
        raw=dict(zip(("x", "y"), P.team_to_raw(lx, ay, v["s"], v["team"]))),
        flip=dict(zip(("lx", "ay"), P.flip_team_basis(lx, ay))),
        label=P.left_right(lx),
        pv=dict(zip(("x", "y"), P.to_matplotlib_vertical(lx, ay))),
        ph=dict(zip(("x", "y"), P.to_matplotlib_horizontal(lx, ay))),
        pd=dict(zip(("x", "y"), P.to_matplotlib_depth(lx, 50.325 - ay))),
        sv=dict(zip(("x", "y"), P.to_screen_vertical(lx, ay, 500, 400, 8))),
        sh=dict(zip(("x", "y"), P.to_screen_horizontal(lx, ay, 500, 400, 8))),
        pm=dict(zip(("x", "y"), P.to_pitch_m(lx, ay))),
        pm105=dict(zip(("x", "y"), P.to_pitch_m(lx, ay, length=105, width=68))),
        s=v["s"])
    # -0.0 は JSON往復で 0 になるため、数値は等号（-0.0 == 0.0）で比べる
    def same(a, b):
        if isinstance(a, dict):
            return set(a) == set(b) and all(same(a[k], b[k]) for k in a)
        return a == b
    if not same(o, want):
        bad.append(f"pitch.js不一致 {v}: {o} != {want}")

print(f"監査の再現: 試合×ハーフ {s_checks}単位のs、名指し選手 {len(units)}単位の"
      f"(lx,ay)・逆変換・180度回転")
print(f"既知選手: Kitahara lx>0 {sum(u[7] > 0 for u in kit)}/{len(kit)}単位"
      f"（lx {min(u[7] for u in kit)}〜{max(u[7] for u in kit)}）、"
      f"Shimabukuro lx<0 {sum(u[7] < 0 for u in shi)}/{len(shi)}単位"
      f"（lx {min(u[7] for u in shi)}〜{max(u[7] for u in shi)}）、"
      f"両名そろった {pairs}単位で描画5変換の向き")
print(f"pitch.js照合: {len(js_out)}単位 × 12項目")
if bad:
    print(f"不一致 {len(bad)}件")
    for b in bad[:20]:
        print(" -", b)
    sys.exit(1)
print("不一致 0件")
