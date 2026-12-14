#!/usr/bin/env python3
"""Q-065 選手別ボールロストと時間帯 (2026-12-11夜)。

問い: 監督観察 (2026-12-07)「DM・CMは疲労が早く、中盤3枚はボールロストも
多い」のロスト側を記録する。Q-057 が走行の量までで「ボールロスト自体は
未測定」と残した次の一手。交代・戦術の提案はしない。決定C維持。

定義は結果を見る前にここで固定した:

母数 (既存の門の再利用):
- 9試合のノジマのボールイベント (FM.BALL_TYPES) のうち、再開フラグ
  (スローイン8/FK16/コーナー64/自陣FK32 = Q-012 の RESTART) なし、
  セットプレー除外区間 (FM.setpiece_exclusion_intervals) の外のもの。
  除外件数は診断に残す。時刻・帯は蹴ったフレーム、帯は Q-057 と同じ6帯
  (0-15/15-30/30-45+ =前ピリオド残り全部/45-60/60-75/75分-終了)。
- 選手名・位置グループ・先発/途中・帯別出場分は Q-057
  physical-load-2026-12-11.json を正とする (Sasai はデータ上 CM、
  Tomoe は ST 群、Otake は異常レコードを ST に置き直し済み)。
  DM/CM = Barreiros/Hazekawa/Sasai/Nakao。

「ボールロスト」は1つの数字に潰さず、判別できる範囲で3層に分ける:
1. 主指標 = 未完了パス率。パス試行 (種別7/8/10/11) のうち未完了
   (8/10/11)。出し手に帰属できる唯一のきれいな分母つき指標。
   種別8=接触で終わったと見られる、10=未実現の行き先が混ざる、
   11=ピッチ外 (FORMAT第9節17)。インターセプト/寄せられた無理パス/
   受け手側の事情/無関係なミスはイベント記録では判別できないので、
   「ミス率」とは呼ばない。パスの難しさ (距離・向き・寄せ) で調整して
   いないため、選手間比較は役割と蹴る場所の差を含む。起点サード内訳を
   併記する。
2. 副次イベント: 未完了クロス (13/15/16、完了12が分母側)、クリア等 (24。
   意図的な蹴り出しが混ざるのでロストに数えず別掲)、シュート (1〜5、別掲)。
3. 保持局面の終わり方: ノジマ保持局面 (LP.seq_indices) のうち、次に保持
   表示が出た側が相手だった局面を「相手へ移った局面」とし、局面内の
   ノジマ最後のボールイベントで分ける (Q-058 と同じ考え方)。
     未完了パス / 未完了クロス / シュート後 / クリア等 /
     完了パス・クロス後の記録なし喪失 / イベント記録なし
   最後の2つはドリブル喪失・タックル・競り合い・タッチのずれ・ファウル・
   外に出た球が判別不能のまま混ざる。完了後の記録なしは受け手へ「仮帰属」
   と明記してだけ数え、イベント記録なしは誰にも帰属させない。
   局面の開始か終了がセットプレー除外区間内、または最後のイベントに
   再開フラグがある局面は主集計から外して件数を残す。保持表示には
   通常0.25秒・少数に1〜2秒級の遅れがある (Q-066) ため、境界付近の
   局面の切り方はその級で動きうる。

率の分母は3つ併記: パス試行あたり (主)、出場90分あたり (Q-057帯別分。
フル出場は追加時間込み約96分)、関与100回あたり。関与 = 受領
(オープンプレー完了パス/クロスの受け手) + 自分のボールイベント
(パス/クロス/シュート/クリア等)。受けてすぐ蹴れば2回数える代理量で、
タッチ数ではない。

時間帯の読みの約束: 後ろの帯は残った選手だけ (生存偏り)、途中出場が混ざる、
スコア・保持率・蹴る場所の構成が帯で動く。疲労そのもの (コンディション) は
約束どおり読んでおらず、帯の変化を疲労の効果とは呼ばない。先発のみの帯表と、
同じ選手×試合で 0-30分 と後ろの帯の対応変化 (両側パス試行10本以上) を
併記するが、9試合の発見標本の切り直しなので判定はしない。

出力: player-ball-loss-2026-12-11.json (イベント明細・局面明細・全表) / .png
.md は読みを含むため手書き。再実行: python3 player-ball-loss-2026-12-11.py
"""
import collections, importlib.util, json, math, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


