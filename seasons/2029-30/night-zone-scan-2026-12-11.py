#!/usr/bin/env python3
"""Q-027 2D新規現象スキャン（ゾーン別、2026-12-11夜、ノエル）。

同じ9試合の4回目のスキャン（昼=局面別×ゾーン別A〜H、今夜Q-012=選手別、
12-10=時間帯・スコア別）であり、新規試合が来るまで発見の歩留まりは
下がるのが当然である。掘り続ければ多重比較の上振れセルは必ず出るため、
本スキャンは「新しい物差しで見て、門を通らなければ0件と書く」ことを
成果とする。無理に候補を作らない。決定C維持。

=== 結果を見る前に固定した設計（事前固定） ===
昼A〜H（喪失ゾーン×15秒被シュート=T-21、ブロック入口レーン、スローイン
=F-22、FK、相手セットプレーこぼれ、シュートこぼれ、キックオフ、再開
フラグ）とQ-012（選手×サード受領、最寄り守備者、トランジション代理）、
既存17件（T-20エリア入り方・入口レーン、T-10右ワイド受領、T-12 GK起点
等）と母数・物差しが重なる観点は繰り返さない。未踏の物差しだけを取る:

物差し共通: FORMAT.md第9節。座標18項（lx+=自チームの左、ay+=攻撃、
相手基準は180度回転。描画は assets/pitch.py to_matplotlib_vertical、
Kitahara lx>0／Shimabukuro lx<0 をQ-012明細から機械検算）。スロット
13項（定数は fmlens_metrics から import）。接触は19項（完了+1）。
セットプレー除外は4項の除外区間方式。軌跡終点は17項により未完了パスの
行き先に使わない（遷移先は完了パスの受け手実位置のみ）。15ゾーン=
5レーン（境界9.16／20.16m、左右は lx の符号）×サード3。90分制。
保持表示は3項の補助物差し（「10秒以内喪失」=保持表示の交代）。窓の
数字は集中場所の指標で因果ではない（7項）。xGは指標に入れない。
クロス（種別12〜16）は分母に入れない（クロス偏重回避、T-20/T-01と
分ける）。試合の解析基盤（Match）はQ-012スクリプトから import して
複製しない。

分母の土台: オープンプレーのパス試み1本（種別7完了／8・10・11未完了、
スローイン・FK・コーナーのフラグなし、蹴ったフレームが自チームの
セットプレー除外区間の外）。起点ゾーン=イベント座標、遷移先ゾーン=
完了時のみ受け手の完了+1実位置。

(Z1) 15ゾーン遷移行列: 完了パスの起点15×遷移先15を自軍・相手で記述
  （225セルを候補探しには使わない。記述と明細のみ）。候補の比較セルは
  次に事前限定する: (a) 起点ゾーン15別のパス完了率、(b) 起点サード3×
  レーンの動き3（内側の帯へ／同じ帯／外側の帯へ。帯=中央・ハーフ
  スペース・ワイド）の10秒以内喪失、(c) 起点サード×サードの動き
  （前へ／同じ／後ろへ）の同喪失、(d) 同じゾーン内にとどまる完了パスの
  割合（起点サード別）。
(Z2) ゾーンの人数差: 完了受領の瞬間に遷移先ゾーン内にいたフィールド
  プレーヤーの人数差（味方−相手、+2以上／−1〜+1／−2以下）×遷移先
  サード3の10秒以内喪失。Q-012の最寄り相手距離とは別の物差し
  （点の近さでなくゾーンの人数）。
(Z3) 境界を越えるパス: (a) 自陣→ミドルサード境界を越えた完了パスの
  遷移先の帯3別喪失、(b) ミドル→自陣、(c) ファイナル→ミドルへ戻した
  完了パスの同（ミドル→ファイナル入口はT-20の母数に近いため候補セルに
  しない。行列の記述には含む）、(d) 中央を横切る完了パス（左のハーフ
  スペース／ワイドから右の同、または逆。自陣・ミドル起点）の喪失と
  10秒以内ファイナルサード到達。
(Z4) ボールの滞留と人数密度: 1秒間隔サンプル（保持表示あり、セット
  プレー除外区間の外、直近5秒以内にボールイベントがある「動いている」
  フレームのみ。再開の待ち時間を滞留に数えないため。第9節12項の教訓）。
  ボールゾーン15別の時間の取り分と、そのゾーン内の味方・相手人数の
  平均。サンプル同士が独立でない（自己相関）ため候補の門にはかけず、
  記述のみと事前に決める。
(Z5) セットプレー後の再配置: コーナー／FK除外区間が終わった瞬間
  （保持交代の直前）のボールゾーンと区間の長さ。コーナーはT-11と
  母数が重なり、件数も小さいため記録のみ、候補化しない（事前固定）。
トランジション局面はF-05／T-21と同一標本のため新規セルを作らない
（Z1〜Z3のパスにはトランジション中のパスも含むが、母数はパス1本で
喪失・奪取1回とは別。重なりは留保に書く）。非保持は相手パスの鏡像
として同じ表で読む（独立標本ではない）。

チーム内対照（事前固定、一般現象Fの検出用）: サード別に「内側の帯へ
対 外側の帯へ」「人数差+2以上 対 −2以下」の喪失差、自陣・ミドルで
「中央を横切る 対 横切らない」、サード別に「後ろのサードへ 対 同じ
サード」。自軍・相手の両方で計算し、鏡像で向きが揃うかを見る。

候補の門（Q-012と同じ形、事前固定）: (a) 分母50本以上（自軍・相手比較
  では両側50本以上）、(b) 差10ポイント以上、(c) ベレーザ2試合を除いても
  向きが残り5ポイント以上、(d) 鏡像確認（自軍・相手比較では相手が鏡像
  そのもの。左右のあるセルは左右を分けて片側だけの偏りでないか確認。
  チーム内対照では相手側でも向きを見る）、(e) 既存17件と母数・問いが
  重ならない、(f) 幾何・定義・役割の当然（例: ワイドから内側へは
  距離が長い、ファイナルサードは喪失が高い）で説明が付くものは候補に
  せず理由を残す。パス長・最寄り相手など場面の選択で説明できそうな
  セルは、事後の層別と明記して縮み具合を必ず点検する。候補0件でも
  落とした観点を分母つきで全部残す。多重比較のセル数を機械集計して
  明記する。

出力: night-zone-scan-2026-12-11.json（パス行明細・行列・全比較セル・
  滞留・セットプレー後）と図1点（15ゾーンのピッチ図）。
"""
import bisect, collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE)); sys.path.insert(0, str(BASE / "assets"))
_spec = importlib.util.spec_from_file_location("Q12", BASE / "night-phenomena-scan-2026-12-11.py")
Q12 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(Q12)
B, FM, PITCH = Q12.B, Q12.FM, Q12.PITCH
THIRDS = Q12.THIRDS
LANES = ["左ワイド", "左ハーフスペース", "中央", "右ハーフスペース", "右ワイド"]
ZONES = [f"{t}{l}" for t in THIRDS for l in LANES]
pct, med, lane5, lane_rank = Q12.pct, Q12.med, Q12.lane5, Q12.lane_rank


