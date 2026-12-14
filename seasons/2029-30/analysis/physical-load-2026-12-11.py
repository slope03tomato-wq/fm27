#!/usr/bin/env python3
"""Q-057 選手別フィジカルと疲労の記録（2026-12-11夜）。

監督観察（2026-12-07）「展開によっては70分以降もチームとしてプレスはできるが、
DM・CMはどのポジションより疲労が早く交代を多く使い、中盤3枚はボールロストも
多い」を、出場時間と走行距離の範囲で記録にする。ROUTINE.md の約束どおり
コンディションは読まない（フレーム内の overallPhysicalCondition / matchSharpness
相当ビットは、パーサが同期のために読み飛ばすだけで記録・集計しない）。
したがって本記録が測るのは「量の出方」であって疲労そのものではない。
交代タイミング変更の提案はしない。決定C維持。

事前に固定した定義（結果を見てから動かさない）:
- フレーム間隔: displayTick 240/分 = 4フレーム/秒（0.25秒）。座標はcm量子化。
- 主距離 = フレーム内の FM 自身の累積 distanceM（整数m）の差分。
  座標差分の合計は検算用に併記する（生／再配置ジャンプ除外／平滑化・間引き感度）。
- 再配置ジャンプ = 1フレーム（0.25秒）で2.5m超（10m/s超）の座標移動。
  FM が止まった時間の再配置を圧縮したもので、distanceM にはその一部が入る。
- 速度 = フレームの speed フィールド（cm/s推定をm/sへ。第9節9と同じ扱い）。
  高速走行 = 5.5m/s以上（19.8km/h）、スプリント帯 = 7.0m/s以上（25.2km/h）。
  FIFA系の一般的な帯（HSR 19.8〜25.2km/h、sprint >25.2km/h）をそのまま使う。
  女子向けの低い帯もあるが、FM 内の比較が目的なので一般帯で固定し、
  絶対水準を現実の女子サッカーと混ぜない。
- 高速走行距離・スプリント帯距離 = 該当フレームの speed×0.25秒の合計。
- スプリント回数（本記録の定義）= speed>=7.0m/s が合計0.5秒以上続く区間。
  0.75秒以下の途切れは同じ1回につなぐ。FM 公式の sprints とは定義が違う
  可能性があるため、シーズン枠の増分と照合して差を明記する。
- 時間帯はピリオドを分けた6帯: 0-15 / 15-30 / 30-45+（前ピリオドの残り全部）/
  45-60 / 60-75 / 75-終了。率はピッチ上の実時間（フレーム数/240分）で割る。
  90分制で書き、前半／後半と表現しない（帯の定義説明でのみピリオドと言う）。
- 位置グループはメタデータの position。例外は Mayu Otake（異常レコードで
  position=GK。Q-020。戦術画面どおり ST に置く。生値は position_raw に残す）。

検算: (1) distanceM 最終値 vs シーズンスタッツ枠 distanceKmTimes10 の
試合間増分（Q-030 のきれいな6区間、単一試合だけを挟む区間）。
(2) 本記録のスプリント回数 vs 同 sprints 増分。
(3) 座標合計（生・ジャンプ除外・1秒移動平均・1/2/5秒間引き）vs distanceM。

1分区間基盤（minute-bins-canonical-2026-12-11.json）との接続はノジマ選手の
受領＋完了パス（以下「関与」）で、45〜48分は両ピリオドが同じ整数分に入るため
接続集計から外す（記録本体の帯はピリオドを分けているので無傷）。

出力: physical-load-2026-12-11.json（選手×試合×帯の明細＋ノジマ選手×分＋要約）、
physical-load-2026-12-11.png（図1点）。報告書 .md は手書き。
再実行: python3 physical-load-2026-12-11.py（9試合フレーム解析で数分）
"""
import collections
import json
import math
import pathlib
import statistics
import struct
import zlib

import fmlens_metadata as fm

BASE = pathlib.Path(__file__).resolve().parent
HSR, SPRINT, JUMP_M = 5.5, 7.0, 2.5
BANDS = ["0-15分", "15-30分", "30-45+分", "45-60分", "60-75分", "75分-終了"]
OTAKE = 2000335276
GROUP = {"GK": "GK", "SW": "CB", "DC": "CB", "DL": "SB/WB", "DR": "SB/WB",
         "WBL": "SB/WB", "WBR": "SB/WB", "DM": "DM", "MC": "CM",
         "ML": "AM/WG", "MR": "AM/WG", "AML": "AM/WG", "AMR": "AM/WG",
         "AMC": "AM/WG", "ST": "ST"}