S = load("SCAN", "night-phenomena-scan-2026-12-11.py")   # Match・門の正本
B, FM = S.B, S.FM
STEM = "player-ball-loss-2026-12-11"
PHYS = json.loads((BASE / "physical-load-2026-12-11.json").read_text(encoding="utf-8"))
BANDS = ["0-15分", "15-30分", "30-45+分", "45-60分", "60-75分", "75分-終了"]
GROUPS = ["GK", "CB", "SB/WB", "DM", "CM", "AM/WG", "ST"]
CATS = ["未完了パス", "未完了クロス", "シュート後", "クリア等",
        "完了後の記録なし喪失", "イベント記録なし"]

# Q-057 を正とする選手表・帯別分・先発
PLAYER = {}          # pid -> name/group/position
MINUTES = collections.defaultdict(float)   # (date,pid,band) -> 分
STARTER = {}
for r in PHYS["band_rows"]:
    if r["team"] != "ノジマ":
        continue
    PLAYER[r["pid"]] = dict(name=r["name"], group=r["group"], position=r["position"])
    MINUTES[(r["date"], r["pid"], r["band"])] += r["minutes"]
    STARTER[(r["date"], r["pid"])] = r["starter"]


def band_of(period, minute):
    if period == 1:
        return BANDS[0] if minute < 15 else BANDS[1] if minute < 30 else BANDS[2]
    return BANDS[3] if minute < 60 else BANDS[4] if minute < 75 else BANDS[5]


def pct(k, n, d=1): return round(100 * k / n, d) if n else None
def r2(x): return round(x, 2) if x is not None else None


def ev_kind(t):
    if t == 7: return "完了パス"
    if t in (8, 10, 11): return "未完了パス"
    if t == 12: return "完了クロス"
    if t in (13, 15, 16): return "未完了クロス"
    if t in FM.SHOT_TYPES: return "シュート"
    if t == FM.CLEAR_TYPE: return "クリア等"
    return f"その他{t}"


def extract():
    events, episodes = [], []
    diag = collections.Counter()
    for m in B.collect_matches():
        M = S.Match(m, {})
        noj, opp = M.noj, M.opp

        def frame_band(i):
            f = M.frames[i]
            return band_of(f["per"], f["dt"] / 240), round(f["dt"] / 240, 1)

        for e in M.events:
            if e["team"] != noj or e["eventType"] not in FM.BALL_TYPES:
                continue
            diag["ノジマボールイベント全件"] += 1
            if e["flags"] & S.RESTART:
                diag["再開フラグ除外"] += 1; continue
            if M.in_sp(noj, e["_i"]):
                diag["セットプレー除外区間"] += 1; continue
            pid = e["playerId"]
            if pid not in PLAYER:
                diag["Q-057選手表に無い出し手"] += 1; continue
            band, minute = frame_band(e["_i"])
            per = M.frames[e["_i"]]["per"]
            lx, ay = M.conv(per, e["lat"], e["lon"])   # ノジマ基準 (ay+=攻撃)
            rid = e.get("receiverId")
            events.append(dict(
                date=m["date"], opponent=m["opponent"], minute=minute, band=band,
                pid=pid, name=PLAYER[pid]["name"], group=PLAYER[pid]["group"],
                starter=STARTER.get((m["date"], pid)),
                type=e["eventType"], kind=ev_kind(e["eventType"]), flags=e["flags"],
                lx=round(lx, 2), ay=round(ay, 2), third=FM.third_of(ay, M.halfL),
                lane=S.lane5(lx),
                receiver_id=rid if (e["eventType"] in (7, 12) and rid in PLAYER) else None,
                beleza=m["date"] in FM.BELEZA_DATES))

        # ---- 保持局面の終わり方
        for s_i, e_i in M.seqs[noj]:
            diag["ノジマ保持局面全件"] += 1
            per = M.frames[e_i]["per"]
            nxt = None
            for k in range(e_i + 1, min(e_i + 241, len(M.frames))):
                if M.frames[k]["per"] != per:
                    break
                if M.frames[k]["poss"] is not None:
                    nxt = M.frames[k]["poss"]; break
            if nxt != opp:
                diag["相手へ移らなかった局面(ピリオド末・表示なし・自軍再開)"] += 1
                continue
            if M.in_sp(noj, s_i) or M.in_sp(noj, e_i):
                diag["開始か終了がセットプレー除外区間"] += 1; continue
            own = [x for x in M.events_in(s_i, e_i)
                   if x["team"] == noj and x["eventType"] in FM.BALL_TYPES]
            last = own[-1] if own else None
            if last is not None and last["flags"] & S.RESTART:
                diag["最後のイベントが再開フラグ付き"] += 1; continue
            if last is None:
                cat, pid, attrib = "イベント記録なし", None, "帰属なし"
                band, minute = frame_band(e_i); typ = None
            else:
                typ = last["eventType"]; band, minute = frame_band(last["_i"])
                k = ev_kind(typ)
                if k in ("完了パス", "完了クロス"):
                    cat = "完了後の記録なし喪失"
                    pid = last.get("receiverId")
                    pid = pid if pid in PLAYER else None
                    attrib = "受け手へ仮帰属" if pid else "受け手不明"
                elif k == "シュート":
                    cat, pid, attrib = "シュート後", last["playerId"], "打ち手"
                else:
                    cat, pid, attrib = k, last["playerId"], "出し手"
                    pid = pid if pid in PLAYER else None
            episodes.append(dict(
                date=m["date"], opponent=m["opponent"], minute=minute, band=band,
                category=cat, type=typ, pid=pid,
                name=PLAYER[pid]["name"] if pid else None,
                group=PLAYER[pid]["group"] if pid else None,
                starter=STARTER.get((m["date"], pid)) if pid else None,
                attribution=attrib, n_own_events=len(own),
                beleza=m["date"] in FM.BELEZA_DATES))
    return events, episodes, diag


