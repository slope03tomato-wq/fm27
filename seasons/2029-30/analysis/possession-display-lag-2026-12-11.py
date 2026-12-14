#!/usr/bin/env python3
"""Q-066 保持表示遅れの分布: 全局面（2026-12-11夜）。

発端: Q-051 目視2場面で保持表示の交代が実際の回収イベントより
約0.2〜0.25秒遅れた。Q-060 は δ=0.25/0.5/1.0秒の境界感度までで、
「遅れが一方向・一定という保証は2場面では無い。遅れ自体を測るなら
回収イベント時刻と表示交代時刻の差を全局面で集計する別件が要る」と
残した。本件はその別件。判定は動かさない。決定C維持。

=== 結果を見る前に固定した定義 ===
単位: 保持表示の交代1回（9試合・両軍・全ピリオド内）。表示が
  チームA→（None区間をはさんでもよい）→チームB（B≠A）に変わった
  最初のフレームを交代時刻 t_disp とする。ピリオド開始直後の初回表示は
  交代ではないので入れない。時刻は Q-060 と同じ clock（displayTick累積、
  1単位=0.25秒。10秒窓の物差しと同単位）。None区間の長さだけは
  フレーム数/4 秒でも残す（止まった時間は clock が進まないため）。
回収イベントの代理（2定義、主は①）:
  ①支配イベント = FM.BALL_TYPES から種別24（クリア等）を除く
    （パス7・8・10・11／クロス12・13・15・16／シュート1〜5）。
    パス・クロス・シュートを蹴った選手はその瞬間にボールを
    支配していたと言えるが、クリア等は支配なき接触でありうるため。
  ②全ボールイベント = FM.BALL_TYPES 全部（参考）。
  イベント時刻はイベントのフレーム（蹴った瞬間）。探索範囲は
  同ピリオド内かつ前後の交代の間（前の交代より前・次の交代より先の
  イベントは当該交代の証拠にしない）。
交代ごとの型（①で分類、②も同じ手順で併記）:
  型1 表示前回収: 交代以前（t_disp以下）の最後のイベントがB。
    そのB連続（間にAイベントなし）の最初のBイベント t_B が回収の証拠で、
    真の回収は t_B 以前。よって遅れの下限 = t_disp − t_B（≥0）。
    「遅れの実測値」ではなく下限である（受けてから蹴るまでの時間が乗る）。
  型2 表示後初イベント: 交代以前の最後がA（または無し）で、交代後の
    最初のイベントがB。真の回収は (Aの最後のイベント, Bの最初の
    イベント] のどこかで、遅れは区間 [t_disp−t_B後, t_disp−t_A前) に
    あることしか分からない（区間打ち切り。符号も確定しない回が多い）。
  型3 表示後に失った側のイベント: 交代以前の最後がAで、交代後の最初もA。
    表示が回収より先に付いたか、競り合いで表示だけ先行した回。
    「遅れだけ・一方向」の反例候補として数える。
  型4 その他: イベントが範囲内に無い／型1だが交代後最初がA、等は
    内訳を残して分ける（捨てない）。
機序診断（下限の裾を見た後に足した事後の点検。型と層の定義は不変）: 証拠イベントの\n  飛行秒数（completionTick−蹴った時刻）と表示−完了。表示が蹴った瞬間\n  でなく完了に付くなら、下限の裾は飛行時間で説明できるはずである。\n層（事前固定）: 全交代／オープンプレー部分集合（証拠または次のBイベントに
  再開フラグ スローイン8・FK16/32・コーナー64 が無く、None区間が
  フレーム換算2秒以下）／再開系／得た側（ノジマ／相手）／表示保持の
  短さ（次の交代まで2秒以下＝競り合い級の点滅）／失った側の最後の
  イベント種別群。Q-060 の δ=0.25/0.5/1.0秒と比べるため、型1の下限が
  そのδを超える件数（分母つき）を主表にする。
読み方の約束: 型1の下限は「少なくともこれだけ遅れた」、型2は区間まで。
  全交代の平均遅れのような1つの数字は作らない（打ち切りを無視した
  平均は嘘になる）。Q-060 の条件つき留保（①遅れだけの範囲）が
  どうなるかは、型3の件数と型1下限の裾で述べる。

出力: possession-display-lag-2026-12-11.json（交代明細＋表）／.png
再実行: python3 possession-display-lag-2026-12-11.py（9試合、数分）
"""
import bisect, collections, importlib.util, json, pathlib, statistics as st, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
STEM = "possession-display-lag-2026-12-11"
RESTART = 8 | 16 | 32 | 64
DELTAS = (0.25, 0.5, 1.0, 2.0)


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


