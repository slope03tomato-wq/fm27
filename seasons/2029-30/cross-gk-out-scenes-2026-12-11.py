#!/usr/bin/env python3
"""Q-088 GK+外クロス場面記録（2026-12-11夜）。

母数は Q-086 completed-cross-conditions-2026-12-11.json のノジマ分174本
（Q-084オープンプレークロス、行き先 GK24・外18・完了31本ほか。判定は
動かさず、tick・種別・蹴り手・次イベントを生フレームで照合する）。

場面の選び方（映像を見る前に機械的に固定。見栄えで選ばない）:
  1 GK・入口15秒超: GK24本中入口から15秒超9本の中で、深さ・弾道最高点・
    距離・入口からの秒数の4量が中央値に最も近い本
    （各量を四分位範囲で割った距離の最小）
  2 GK・入口15秒以内: GK24本中15秒以内14本（入口秒数欠け1本は対象外）で同じ4量
  3 外・ローボール: 外18本中ローボール12本で同じ4量
  4 対照・完了: 完了31本で同じ4量
Q-086の読み（GKは時間が経った球、外は低くて長い球、完了は事前条件で
分かれない）が絵と合うかの検算用で、4場面は率の証拠ではない。
「GK」はQ-084の行き先分類（次のボールイベントが相手GK）であって、
GKが収めた瞬間の記録そのものではない。「外」は種別16。着地／完了付近は飛行秒数後のフレーム
（外のcompletionTickは再開側まで飛ぶ例があったため使わない）。
保持表示には遅れがある（Q-066）。決定C維持、介入の見返りは未測定。

フォーマットは press-scenes-2026-12-11.py の再生基盤を踏襲（全面ピッチ・
全22人・×1.0・90分制・左右機械検算）。各場面は蹴る5秒前〜次イベント
（外は着地4秒後）の3秒後まで。GK場面はGKが持つ時間も含むため長い。

出力: cross-gk-out-scenes-2026-12-11.html / -check.png。検算メモ.mdは手書き。
再実行: python3 cross-gk-out-scenes-2026-12-11.py
"""
import collections, importlib.util, json, math, pathlib, re, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("PS", BASE / "press-scenes-2026-12-11.py")
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
S, T12, NAME, SHORT, B, FM, RS = PS.S, PS.T12, PS.NAME, PS.SHORT, PS.B, PS.FM, PS.RS
STEM = "cross-gk-out-scenes-2026-12-11"
Q086 = json.loads((BASE / "completed-cross-conditions-2026-12-11.json").read_text(encoding="utf-8"))
pname, clock = PS.pname, PS.clock


def val(r, k):
    return r["depth_m"] if k == "depth_m" else r["t20d"][k]


def pick():
    rows = [r for r in Q086["rows"] if r["side"] == "ノジマ"]
    assert len(rows) == 174
    gk = [r for r in rows if r["destination"] == "GK"]
    out_ = [r for r in rows if r["destination"] == "外"]
    comp = [r for r in rows if r["destination"] == "完了"]
    g1 = [r for r in gk if (r["t20d"]["ft_sec"] or 0) > 15]
    g2 = [r for r in gk if r["t20d"]["ft_sec"] is not None and r["t20d"]["ft_sec"] <= 15]
    g3 = [r for r in out_ if r["t20d"]["height_class"] == "ローボール"]
    assert (len(gk), len(out_), len(comp), len(g1), len(g2), len(g3)) == (24, 18, 31, 9, 14, 12)
    ks = ["depth_m", "height_m", "dist_m", "ft_sec"]

    def best(rs):
        med = {k: st.median([val(r, k) for r in rs]) for k in ks}; iqr = {}
        for k in ks:
            q = st.quantiles([val(r, k) for r in rs], n=4); iqr[k] = q[2] - q[0] or 1
        return min(rs, key=lambda r: math.sqrt(
            sum(((val(r, k) - med[k]) / iqr[k]) ** 2 for k in ks))), med
    out = []
    for label, rs, desc in [
            ("GK・入口から15秒超", g1, "GK24本中入口15秒超9本"),
            ("GK・入口から15秒以内", g2, "GK24本中15秒以内14本（欠け1本対象外）"),
            ("外・ローボール", g3, "外18本中ローボール12本"),
            ("対照・完了", comp, "完了31本")]:
        r, med = best(rs)
        why = (f"{desc}の中央値（深さ{med['depth_m']:.1f}m・最高点{med['height_m']:.2f}m・"
               f"距離{med['dist_m']:.1f}m・入口から{med['ft_sec']:.1f}秒）に最も近い本")
        out.append((label, r, why))
    assert len({(r["date"], r["tick"]) for _, r, _ in out}) == 4
    return out