def summarise(evs, eps, minutes):
    """evs=出し手イベント行 (+受領は別に数えて渡す形にしない: ここでは
    evs に kind='受領' の行も混ぜてある)。eps=帰属つき局面行。"""
    c = collections.Counter(r["kind"] for r in evs)
    att = c["完了パス"] + c["未完了パス"]
    crs = c["完了クロス"] + c["未完了クロス"]
    inv = c["受領"] + att + crs + c["シュート"] + c["クリア等"]
    thirds = collections.Counter(r["third"] for r in evs
                                 if r["kind"] in ("完了パス", "未完了パス"))
    inc_thirds = collections.Counter(r["third"] for r in evs if r["kind"] == "未完了パス")
    return dict(
        minutes=r2(minutes), pass_attempts=att, pass_incomplete=c["未完了パス"],
        pass_incomplete_pct=pct(c["未完了パス"], att),
        pass_incomplete_per90=r2(90 * c["未完了パス"] / minutes) if minutes else None,
        pass_attempts_per90=r2(90 * att / minutes) if minutes else None,
        incomplete_types=dict(collections.Counter(
            r["type"] for r in evs if r["kind"] == "未完了パス")),
        cross_attempts=crs, cross_incomplete=c["未完了クロス"],
        clears=c["クリア等"], shots=c["シュート"], receptions=c["受領"],
        involvements=inv,
        loss_events_per100_inv=pct(c["未完了パス"] + c["未完了クロス"], inv),
        pass_thirds=dict(thirds),
        incomplete_pct_by_third={t: dict(k=inc_thirds[t], n=thirds[t],
                                         pct=pct(inc_thirds[t], thirds[t]))
                                 for t in ("自陣サード", "ミドルサード", "ファイナルサード")},
        episodes_attributed=dict(collections.Counter(r["category"] for r in eps)))