S = load("SCAN", "night-phenomena-scan-2026-12-11.py")
B, FM = S.B, S.FM
CONTROL = tuple(t for t in FM.BALL_TYPES if t != FM.CLEAR_TYPE)


def pct(k, n): return round(100 * k / n, 1) if n else None
def q(xs, p):
    if not xs: return None
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]


def type_group(t):
    if t is None: return "なし"
    if t == 24: return "クリア等"
    if t == 7: return "完了パス"
    if t in (8, 10, 11): return "未完了パス"
    if t in FM.CROSS_TYPES: return "クロス"
    if t in FM.SHOT_TYPES: return "シュート"
    return f"その他{t}"


def classify(evs, ev_i, lo, flip, hi, A, Bb, clock, by_tick=None):
    """evs=対象イベント(フレーム順), 範囲 (lo, hi) は前後交代のフレーム(排他寄り)。
    交代以前は _i<=flip、交代後は _i>flip。"""
    a = bisect.bisect_right(ev_i, lo)          # lo より後
    b = bisect.bisect_left(ev_i, hi)           # hi より前
    seg = evs[a:b]
    pre = [e for e in seg if e["_i"] <= flip]
    post = [e for e in seg if e["_i"] > flip]
    sec = lambda i, j: round((clock[i] - clock[j]) / 4, 2)
    def comp(e):
        ci = (by_tick or {}).get(e.get("completionTick"))
        if ci is None: return dict(証拠飛行_sec=None, 表示引く証拠完了_sec=None)
        return dict(証拠飛行_sec=sec(ci, e["_i"]), 表示引く証拠完了_sec=sec(flip, ci))
    out = dict(型=None, 遅れ下限_sec=None, 区間下限_sec=None, 区間上限_sec=None,
               証拠イベント種別=None, 証拠flags=None, 失った側最後の種別=None,
               次のBまで_sec=None, A最後から_sec=None)
    last_a = [e for e in pre if e["team"] == A]
    if last_a:
        out["失った側最後の種別"] = last_a[-1]["eventType"]
        out["A最後から_sec"] = sec(flip, last_a[-1]["_i"])
    next_b = [e for e in post if e["team"] == Bb]
    if next_b:
        out["次のBまで_sec"] = sec(next_b[0]["_i"], flip)
    if pre and pre[-1]["team"] == Bb:
        run = []
        for e in reversed(pre):
            if e["team"] != Bb: break
            run.append(e)
        first = run[-1]
        out.update(型="型1 表示前回収" if not (post and post[0]["team"] == A)
                   else "型4 表示前B・表示後A",
                   遅れ下限_sec=sec(flip, first["_i"]),
                   証拠イベント種別=first["eventType"], 証拠flags=first["flags"],
                   証拠選手id=first["playerId"], B連続イベント数=len(run), **comp(first))
    elif post and post[0]["team"] == Bb:
        nb = post[0]
        out.update(型="型2 表示後初イベント",
                   区間下限_sec=round(-sec(nb["_i"], flip), 2),
                   区間上限_sec=out["A最後から_sec"],
                   証拠イベント種別=nb["eventType"], 証拠flags=nb["flags"],
                   証拠選手id=nb["playerId"], **comp(nb))
    elif post and post[0]["team"] == A:
        nb = next_b[0] if next_b else None
        out.update(型="型3 表示後に失った側",
                   証拠イベント種別=nb["eventType"] if nb else None,
                   証拠flags=nb["flags"] if nb else None,
                   表示後A最初まで_sec=sec(post[0]["_i"], flip),
                   表示後A種別=post[0]["eventType"])
    else:
        out["型"] = "型4 イベントなし"
    return out