def build_scenes(picked):
    matches = {m["date"]: m for m in B.collect_matches()}; out = []
    for date in sorted({r["date"] for _, r, _ in picked}):
        m = matches[date]; M = S.Match(m, {})
        raw, _ = B.parse(m["path"])
        zmap = {f["tick"]: f["ballZ"] / 100 for f in raw}
        acc = collections.defaultdict(list)
        for f in M.frames[::20]:
            for pid in (T12.KITAHARA, RS.SHIMA):
                if pid in f["pos"]:
                    acc[pid].append(f["pos"][pid]["lx"])
        assert st.mean(acc[T12.KITAHARA]) > 0 and st.mean(acc[RS.SHIMA]) < 0, date
        opp = "away" if M.noj == "home" else "home"
        for num, (label, r, why) in enumerate(picked, 1):
            if r["date"] != date:
                continue
            e = next(x for x in M.events if x["tick"] == r["tick"]
                     and x["eventType"] == r["type"] and x["playerId"] == r["kicker_id"])
            i, per, t = e["_i"], M.frames[e["_i"]]["per"], r["t20d"]
            # 外のcompletionTickは再開側まで飛ぶ例があるため、着地は飛行秒数で統一
            j = M.frame_after(i, t["flight_sec"])
            nxt = None
            if r.get("next_tick") is not None:
                nxt = next((x for x in M.events if x["tick"] == r["next_tick"]
                            and x["eventType"] == r["next_type"]), None)
                assert nxt is not None, (date, num, "次イベント不一致")
            mark = nxt["_i"] if nxt else M.frame_after(j, 4)
            a = M.frame_before(i, 5)
            b = min(M.frame_after(mark, 3), len(M.frames) - 1)
            if M.frames[b]["per"] != per:
                b = mark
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
            assert all(len(f["players"]) == 22 for f in frames)
            kick_f, land_f = M.frames[i], M.frames[j]
            if r["destination"] == "GK":
                hl_id = next(pid for pid, p in land_f["pos"].items()
                             if p["team"] == opp and p["slot"] == FM.frame_gk_slot(opp))
            elif r["destination"] == "完了" and r["receiver_id"] in land_f["pos"]:
                hl_id = r["receiver_id"]
            else:
                hl_id = r["kicker_id"]
            rp = land_f["pos"][hl_id]
            # 着地付近でボールに近い選手（記述用）
            near = sorted((math.hypot(p["lx"] - land_f["blx"], p["ay"] - land_f["bay"]), pid, p["team"])
                          for pid, p in land_f["pos"].items())[:5]
            evs = [dict(sec=round((M.clock[x["_i"]] - M.clock[i]) / 4, 1),
                        type=PS.EV.get(x["eventType"], f"種別{x['eventType']}"),
                        raw_type=x["eventType"],
                        side="ノジマ" if x["team"] == M.noj else "相手",
                        who=pname(x["playerId"]), flags=x["flags"])
                   for x in M.events_in(i, b) if x["eventType"] in FM.BALL_TYPES]
            _np = re.sub(r"名前未確認\(id\d+\)", "名前未確認", r.get("next_player") or "")
            nxt_txt = (f"次は{r['next_sec']}秒後に{r['next_side']}{_np}"
                       f"（種別{r['next_type']}）" if nxt else "30秒内の次イベントなし")
            verdict = (f"集計判定: 行き先={r['destination']}（種別{r['type']}）・"
                       f"入口から{t['ft_sec']}秒・{t['height_class']}・エリア内 味方{t['own_box_n']}対相手{t['opp_box_n']}人・"
                       f"{nxt_txt}・10秒内自軍シュート{r['shots10_own']}本／スコアは{t['score']}")
            out.append(dict(
                num=num, label=label, why=why, date=date, short=SHORT[date],
                opponent=r["opponent"], nojima_side=M.noj, clock=clock(kick_f["dt"]),
                kick_dt=kick_f["dt"], recv_dt=land_f["dt"], mark_dt=M.frames[mark]["dt"],
                mark_label=("次のボールイベント" if nxt else "着地から4秒後"),
                line=round(M.halfL / 3, 3), line_label="ファイナルサードの境",
                halfL=round(M.halfL, 3), halfW=34.3125, recv_slot=rp["slot"],
                recv_name=("相手GK（名前未確認）" if pname(hl_id).startswith("名前未確認") else pname(hl_id)), passer_name=pname(r["kicker_id"]),
                verdict=verdict,
                row=dict(destination=r["destination"], type=r["type"], lane0=r["lane0"],
                         depth_m=r["depth_m"], goal_angle_deg=r["goal_angle_deg"],
                         height_m=t["height_m"], height_class=t["height_class"],
                         dist_m=t["dist_m"], forward_m=t["forward_m"],
                         end_depth_m=t["end_depth_m"], end_in_box=t["end_in_box"],
                         ft_sec=t["ft_sec"], flight_sec=t["flight_sec"],
                         own_box_n=t["own_box_n"], opp_box_n=t["opp_box_n"],
                         kicker_pressure_m=t["kicker_pressure_m"],
                         kick_pocket=t["kick_pocket"], line_h_m=t["line_h_m"],
                         next_sec=r.get("next_sec"), next_player=r.get("next_player"),
                         next_type=r.get("next_type"), shots10_own=r["shots10_own"],
                         completion_tick=e.get("completionTick")),
                ball_kick=[round(kick_f["blx"], 1), round(kick_f["bay"], 1)],
                row_kick=[r["lx0"], r["ay0"]],
                ball_land=[round(land_f["blx"], 1), round(land_f["bay"], 1),
                           round(zmap.get(land_f["tick"], 0), 2)],
                near_land=[[pname(pid), "ノジマ" if tm == M.noj else "相手", round(d, 1)]
                           for d, pid, tm in near],
                poss_kick=kick_f["poss"], poss_land=land_f["poss"],
                poss_mark=M.frames[mark]["poss"], events=evs,
                unknown=any(not p["real"] for p in frames[0]["players"] if p["team"] != M.noj),
                frames=frames))
        print(date, "frames done", flush=True)
    return sorted(out, key=lambda s: s["num"])


