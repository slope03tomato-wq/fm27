#!/usr/bin/env python3
"""Q-060 保持表示の遅れと10秒窓境界の感度（2026-12-11夜）。

発端: Q-051 プレス場面の目視検算で、保持表示の交代が実際の回収より
約0.2〜0.25秒遅れて付く場面が4場面中2場面あった（典型A 6.00秒表示/
実回収約5.8秒、終盤 4.75秒/約4.5秒）。4場面とも10秒境界から遠く判定は
動かなかったが、「10秒以内」物差し全体で境界付近に何件あり、全部
ひっくり返ったら今夜の率と差が最大どれだけ動くかを機械集計する。
判定は動かさない。決定C維持。遅れの大きさ自体は2場面の目視しか根拠が
無いので、δ=0.25秒（目視の上限）・0.5秒（その2倍）を主、1.0秒を参考に置く。

対象と定義（すべて既存定義のまま、時刻列だけ足す）:
  A 後方の非対称（Q-027/Q-047）: オープンプレー完了パス（種別7、スローイン・
    FK・コーナーのフラグなし、セットプレー除外区間の外、受け手あり）、
    起点=蹴った位置のサード、10秒以内喪失=受領（完了+1フレーム）から10秒
    以内に保持表示が相手へ移る。press-scenes-2026-12-11.py の再抽出を
    全サードに広げ、Q-047 JSON 明細8,733行と日付・側・分・出し手・起点座標・
    サード・判定が不一致0件であることを assert する。足す列は保持表示交代
    までの秒数（同ピリオド内、10秒の先も測る）と窓の実際の終わり秒数。
    主表は自陣サード（全体／75分より前／75〜84分／84分以降／75分以降）、
    ミドル・ファイナルサード全体は参考。
  B 右SB到達（Q-012/Q-042）: right-sb-downstream-2026-12-11.json の
    ミドルサード受領 named 1,977行（Shimabukuro 181回・到達143回）を
    frame_i で生フレームへ戻し、線を越えた秒数を10秒の先（11秒まで、
    保持表示交代の手前で止める原定義のまま）まで測り直す。原判定・
    cross_sec の再現を assert する。期待値との差は Q-042 と同じ2層
    （事前固定=最寄り距離帯3、提案=＋レーン5＋等分4帯）で再計算する。

読み方の区別（ここが芯）:
  1 遅れだけの向き: 保持表示が実回収より遅いだけなら、喪失の真の時刻は
    表示より早い。10秒以内の行は外へ出ず、動けるのは表示が (10, 10+δ] の
    行が喪失へ入る向きだけである。両軍とも率は上がる向きにしか動かない。
  2 敵対的上限（±δ全部ひっくり返し）: 時刻の誤差の向きを問わず、境界±δの
    行を差が最も縮む／最も広がる向きに全部倒した算術の上限。現実の遅れの
    見積もりではなく、「境界の行だけでは差をここまでしか動かせない」証明用。
  3 右SB到達はボールの位置で決まり保持表示の遅れそのものでは動かない。
    遅れが効く経路は窓の終わり（保持表示交代で切る）が真の喪失よりδ長く
    なることだけなので、表示喪失の手前δ以内に線を越えた回を別に数える。
    ±δ境界は「10秒という切り方自体の恣意性」の感度として併記する。

留保: 10秒窓は同じ保持局面の行同士で重なり、本数は独立な観測数ではない。
フレームの時刻刻み（clock 1単位=0.25秒）自体がδ=0.25と同級であることは
診断に出す。窓がピリオド末で10秒に届かない行も件数を残す（原定義のまま
分母に入っている）。遅れが場面によらず一定・一方向という保証は2場面では
無いため、1は「遅れだけなら」の条件つきである。

出力: window-boundary-sensitivity-2026-12-11.json（表＋境界行明細）／.png
再実行: python3 window-boundary-sensitivity-2026-12-11.py（9試合再抽出、数分）
"""
import collections, importlib.util, json, math, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
STEM = "window-boundary-sensitivity-2026-12-11"
DELTAS = (0.25, 0.5, 1.0)
SHIMA = 2000231621


def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, BASE / fn)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


