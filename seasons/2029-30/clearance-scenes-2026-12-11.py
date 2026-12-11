#!/usr/bin/env python3
"""Q-077 生フレーム再生5: クリア回収場面（2026-12-11夜）。

母数は Q-068 cb-recovery-possessions-2026-12-11.json のノジマ回収101本
（相手の自陣サード発オープンプレーのクリア等176本中、蹴った後の最初の
ボールイベントがノジマだった分。Q-064と tick で結合し、蹴った選手・
回収イベント・保持局面の区間が一致することを assert。判定は動かさない）。

場面の選び方（映像を見る前に機械的に固定。見栄えで選ばない）:
  1 浅い・シュートあり: 相手自陣サード落下16本中オープンプレーの
    シュートがあった6本の中で、落下縦位置・局面の長さ・最大イベント
    縦位置の3量が中央値に最も近い本（各量を四分位範囲で割った距離の最小）
  2 浅い・シュートなし: 同じ16本中シュートなし10本の中で同じ3量
  3 ミドル・ファイナル到達: ミドルサード落下78本中ファイナルサードの
    イベントまで届いた43本（シュート0本）の中で同じ3量
  4 ミドル・到達せず: 届かなかった35本のうち表示局面とクリア等以外のイベントのある30本の中で
    同じ3量（表示局面なし4本と回収がクリア等だけで終わった1本は3量が揃わないため選定対象外と明記）
代表場面は判定と絵の一致を見るためのもので、率の証拠ではない。
「回収」は次のボールイベントの開始であって、ボールを最初に触った瞬間
そのものではない（Q-064の定義のまま）。保持表示には遅れがある（Q-066）。

フォーマットは press-scenes-2026-12-11.py の再生基盤・テンプレートを踏襲:
全面ピッチ実寸・全22人・小アイコン番号・大きい黄色ボール・線形補間・
×1.0・90分制・攻撃方向と左右ラベル。座標はFORMAT.md第9節18項
（lx+=ノジマ左=画面上、ay+=ノジマ攻撃=画面右。相手自陣は画面右側）。
各場面は蹴る3秒前〜保持局面の終わり3秒後（局面の長さで場面ごとに違う）。
静止区間スキップOFF。配置の数字（ボールよりゴール側の相手人数等）は
記述用の補助で判定には使わない。

出力: clearance-scenes-2026-12-11.html（単体再生4場面）／
      clearance-scenes-2026-12-11-check.png（クリア等のイベント時刻・回収・
      シュート／最後の球の静止画）
検算メモ .md は目視結果を含むため手書き。
再実行: python3 clearance-scenes-2026-12-11.py
"""
import importlib.util, json, math, pathlib, re, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
_spec = importlib.util.spec_from_file_location("PS", BASE / "press-scenes-2026-12-11.py")
PS = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PS)
S, T12, NAME, SHORT, B, FM, RS = PS.S, PS.T12, PS.NAME, PS.SHORT, PS.B, PS.FM, PS.RS
STEM = "clearance-scenes-2026-12-11"
Q068 = json.loads((BASE / "cb-recovery-possessions-2026-12-11.json").read_text(encoding="utf-8"))
Q064 = json.loads((BASE / "clearance-recovery-2026-12-11.json").read_text(encoding="utf-8"))
RESTART = FM.THROW_BIT | FM.FK_BIT | 32 | FM.CORNER_BIT
pname, clock = PS.pname, PS.clock