def template():
    t = PS.TEMPLATE
    t = t.replace("プレス4場面 — 自陣起点パスの10秒以内喪失（Q-051目視検算）",
                  "GK+外クロス4場面 — こぼれの余地なく終わる形（Q-088目視検算）")
    t = t.replace("プレス4場面 — 自陣サード起点の完了パスが10秒以内に失われる／失われない絵",
                  "GK+外クロス4場面 — 時間が経ったGK行き・低くて長い外・完了の対照")
    t = t.replace("蹴った瞬間へ", "クロスへ").replace("'蹴った瞬間'", "'クロスのイベント時刻'")
    t = t.replace("受領へ", "着地へ").replace("喪失／10秒後へ", "次イベントへ")
    t = re.sub(r"<p>fmlens実測再生.*?</p>", """<p>fmlens実測再生（Q-086「完了31本は事前条件で
分かれないが、失敗の形は分かれる。GK24本は入口から中央値14.25秒、外18本は最高点中央値0.46m・
距離45.55m」の目視検算。判定は動かしていない）。ノジマが画面右へ攻める向きに統一し、画面下＝
ノジマ右です（生成時に左右を機械検算）。金の破線＝ファイナルサードの境。「GK」は次のボール
イベントが相手GKという行き先分類で、収めた瞬間の記録そのものではありません。GK場面はGKが
持つ時間まで含むため長く、その長さ自体が「こぼれの余地なく終わる」絵の一部です。保持表示には
遅れがあります（Q-066）。リアルタイム×1.0、静止区間スキップOFF、90分制、蹴る5秒前から。
実背番号が未確認の相手選手は布陣順番号です。選び方と目視結果は
cross-gk-out-scenes-2026-12-11.md。</p>""", t, flags=re.S)
    t = t.replace("パス ${s.clock}", "クロス ${s.clock}")
    t = re.sub(r"x\.fillText\(`起点:.*?24,72\);",
               "x.fillText(`蹴った所: ${r.lane0} 深さ${r.depth_m}m 角度${r.goal_angle_deg}度　距離${r.dist_m}m 最高点${r.height_m}m（${r.height_class}）飛行${r.flight_sec}秒　入口から${r.ft_sec}秒　${s.passer_name}→${s.recv_name}`,24,72);",
               t, flags=re.S)
    t = t.replace("'受領から +':'受領まで '", "'着地から +':'着地まで '")
    t = t.replace("[s.recv_dt,'受領']", "[s.recv_dt,'着地／完了付近']")
    assert "Q-051" not in t and "起点:" not in t and "10秒以内喪失" not in t
    return t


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
        d.text((16, y0), f"{s['num']}/4 {s['label']}｜{s['date']} {s['short']}戦 クロス{s['clock']}　"
                         f"深さ{r['depth_m']}m 距離{r['dist_m']}m 最高点{r['height_m']}m 飛行{r['flight_sec']}秒 "
                         f"{s['passer_name']}→{s['recv_name']}",
               font=F["t"], fill=(255, 255, 255))
        d.text((16, y0 + 30), s["verdict"] + "　（破線＝ファイナルサードの境、下＝ノジマ右）",
               font=F["s"], fill=(255, 224, 150))
        cols = [(s["kick_dt"], "クロスのイベント時刻"), (s["recv_dt"], "着地／完了付近"),
                (s["mark_dt"], s["mark_label"])]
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
    scenes = build_scenes(pick())
    (BASE / f"{STEM}.html").write_text(
        template().replace("__DATA__", json.dumps(scenes, ensure_ascii=False)), encoding="utf-8")
    check_png(scenes)
    for s in scenes:
        print("\n", s["num"], s["label"], s["date"], s["short"], s["clock"],
              s["passer_name"], "->", s["recv_name"], "poss", s["poss_kick"],
              s["poss_land"], s["poss_mark"], "noj", s["nojima_side"],
              "frames", len(s["frames"]), "sec", (s["frames"][-1]["dt"] - s["frames"][0]["dt"]) / 4)
        print("  why:", s["why"]); print(" ", s["verdict"])
        print("  row:", json.dumps(s["row"], ensure_ascii=False))
        print("  ball kick", s["ball_kick"], "row", s["row_kick"], "land", s["ball_land"],
              "near_land", json.dumps(s["near_land"], ensure_ascii=False))
        print("  events:", json.dumps(s["events"], ensure_ascii=False))