# ---------- fmlens パーサ（既存 build_cross_ledger / unaggregated と同じ形式。
# 速度と distanceM と交代分だけ保持し、コンディション系ビットは記録しない） ----------
class R:
    __slots__ = ("b", "o")
    def __init__(s, b): s.b = b; s.o = 0
    def byte(s): v = s.b[s.o]; s.o += 1; return v
    def sbyte(s): v = struct.unpack_from("<b", s.b, s.o)[0]; s.o += 1; return v
    def u16(s): v = struct.unpack_from("<H", s.b, s.o)[0]; s.o += 2; return v
    def i16(s): v = struct.unpack_from("<h", s.b, s.o)[0]; s.o += 2; return v
    def u32(s): v = struct.unpack_from("<I", s.b, s.o)[0]; s.o += 4; return v
    def i32(s): v = struct.unpack_from("<i", s.b, s.o)[0]; s.o += 4; return v
    def f32(s): v = struct.unpack_from("<f", s.b, s.o)[0]; s.o += 4; return v
    def bytes(s, n): v = s.b[s.o:s.o + n]; s.o += n; return v
    def varuint(s):
        r = sh = 0
        while True:
            x = s.b[s.o]; s.o += 1; r |= (x & 0x7f) << sh; sh += 7
            if not x & 0x80: return r
    def varint(s):
        raw = s.varuint(); return (raw >> 1) ^ -(raw & 1)
    def floatxor(s, prev):
        bits = struct.unpack("<I", struct.pack("<f", prev))[0] ^ s.varuint()
        return struct.unpack("<f", struct.pack("<I", bits & 0xffffffff))[0]
    def string(s): return s.bytes(s.varuint()).decode()
    @property
    def atEnd(s): return s.o >= len(s.b)


DIAG = collections.Counter()


def read_team(r, prev):
    mask = r.varuint(); out = list(prev) if prev else [0] * 25
    for bit in range(25):
        if mask >> bit & 1:
            out[bit] = r.floatxor(out[bit]) if bit == 1 else out[bit] + r.varint()
    return out


# player = [slot, pid, team, x, y, speed, on, distM, subOnMin, subOffMin]
def fields(r, p, mask):
    has = lambda b: (mask >> b) & 1
    if has(0): r.varuint()
    if has(1): r.byte()
    if has(2): p[6] = r.byte() != 0
    for bit in range(3, 9):
        if has(bit):
            v = r.varint()
            if bit == 3: p[8] = v
            if bit == 4: p[9] = v
    if has(9): r.varuint()
    if has(10): r.varuint()
    for bit in range(11, 43):
        if bit == 36: continue
        if bit == 37 and has(36):
            DIAG["bit36_distance_float"] += 1; r.varuint()
        if has(bit): r.varint()  # 37/38（コンディション系）含め値は記録しない
    if has(43): r.varint()
    return p


COMPACT = ((1 << 44) - 1) & ~(1 << 36)


def full_player(r):
    slot = r.varuint(); pid = r.varint(); team = "away" if r.byte() == 1 else "home"
    x = r.i16() / 100; y = r.i16() / 100; speed = r.varuint(); r.varuint()  # angle
    p = [slot, pid, team, x, y, speed, False, 0, 0, 0]
    fields(r, p, COMPACT); p[7] = r.varint()
    return p


def skip_event(r):
    r.varint(); r.varint(); r.f32(); r.f32(); r.byte()
    for _ in range(8): r.varint()
    r.bytes(r.varuint() * 8)


def skip_tail(r, fn):
    r.varuint()
    for _ in range(r.varuint()): fn(r)


def skip_mom(r): r.f32(); r.varint(); r.varint(); r.varint()


def skip_rating(r, n):
    if not r.byte(): return
    mm = r.varuint()
    if mm & 1: r.varuint()
    if mm & 2: r.byte()
    if mm & 4: r.byte()
    for _ in range(n):
        mask = r.varuint(); has = lambda b: (mask >> b) & 1
        if has(0):
            ch = r.varuint()
            for i in range(36):
                if ch >> i & 1: r.byte()
        for bit in (1, 2):
            if has(bit): r.varint()
        for bit in (3, 4, 5):
            if has(bit): r.sbyte()
        for bit in (6, 7, 8):
            if has(bit): r.byte()
        if has(9): r.varint()
        if has(11): r.varuint()
        if has(13): r.varuint()
        for bit in (14, 15):
            if has(bit): r.sbyte()
        if has(16): r.varint()
        if has(18): r.varuint(); r.bytes(r.varuint() * 16)
        for bit in (19, 20, 21, 22):
            if has(bit): r.byte()


def skip_tactics(r):
    m = r.byte()
    if m in (0, 1): return
    if m == 2: r.string(); return
    if m == 3: r.bytes(r.varuint()); return
    raise ValueError(m)


def parse(path, cb):
    r = R(pathlib.Path(path).read_bytes())
    assert r.bytes(8) == b"FMLENS2\x00"
    r.u16(); r.u16(); r.o = r.u32()
    while not r.atEnd:
        rt = r.byte()
        if rt in (1, 5, 7, 3):
            ln = r.u32(); r.u32(); r.bytes(ln)
        elif rt == 4:
            ln = r.u32(); r.u32(); r.bytes(ln); break
        elif rt == 2:
            tail = r.bytes(28); r.u32(); hr = R(tail)
            hr.u32(); comp = hr.u16(); hr.i32(); hr.i32()
            fc = hr.u16(); ulen = hr.u32(); clen = hr.u32(); hr.u32()
            payload = r.bytes(clen)
            if comp == 1: payload = zlib.decompress(payload)
            assert len(payload) == ulen
            read_frames(payload, fc, cb)
        else:
            raise ValueError(rt)