S = load("SCAN", "night-phenomena-scan-2026-12-11.py")
B, FM = S.B, S.FM
PRESS = json.loads((BASE / "press-asymmetry-time-2026-12-11.json").read_text(encoding="utf-8"))
RSB = json.loads((BASE / "right-sb-downstream-2026-12-11.json").read_text(encoding="utf-8"))


def pct(k, n): return round(100 * k / n, 1) if n else None


# ---------------------------------------------------------------- 抽出（9試合1回）
def extract():
    passes, rsb_rows, diag = [], [], collections.Counter()
    want = collections.defaultdict(list)
    for r in RSB["rows_middle_named"]:
        want[r["date"]].append(r)
    for m in B.collect_matches():
        M = S.Match(m, {})
        F = M.frames
        for a, b in zip(M.clock, M.clock[1:]):
            if 0 < b - a <= 8:
                diag[f"clock刻み{b - a}単位"] += 1
        # A: Q-027 pass_rows と同じ門（press-scenes の再抽出を全サードへ）
        for e in M.events:
            if e["eventType"] not in FM.PASS_TYPES:
                continue
            if e["flags"] & (FM.THROW_BIT | FM.FK_BIT | FM.CORNER_BIT):
                continue
            team = e["team"]; other = "away" if team == "home" else "home"
            i = e["_i"]
            if M.in_sp(team, i) or e["eventType"] != 7:
                continue
            s = M.s_of(team); per = F[i]["per"]
            lx0, ay0 = M.conv(per, e["lat"], e["lon"]); lx0, ay0 = s * lx0, s * ay0
            ci = M.by_tick.get(e.get("completionTick"))
            if ci is None or ci < i or e["receiverSlot"] == FM.EVENT_NO_RECEIVER:
                continue
            j = min(ci + 1, len(F) - 1)
            if F[j]["per"] != per or F[j]["pos"].get(e["receiverId"]) is None:
                continue
            end = M.frame_after(j, 10)
            loss = None
            for k in range(j, len(F)):
                if F[k]["per"] != per:
                    break
                if F[k]["poss"] == other:
                    loss = k; break
            sec = lambda k: round((M.clock[k] - M.clock[j]) / 4, 2) if k is not None else None
            passes.append(dict(
                date=m["date"], side="ノジマ" if team == M.noj else "相手",
                minute=round(F[i]["dt"] / 240, 1), passer_id=e["playerId"],
                lx0=round(lx0, 2), ay0=round(ay0, 2), third0=FM.third_of(ay0, M.halfL),
                loss_10s=loss is not None and loss <= end,
                loss_sec=sec(loss), window_end_sec=sec(end)))
        # B: 右SB明細の行を生フレームへ戻し、線越えを11秒まで
        line = M.halfL / 3
        for r in want[m["date"]]:
            i = r["frame_i"]
            assert F[i]["pos"].get(r["receiver_id"]) is not None, (m["date"], i)
            cross, loss = None, None
            for k in range(i, M.frame_after(i, 11) + 1):
                if F[k]["poss"] == M.opp:
                    loss = k; break
                if cross is None and F[k]["bay"] > line:
                    cross = k
            sec = lambda k: round((M.clock[k] - M.clock[i]) / 4, 2) if k is not None else None
            x = dict(r, cross_sec_11=sec(cross), loss_sec_11win=sec(loss),
                     window_end_sec=sec(M.frame_after(i, 10)))
            # 原判定の再現: 10秒以内の線越え＝final_10s、越えた秒数も一致
            assert (x["cross_sec_11"] is not None and x["cross_sec_11"] <= 10) == r["final_10s"], x
            if r["cross_sec"] is not None:
                assert x["cross_sec_11"] == r["cross_sec"], x
            rsb_rows.append({k: x[k] for k in (
                "date", "opponent", "beleza", "minute", "frame_i", "receiver_id",
                "receiver", "lx", "ay", "lane5", "nearest_band", "accident", "halfL",
                "final_10s", "cross_sec", "cross_sec_11", "loss_sec", "loss_sec_11win",
                "window_end_sec")})
        print(m["date"], "パス累計", len(passes), "右SB累計", len(rsb_rows), flush=True)
    key = lambda r: (r["date"], r["side"], r["minute"], r["passer_id"], r["lx0"],
                     r["ay0"], r["third0"], r["loss_10s"])
    a = collections.Counter(map(key, passes))
    b = collections.Counter(map(key, PRESS["rows"]))
    assert a == b, ("Q-047明細と不一致", list((a - b).items())[:3], list((b - a).items())[:3])
    sh = [r for r in rsb_rows if r["receiver_id"] == SHIMA]
    assert len(rsb_rows) == 1977 and len(sh) == 181 and sum(r["final_10s"] for r in sh) == 143
    return passes, rsb_rows, diag