def extract():
    rows = []
    for m in B.collect_matches():
        M = S.Match(m, {}); F = M.frames
        flips = []   # (flip_i, A, B, none_frames, prev_team_last_i)
        cur, cur_last, none_start = None, None, None
        for i, f in enumerate(F):
            if i and f["per"] != F[i - 1]["per"]:
                cur, cur_last, none_start = None, None, None
            p = f["poss"]
            if p in ("home", "away"):
                if cur is not None and p != cur:
                    flips.append((i, cur, p, 0 if none_start is None else i - none_start))
                cur, cur_last, none_start = p, i, None
            elif cur is not None and none_start is None:
                none_start = i
        sets = {}
        for name, types in (("支配", CONTROL), ("全", FM.BALL_TYPES)):
            evs = [e for e in M.events if e["eventType"] in types]
            sets[name] = (evs, [e["_i"] for e in evs])
        for n, (i, A, Bb, none_fr) in enumerate(flips):
            per = F[i]["per"]
            lo = flips[n - 1][0] if n and F[flips[n - 1][0]]["per"] == per else \
                min(k for k in range(len(F)) if F[k]["per"] == per) - 1
            hi = flips[n + 1][0] if n + 1 < len(flips) and F[flips[n + 1][0]]["per"] == per else \
                max(k for k in range(len(F)) if F[k]["per"] == per) + 1
            r = dict(date=m["date"], minute=round(F[i]["dt"] / 240, 2), frame_i=i,
                     得た側="ノジマ" if Bb == M.noj else "相手",
                     None区間_frames=none_fr, None区間_sec_フレーム換算=round(none_fr / 4, 2),
                     次の交代まで_sec=round((M.clock[min(hi, len(F) - 1)] - M.clock[i]) / 4, 2)
                     if hi <= len(F) - 1 else None,
                     前の交代から_sec=round((M.clock[i] - M.clock[max(lo, 0)]) / 4, 2))
            for name, (evs, ev_i) in sets.items():
                c = classify(evs, ev_i, lo, i, hi, A, Bb, M.clock, M.by_tick)
                r.update({f"{name}_{k}": v for k, v in c.items()})
            fl = r["支配_証拠flags"]
            r["再開系"] = bool(fl is not None and fl & RESTART)
            r["オープンプレー部分集合"] = bool(
                fl is not None and not (fl & RESTART) and none_fr <= 8)
            r["失った側最後の群"] = type_group(r["支配_失った側最後の種別"])
            rows.append(r)
        print(m["date"], "交代累計", len(rows), flush=True)
    return rows


def table(rows, prefix="支配"):
    n = len(rows)
    types = collections.Counter(r[f"{prefix}_型"] for r in rows)
    t1 = [r for r in rows if r[f"{prefix}_遅れ下限_sec"] is not None]
    lags = [r[f"{prefix}_遅れ下限_sec"] for r in t1]
    t2 = [r for r in rows if r[f"{prefix}_型"] == "型2 表示後初イベント"]
    widths = [round(r[f"{prefix}_区間上限_sec"] - r[f"{prefix}_区間下限_sec"], 2)
              for r in t2 if r[f"{prefix}_区間上限_sec"] is not None]
    return dict(
        n=n, 型内訳={k: dict(k=v, pct=pct(v, n)) for k, v in sorted(types.items())},
        型1等_下限あり=dict(
            n=len(t1), 分母比_pct=pct(len(t1), n),
            下限_中央値=round(st.median(lags), 2) if lags else None,
            下限_p75=q(lags, .75), 下限_p90=q(lags, .90), 下限_p95=q(lags, .95),
            下限_最大=max(lags) if lags else None,
            下限0秒=sum(x == 0 for x in lags),
            **{f"下限が{d}秒超": dict(k=sum(x > d for x in lags),
               型1内pct=pct(sum(x > d for x in lags), len(t1)),
               全交代pct=pct(sum(x > d for x in lags), n)) for d in DELTAS}),
        型2=dict(n=len(t2),
                 区間幅_中央値=round(st.median(widths), 2) if widths else None,
                 区間幅_p90=q(widths, .90),
                 遅れ上限が0以下_表示先行確定=sum(
                     r[f"{prefix}_区間上限_sec"] is not None and r[f"{prefix}_区間上限_sec"] <= 0
                     for r in t2),
                 遅れが0をまたぎうる=sum(
                     r[f"{prefix}_区間上限_sec"] is not None and r[f"{prefix}_区間上限_sec"] > 0
                     for r in t2),
                 上限0点5秒以下_遅れ小確定=sum(
                     r[f"{prefix}_区間上限_sec"] is not None and r[f"{prefix}_区間上限_sec"] <= 0.5
                     for r in t2)))