def pick():
    rows = [r for r in Q068["rows"] if r["cohort"] == "ノジマ回収"]
    assert len(rows) == 101
    sh = [r for r in rows if r["land_third_kicker"] == "自陣サード"]
    mi = [r for r in rows if r["land_third_kicker"] == "ミドルサード"]
    g1 = [r for r in sh if r["shots_open"] > 0]
    g2 = [r for r in sh if r["shots_open"] == 0]
    g3 = [r for r in mi if r["reached_final"]]
    g4all = [r for r in mi if not r["reached_final"]]
    g4 = [r for r in g4all if r["seq"] is not None and r["max_event_ay"] is not None]
    assert (len(sh), len(mi), len(g1), len(g2), len(g3), len(g4all), len(g4)) == \
        (16, 78, 6, 10, 43, 35, 30), (len(sh), len(mi), len(g1), len(g2), len(g3), len(g4all), len(g4))
    assert all(r["shots_open"] == 0 for r in mi)
    ks = ["land_ay_recoverer", "duration_sec", "max_event_ay"]

    def best(rs):
        med = {k: st.median([r[k] for r in rs]) for k in ks}; iqr = {}
        for k in ks:
            q = st.quantiles([r[k] for r in rs], n=4); iqr[k] = q[2] - q[0] or 1
        return min(rs, key=lambda r: math.sqrt(
            sum(((r[k] - med[k]) / iqr[k]) ** 2 for k in ks))), med
    out = []
    for label, rs, desc in [
            ("浅いクリア・シュートまで行く", g1,
             "相手自陣サード落下16本中オープンプレーのシュートがあった6本"),
            ("浅いクリア・シュートなし", g2, "同じ16本中シュートなし10本"),
            ("ミドル落下・ファイナルまで届いて止まる", g3,
             "ミドルサード落下78本中ファイナルサードのイベントまで届いた43本（シュート0本）"),
            ("ミドル落下・ファイナルに届かない", g4,
             "届かなかった35本のうち3量の揃う30本（表示局面なし4本・クリア等のみ1本は選定対象外）")]:
        r, med = best(rs)
        why = (f"{desc}の中央値（落下縦{med['land_ay_recoverer']:+.1f}m・局面"
               f"{med['duration_sec']:.1f}秒・最大イベント縦{med['max_event_ay']:+.1f}m）に最も近い本")
        out.append((label, r, why))
    assert len({(r["date"], r["tick"]) for _, r, _ in out}) == 4
    return out


def shape(M, f):
    """回収時点の配置の記述数字（判定には使わない）。ayはノジマ基準。"""
    opp = "away" if M.noj == "home" else "home"
    def fp(team):
        return [(pid, p) for pid, p in f["pos"].items()
                if p["team"] == team and p["slot"] != FM.frame_gk_slot(team)]
    near = sorted((math.hypot(p["lx"] - f["blx"], p["ay"] - f["bay"]), pid)
                  for pid, p in fp(opp))
    return dict(ball=[round(f["blx"], 1), round(f["bay"], 1)], poss=f["poss"],
                opp_goal_side=sum(p["ay"] > f["bay"] for _, p in fp(opp)),
                noj_goal_side=sum(p["ay"] > f["bay"] for _, p in fp(M.noj)),
                opp_line_ay=round(max(p["ay"] for _, p in fp(opp)), 1),
                nearest_opp=[[pname(pid), round(d, 1)] for d, pid in near[:3]],
                nojima=PS.shape(M, f))