# ---------------------------------------------------------------- 境界の数え方
def boundary(rows, tkey, verdict, delta):
    """境界±δ: 内側=判定ありで時刻が (10-δ, 10]、外側=判定なしで (10, 10+δ]。"""
    inside = [r for r in rows if r[verdict] and r[tkey] is not None
              and 10 - delta < r[tkey] <= 10]
    outside = [r for r in rows if not r[verdict] and r[tkey] is not None
               and 10 < r[tkey] <= 10 + delta]
    return inside, outside


def group_table(rows, tkey="loss_sec", verdict="loss_10s"):
    n, k = len(rows), sum(r[verdict] for r in rows)
    out = dict(n=n, k=k, pct=pct(k, n),
               窓が10秒未満=sum(r["window_end_sec"] < 10 for r in rows),
               時刻なし_ピリオド内に交代なし=sum(r[tkey] is None for r in rows))
    for d in DELTAS:
        ins, outs = boundary(rows, tkey, verdict, d)
        out[f"δ{d}"] = dict(
            内側境界=len(ins), 外側境界=len(outs),
            境界合計=len(ins) + len(outs),
            境界の分母比_pct=pct(len(ins) + len(outs), n),
            率の下限_内側全部外へ=pct(k - len(ins), n),
            率の上限_外側全部内へ=pct(k + len(outs), n),
            遅れだけなら上限=pct(k + len(outs), n))
    return out


def diff_bounds(a_rows, b_rows, tkey="loss_sec", verdict="loss_10s"):
    """差 = a率 − b率（ポイント）。敵対的上限と遅れだけの範囲。"""
    def kn(rs): return sum(r[verdict] for r in rs), len(rs)
    (ka, na), (kb, nb) = kn(a_rows), kn(b_rows)
    out = dict(差_pp=round(100 * ka / na - 100 * kb / nb, 2))
    for d in DELTAS:
        ia, oa = boundary(a_rows, tkey, verdict, d)
        ib, ob = boundary(b_rows, tkey, verdict, d)
        out[f"δ{d}"] = dict(
            敵対的_差の最小=round(100 * (ka - len(ia)) / na - 100 * (kb + len(ob)) / nb, 2),
            敵対的_差の最大=round(100 * (ka + len(oa)) / na - 100 * (kb - len(ib)) / nb, 2),
            遅れだけ_差の最小=round(100 * ka / na - 100 * (kb + len(ob)) / nb, 2),
            遅れだけ_差の最大=round(100 * (ka + len(oa)) / na - 100 * kb / nb, 2),
            動ける行数=len(ia) + len(oa) + len(ib) + len(ob))
    return out


def press_tables(passes):
    bands = {"全体": (0, 999), "75分より前": (0, 75), "75〜84分": (75, 84),
              "84分以降": (84, 999), "75分以降": (75, 999)}
    out = {}
    for third in ("自陣サード", "ミドルサード", "ファイナルサード"):
        sub = [r for r in passes if r["third0"] == third]
        use = bands if third == "自陣サード" else {"全体": (0, 999)}
        out[third] = {}
        for name, (lo, hi) in use.items():
            rs = {s: [r for r in sub if r["side"] == s and lo <= r["minute"] < hi]
                  for s in ("ノジマ", "相手")}
            out[third][name] = dict(
                ノジマ=group_table(rs["ノジマ"]), 相手=group_table(rs["相手"]),
                差_相手引くノジマ=diff_bounds(rs["相手"], rs["ノジマ"]))
    return out