def zone(lx, ay, halfL): return FM.third_of(ay, halfL) + lane5(lx)
def band(lx): return ["中央", "ハーフスペース", "ワイド"][lane_rank(lx)]


def pass_rows(M, diag):
    rows = []
    for e in M.events:
        if e["eventType"] not in FM.PASS_TYPES:
            continue
        if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
            diag["パス_再開フラグ除外"] += 1; continue
        team = e["team"]; other = "away" if team == "home" else "home"
        i = e["_i"]
        if M.in_sp(team, i):
            diag["パス_セットプレー除外区間"] += 1; continue
        s = M.s_of(team); per = M.frames[i]["per"]
        lx0, ay0 = M.conv(per, e["lat"], e["lon"]); lx0, ay0 = s * lx0, s * ay0
        r = dict(date=M.m["date"], opponent=M.m["opponent"], beleza=M.beleza,
                 side="ノジマ" if team == M.noj else "相手",
                 minute=round(M.frames[i]["dt"] / 240, 1), type=e["eventType"],
                 completed=e["eventType"] == 7,
                 passer_id=e["playerId"], receiver_id=e.get("receiverId"),
                 lx0=round(lx0, 2), ay0=round(ay0, 2),
                 third0=FM.third_of(ay0, M.halfL), lane0=lane5(lx0),
                 zone0=zone(lx0, ay0, M.halfL))
        if r["completed"]:
            ci = M.by_tick.get(e.get("completionTick"))
            if ci is None or ci < i or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
                diag["完了_受け手または完了フレーム不明"] += 1; rows.append(r); continue
            j = min(ci + 1, len(M.frames) - 1)
            if M.frames[j]["per"] != per:
                diag["完了_ピリオド跨ぎ"] += 1; rows.append(r); continue
            f = M.frames[j]; rp = f["pos"].get(e["receiverId"])
            if rp is None:
                diag["完了_受け手フレーム不在"] += 1; rows.append(r); continue
            lx1, ay1 = s * rp["lx"], s * rp["ay"]
            z1 = zone(lx1, ay1, M.halfL)
            own_n = opp_n = 0; nearest = None
            for p in f["pos"].values():
                if p["slot"] == FM.frame_gk_slot(p["team"]): continue
                if zone(s * p["lx"], s * p["ay"], M.halfL) == z1:
                    if p["team"] == team: own_n += 1
                    else: opp_n += 1
                if p["team"] == other:
                    d = math.hypot(p["lx"] - rp["lx"], p["ay"] - rp["ay"])
                    nearest = d if nearest is None else min(nearest, d)
            loss = None; final = False
            for k in range(j, M.frame_after(j, 10) + 1):
                if M.frames[k]["poss"] == other: loss = k; break
                if s * M.frames[k]["bay"] > M.halfL / 3: final = True
            t0, t1 = THIRDS.index(r["third0"]), THIRDS.index(FM.third_of(ay1, M.halfL))
            r.update(lx1=round(lx1, 2), ay1=round(ay1, 2),
                     third1=FM.third_of(ay1, M.halfL), lane1=lane5(lx1), zone1=z1,
                     pass_m=round(math.hypot(lx1 - lx0, ay1 - ay0), 2),
                     forward_m=round(ay1 - ay0, 2),
                     lane_move=("内側の帯へ" if lane_rank(lx1) < lane_rank(lx0)
                                else "外側の帯へ" if lane_rank(lx1) > lane_rank(lx0) else "同じ帯"),
                     third_move="前のサードへ" if t1 > t0 else "後ろのサードへ" if t1 < t0 else "同じサード",
                     same_zone=z1 == r["zone0"],
                     switch=(lx0 > 9.16 and lx1 < -9.16) or (lx0 < -9.16 and lx1 > 9.16),
                     zone_own_n=own_n, zone_opp_n=opp_n, zone_numdiff=own_n - opp_n,
                     numband=("+2以上" if own_n - opp_n >= 2
                              else "-2以下" if own_n - opp_n <= -2 else "-1〜+1"),
                     nearest_def_m=round(nearest, 2) if nearest is not None else None,
                     facing=Q12.facing3(M.facing_deg(per, rp["ang"], team)),
                     loss_10s=loss is not None, final_10s=final)
        rows.append(r)
    return rows


