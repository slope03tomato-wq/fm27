#!/usr/bin/env python3
"""C-10訂正のための測定（2026-12-15、ユーザー指摘「はかれてから推論にしてほしい」）。

C-10は「Nagaoの攻撃参加・運びの側は未測定で言えない」という未測定を
候補にしたものだった。指摘を受け、候補化の前に実際に測る。

定義（結果を見る前にここで固定。既存の物差しに揃える）:
- 対象: 全11試合の .fmlens（data/2029-30/fmlens/）。オープンプレーのみ
  （セットプレー除外は FORMAT §9 の除外区間方式、xVD と同じ作り方で
  両チーム分を合併し、区間に重なるイベント・保持区間は除く）。
- 座標: daytime ローダの to_nojima 標準化（lx=横、ay=縦。ay+ がノジマの
  攻撃方向）。サード区分は ay を3等分（ファイナルサード = ay > halfL/3）。
  レーン境界は 9.16m／20.16m（|lx|）。
- 出場時間: 本人が _on（ノジマ側のピッチ上集合）に含まれるフレーム数
  ÷240（4 ticks/秒）。90分あたり換算の分母に使う。
- 受領: パス（種別7,8,10,11）またはクロス（12,13,15,16）のイベントで
  receiverId が本人、チーム=ノジマのもの。受領位置はイベント終点
  （elx, eay）。
- 前向き受け: 受領完了フレームでの本人の身体の向きベクトル（t20 の
  body_vector と同じ換算）と、本人位置から相手ゴール中央への方向の
  なす角が45度以内（既存の「前向き」定義どおり）。
- パス: 種別7,8,10,11 で playerId が本人。前進パス = 終点が起点より
  相手ゴール側へ5m以上（eay - ay >= 5）。ファイナルサード到達への
  関与として「本人のパスの終点がファイナルサード」も数える。
- クロス: 種別12,13,15,16 で playerId が本人。エリア内到達 =
  終点が ay >= halfL-16.5 かつ |elx| <= 20.16。
- 運び（ドリブル）: xVD の試行定義どおり、同一選手の保持連続区間で
  ボールが開始位置から最大5m以上動いたもの（推定）。前進の運び =
  区間終了時の ay が開始時より5m以上大きいもの。
- 比較基準: Kitahara（同じ左サイドの先発試合分）を同一定義で集計し、
  90分あたりで並べる。Nagao は千葉戦分も別掲する。

留保: 保持者記録は全フレームに無い（仙台戦で約26%）ため、運びの件数は
少なめに出る可能性がある（両選手に同じ条件で効く）。受領・パス・クロスは
イベント記録ベース。Nagao の出場時間は短く、標本の小ささは結果に明記する。

出力: c10-nagao-attack-measurement-2026-12-15.json
再実行: python3 c10-nagao-attack-measurement-2026-12-15.py
"""
import collections, importlib.util, json, math, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import fmlens_metrics as M  # noqa: E402

def _load_mod(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

D = _load_mod("daytime", "daytime-t17-t19-f05-2026-12-11.py")
B = D.B

PHEN = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text(encoding="utf-8"))
MATCH_INFO = {m["date"]: m for m in PHEN["matches"]}
# 現象スキャン（2026-12-11）より後に増えた試合はここで補う（メタデータで確認済み）
MATCH_INFO.setdefault("2029-10-31", dict(date="2029-10-31", nojima="home",
                                         opponent="ジェフ千葉レディース"))
FDIR = BASE / "data/2029-30/fmlens"
PATHS = {p.name[:10]: p for p in sorted(FDIR.glob("*.fmlens"))}
REPLAY = {p.name[7:17]: p for p in sorted(FDIR.glob("replay-*.json"))}

PASS_TYPES = (7, 8, 10, 11)
CROSS_TYPES = (12, 13, 15, 16)
TARGETS = ("Nonoka Nagao", "Kitahara")  # Kitahara は姓で照合（下で部分一致）


def name_to_pid(date):
    """replay JSON の players から名前→pid を作る。"""
    d = json.loads(REPLAY[date].read_text(encoding="utf-8"))
    return {p["name"]: p["id"] for p in d["players"]}


def body_vector(period, ang, sign):
    if ang is None or ang >= 361:
        return None
    s_orient = B.ORIENT.get(period, -1 if period == 1 else 1)
    th = math.radians(ang)
    return (sign * (-s_orient * math.sin(th)), sign * (s_orient * math.cos(th)))


def angle_between(u, v):
    if u is None or v is None or math.hypot(*v) < 1e-9:
        return None
    c = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def holder_of(frame):
    hs = frame.get("holderSlot")
    if hs is None:
        return None
    for p in frame["players"]:
        if p[0] == hs and p[4] and p[1]:
            return p[1], p[2]
    return None


def third(ay, halfL):
    t = (2 * halfL) / 3
    return "ファイナル" if ay > halfL - t else "ミドル" if ay > -halfL + t else "ディフェンシブ"


def empty_agg():
    return dict(matches=[], minutes=0.0,
                receptions=0, receptions_by_third=collections.Counter(),
                recv_fwd=0, recv_fwd_judgeable=0, recv_final=0,
                passes=0, passes_fwd5=0, passes_to_final=0,
                crosses=0, crosses_into_box=0,
                carries=0, carries_dist_sum=0.0, carries_fwd5=0, carries_to_final=0)


def per90(agg):
    m = agg["minutes"]
    if not m:
        return {}
    f = 90.0 / m
    keys = ("receptions", "recv_fwd", "recv_final", "passes", "passes_fwd5",
            "passes_to_final", "crosses", "crosses_into_box", "carries",
            "carries_fwd5", "carries_to_final")
    return {k: round(agg[k] * f, 2) for k in keys}