# ---------------------------------------------------------------- 右SB
STRATA = {
    "事前固定（距離帯3）": lambda r: (r["nearest_band"],),
    "＋レーン5＋等分4帯（提案）": lambda r: (
        r["nearest_band"], r["lane5"],
        min(3, math.floor((r["ay"] + r["halfL"] / 3) / (r["halfL"] / 6)))),
}


def expected_diff(rows, verdict_of, key):
    agg = collections.defaultdict(lambda: [0, 0])
    for y in rows:
        if y["receiver_id"] == SHIMA:
            continue
        t = agg[key(y)]; t[0] += bool(verdict_of(y)); t[1] += 1
    sub = [r for r in rows if r["receiver_id"] == SHIMA]
    exp = sum(agg[key(x)][0] / agg[key(x)][1] for x in sub if agg[key(x)][1])
    k = sum(bool(verdict_of(x)) for x in sub)
    return dict(k=k, n=len(sub), pct=pct(k, len(sub)), expected_k=round(exp, 2),
                diff_pp=round(100 * (k - exp) / len(sub), 2))


def rsb_tables(rows):
    sh = [r for r in rows if r["receiver_id"] == SHIMA]
    others = [r for r in rows if r["receiver_id"] != SHIMA]
    out = dict(
        Shimabukuro到達=group_table(sh, "cross_sec_11", "final_10s"),
        他の味方到達=group_table(others, "cross_sec_11", "final_10s"),
        Shimabukuro喪失=dict(n=181, k=sum(r["loss_sec"] is not None and r["loss_sec"] <= 10
                                          for r in sh)),
        期待値との差={}, 喪失直前の線越え={})
    # Shimabukuro の10秒以内喪失（保持表示そのもの。Q-042 は63/181回）
    for r in rows:
        r["_loss10"] = r["loss_sec"] is not None and r["loss_sec"] <= 10
    out["Shimabukuro喪失"] = group_table(sh, "loss_sec", "_loss10")
    for d in DELTAS:
        # 遅れが効く唯一の経路: 表示喪失の手前δ以内に線を越えた到達回
        f = lambda rs: [r for r in rs if r["final_10s"] and r["loss_sec"] is not None
                        and 0 <= r["loss_sec"] - r["cross_sec_11"] <= d]
        out["喪失直前の線越え"][f"δ{d}"] = dict(
            Shimabukuro=len(f(sh)), Shimabukuro分母_到達=sum(r["final_10s"] for r in sh),
            他の味方=len(f(others)), 他の味方分母_到達=sum(r["final_10s"] for r in others))
    for sname, key in STRATA.items():
        t = {"原判定": expected_diff(rows, lambda r: r["final_10s"], key)}
        for d in DELTAS:
            ins = {id(r) for r in boundary(rows, "cross_sec_11", "final_10s", d)[0]}
            outs = {id(r) for r in boundary(rows, "cross_sec_11", "final_10s", d)[1]}
            late = {id(r) for r in rows if r["final_10s"] and r["loss_sec"] is not None
                    and 0 <= r["loss_sec"] - r["cross_sec_11"] <= d}
            # 敵対的最小: 本人の内側境界を外へ＋味方の外側境界を内へ（期待値が上がる）
            t[f"δ{d}_敵対的最小"] = expected_diff(rows, lambda r: (
                r["final_10s"] and not (r["receiver_id"] == SHIMA and id(r) in ins)
                or (r["receiver_id"] != SHIMA and id(r) in outs)), key)
            t[f"δ{d}_敵対的最大"] = expected_diff(rows, lambda r: (
                r["final_10s"] and not (r["receiver_id"] != SHIMA and id(r) in ins)
                or (r["receiver_id"] == SHIMA and id(r) in outs)), key)
            # 遅れだけ（窓がδ長い）: 喪失直前δの線越えを両側とも落とす／本人だけ落とす
            t[f"δ{d}_遅れ_両側落とし"] = expected_diff(
                rows, lambda r: r["final_10s"] and id(r) not in late, key)
            t[f"δ{d}_遅れ_本人だけ最悪"] = expected_diff(rows, lambda r: (
                r["final_10s"] and not (r["receiver_id"] == SHIMA and id(r) in late)), key)
        out["期待値との差"][sname] = t
    return out