def dwell_samples(M):
    ball_i = [e["_i"] for e in M.events if e["eventType"] in FM.BALL_TYPES]
    out = []
    for i in range(0, len(M.frames), 4):          # 約1秒間隔
        f = M.frames[i]; team = f["poss"]
        if team not in ("home", "away") or M.in_sp(team, i): continue
        k = bisect.bisect_right(ball_i, i)
        if not k or (M.clock[i] - M.clock[ball_i[k - 1]]) / 4 > 5: continue
        if M.frames[ball_i[k - 1]]["per"] != f["per"]: continue
        s = M.s_of(team); z = zone(s * f["blx"], s * f["bay"], M.halfL)
        own = opp = 0
        for p in f["pos"].values():
            if p["slot"] == FM.frame_gk_slot(p["team"]): continue
            if zone(s * p["lx"], s * p["ay"], M.halfL) == z:
                if p["team"] == team: own += 1
                else: opp += 1
        out.append(dict(date=M.m["date"], beleza=M.beleza,
                        side="ノジマ" if team == M.noj else "相手",
                        zone=z, own_n=own, opp_n=opp))
    return out


def setpiece_after(M):
    out = []
    for team in ("home", "away"):
        s = M.s_of(team)
        for lo, hi, kind, e in M.sp[team]:
            f = M.frames[hi]
            out.append(dict(date=M.m["date"], beleza=M.beleza,
                            side="ノジマ" if team == M.noj else "相手", kind=kind,
                            minute=round(M.frames[lo]["dt"] / 240, 1),
                            duration_sec=round((M.clock[hi] - M.clock[lo]) / 4, 2),
                            end_zone=zone(s * f["blx"], s * f["bay"], M.halfL),
                            end_third=FM.third_of(s * f["bay"], M.halfL),
                            next_poss=(M.frames[hi + 1]["poss"] if hi + 1 < len(M.frames)
                                       and M.frames[hi + 1]["per"] == f["per"] else None),
                            team=team))
    return out