def build_scenes(picked):
    q064 = {(r["date"], r["tick"]): r for r in Q064["rows"] if r["main"] and r["side"] == "相手"}
    matches = {m["date"]: m for m in B.collect_matches()}; out = []
    for date in sorted({r["date"] for _, r, _ in picked}):
        m = matches[date]; M = S.Match(m, {})
        raw, _ = B.parse(m["path"])
        zmap = {f["tick"]: f["ballZ"] / 100 for f in raw}
        import collections
        acc = collections.defaultdict(list)   # 左右の機械検算（第9節18項）
        for f in M.frames[::20]:
            for pid in (T12.KITAHARA, RS.SHIMA):
                if pid in f["pos"]:
                    acc[pid].append(f["pos"][pid]["lx"])
        assert st.mean(acc[T12.KITAHARA]) > 0 and st.mean(acc[RS.SHIMA]) < 0, date
        for num, (label, r, why) in enumerate(picked, 1):
            if r["date"] != date:
                continue
            c = q064[(date, r["tick"])]
            e = next(x for x in M.events if x["tick"] == r["tick"]
                     and x["eventType"] == FM.CLEAR_TYPE and x["playerId"] == c["kicker_id"])
            i = e["_i"]; per = M.frames[i]["per"]
            nxt = next(x for x in M.events_in(i, M.frame_after(i, 30))
                       if x["tick"] > e["tick"] and x["eventType"] in FM.BALL_TYPES
                       and M.frames[x["_i"]]["per"] == per)
            assert nxt["playerId"] == c["next_player_id"] and nxt["team"] == M.noj
            j, (sa, sb) = nxt["_i"], r["seq"]
            own = [x for x in M.events_in(j, sb)
                   if x["team"] == M.noj and x["eventType"] in FM.BALL_TYPES]
            shots = [x for x in own if x["eventType"] in FM.SHOT_TYPES
                     and not (x["flags"] & RESTART) and not M.in_sp(M.noj, x["_i"])]
            assert len(shots) == r["shots_open"], (date, num, len(shots), r["shots_open"])
            mark_ev = shots[0] if shots else (own[-1] if own else nxt)
            mark = mark_ev["_i"]
            a, b = M.frame_before(i, 3), min(M.frame_after(sb, 3), len(M.frames) - 1)
            if M.frames[b]["per"] != per:
                b = sb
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
            kick_f, recv_f = M.frames[i], M.frames[j]
            rp = recv_f["pos"][nxt["playerId"]]
            evs = [dict(sec=round((M.clock[x["_i"]] - M.clock[j]) / 4, 1),
                        type=PS.EV.get(x["eventType"], f"種別{x['eventType']}"),
                        side="ノジマ" if x["team"] == M.noj else "相手",
                        who=pname(x["playerId"]), flags=x["flags"])
                   for x in M.events_in(i, sb) if x["eventType"] in FM.BALL_TYPES]
            land = {"自陣サード": "相手自陣サード（浅い）", "ミドルサード": "ミドルサード"}[r["land_third_kicker"]]
            verdict = (f"集計判定: {land}落下、ノジマ回収／局面{r['duration_sec']}秒・"
                       f"完了パス{r['completed_passes']}本・ファイナル到達"
                       f"{'あり' if r['reached_final'] else 'なし'}・エリア内イベント"
                       f"{'あり' if r['box_event'] else 'なし'}・オープンプレーのシュート"
                       f"{r['shots_open']}本・終わり方={r['ending']}／スコアはノジマ{r['score_nojima']}")
            out.append(dict(
                num=num, label=label, why=why, date=date, short=SHORT[date],
                opponent=r["opponent"], nojima_side=M.noj, clock=clock(kick_f["dt"]),
                kick_dt=kick_f["dt"], recv_dt=recv_f["dt"], mark_dt=M.frames[mark]["dt"],
                mark_label=("シュートの瞬間" if shots else
                            f"最後の球（{PS.EV.get(mark_ev['eventType'], 'イベント')}）"),
                line=round(M.halfL / 3, 3), line_label="相手自陣サードの境",
                halfL=round(M.halfL, 3), halfW=34.3125, recv_slot=rp["slot"],
                recv_name=pname(nxt["playerId"]), passer_name=pname(e["playerId"]),
                verdict=verdict,
                row=dict(land=land, land_ay=r["land_ay_recoverer"],
                         clearance_m=c["clearance_m"], forward_m=c["forward_m"],
                         flight_sec=c["flight_sec"], recovery_type=r["recovery_type"],
                         recovery_ay=r["recovery_ay"], recovery_lane=r["recovery_lane"],
                         duration_sec=r["duration_sec"], max_event_ay=r["max_event_ay"],
                         ending=r["ending"], shots_open=r["shots_open"],
                         kicker_gk=r["kicker_gk"], cb2=r["cb2"], seq_match=r["seq_match"],
                         seq_start_offset_sec=r["seq_start_offset_sec"],
                         restart_events=r["restart_events"], crosses=r["crosses"],
                         box_event=r["box_event"], minute=r["minute"],
                         land_in_pitch=c["land_in_pitch"], next_sec=c["next_sec"]),
                shape_kick=shape(M, kick_f), shape_recv=shape(M, recv_f),
                shape_mark=shape(M, M.frames[mark]), events=evs,
                ball_recv_dist=round(math.hypot(recv_f["blx"] - rp["lx"],
                                                recv_f["bay"] - rp["ay"]), 2),
                poss_recv=recv_f["poss"], poss_mark=M.frames[mark]["poss"],
                unknown=any(not p["real"] for p in frames[0]["players"] if p["team"] != M.noj),
                frames=frames))
        print(date, "frames done", flush=True)
    return sorted(out, key=lambda s: s["num"])