def figure(passes, rsb, press):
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
    own = [r for r in passes if r["third0"] == "自陣サード"]
    for ax, (rows, tkey, title, cols) in zip(axes[:2], [
            (own, "loss_sec", "A 自陣サード起点: 保持表示交代までの秒数\n（縦線=10秒境界、帯=±0.5秒）",
             (("ノジマ", "#1a7f4b"), ("相手", "#c0392b"))),
            (rsb, "cross_sec_11", "B ミドルサード受領: 線を越えた秒数\n（11秒まで・喪失手前で停止）",
             (("Shimabukuro", "#1a7f4b"), ("他の味方", "#888888")))]):
        for lab, col in cols:
            sub = [r for r in rows if (r.get("side") == lab if "side" in r else
                   (r["receiver_id"] == SHIMA) == (lab == "Shimabukuro"))]
            ts = [r[tkey] for r in sub if r[tkey] is not None and r[tkey] <= 14]
            ax.hist(ts, bins=[x / 2 for x in range(0, 29)], histtype="step",
                    linewidth=2, color=col, label=f"{lab}（分母{len(sub)}）")
        ax.axvline(10, color="black", linewidth=1.5)
        ax.axvspan(9.5, 10.5, color="#FFD400", alpha=0.35)
        ax.set_xlabel("秒"); ax.set_title(title, fontsize=10.5)
        ax.grid(alpha=0.25); ax.legend(fontsize=9)
    ax = axes[2]
    names = ["全体", "75分より前", "75〜84分", "84分以降", "75分以降"]
    for i, nm in enumerate(names):
        d = press["自陣サード"][nm]["差_相手引くノジマ"]
        ax.plot([d["δ0.5"]["敵対的_差の最小"], d["δ0.5"]["敵対的_差の最大"]],
                [i, i], color="#c0392b", linewidth=3, alpha=0.45,
                label="±0.5秒 敵対的上限" if i == 0 else None)
        ax.plot([d["δ0.5"]["遅れだけ_差の最小"], d["δ0.5"]["遅れだけ_差の最大"]],
                [i, i], color="#1a7f4b", linewidth=3,
                label="遅れ0.5秒だけの範囲" if i == 0 else None)
        ax.plot(d["差_pp"], i, "ko", ms=6)
        ax.text(d["差_pp"], i + 0.22, f"{d['差_pp']:+.1f}", ha="center", fontsize=9)
    ax.axvline(0, color="black", linewidth=1)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=10)
    ax.invert_yaxis(); ax.set_xlabel("差（相手−ノジマ、ポイント）")
    ax.set_title("C 自陣サードの差は境界の行で\nどこまで動けるか", fontsize=10.5)
    ax.grid(alpha=0.25); ax.legend(fontsize=8.5, loc="lower right")
    fig.suptitle("10秒窓境界の感度（Q-060、9試合。判定は動かしていない）",
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(BASE / f"{STEM}.png", dpi=160)


def main():
    passes, rsb, diag = extract()
    press, rsb_t = press_tables(passes), rsb_tables(rsb)
    for r in rsb:
        r.pop("_loss10", None)
    near = lambda rows, t: [r for r in rows if r[t] is not None and 9 <= r[t] <= 11]
    out = dict(
        title="Q-060 保持表示の遅れと10秒窓境界の感度",
        definitions="スクリプト冒頭のdocstringが正。δ=0.25（Q-051目視の上限）/0.5（2倍）/1.0（参考）",
        checks=dict(Q047明細8733行="日付・側・分・出し手・起点座標・サード・判定 不一致0件",
                    右SB1977行="原判定とcross_sec再現、Shimabukuro 143/181回",
                    clock刻み=dict(diag)),
        後方の非対称=press, 右SB=rsb_t,
        境界行明細=dict(
            パス_喪失9から11秒=near(passes, "loss_sec"),
            右SB_線越え9から11秒=near(rsb, "cross_sec_11")))
    (BASE / f"{STEM}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    figure(passes, rsb, press)
    print(json.dumps(dict(診断=dict(diag), 後方=press, 右SB=rsb_t),
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