def figure(rows, tabs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"):
        if pathlib.Path(p).exists():
            font_manager.fontManager.addfont(p)
            plt.rcParams["font.family"] = "Noto Sans CJK JP"
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.6))
    op = [r for r in rows if r["オープンプレー部分集合"]]
    ax = axes[0]
    for lab, rs, col in (("全交代", rows, "#888888"), ("オープンプレー", op, "#1a7f4b")):
        lags = [min(r["支配_遅れ下限_sec"], 5) for r in rs
                if r["支配_遅れ下限_sec"] is not None]
        ax.hist(lags, bins=[x / 4 for x in range(0, 22)], histtype="step",
                linewidth=2, color=col, label=f"{lab} 型1等 n={len(lags)}")
    for d in (0.25, 0.5, 1.0):
        ax.axvline(d, color="#c0392b", linestyle="--", linewidth=1)
        ax.text(d, ax.get_ylim()[1] * .96, f" δ{d}", fontsize=8.5, color="#c0392b")
    ax.set_xlabel("遅れの下限（秒、5秒で打ち切り表示）")
    ax.set_title("A 型1: 表示前に回収イベントがあった交代\n下限＝表示−最初のBイベント", fontsize=10.5)
    ax.grid(alpha=.25); ax.legend(fontsize=9)
    ax = axes[1]
    names = ["全交代", "オープンプレー", "再開系", "ノジマが得た", "相手が得た", "点滅(次まで2秒以下)"]
    keys = ["全交代", "オープンプレー部分集合", "再開系", "ノジマが得た", "相手が得た", "点滅"]
    types = sorted({r["支配_型"] for r in rows})
    cols = {"型1 表示前回収": "#1a7f4b", "型2 表示後初イベント": "#2e6da4",
             "型3 表示後に失った側": "#c0392b"}
    bottom = [0] * len(keys)
    for t in types:
        vals = [tabs[k]["型内訳"].get(t, {}).get("pct") or 0 for k in keys]
        ax.barh(names, vals, left=bottom, label=t, color=cols.get(t, "#bbbbbb"))
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.invert_yaxis(); ax.set_xlabel("交代の割合（%）")
    ax.set_title("B 交代の型内訳（層別）", fontsize=10.5)
    ax.grid(alpha=.25, axis="x"); ax.legend(fontsize=7.5, loc="lower center",
                                            bbox_to_anchor=(.5, -.32))
    ax = axes[2]
    t2 = [r for r in op if r["支配_型"] == "型2 表示後初イベント"
          and r["支配_区間上限_sec"] is not None]
    lo = [max(r["支配_区間下限_sec"], -10) for r in t2]
    hi = [min(r["支配_区間上限_sec"], 10) for r in t2]
    ax.hist(hi, bins=[x / 2 for x in range(0, 21)], color="#2e6da4", alpha=.65,
            label="遅れの上限（表示−A最後）")
    ax.hist(lo, bins=[x / 2 for x in range(-20, 1)], color="#c0392b", alpha=.65,
            label="遅れの下限（表示−B最初）")
    ax.axvline(0, color="black")
    ax.set_xlabel("秒（±10秒で打ち切り表示）")
    ax.set_title(f"C 型2オープンプレー n={len(t2)}: 遅れは区間までしか\n分からない（0をまたぐ）", fontsize=10.5)
    ax.grid(alpha=.25); ax.legend(fontsize=8.5)
    fig.suptitle("保持表示遅れの分布（Q-066、9試合全局面。判定は動かしていない）", fontsize=12)
    fig.tight_layout(); fig.savefig(BASE / f"{STEM}.png", dpi=160)


def main():
    rows = extract()
    sub = {
        "全交代": rows,
        "オープンプレー部分集合": [r for r in rows if r["オープンプレー部分集合"]],
        "再開系": [r for r in rows if r["再開系"]],
        "ノジマが得た": [r for r in rows if r["得た側"] == "ノジマ"],
        "相手が得た": [r for r in rows if r["得た側"] == "相手"],
        "点滅": [r for r in rows if r["次の交代まで_sec"] is not None
                 and r["次の交代まで_sec"] <= 2],
        "点滅でない": [r for r in rows if r["次の交代まで_sec"] is None
                       or r["次の交代まで_sec"] > 2],
    }
    tabs = {k: table(v) for k, v in sub.items()}
    tabs["全ボールイベント参考_全交代"] = table(rows, "全")
    tabs["失った側最後の群別"] = {
        g: table([r for r in rows if r["失った側最後の群"] == g])
        for g in sorted({r["失った側最後の群"] for r in rows})}
    tabs["試合別"] = {d: table([r for r in rows if r["date"] == d])
                      for d in sorted({r["date"] for r in rows})}
    # Q-051目視2場面の照合候補: 新潟2029-09-01 66分台と77分台の交代
    check = [r for r in rows if r["date"] == "2029-09-01"
             and (66.5 <= r["minute"] <= 66.9 or 77.8 <= r["minute"] <= 78.1)]
    out = dict(title="Q-066 保持表示遅れの分布: 全局面",
               definitions="スクリプト冒頭のdocstringが正。主=支配イベント(クリア等除く)、下限/区間までで平均遅れは作らない",
               表=tabs, Q051場面付近の交代=check, 交代明細=rows)
    (BASE / f"{STEM}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    figure(rows, tabs)
    print(json.dumps(dict(表={k: v for k, v in tabs.items() if k not in ("試合別",)},
                          試合別n={k: v["n"] for k, v in tabs["試合別"].items()},
                          Q051付近=check), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