def read_frames(payload, fc, cb):
    r = R(payload); prev = None
    for _ in range(fc):
        flags = r.byte(); roster = flags & 1; pitch = flags & 2
        seq = (prev["seq"] if prev else 0) + r.varint()
        tick = (prev["tick"] if prev else 0) + r.varint()
        dtick = (prev["dtick"] if prev else 0) + r.varint()
        cap = (prev["cap"] if prev else 0) + r.varint()
        period = (prev["period"] if prev else 0) + r.varint()
        poss = {0: None, 1: "home", 2: "away"}[r.byte()]; r.varuint()
        bx = (prev["bx"] if prev else 0) + (r.varint() if flags & 4 else 0)
        by = (prev["by"] if prev else 0) + (r.varint() if flags & 8 else 0)
        bz = (prev["bz"] if prev else 0) + (r.varint() if flags & 16 else 0)
        if pitch: r.f32(); r.f32()
        home = read_team(r, prev["home"] if prev else None)
        away = read_team(r, prev["away"] if prev else None)
        if roster:
            players = [full_player(r) for _ in range(r.varuint())]
            DIAG["roster_frames"] += 1
        else:
            players = []
            for prior in prev["players"]:
                qx = round(prior[3] * 100) + r.varint()
                qy = round(prior[4] * 100) + r.varint()
                pf = r.byte(); p = list(prior); p[3] = qx / 100; p[4] = qy / 100
                if pf & 4: p[5] = prior[5] + r.varint()
                if pf & 8: r.varint()  # angle 差分（本記録では使わない）
                fields(r, p, r.varuint() if pf & 1 else 0)
                if pf & 2: p[7] = prior[7] + r.varint()
                players.append(p)
        skip_tail(r, skip_event); skip_tail(r, skip_mom); skip_tail(r, skip_mom)
        skip_rating(r, len(players)); skip_tactics(r)
        fr = dict(seq=seq, tick=tick, dtick=dtick, cap=cap, period=period,
                  poss=poss, bx=bx, by=by, bz=bz, home=home, away=away,
                  players=players)
        cb(fr); prev = fr


# ---------- 集計 ----------
def band_of(period, minute):
    if period == 1:
        return BANDS[0] if minute < 15 else BANDS[1] if minute < 30 else BANDS[2]
    return BANDS[3] if minute < 60 else BANDS[4] if minute < 75 else BANDS[5]


def sprint_episodes(flags):
    """flags: フレームごとの speed>=7.0 か。0.75秒（3フレーム）以下の途切れを
    つなぎ、閾値以上の合計が0.5秒（2フレーム）以上の区間を1回とする。
    戻りは開始インデックスの列。"""
    idx = [i for i, f in enumerate(flags) if f]
    if not idx: return []
    groups, cur = [], [idx[0]]
    for i in idx[1:]:
        if i - cur[-1] <= 4: cur.append(i)
        else: groups.append(cur); cur = [i]
    groups.append(cur)
    return [g[0] for g in groups if len(g) >= 2]


def segments(frames):
    """period 1 と、period 2 の時計が45分へ戻った後。間の静止フレームは捨てる。"""
    p1 = [f for f in frames if f["period"] == 1]
    p2 = [f for f in frames if f["period"] == 2]
    start = 0
    for i in range(1, len(p2)):
        if p2[i]["dtick"] < p2[i - 1]["dtick"]:
            start = i; break
    return [p1, p2[start:]], start


def mean(xs): return round(statistics.mean(xs), 2) if xs else None
def med(xs): return round(statistics.median(xs), 2) if xs else None


def corr(pairs):
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    if len(pairs) < 3: return dict(n=len(pairs), r=None)
    xs, ys = zip(*pairs)
    if statistics.pstdev(xs) == 0 or statistics.pstdev(ys) == 0:
        return dict(n=len(pairs), r=None)
    return dict(n=len(pairs), r=round(statistics.correlation(xs, ys), 3))