def main():
    events, episodes, diag = extract()
    # 受領行 (関与の分母用。帯・選手は受け手、時刻は蹴った時刻の代理)
    recs = [dict(r, kind="受領", pid=r["receiver_id"],
                 name=PLAYER[r["receiver_id"]]["name"],
                 group=PLAYER[r["receiver_id"]]["group"],
                 starter=STARTER.get((r["date"], r["receiver_id"])))
            for r in events if r["receiver_id"]]
    rows = events + recs
    diag["オープンプレーイベント"] = len(events)
    diag["受領行"] = len(recs)
    diag["相手へ移った局面(主集計)"] = len(episodes)

    def mins(pids=None, band=None, starter=None):
        return sum(v for (d, p, b), v in MINUTES.items()
                   if (pids is None or p in pids) and (band is None or b == band)
                   and (starter is None or STARTER.get((d, p)) == starter))

    pids = sorted(PLAYER, key=lambda p: -mins({p}))
    by_player = {}
    for p in pids:
        by_player[PLAYER[p]["name"]] = dict(
            pid=p, group=PLAYER[p]["group"], position=PLAYER[p]["position"],
            **summarise([r for r in rows if r["pid"] == p],
                        [r for r in episodes if r["pid"] == p], mins({p})),
            by_band={b: summarise([r for r in rows if r["pid"] == p and r["band"] == b],
                                  [r for r in episodes if r["pid"] == p and r["band"] == b],
                                  mins({p}, b)) for b in BANDS})

    def cohort(label, pred_row, pids_c, starter=None):
        return dict(
            label=label,
            overall=summarise([r for r in rows if pred_row(r)],
                              [r for r in episodes if r["pid"] and pred_row(r)],
                              mins(pids_c, starter=starter)),
            by_band={b: summarise([r for r in rows if pred_row(r) and r["band"] == b],
                                  [r for r in episodes if r["pid"] and pred_row(r)
                                   and r["band"] == b],
                                  mins(pids_c, b, starter)) for b in BANDS})

    dmcm = {p for p in PLAYER if PLAYER[p]["group"] in ("DM", "CM")}
    fp = {p for p in PLAYER if PLAYER[p]["group"] != "GK"}
    cohorts = {}
    for g in GROUPS:
        gp = {p for p in PLAYER if PLAYER[p]["group"] == g}
        cohorts[g] = cohort(g, lambda r, g=g: r["group"] == g, gp)
    cohorts["DM/CM"] = cohort("DM/CM", lambda r: r["group"] in ("DM", "CM"), dmcm)
    cohorts["DM/CM先発"] = cohort("DM/CM先発",
        lambda r: r["group"] in ("DM", "CM") and r["starter"], dmcm, starter=True)
    cohorts["その他FP先発"] = cohort("その他FP先発",
        lambda r: r["group"] not in ("DM", "CM", "GK") and r["starter"],
        fp - dmcm, starter=True)
    cohorts["全FP"] = cohort("全FP", lambda r: r["group"] != "GK", fp)

    # 局面の終わり方 (全体・帯別・ベレーザ除外)
    def ep_table(eps):
        c = collections.Counter(r["category"] for r in eps)
        return dict(n=len(eps), **{k: dict(k=c[k], pct=pct(c[k], len(eps))) for k in CATS})
    episode_tables = dict(
        overall=ep_table(episodes),
        by_band={b: ep_table([r for r in episodes if r["band"] == b]) for b in BANDS},
        beleza_excluded=ep_table([r for r in episodes if not r["beleza"]]),
        by_match={d: ep_table([r for r in episodes if r["date"] == d])
                  for d in sorted({r["date"] for r in episodes})})

    # 対応変化: 同じ選手×試合、先発、0-30分 vs 後ろの帯 (両側試行10本以上)
    paired = {}
    for label, pred in (("DM/CM先発", lambda r: r["group"] in ("DM", "CM")),
                        ("その他FP先発", lambda r: r["group"] not in ("DM", "CM", "GK"))):
        cells = collections.defaultdict(lambda: [0, 0])   # (date,pid,band)->[未完了,試行]
        for r in events:
            if r["starter"] and pred(r) and r["kind"] in ("完了パス", "未完了パス"):
                c = cells[(r["date"], r["pid"], r["band"])]
                c[1] += 1; c[0] += r["kind"] == "未完了パス"
        paired[label] = {}
        for b in BANDS[2:]:
            diffs, detail = [], []
            for (d, p, bb), (k, n) in sorted(cells.items()):
                if bb != b or n < 10:
                    continue
                ek = sum(cells.get((d, p, x), [0, 0])[0] for x in BANDS[:2])
                en = sum(cells.get((d, p, x), [0, 0])[1] for x in BANDS[:2])
                if en < 10:
                    continue
                diff = 100 * k / n - 100 * ek / en
                diffs.append(diff)
                detail.append(dict(date=d, name=PLAYER[p]["name"],
                                   early=f"{ek}/{en}", band=f"{k}/{n}",
                                   diff_pt=round(diff, 1)))
            paired[label][b] = dict(
                n=len(diffs),
                mean_diff_pt=round(st.mean(diffs), 1) if diffs else None,
                median_diff_pt=round(st.median(diffs), 1) if diffs else None,
                up=sum(1 for x in diffs if x > 0), detail=detail)

    # ベレーザ除外の主指標 (選手別・DM/CM帯別) — 相手構成の感度
    sens = dict(
        dmcm_by_band_no_beleza={
            b: summarise([r for r in rows if r["group"] in ("DM", "CM")
                          and r["band"] == b and not r["beleza"]], [], 0)
            for b in BANDS},
        player_no_beleza={PLAYER[p]["name"]: summarise(
            [r for r in rows if r["pid"] == p and not r["beleza"]], [], 0)
            for p in pids})

    # 未完了パスが実際に保持を終わらせたか (局面の最後のイベントと
    # 日付・出し手・分・種別の多重集合で照合。同じ分の同種別が複数あれば
    # 件数だけ合うので、行単位の同定ではなく件数の照合)
    ep_keys = collections.Counter((r["date"], r["pid"], r["minute"], r["type"])
                                  for r in episodes if r["category"] == "未完了パス")
    inc = [r for r in events if r["kind"] == "未完了パス"]
    ended = []
    for r in inc:
        k = (r["date"], r["pid"], r["minute"], r["type"])
        hit = ep_keys[k] > 0
        if hit: ep_keys[k] -= 1
        ended.append(dict(r, ended_possession=hit))
    def end_table(rs):
        return dict(k=sum(r["ended_possession"] for r in rs), n=len(rs),
                    pct=pct(sum(r["ended_possession"] for r in rs), len(rs)))
    incomplete_ending = dict(
        overall=end_table(ended),
        by_type={str(t): end_table([r for r in ended if r["type"] == t]) for t in (8, 10, 11)},
        by_group={g: end_table([r for r in ended if r["group"] == g]) for g in GROUPS},
        by_band={b: end_table([r for r in ended if r["band"] == b]) for b in BANDS},
        by_player={PLAYER[p]["name"]: end_table([r for r in ended if r["pid"] == p])
                   for p in pids},
        note="未完了でも味方が拾えば保持は続く。種別10は未実現の行き先が混ざる")
    # DM/CM先発の帯別・起点サード構成 (場所の構成差の点検)
    dmcm_thirds = {}
    for b in BANDS:
        rs = [r for r in events if r["group"] in ("DM", "CM") and r["starter"]
              and r["band"] == b and r["kind"] in ("完了パス", "未完了パス")]
        dmcm_thirds[b] = {t: dict(
            k=sum(r["kind"] == "未完了パス" for r in rs if r["third"] == t),
            n=sum(r["third"] == t for r in rs),
            pct=pct(sum(r["kind"] == "未完了パス" for r in rs if r["third"] == t),
                    sum(r["third"] == t for r in rs)))
            for t in ("自陣サード", "ミドルサード", "ファイナルサード")}


    out = dict(
        title="Q-065 選手別ボールロストと時間帯 (2026-12-11夜)",
        definitions=dict(
            main="未完了パス率 = 種別8/10/11 ÷ パス試行7/8/10/11。オープンプレー"
                 "(再開フラグ8/16/64/32なし・セットプレー除外区間の外)、出し手帰属。"
                 "インターセプト/無理パス/受け手側/ミスは判別不能、難しさ未調整",
            episodes="ノジマ保持局面のうち次に保持表示が出た側が相手の局面を、"
                     "局面内最後のノジマボールイベントで分類。記録なし系は"
                     "ドリブル喪失・タックル・競り合い・タッチ・ファウル・外が判別不能。"
                     "完了後の記録なしは受け手へ仮帰属、イベント記録なしは帰属なし",
            involvement="受領(完了パス/クロスの受け手)+自分のボールイベント。タッチ数ではない",
            bands=BANDS, minutes="Q-057帯別出場分 (追加時間込み)",
            caution="後ろの帯は生存偏り+途中出場+スコア/保持率/場所の構成差。"
                    "コンディション未読、疲労の効果とは呼ばない。判定なし、決定C"),
        diagnostics=dict(diag), by_player=by_player, cohorts=cohorts,
        episode_tables=episode_tables, paired=paired, sensitivity=sens,
        incomplete_ending=incomplete_ending, dmcm_starter_thirds_by_band=dmcm_thirds,
        event_rows=events, episode_rows=episodes)
    (BASE / f"{STEM}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    make_figure(cohorts, by_player)
    print(json.dumps(dict(diag=dict(diag),
                          episodes=episode_tables["overall"],
                          dmcm_bands={b: (cohorts["DM/CM先発"]["by_band"][b]["pass_incomplete"],
                                          cohorts["DM/CM先発"]["by_band"][b]["pass_attempts"],
                                          cohorts["DM/CM先発"]["by_band"][b]["pass_incomplete_pct"])
                                      for b in BANDS}),
                     ensure_ascii=False, indent=1))


def make_figure(cohorts, by_player):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import font_manager
    import matplotlib.pyplot as plt
    for fnt in font_manager.findSystemFonts():
        if "Noto" in fnt and "CJK" in fnt:
            try: font_manager.fontManager.addfont(fnt)
            except Exception: pass
    plt.rcParams["font.family"] = ["Noto Sans CJK JP", "Noto Serif CJK JP", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=160)
    ax = axes[0]
    for label, c, mk in (("DM/CM先発", "#c0392b", "o"), ("その他FP先発", "#2471a3", "s"),
                         ("全FP", "#7f8c8d", "^")):
        t = cohorts[label]["by_band"]
        xs = [i for i, b in enumerate(BANDS) if t[b]["pass_attempts"]]
        ax.plot(xs, [t[BANDS[i]]["pass_incomplete_pct"] for i in xs], "-",
                color=c, marker=mk, lw=2, ms=5, label=label)
        if label == "DM/CM先発":
            for i in xs:
                ax.annotate(f"{t[BANDS[i]]['pass_incomplete']}/{t[BANDS[i]]['pass_attempts']}",
                            (i, t[BANDS[i]]["pass_incomplete_pct"]),
                            textcoords="offset points", xytext=(0, 8),
                            ha="center", fontsize=8, color=c)
    ax.set_title("未完了パス率の時間帯（オープンプレー、難しさ未調整）", fontsize=11, loc="left")
    ax.set_ylabel("未完了 ÷ パス試行 %"); ax.legend(fontsize=9, frameon=False)
    ax = axes[1]
    colors = ["#c0392b", "#2471a3", "#1e8449", "#7d3c98"]
    dmcm = [(n, v) for n, v in by_player.items() if v["group"] in ("DM", "CM")]
    for (name, v), c in zip(dmcm, colors):
        xs = [i for i, b in enumerate(BANDS) if v["by_band"][b]["pass_attempts"] >= 20]
        ax.plot(xs, [v["by_band"][BANDS[i]]["pass_incomplete_pct"] for i in xs], "-o",
                color=c, lw=2, ms=5,
                label=f"{name} ({v['pass_incomplete']}/{v['pass_attempts']})")
    ax.set_title("DM/CM個人（帯の試行20本未満は描かない）", fontsize=11, loc="left")
    ax.set_ylabel("未完了 ÷ パス試行 %"); ax.legend(fontsize=8.5, frameon=False)
    for ax in axes:
        ax.set_xticks(range(len(BANDS))); ax.set_xticklabels(BANDS, fontsize=9)
        ax.grid(alpha=.25); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.suptitle("Q-065 選手別ボールロスト（9試合。後ろの帯は残った選手だけ、"
                 "疲労そのものではない）", fontsize=12, x=.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .92))
    fig.savefig(BASE / f"{STEM}.png")


if __name__ == "__main__":
    main()