def template():
    t = PS.TEMPLATE
    t = t.replace("プレス4場面 — 自陣起点パスの10秒以内喪失（Q-051目視検算）",
                  "クリア回収4場面 — 浅い分とミドル落下（Q-077目視検算）")
    t = t.replace("プレス4場面 — 自陣サード起点の完了パスが10秒以内に失われる／失われない絵",
                  "クリア回収4場面 — 相手の蹴り出しを拾ってから局面が終わるまで")
    t = t.replace("蹴った瞬間へ", "クリア等へ").replace("'蹴った瞬間'", "'クリア等のイベント時刻'")
    t = t.replace("受領へ", "回収へ").replace("喪失／10秒後へ", "シュート／最後の球へ")
    t = re.sub(r"<p>fmlens実測再生.*?</p>", """<p>fmlens実測再生（Q-064「相手クリア176本中
ノジマ回収101本、回収率は両軍ほぼ同じで差は量」とQ-068「ミドルサード落下78本からは
局面終了まで追ってもオープンプレーのシュート0本、浅い16本から6本」の目視検算。
判定は動かしていない）。ノジマが画面右へ攻める向きに統一し、画面下＝ノジマ右です
（生成時にKitahara左・Shimabukuro右を機械検算）。金の破線＝相手自陣サードの境で、
その右に落ちた分が「浅い」です。「回収」は蹴った後の最初のボールイベントの開始で、
最初に触った瞬間そのものではありません。保持表示には通常0.25秒・裾1〜2秒級の遅れが
あります（Q-066）。リアルタイム×1.0、静止区間スキップOFF、90分制、蹴る3秒前から
保持局面の終わり3秒後まで（場面ごとに長さが違います）。実背番号が未確認の相手選手は
布陣順番号です。選び方と目視結果は clearance-scenes-2026-12-11.md。</p>""", t, flags=re.S)
    t = t.replace("パス ${s.clock}", "クリア等 ${s.clock}")
    t = re.sub(r"x\.fillText\(`起点:.*?24,72\);",
               "x.fillText(`落下: ${r.land}（ノジマ基準 縦${r.land_ay}m）　クリア等${r.clearance_m}m・前進${r.forward_m}m・飛行${r.flight_sec}秒　回収は${r.recovery_lane} 縦${r.recovery_ay}mの${r.recovery_type}　${s.passer_name}→${s.recv_name}`,24,72);",
               t, flags=re.S)
    t = t.replace("'受領から +':'受領まで '", "'回収から +':'回収まで '")
    t = t.replace("[s.recv_dt,'受領']", "[s.recv_dt,'回収（次のボールイベント）']")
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
        d.text((16, y0), f"{s['num']}/4 {s['label']}｜{s['date']} {s['short']}戦 クリア等{s['clock']}　"
                         f"{r['land']} 縦{r['land_ay']:+}m クリア等{r['clearance_m']}m 飛行{r['flight_sec']}秒 "
                         f"{s['passer_name']}→回収 {s['recv_name']}（{r['recovery_type']}）",
               font=F["t"], fill=(255, 255, 255))
        d.text((16, y0 + 30), s["verdict"] + "　（破線＝相手自陣の境、下＝ノジマ右）",
               font=F["s"], fill=(255, 224, 150))
        cols = [(s["kick_dt"], "クリア等のイベント時刻"), (s["recv_dt"], "回収（次のボールイベント）"),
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
              s["passer_name"], "->", s["recv_name"], "balldist", s["ball_recv_dist"],
              "poss", s["poss_recv"], "->", s["poss_mark"], "noj", s["nojima_side"],
              "frames", len(s["frames"]), "sec", (s["frames"][-1]["dt"] - s["frames"][0]["dt"]) / 4)
        print("  why:", s["why"]); print(" ", s["verdict"])
        print("  row:", json.dumps(s["row"], ensure_ascii=False))
        for k in ("shape_kick", "shape_recv", "shape_mark"):
            v = {kk: vv for kk, vv in s[k].items() if kk != "nojima"}
            print(" ", k, json.dumps(v, ensure_ascii=False),
                  "nojima back4/front3", s[k]["nojima"]["back4"], s[k]["nojima"]["front3"],
                  "near", s[k]["nojima"]["near_ball"])
        print("  events:", json.dumps(s["events"], ensure_ascii=False))