def main():
    bins = json.loads((BASE / "minute-bins-canonical-2026-12-11.json").read_text())
    match_info = {}
    for row in bins["rows"]:
        match_info[row["date"]] = dict(opponent=row["opponent"],
                                       nojima_side=row["nojima_side"])
    paths = {p.name[:10]: p for p in (BASE / "data/2029-30/fmlens").glob("*.fmlens")}
    assert set(paths) == set(match_info), (sorted(paths), sorted(match_info))

    band_rows, minute_rows, player_matches, diag_matches = [], [], [], {}
    season = {}   # date -> pid -> usable season stats（試合前時点）
    for date in sorted(paths):
        meta = [m for m in fm.read_metadata_timeline(paths[date]) if m["players"]][-1]
        info = {p["playerId"]: p for p in meta["players"]}
        season[date] = {p["playerId"]: fm.usable_season_stats(p) for p in meta["players"]}
        frames = []
        parse(paths[date], frames.append)
        segs, dropped = segments(frames)
        side = match_info[date]["nojima_side"]
        diag = collections.Counter(frames_total=len(frames),
                                   period2_static_dropped=dropped)
        dtick_diffs = collections.Counter()
        poss_band = collections.defaultdict(collections.Counter)
        # pid -> band -> Counter / pid -> minute -> Counter / pid -> 系列
        agg = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
        magg = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
        series = collections.defaultdict(list)   # pid -> [(seg, band, speed, on)]
        points = collections.defaultdict(lambda: collections.defaultdict(list))
        first_on, last_state = {}, {}
        for si, seg in enumerate(segs):
            for f in seg:
                for p in f["players"]:
                    last_state[p[1]] = p
                    if p[6] and p[1] not in first_on:
                        first_on[p[1]] = (f["period"], f["dtick"] / 240)
            for a, b in zip(seg, seg[1:]):
                dtick_diffs[b["dtick"] - a["dtick"]] += 1
                minute = b["dtick"] / 240
                band = band_of(b["period"], minute)
                poss_band[band][b["poss"] or "none"] += 1
                for pa, pb in zip(a["players"], b["players"]):
                    pid = pb[1]
                    series[pid].append((si, band, pb[5] / 100, bool(pa[6] and pb[6])))
                    if not (pa[6] and pb[6]):
                        continue
                    step = math.hypot(pb[3] - pa[3], pb[4] - pa[4])
                    v = pb[5] / 100
                    c = agg[pid][band]
                    c["frames"] += 1
                    c["dist_fm_m"] += pb[7] - pa[7]
                    c["coord_raw_m"] += step
                    c["speed_integral_m"] += v / 4
                    if step > JUMP_M:
                        c["jumps"] += 1; c["jump_coord_m"] += step
                        c["jump_dist_fm_m"] += pb[7] - pa[7]
                        diag["jumps"] += 1
                    else:
                        c["coord_clean_m"] += step
                    if step == 0: c["zero_steps"] += 1
                    if v >= HSR: c["hsr_m"] += v / 4; c["hsr_frames"] += 1
                    if v >= SPRINT: c["sprint_band_m"] += v / 4
                    c["max_speed"] = max(c["max_speed"], v)
                    if pb[2] == side:
                        m = magg[pid][int(minute)]
                        m["frames"] += 1; m["dist_fm_m"] += pb[7] - pa[7]
                        if v >= HSR: m["hsr_m"] += v / 4
                        m["periods"] = m.get("periods", 0) | (1 << b["period"])
                # 平滑化感度用の座標列（ピッチ上のみ）
                for pb in b["players"]:
                    if pb[6]: points[pb[1]][si].append((pb[3], pb[4]))
        # スプリント回数（開始帯へ帰属）
        sprint_counts = collections.defaultdict(collections.Counter)
        for pid, rows in series.items():
            for si in (0, 1):
                sub = [r for r in rows if r[0] == si]
                flags = [r[3] and r[2] >= SPRINT for r in sub]
                for i in sprint_episodes(flags):
                    sprint_counts[pid][sub[i][1]] += 1
        starters = {pid for pid, (per, mn) in first_on.items() if per == 1 and mn < 1}
        for pid, bands in agg.items():
            pl = info.get(pid, {})
            raw_pos = pl.get("position")
            pos = "ST" if pid == OTAKE else raw_pos
            st = last_state[pid]
            total = collections.Counter()
            for band in BANDS:
                c = bands.get(band)
                if not c or not c["frames"]: continue
                minutes = c["frames"] / 240
                row = dict(date=date, opponent=match_info[date]["opponent"],
                           pid=pid, name=pl.get("displayName"),
                           team="ノジマ" if st[2] == side else "相手",
                           position_raw=raw_pos, position=pos,
                           group=GROUP.get(pos), starter=pid in starters,
                           band=band, minutes=round(minutes, 2),
                           dist_fm_m=int(c["dist_fm_m"]),
                           m_per_min=round(c["dist_fm_m"] / minutes, 1),
                           hsr_m=round(c["hsr_m"], 1),
                           hsr_m_per_min=round(c["hsr_m"] / minutes, 1),
                           sprint_band_m=round(c["sprint_band_m"], 1),
                           sprints_own_def=int(sprint_counts[pid][band]),
                           max_speed_m_s=round(c["max_speed"], 2),
                           coord_raw_m=round(c["coord_raw_m"], 1),
                           coord_clean_m=round(c["coord_clean_m"], 1),
                           jumps=int(c["jumps"]),
                           jump_dist_fm_m=int(c["jump_dist_fm_m"]),
                           zero_step_share=round(c["zero_steps"] / c["frames"], 3))
                band_rows.append(row)
                for k in ("frames", "dist_fm_m", "coord_raw_m", "coord_clean_m",
                          "speed_integral_m", "hsr_m", "sprint_band_m", "jumps",
                          "jump_dist_fm_m", "jump_coord_m", "zero_steps"):
                    total[k] += c[k]
                total["max_speed"] = max(total["max_speed"], c["max_speed"])
            # 平滑化・間引き感度（ジャンプは間隔比例の上限で除外）
            variants = {}
            for k, label in ((4, "coord_every_1s_m"), (8, "coord_every_2s_m"),
                             (20, "coord_every_5s_m")):
                tot = 0.0
                for pts in points[pid].values():
                    q = pts[::k]
                    tot += sum(d for d in (math.hypot(b[0] - a[0], b[1] - a[1])
                                           for a, b in zip(q, q[1:]))
                               if d <= JUMP_M * k)
                variants[label] = round(tot)
            ma = 0.0
            for pts in points[pid].values():
                if len(pts) > 4:
                    sm = [(sum(p[0] for p in pts[i:i + 4]) / 4,
                           sum(p[1] for p in pts[i:i + 4]) / 4)
                          for i in range(len(pts) - 3)]
                    ma += sum(d for d in (math.hypot(b[0] - a[0], b[1] - a[1])
                                          for a, b in zip(sm, sm[1:]))
                              if d <= JUMP_M)
            variants["coord_ma1s_m"] = round(ma)
            minutes = total["frames"] / 240
            player_matches.append(dict(
                date=date, opponent=match_info[date]["opponent"], pid=pid,
                name=pl.get("displayName"),
                team="ノジマ" if st[2] == side else "相手",
                position_raw=raw_pos, position=pos, group=GROUP.get(pos),
                starter=pid in starters, minutes=round(minutes, 1),
                sub_on_minute=st[8] or None, sub_off_minute=st[9] or None,
                dist_fm_m=int(total["dist_fm_m"]),
                dist_fm_final_field=int(st[7]),
                m_per_min=round(total["dist_fm_m"] / minutes, 1) if minutes else None,
                hsr_m=round(total["hsr_m"]), sprint_band_m=round(total["sprint_band_m"]),
                sprints_own_def=int(sum(sprint_counts[pid].values())),
                max_speed_m_s=round(total["max_speed"], 2),
                coord_raw_m=round(total["coord_raw_m"]),
                coord_clean_m=round(total["coord_clean_m"]),
                speed_integral_m=round(total["speed_integral_m"]),
                jumps=int(total["jumps"]), jump_dist_fm_m=int(total["jump_dist_fm_m"]),
                jump_coord_m=round(total["jump_coord_m"]), **variants))
        for pid, mins in magg.items():
            for mn, c in sorted(mins.items()):
                minute_rows.append(dict(date=date, pid=pid, minute=mn,
                                        minutes=round(c["frames"] / 240, 3),
                                        dist_fm_m=int(c["dist_fm_m"]),
                                        hsr_m=round(c["hsr_m"], 1),
                                        both_periods=c["periods"] == 0b110))
        diag_matches[date] = dict(
            **diag, dtick_diffs={str(k): v for k, v in dtick_diffs.items()},
            clock_end_minute=round(segs[1][-1]["dtick"] / 240, 2) if segs[1] else None,
            period1_end_minute=round(segs[0][-1]["dtick"] / 240, 2) if segs[0] else None,
            possession_frames_by_band={b: dict(poss_band[b]) for b in BANDS},
            nojima_side=side)
        print(date, "frames", len(frames), "players", len(agg), "jumps", diag["jumps"])

    # ---------- 検算1・2: シーズン枠の試合間増分（Q-030 きれいな6区間） ----------
    q030 = json.loads((BASE / "fmlens-season-stats-check-2026-12-11.json").read_text())
    pm = {(r["date"], r["pid"]): r for r in player_matches}
    checks = []
    for iv in q030["checks"]["intervals"]:
        if not iv["clean"]: continue
        slot, d0, d1 = iv["competitionSlot"], iv["fromDate"], iv["toDate"]
        for pid in set(season[d0]) & set(season[d1]):
            a, b = season[d0][pid], season[d1][pid]
            if not a or not b or (d0, pid) not in pm: continue
            def det(s, k):
                x = (s or {}).get(slot) or {}
                return ((x.get("detailed") or {}).get(k)) or 0
            def base(s, k):
                return ((s or {}).get(slot) or {}).get(k) or 0
            if base(b, "minutes") - base(a, "minutes") <= 0: continue
            checks.append(dict(
                date=d0, pid=pid, name=pm[(d0, pid)]["name"], slot=slot,
                season_minutes=base(b, "minutes") - base(a, "minutes"),
                frame_minutes=pm[(d0, pid)]["minutes"],
                season_dist_m=(det(b, "distanceKmTimes10")
                               - det(a, "distanceKmTimes10")) * 100,
                frame_dist_fm_m=pm[(d0, pid)]["dist_fm_final_field"],
                season_sprints=det(b, "sprints") - det(a, "sprints"),
                own_sprints=pm[(d0, pid)]["sprints_own_def"],
                max_speed_m_s=pm[(d0, pid)]["max_speed_m_s"]))
    for c in checks:
        c["dist_diff_m"] = c["frame_dist_fm_m"] - c["season_dist_m"]
        c["sprint_diff"] = c["own_sprints"] - c["season_sprints"]

    # ---------- 要約 ----------
    fp = [r for r in player_matches if r["group"] != "GK" and r["minutes"] >= 45]
    def ratio(rows, k):
        return dict(n=len(rows),
                    median_ratio=med([r[k] / r["dist_fm_m"] for r in rows if r["dist_fm_m"]]),
                    median_diff_pct=med([(r[k] - r["dist_fm_m"]) / r["dist_fm_m"] * 100
                                         for r in rows if r["dist_fm_m"]]))
    validation = dict(
        season_increment=dict(
            n=len(checks),
            dist_diff_m=dict(median=med([c["dist_diff_m"] for c in checks]),
                             min=min(c["dist_diff_m"] for c in checks),
                             max=max(c["dist_diff_m"] for c in checks),
                             within_100m=sum(abs(c["dist_diff_m"]) <= 100 for c in checks),
                             note="シーズン枠は0.1km=100m刻み"),
            sprints=dict(season_median=med([c["season_sprints"] for c in checks]),
                         own_median=med([c["own_sprints"] for c in checks]),
                         diff_median=med([c["sprint_diff"] for c in checks]),
                         corr=corr([(c["season_sprints"], c["own_sprints"]) for c in checks])),
            rows=checks),
        coord_vs_fm_45min_fp={k: ratio(fp, k) for k in
                              ("coord_raw_m", "coord_clean_m", "speed_integral_m",
                               "coord_ma1s_m", "coord_every_1s_m", "coord_every_2s_m",
                               "coord_every_5s_m")},
        jumps=dict(player_matches=len(fp),
                   jumps_per_match_median=med([r["jumps"] for r in fp]),
                   jump_dist_fm_share_pct_median=med(
                       [r["jump_dist_fm_m"] / r["dist_fm_m"] * 100 for r in fp
                        if r["dist_fm_m"]])),
        parser_diag=dict(DIAG))

    def band_table(rows, min_minutes=10):
        out = {}
        for band in BANDS:
            sub = [r for r in rows if r["band"] == band and r["minutes"] >= min_minutes]
            out[band] = dict(n=len(sub), m_per_min=mean([r["m_per_min"] for r in sub]),
                             m_per_min_median=med([r["m_per_min"] for r in sub]),
                             hsr_m_per_min=mean([r["hsr_m_per_min"] for r in sub]),
                             sprints_per_15min=mean(
                                 [r["sprints_own_def"] / r["minutes"] * 15 for r in sub]))
        return out

    starters = [r for r in band_rows if r["starter"]]
    cohorts = {
        "ノジマ DM/CM": [r for r in starters if r["team"] == "ノジマ"
                         and r["group"] in ("DM", "CM")],
        "ノジマ その他FP": [r for r in starters if r["team"] == "ノジマ"
                            and r["group"] not in ("DM", "CM", "GK", None)],
        "相手 DM/CM": [r for r in starters if r["team"] == "相手"
                       and r["group"] in ("DM", "CM")],
        "相手 その他FP": [r for r in starters if r["team"] == "相手"
                          and r["group"] not in ("DM", "CM", "GK", None)],
    }
    by_cohort = {k: band_table(v) for k, v in cohorts.items()}
    by_group_nojima = {g: band_table([r for r in starters if r["team"] == "ノジマ"
                                      and r["group"] == g])
                       for g in ("CB", "SB/WB", "DM", "CM", "AM/WG", "ST")}

    # 対応のある変化: 同じ選手×試合で 0-30分（2帯の加重平均）対 各帯
    def paired(rows):
        by = collections.defaultdict(dict)
        for r in rows: by[(r["date"], r["pid"], r["name"])][r["band"]] = r
        out = {}
        for band in BANDS[2:]:
            d_m, d_h, names = [], [], []
            for key, bands in by.items():
                early = [bands[b] for b in BANDS[:2]
                         if b in bands and bands[b]["minutes"] >= 10]
                late = bands.get(band)
                if len(early) < 2 or not late or late["minutes"] < 10: continue
                em = sum(r["minutes"] for r in early)
                e_m = sum(r["dist_fm_m"] for r in early) / em
                e_h = sum(r["hsr_m"] for r in early) / em
                d_m.append(late["m_per_min"] - e_m)
                d_h.append(late["hsr_m_per_min"] - e_h)
                names.append(dict(date=key[0], name=key[2],
                                  early_m_per_min=round(e_m, 1),
                                  late_m_per_min=late["m_per_min"],
                                  early_hsr=round(e_h, 1),
                                  late_hsr=late["hsr_m_per_min"],
                                  late_minutes=late["minutes"]))
            out[band] = dict(n=len(d_m), m_per_min_change_mean=mean(d_m),
                             m_per_min_change_median=med(d_m),
                             hsr_change_mean=mean(d_h), hsr_change_median=med(d_h),
                             rows=names)
        return out
    paired_by_cohort = {k: paired(v) for k, v in cohorts.items()}

    # 交代: 先発の途中交代（フレームの subOff 分）
    subs = {}
    for label, rows in (("ノジマ", [r for r in player_matches if r["team"] == "ノジマ"]),
                        ("相手", [r for r in player_matches if r["team"] == "相手"])):
        subs[label] = {}
        for g in ("GK", "CB", "SB/WB", "DM", "CM", "AM/WG", "ST"):
            st = [r for r in rows if r["starter"] and r["group"] == g]
            off = [r for r in st if r["sub_off_minute"]]
            subs[label][g] = dict(
                starter_matches=len(st), subbed_off=len(off),
                off_minutes=sorted(r["sub_off_minute"] for r in off),
                minutes_median=med([r["minutes"] for r in st]),
                m_per_min_median=med([r["m_per_min"] for r in st]),
                hsr_m_median=med([r["hsr_m"] for r in st]))
    midfield_matches = [r for r in player_matches if r["team"] == "ノジマ"
                        and r["group"] in ("DM", "CM")]
    by_player = {}
    for pid in sorted({r["pid"] for r in player_matches if r["team"] == "ノジマ"}):
        rows = [r for r in player_matches if r["pid"] == pid]
        by_player[rows[0]["name"]] = dict(
            pid=pid, groups=sorted({r["group"] for r in rows if r["group"]}),
            matches=len(rows), starts=sum(r["starter"] for r in rows),
            minutes=round(sum(r["minutes"] for r in rows), 1),
            dist_km=round(sum(r["dist_fm_m"] for r in rows) / 1000, 2),
            m_per_min=round(sum(r["dist_fm_m"] for r in rows)
                            / sum(r["minutes"] for r in rows), 1),
            hsr_m_per_min=round(sum(r["hsr_m"] for r in rows)
                                / sum(r["minutes"] for r in rows), 1),
            sprints_own_def=sum(r["sprints_own_def"] for r in rows),
            max_speed_m_s=max(r["max_speed_m_s"] for r in rows),
            sub_off_minutes=[r["sub_off_minute"] for r in rows if r["sub_off_minute"]])

    # ---------- 1分区間基盤との接続（関与=受領+完了パス、45〜48分除外） ----------
    touch = collections.defaultdict(int)
    for row in bins["rows"]:
        for pid, c in (row.get("nojima_player_counts") or {}).items():
            touch[(row["date"], int(pid), row["minute"])] += (
                c.get("receptions", 0) + c.get("passes_completed_by", 0))
    windows = {"0-29分": (0, 29), "30-44分": (30, 44),
               "49-59分": (49, 59), "60-74分": (60, 74), "75分以降": (75, 200)}
    win_rows = []
    mmap = collections.defaultdict(list)
    for r in minute_rows: mmap[(r["date"], r["pid"])].append(r)
    pmmap = {(r["date"], r["pid"]): r for r in player_matches}
    for (date, pid), rows in mmap.items():
        base = pmmap.get((date, pid))
        if not base or base["group"] == "GK": continue
        for label, (lo, hi) in windows.items():
            sub = [r for r in rows if lo <= r["minute"] <= hi]
            minutes = sum(r["minutes"] for r in sub)
            if minutes < 8: continue
            t = sum(touch[(date, pid, r["minute"])] for r in sub)
            win_rows.append(dict(date=date, pid=pid, name=base["name"],
                                 group=base["group"], starter=base["starter"],
                                 window=label, minutes=round(minutes, 1),
                                 m_per_min=round(sum(r["dist_fm_m"] for r in sub) / minutes, 1),
                                 hsr_m_per_min=round(sum(r["hsr_m"] for r in sub) / minutes, 1),
                                 touches=t, touches_per_min=round(t / minutes, 3)))
    connection = dict(
        note="関与=受領+完了パス（minute-bins）。45〜48分は両ピリオド混在のため除外。"
             "窓に8分以上出ていた選手×試合×窓のみ",
        corr_all_windows=corr([(r["m_per_min"], r["touches_per_min"]) for r in win_rows]),
        corr_hsr=corr([(r["hsr_m_per_min"], r["touches_per_min"]) for r in win_rows]),
        by_window={w: dict(
            n=len([r for r in win_rows if r["window"] == w]),
            corr=corr([(r["m_per_min"], r["touches_per_min"])
                       for r in win_rows if r["window"] == w]),
            dm_cm=dict(
                n=len([r for r in win_rows if r["window"] == w
                       and r["group"] in ("DM", "CM") and r["starter"]]),
                m_per_min=mean([r["m_per_min"] for r in win_rows if r["window"] == w
                                and r["group"] in ("DM", "CM") and r["starter"]]),
                touches_per_min=mean([r["touches_per_min"] for r in win_rows
                                      if r["window"] == w and r["starter"]
                                      and r["group"] in ("DM", "CM")])))
            for w in windows},
        rows=win_rows)
    # 変化どうしの対応（0-29 対 60-74 / 75以降）
    for late in ("60-74分", "75分以降"):
        pairs, detail = [], []
        by = collections.defaultdict(dict)
        for r in win_rows:
            if r["starter"]: by[(r["date"], r["pid"], r["name"], r["group"])][r["window"]] = r
        for key, w in by.items():
            if "0-29分" in w and late in w:
                dm = w[late]["m_per_min"] - w["0-29分"]["m_per_min"]
                dt = w[late]["touches_per_min"] - w["0-29分"]["touches_per_min"]
                pairs.append((dm, dt))
                detail.append(dict(date=key[0], name=key[2], group=key[3],
                                   m_per_min_change=round(dm, 1),
                                   touches_per_min_change=round(dt, 3)))
        connection[f"change_0-29_to_{late}"] = dict(corr=corr(pairs), rows=detail)

    paired_by_group = {g: paired([r for r in starters if r["team"] == "ノジマ"
                                  and r["group"] == g])
                       for g in ("CB", "SB/WB", "DM", "CM", "AM/WG", "ST")}
    # 交代直前10分（ノジマ先発、1分明細から。0-29分との対応）
    before_sub = []
    for r in player_matches:
        if not (r["team"] == "ノジマ" and r["starter"] and r["sub_off_minute"]):
            continue
        ms = mmap[(r["date"], r["pid"])]; off = r["sub_off_minute"]
        def rate(lo, hi, ms=ms):
            s = [m for m in ms if lo <= m["minute"] <= hi]
            t = sum(m["minutes"] for m in s)
            return (round(sum(m["dist_fm_m"] for m in s) / t, 1),
                    round(sum(m["hsr_m"] for m in s) / t, 1)) if t else (None, None)
        e, l = rate(0, 29), rate(off - 10, off)
        before_sub.append(dict(date=r["date"], name=r["name"], group=r["group"],
                               off_minute=off, early_m_per_min=e[0], early_hsr=e[1],
                               last10_m_per_min=l[0], last10_hsr=l[1],
                               m_change=round(l[0] - e[0], 1),
                               hsr_change=round(l[1] - e[1], 1)))
    before_sub_summary = {}
    for label, rows in (("DM/CM", [r for r in before_sub if r["group"] in ("DM", "CM")]),
                        ("SB/WB", [r for r in before_sub if r["group"] == "SB/WB"]),
                        ("その他FP", [r for r in before_sub
                                      if r["group"] not in ("DM", "CM", "SB/WB", "GK", None)])):
        before_sub_summary[label] = dict(
            n=len(rows), m_change_mean=mean([r["m_change"] for r in rows]),
            m_change_median=med([r["m_change"] for r in rows]),
            hsr_change_mean=mean([r["hsr_change"] for r in rows]),
            hsr_down=sum(r["hsr_change"] < 0 for r in rows),
            m_down=sum(r["m_change"] < 0 for r in rows))
    entrants = {}
    for band in BANDS[3:]:
        entrants[band] = {}
        for label, rows in (
                ("先発DM/CM", [r for r in band_rows if r["band"] == band
                               and r["team"] == "ノジマ" and r["group"] in ("DM", "CM")
                               and r["starter"] and r["minutes"] >= 8]),
                ("途中DM/CM", [r for r in band_rows if r["band"] == band
                               and r["team"] == "ノジマ" and r["group"] in ("DM", "CM")
                               and not r["starter"] and r["minutes"] >= 8]),
                ("途中全FP", [r for r in band_rows if r["band"] == band
                              and r["team"] == "ノジマ" and r["group"] not in ("GK", None)
                              and not r["starter"] and r["minutes"] >= 8])):
            entrants[band][label] = dict(
                n=len(rows), m_per_min=mean([r["m_per_min"] for r in rows]),
                hsr_m_per_min=mean([r["hsr_m_per_min"] for r in rows]))
    possession_pooled = {}
    for band in BANDS:
        n = o = x = 0
        for v in diag_matches.values():
            p = v["possession_frames_by_band"][band]; s = v["nojima_side"]
            n += p.get(s, 0)
            o += p.get("away" if s == "home" else "home", 0)
            x += p.get("none", 0)
        possession_pooled[band] = dict(nojima_pct=round(n / (n + o + x) * 100, 1),
                                       opp_pct=round(o / (n + o + x) * 100, 1),
                                       none_pct=round(x / (n + o + x) * 100, 1))

    out = dict(
        title="選手別フィジカルと疲労の記録（Q-057、2026-12-11）",
        definitions=dict(
            frame="displayTick 240/分=4フレーム/秒、座標cm量子化、speed=cm/s推定",
            distance="主=フレーム内 distanceM（FM自身の累積、整数m）の差分。"
                     "座標合計は検算用",
            jump=f"1フレームで{JUMP_M}m超の座標移動（止まった時間の再配置の圧縮）",
            hsr=f"speed>={HSR}m/s（19.8km/h）", sprint_band=f"speed>={SPRINT}m/s（25.2km/h）",
            sprints_own_def="speed>=7.0m/s合計0.5秒以上、0.75秒以下の途切れは同一回",
            bands=BANDS, band_note="30-45+は前ピリオドの残り全部、75分-終了は追加時間込み。"
                                   "率は実出場時間で割る",
            condition="コンディション系フィールドは約束どおり読んでいない。"
                      "疲労そのものは測っていない",
            otake="position_raw=GK（異常レコード）を ST としてグループ化"),
        diagnostics=diag_matches, validation=validation,
        summary=dict(by_cohort_starters=by_cohort, by_group_nojima_starters=by_group_nojima,
                     paired_change_vs_0_30=paired_by_cohort,
                     paired_change_by_group_nojima=paired_by_group,
                     before_substitution=dict(summary=before_sub_summary,
                                              rows=before_sub),
                     starters_vs_entrants=entrants,
                     possession_pooled=possession_pooled, substitutions=subs,
                     nojima_by_player=by_player,
                     nojima_dm_cm_player_matches=midfield_matches),
        minute_bins_connection=connection,
        band_rows=band_rows, player_matches=player_matches,
        nojima_minute_rows=minute_rows)
    (BASE / "physical-load-2026-12-11.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1))
    make_figure(by_cohort)
    print(json.dumps(dict(validation={k: v for k, v in validation.items()
                                      if k != "season_increment"},
                          season={k: v for k, v in validation["season_increment"].items()
                                  if k != "rows"}), ensure_ascii=False, indent=1))
    print(json.dumps(by_cohort, ensure_ascii=False, indent=1))


def make_figure(by_cohort):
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
    style = {"ノジマ DM/CM": ("#c0392b", "-", "o"), "ノジマ その他FP": ("#2471a3", "-", "s"),
             "相手 DM/CM": ("#c0392b", "--", "o"), "相手 その他FP": ("#7f8c8d", "--", "s")}
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), dpi=160)
    for ax, key, title, ylab in (
            (axes[0], "m_per_min", "走行距離の出方（先発、帯に10分以上）", "m / 分"),
            (axes[1], "hsr_m_per_min", "高速走行 5.5m/s以上（同）", "高速走行 m / 分")):
        for label, table in by_cohort.items():
            xs = [i for i, b in enumerate(BANDS) if table[b][key] is not None]
            ys = [table[BANDS[i]][key] for i in xs]
            c, ls, mk = style[label]
            ax.plot(xs, ys, ls, color=c, marker=mk, lw=2, ms=5, label=label)
            if label == "ノジマ DM/CM":
                for i, y in zip(xs, ys):
                    ax.annotate(f"n={table[BANDS[i]]['n']}", (i, y),
                                textcoords="offset points", xytext=(0, 8),
                                ha="center", fontsize=8, color=c)
        ax.set_xticks(range(len(BANDS)))
        ax.set_xticklabels(BANDS, fontsize=9)
        ax.set_title(title, fontsize=11, loc="left")
        ax.set_ylabel(ylab); ax.grid(alpha=.25); ax.set_axisbelow(True)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
    axes[0].legend(fontsize=9, frameon=False, loc="lower left")
    fig.suptitle("Q-057 選手別フィジカルの記録（9試合・FM自身の走行距離／速度フィールド。"
                 "疲労そのものではない）", fontsize=12, x=.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, .92))
    fig.savefig(BASE / "physical-load-2026-12-11.png")


if __name__ == "__main__":
    main()