def main():
    results = {}
    for date in sorted(PATHS):
        info = MATCH_INFO[date]
        names = name_to_pid(date)
        pids = {}
        for want in TARGETS:
            for nm, pid in names.items():
                if nm == want or (want == "Kitahara" and "Kitahara" in nm):
                    pids[pid] = nm
        if not pids:
            continue
        d = D.load(dict(path=PATHS[date], nojima=info["nojima"], date=date), {})
        frames, rows, halfL = d["frames"], d["rows"], d["halfL"]
        nojima = d["nojima"]
        sign = 1 if nojima == "home" else -1
        by_tick = d["by_tick"]
        ivs = []
        for t in ("home", "away"):
            ivs += M.setpiece_exclusion_intervals(
                frames, t, [r for r in rows if r["team"] == t],
                per_key="period", poss_key="_poss", idx_key="frame_idx")
        def in_excl(i):
            return any(a <= i <= b for a, b, *_ in ivs)
        for pid, nm in pids.items():
            key = "Nagao" if "Nagao" in nm else "Kitahara"
            agg = results.setdefault(key, empty_agg())
            agg_jef = None
            if key == "Nagao" and date == "2029-10-31":
                agg_jef = results.setdefault("Nagao_千葉戦のみ", empty_agg())
            targets = [a for a in (agg, agg_jef) if a is not None]
            mins = sum(1 for f in frames if pid in f["_on"]) / 240.0
            if mins <= 0:
                continue
            for a in targets:
                a["minutes"] += mins
                if date not in a["matches"]:
                    a["matches"].append(date)
            # --- イベント（受領・パス・クロス） ---
            for r in rows:
                if r["team"] != nojima or in_excl(r["frame_idx"]):
                    continue
                if r["type"] in PASS_TYPES + CROSS_TYPES and r.get("rid") == pid:
                    for a in targets:
                        a["receptions"] += 1
                        a["receptions_by_third"][third(r["eay"], halfL)] += 1
                        if r["eay"] > halfL / 3:
                            a["recv_final"] += 1
                    # 前向き受け（完了フレームの身体の向き）
                    ck = by_tick.get(r["comp"])
                    if ck is not None:
                        fr = frames[ck]
                        pl = next((p for p in fr["players"] if p[1] == pid and p[4]), None)
                        if pl is not None:
                            lx, ay = d["to_nojima"](fr["period"], pl[3], pl[5])
                            bv = body_vector(fr["period"], pl[6] if len(pl) > 6 else None, sign)
                            deg = angle_between(bv, (0 - lx, halfL - ay))
                            if deg is not None:
                                for a in targets:
                                    a["recv_fwd_judgeable"] += 1
                                    if deg <= 45:
                                        a["recv_fwd"] += 1
                if r["type"] in PASS_TYPES and r.get("pid") == pid:
                    for a in targets:
                        a["passes"] += 1
                        if r["eay"] - r["ay"] >= 5:
                            a["passes_fwd5"] += 1
                        if r["eay"] > halfL / 3:
                            a["passes_to_final"] += 1
                if r["type"] in CROSS_TYPES and r.get("pid") == pid:
                    for a in targets:
                        a["crosses"] += 1
                        if r["eay"] >= halfL - 16.5 and abs(r["elx"]) <= 20.16:
                            a["crosses_into_box"] += 1
            # --- 運び（保持区間、xVD と同じ同定） ---
            segs, cur = [], None
            for i, f in enumerate(frames):
                h = holder_of(f)
                k = (h[0], f["period"]) if h else None
                if cur is None or k != cur[0]:
                    if cur is not None:
                        segs.append((cur[0], cur[1], i - 1))
                    cur = (k, i) if h else None
            if cur is not None:
                segs.append((cur[0], cur[1], len(frames) - 1))
            for (k, s, e) in segs:
                if k[0] != pid:
                    continue
                if any(in_excl(i) for i in range(s, e + 1)):
                    continue
                bx0, by0 = frames[s]["_ball"]
                maxd, end_ay = 0.0, by0
                for i in range(s, e + 1):
                    bx, by = frames[i]["_ball"]
                    maxd = max(maxd, math.hypot(bx - bx0, by - by0))
                    end_ay = by
                if maxd < 5.0:
                    continue
                for a in targets:
                    a["carries"] += 1
                    a["carries_dist_sum"] += maxd
                    if end_ay - by0 >= 5:
                        a["carries_fwd5"] += 1
                    if end_ay > halfL / 3:
                        a["carries_to_final"] += 1
    out = {}
    for key, agg in results.items():
        a = dict(agg)
        a["receptions_by_third"] = dict(a["receptions_by_third"])
        a["minutes"] = round(a["minutes"], 1)
        a["carries_dist_sum"] = round(a["carries_dist_sum"], 1)
        a["recv_fwd_rate"] = (round(a["recv_fwd"] / a["recv_fwd_judgeable"], 3)
                              if a["recv_fwd_judgeable"] else None)
        a["per90"] = per90(agg)
        out[key] = a
    doc = dict(
        title="C-10訂正: Nagaoの攻撃参加・運びの測定（Kitaharaを同一定義の基準に併記）",
        date="2026-12-15",
        definition=("オープンプレーのみ（セットプレー除外区間方式）。受領=パス/クロスの"
                    "receiverIdが本人。前向き受け=完了フレームの身体の向きとゴール方向の"
                    "角45度以内。前進パス=終点が起点より5m以上前。運び=同一保持区間で"
                    "ボールの最大変位5m以上（xVD試行定義・推定）。出場時間=_on フレーム数/240。"),
        results=out)
    (BASE / "c10-nagao-attack-measurement-2026-12-15.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