def rate(rs, metric):
    rs = [r for r in rs if r.get(metric) is not None]
    if not rs: return dict(n=0, k=0, pct=None)
    k = sum(bool(r[metric]) for r in rs)
    return dict(n=len(rs), k=k, pct=pct(k, len(rs)))


def compare(rows, name, filt, metric):
    """自軍・相手の同セル比較（門の機械判定つき。判定の最終判断は考察側）。"""
    def one(sub):
        a = rate([r for r in sub if r["side"] == "ノジマ" and filt(r)], metric)
        b = rate([r for r in sub if r["side"] == "相手" and filt(r)], metric)
        d = round(a["pct"] - b["pct"], 1) if a["pct"] is not None and b["pct"] is not None else None
        return dict(ノジマ=a, 相手=b, diff_pp=d)
    all_, nb = one(rows), one([r for r in rows if not r["beleza"]])
    gate = (all_["ノジマ"]["n"] >= 50 and all_["相手"]["n"] >= 50
            and all_["diff_pp"] is not None and abs(all_["diff_pp"]) >= 10
            and nb["diff_pp"] is not None and abs(nb["diff_pp"]) >= 5
            and (all_["diff_pp"] > 0) == (nb["diff_pp"] > 0))
    return dict(cell=name, metric=metric, all=all_, no_beleza=nb, gate_numeric=bool(gate))


def within(rows, name, filt_a, filt_b, metric="loss_10s"):
    out = dict(cell=name, metric=metric)
    for side in ("ノジマ", "相手"):
        for lab, sub in (("all", rows), ("no_beleza", [r for r in rows if not r["beleza"]])):
            a = rate([r for r in sub if r["side"] == side and filt_a(r)], metric)
            b = rate([r for r in sub if r["side"] == side and filt_b(r)], metric)
            out.setdefault(side, {})[lab] = dict(
                A=a, B=b, diff_pp=round(a["pct"] - b["pct"], 1)
                if a["pct"] is not None and b["pct"] is not None else None)
    return out


def main():
    id2name, rows, dwell, spa, matches = {}, [], [], [], []
    diag = collections.Counter()
    ms = sorted(B.collect_matches(), key=lambda m: m["date"] != "2029-10-24")
    for m in ms:
        M = Q12.Match(m, id2name)
        matches.append(dict(date=m["date"], opponent=m["opponent"], nojima=M.noj, beleza=M.beleza))
        rows += pass_rows(M, diag); dwell += dwell_samples(M); spa += setpiece_after(M)
        print(m["date"], len(rows), len(dwell), len(spa), flush=True)
    comp = [r for r in rows if r.get("zone1")]
    cells = []
    for z in ZONES:
        cells.append(compare(rows, f"Z1a 起点ゾーン完了率 {z}", lambda r, z=z: r["zone0"] == z, "completed"))
    for t in THIRDS:
        for mv in ("内側の帯へ", "同じ帯", "外側の帯へ"):
            cells.append(compare(comp, f"Z1b {t}起点・{mv} 喪失10秒",
                                 lambda r, t=t, mv=mv: r["third0"] == t and r["lane_move"] == mv, "loss_10s"))
        for mv in ("前のサードへ", "同じサード", "後ろのサードへ"):
            cells.append(compare(comp, f"Z1c {t}起点・{mv} 喪失10秒",
                                 lambda r, t=t, mv=mv: r["third0"] == t and r["third_move"] == mv, "loss_10s"))
        cells.append(compare(comp, f"Z1d {t}起点・同じゾーン内 割合",
                             lambda r, t=t: r["third0"] == t, "same_zone"))
        for nb_ in ("+2以上", "-1〜+1", "-2以下"):
            cells.append(compare(comp, f"Z2 遷移先{t}・ゾーン人数差{nb_} 喪失10秒",
                                 lambda r, t=t, n=nb_: r["third1"] == t and r["numband"] == n, "loss_10s"))
    for a, b_ in (("自陣サード", "ミドルサード"), ("ミドルサード", "自陣サード"),
                  ("ファイナルサード", "ミドルサード")):
        for bd in ("中央", "ハーフスペース", "ワイド"):
            cells.append(compare(comp, f"Z3 {a}→{b_}・遷移先{bd} 喪失10秒",
                                 lambda r, a=a, b=b_, bd=bd: r["third0"] == a and r["third1"] == b_
                                 and band(r["lx1"]) == bd, "loss_10s"))
    for metric in ("loss_10s", "final_10s"):
        cells.append(compare(comp, f"Z3d 中央を横切る（自陣・ミドル起点） {metric}",
                             lambda r: r["switch"] and r["third0"] != "ファイナルサード", metric))
    w = []
    for t in THIRDS:
        w.append(within(comp, f"{t}起点 内側の帯へ(A) 対 外側の帯へ(B)",
                        lambda r, t=t: r["third0"] == t and r["lane_move"] == "内側の帯へ",
                        lambda r, t=t: r["third0"] == t and r["lane_move"] == "外側の帯へ"))
        w.append(within(comp, f"遷移先{t} 人数差+2以上(A) 対 -2以下(B)",
                        lambda r, t=t: r["third1"] == t and r["numband"] == "+2以上",
                        lambda r, t=t: r["third1"] == t and r["numband"] == "-2以下"))
        w.append(within(comp, f"{t}起点 後ろのサードへ(A) 対 同じサード(B)",
                        lambda r, t=t: r["third0"] == t and r["third_move"] == "後ろのサードへ",
                        lambda r, t=t: r["third0"] == t and r["third_move"] == "同じサード"))
    w.append(within(comp, "自陣・ミドル起点 中央を横切る(A) 対 横切らない(B) 喪失",
                    lambda r: r["switch"] and r["third0"] != "ファイナルサード",
                    lambda r: not r["switch"] and r["third0"] != "ファイナルサード"))
    w.append(within(comp, "自陣・ミドル起点 中央を横切る(A) 対 横切らない(B) 到達",
                    lambda r: r["switch"] and r["third0"] != "ファイナルサード",
                    lambda r: not r["switch"] and r["third0"] != "ファイナルサード", "final_10s"))
    matrix = {side: {z0: dict(collections.Counter(r["zone1"] for r in comp
                                                  if r["side"] == side and r["zone0"] == z0))
                     for z0 in ZONES} for side in ("ノジマ", "相手")}
    dwell_t = {}
    for side in ("ノジマ", "相手"):
        sub = [d for d in dwell if d["side"] == side]
        dwell_t[side] = dict(samples=len(sub), zones={z: dict(
            n=len(zs := [d for d in sub if d["zone"] == z]),
            share_pct=pct(len(zs), len(sub)),
            own_mean=round(st.mean([d["own_n"] for d in zs]), 2) if zs else None,
            opp_mean=round(st.mean([d["opp_n"] for d in zs]), 2) if zs else None) for z in ZONES})
    spa_t = {}
    for side in ("ノジマ", "相手"):
        for kind in ("コーナー", "FK"):
            sub = [r for r in spa if r["side"] == side and r["kind"] == kind]
            spa_t[f"{side}{kind}"] = dict(
                n=len(sub), duration_med_sec=med([r["duration_sec"] for r in sub]),
                end_third=dict(collections.Counter(r["end_third"] for r in sub)),
                end_zone=dict(collections.Counter(r["end_zone"] for r in sub).most_common()))
    diag_out = dict(diag)
    diag_out.update(
        パス試み_ノジマ=sum(r["side"] == "ノジマ" for r in rows),
        パス試み_相手=sum(r["side"] == "相手" for r in rows),
        完了で遷移先あり_ノジマ=sum(r["side"] == "ノジマ" for r in comp),
        完了で遷移先あり_相手=sum(r["side"] == "相手" for r in comp),
        比較セル数=len(cells), チーム内対照数=len(w),
        門の数字を通ったセル=sum(c["gate_numeric"] for c in cells),
        滞留サンプル=len(dwell), セットプレー後=len(spa))
    out = dict(matches=sorted(matches, key=lambda x: x["date"]), diag=diag_out,
               cells=cells, within=w, matrix=matrix, dwell=dwell_t,
               setpiece_after_table=spa_t, posthoc=posthoc(comp),
               passes=rows, setpiece_after=spa)
    (BASE / "night-zone-scan-2026-12-11.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(diag_out, ensure_ascii=False, indent=1))
    print("\n--- 全比較セル（差の絶対値順） ---")
    for c in sorted(cells, key=lambda c: -abs(c["all"]["diff_pp"] or 0)):
        a, b_ = c["all"]["ノジマ"], c["all"]["相手"]
        print(f"{'門○' if c['gate_numeric'] else '    '} {c['cell']}: ノジマ {a['k']}/{a['n']}={a['pct']}% "
              f"相手 {b_['k']}/{b_['n']}={b_['pct']}% 差{c['all']['diff_pp']} "
              f"ベレーザ除外差{c['no_beleza']['diff_pp']} (n={c['no_beleza']['ノジマ']['n']}/{c['no_beleza']['相手']['n']})")
    print("\n--- チーム内対照 ---")
    for x in w:
        print(x["cell"], x["metric"],
              {s: (x[s]["all"]["A"], x[s]["all"]["B"], x[s]["all"]["diff_pp"],
                   "除外差", x[s]["no_beleza"]["diff_pp"]) for s in ("ノジマ", "相手")})
    print("\n滞留", json.dumps(dwell_t, ensure_ascii=False))
    print("\nセットプレー後", json.dumps(spa_t, ensure_ascii=False))
    print("\n事後点検", json.dumps(out["posthoc"], ensure_ascii=False, indent=1))
    make_figure(cells)


def summ(rs):
    return dict(n=len(rs), loss_10s=rate(rs, "loss_10s"), final_10s=rate(rs, "final_10s"),
                ay0_med=med([r["ay0"] for r in rs]), ay1_med=med([r["ay1"] for r in rs]),
                pass_m_med=med([r["pass_m"] for r in rs]),
                forward_m_med=med([r["forward_m"] for r in rs]),
                nearest_med=med([r["nearest_def_m"] for r in rs]),
                third1=dict(collections.Counter(r["third1"] for r in rs)),
                facing=dict(collections.Counter(r["facing"] for r in rs)))


def posthoc(comp):
    """主集計を見た後の自己点検（事後と明記。門の判定には使わず縮み具合を見る）。"""
    out = {}
    own = [r for r in comp if r["third0"] == "自陣サード"]
    out["自陣サード起点_側別"] = {s: summ([r for r in own if r["side"] == s]) for s in ("ノジマ", "相手")}
    out["自陣サード起点_遷移先縦位置帯別"] = {
        lab: {s: rate([r for r in own if r["side"] == s and f(r)], "loss_10s") for s in ("ノジマ", "相手")}
        for lab, f in (("遷移先ay -33m未満", lambda r: r["ay1"] < -33),
                       ("-33〜-16.8m", lambda r: -33 <= r["ay1"] < -16.78),
                       ("-16.8m以上（ミドル以上）", lambda r: r["ay1"] >= -16.78))}
    out["自陣サード起点_最寄り相手帯別"] = {
        lab: {s: rate([r for r in own if r["side"] == s and f(r)], "loss_10s") for s in ("ノジマ", "相手")}
        for lab, f in (("6m以内", lambda r: (r["nearest_def_m"] or 99) <= 6),
                       ("6m超", lambda r: (r["nearest_def_m"] or 99) > 6))}
    out["自陣サード起点_試合別喪失"] = {
        d: {s: rate([r for r in own if r["side"] == s and r["date"] == d], "loss_10s")
            for s in ("ノジマ", "相手")} for d in sorted({r["date"] for r in own})}
    out["自陣サード起点_左右別"] = {
        lab: {s: rate([r for r in own if r["side"] == s and f(r)], "loss_10s") for s in ("ノジマ", "相手")}
        for lab, f in (("左", lambda r: r["lx0"] > 9.16), ("中央", lambda r: abs(r["lx0"]) <= 9.16),
                       ("右", lambda r: r["lx0"] < -9.16))}
    sw = [r for r in comp if r["switch"] and r["third0"] != "ファイナルサード"]
    out["中央を横切る_側別"] = {s: summ([r for r in sw if r["side"] == s]) for s in ("ノジマ", "相手")}
    out["中央を横切る_起点サード別到達"] = {
        t: {s: rate([r for r in sw if r["side"] == s and r["third0"] == t], "final_10s")
            for s in ("ノジマ", "相手")} for t in THIRDS[:2]}
    out["中央を横切る_遷移先がファイナルでない分のみ到達"] = {
        s: rate([r for r in sw if r["side"] == s and r["third1"] != "ファイナルサード"], "final_10s")
        for s in ("ノジマ", "相手")}
    out["中央を横切る_方向別"] = {
        lab: {s: summ([r for r in sw if r["side"] == s and f(r)]) for s in ("ノジマ", "相手")}
        for lab, f in (("左から右へ", lambda r: r["lx0"] > 9.16), ("右から左へ", lambda r: r["lx0"] < -9.16))}
    out["中央を横切らない_同じ起点サード構成の参考"] = {
        t: {s: rate([r for r in comp if r["side"] == s and not r["switch"] and r["third0"] == t], "final_10s")
            for s in ("ノジマ", "相手")} for t in THIRDS[:2]}
    out["全体の水準"] = {s: dict(完了パス=len([r for r in comp if r["side"] == s]),
                                喪失10秒=rate([r for r in comp if r["side"] == s], "loss_10s"))
                        for s in ("ノジマ", "相手")}
    return out


def make_figure(cells):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager, colors as mcolors
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p); plt.rcParams["font.family"] = "Noto Sans CJK JP"
    # 左右検算: Q-012明細の既知選手
    rec = json.loads((BASE / "night-phenomena-scan-2026-12-11.json").read_text())["receptions"]
    lx_by = {}
    for name in {r["receiver"] for r in rec if r["receiver"]}:
        xs = [r["lx"] for r in rec if r["receiver"] == name]
        if len(xs) >= 50: lx_by[name] = st.mean(xs)
    print("左右検算", PITCH.check_known_sides(lx_by),
          {k: round(v, 1) for k, v in lx_by.items() if "Kitahara" in k or "Shimabukuro" in k})
    zcells = {c["cell"].split()[-1]: c for c in cells if c["cell"].startswith("Z1a")}
    lane_x = {"左ワイド": (20.16, 34.31), "左ハーフスペース": (9.16, 20.16), "中央": (-9.16, 9.16),
              "右ハーフスペース": (-20.16, -9.16), "右ワイド": (-34.31, -20.16)}
    third_y = {"自陣サード": (-50.33, -16.78), "ミドルサード": (-16.78, 16.78),
               "ファイナルサード": (16.78, 50.33)}
    fig, axes = plt.subplots(1, 2, figsize=(12, 7.5))
    for ax, mode in zip(axes, ("rate", "diff")):
        for t in THIRDS:
            for l in LANES:
                c = zcells[f"{t}{l}"]; a = c["all"]["ノジマ"]; d = c["all"]["diff_pp"]
                (x0, x1), (y0, y1) = lane_x[l], third_y[t]
                X0, Y0 = PITCH.to_matplotlib_vertical(x1, y0)   # lx反転で左を画面左へ
                X1, Y1 = PITCH.to_matplotlib_vertical(x0, y1)
                v = a["pct"] if mode == "rate" else d
                cmap = plt.get_cmap("YlGnBu" if mode == "rate" else "RdBu")
                norm = mcolors.Normalize(60, 95) if mode == "rate" else mcolors.Normalize(-15, 15)
                ax.add_patch(plt.Rectangle((X0, Y0), X1 - X0, Y1 - Y0,
                                           facecolor=cmap(norm(v)) if v is not None else "#eee",
                                           edgecolor="white", lw=1.5))
                txt = (f"{a['pct']}%\n{a['k']}/{a['n']}本" if mode == "rate"
                       else f"{d:+.1f}\n相手{c['all']['相手']['n']}本")
                ax.text((X0 + X1) / 2, (Y0 + Y1) / 2, txt, ha="center", va="center", fontsize=8.5,
                         color="white" if mode == "rate" else "black")
        ax.set_xlim(-38, 38); ax.set_ylim(-56, 58); ax.set_aspect("equal")
        ax.set_xlabel("画面左=ノジマの左 ／ 画面右=右"); ax.set_ylabel("縦位置 m（攻撃↑）")
    axes[0].set_title("ノジマ: 起点ゾーン別のパス完了率\nオープンプレー・クロス除く（9試合）", fontsize=11)
    axes[1].set_title("完了率の差（ノジマ−相手、ポイント）\n同じゾーンの相手パスが鏡像。門は±10", fontsize=11)
    fig.tight_layout()
    fig.savefig(BASE / "night-zone-scan-2026-12-11.png", dpi=160)


if __name__ == "__main__":
    main()
