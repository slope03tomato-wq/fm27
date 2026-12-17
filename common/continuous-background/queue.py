#!/usr/bin/env python3
"""fm27常時バックグラウンド: 予算確認・ルーティン別記録・作業キューの排他管理。
使い方:
  queue.py check                 時刻ゲート・予算・予測・次候補を表示(JSON)
  queue.py claim                 優先順の先頭1件だけを running にして表示(排他・逐次実行)
  queue.py complete <id> <要約>  完了にする
  queue.py release <id> [理由]   pendingへ戻す
  queue.py add [--warmup] <priority> <title> [detail]
  queue.py warmup-claim          スタンバイ区間専用: ウォーミングアップ枠の先頭1件だけを取る
  queue.py reprioritize <id> <priority> [理由]  未完了作業の優先順位を変える
  queue.py list
  queue.py ledger                ルーティン別記録(機械正本)と予測の材料を表示
  queue.py finish                今の区間を実測で閉じる(早めに終えるとき)

時間帯 (2026-12-11 20:56 JSTユーザー指示): 昼ルーティン 09:00-17:00 (8時間、
17:00報告・承認束)、夜ルーティン 22:00-翌06:00 (8時間)、スタンバイ
06:00-09:00 と 17:00-22:00。新規 claim は最後の10分まで(昼16:50・夜05:50。
2026-12-15ユーザー指示で変更し、2026-12-15 22:00開始の夜ルーティンから適用。
それ以前の区間は従来どおりまとめ工程の前まで=昼16:00・夜05:00)。

予算: files/token-usage-management.md が正本。2026-12-11 21:01 JSTユーザー指示
「トークンの区分けは、1ルーティンで5ポイントを目安にして」により、1日14
ポイントを朝スタンバイ1 + 昼5 + 夕スタンバイ3 + 夜5 = 14 に配分する
(昼・夜とも8時間で各5ポイントが目安。残り4ポイントはユーザーの質問・トーク分
で、トークが集中する夕方17:00-22:00に3、朝06:00-09:00に1。5は固定の天井では
なく目安で、未使用の遅れがあるときだけ下の繰り越し回収が乗り、先行しているときは
境界の線で縮む)。累計目標 TARGETS[d] は「d日22:00時点の累計の線」として読み、
境界ごとの線は 06時=T-9 / 09時=T-8 / 17時=T-3 / 22時=T / 翌06時=T+5。ルーティンの天井 = min(終了境界の線, 開始実測 + 配分 +
繰り越し回収(遅れのうち最大2ポイント))。遅れが大きい週でも1ルーティンで
一気に食わず、未使用分は次のルーティン・翌日へ繰り越して少しずつ回収する。
先行しているときは境界の線が天井になり、その分だけ配分が縮む。
使用量は subscription-status の整数%のみ(正確なトークン数は出ない)。
つまり実測の差分には最大±1ポイントの丸めが乗り、天井に届いた時点で止める
保守側の運用にする(残り0表示でも真の残りは0〜1ポイントありうる)。

ルーティン別記録: routine-ledger.json が機械記録の正本。check/claim のたびに
今の時間帯を確認し、時間帯が替わっていたら前の区間を境界の実測で閉じる
(開始%・終了%・消費ポイント・キュー完了件数・予定稼働時間・観測時刻)。
スタンバイも同じ形で記録するので、トーク分がルーティン分と混ざらない。
スケジュール指定のcronは昼・夜ルーティンの2つだけで、キューを回す動きは
その本体に内蔵する(毎時の作業員cronは2026-12-11に削除)。境界の実測は、
各ルーティンが開始時(09:00 / 22:00)と終了時(17:00 / 06:00)に check を
行うことで残る。早めに終えるときは finish でその区間を閉じ、次のルーティン
開始時に間のスタンバイ区間が境界値から自動で補われる。
表は token-usage-management.md の ROUTINE-LEDGER マーカー間へ自動生成する。

予測: 閉じた昼・夜ルーティンの実績から 1件あたり / 1時間あたりの消費を出す
(その種類が2件以上貯まれば種類別、なければ昼夜合算、実績がなければ初期値)。
残りポイント ÷ 1件あたり = このルーティンで使い切るのに要る件数とし、
items_needed_to_use_up として出す。claim は常に1件ずつで、その1件が完了
してから次を取る(2026-12-15ユーザー指示「マルチタスクしたら時間の予測が
ずれるから、常に順番に作業する」で逐次実行へ変更。従来の「残り時間で割って
今の並行件数を決める(最大4件)」は廃止し、items_this_run は claim してよい
件数として 1 か 0 のみを返す)。序盤に食い潰さないよう、
経過時間に比例するペース上限(直線+2ポイントの先行まで)も併せて掛け、
ペース上限に届いたらルーティンは待機して後で再確認する。
消費には会議・報告・昼のトークも含まれるので「キュー1件の純コスト」ではなく
「ルーティン全体をキュー件数で割った実効値」である。

ウォーミングアップ枠 (2026-12-15ユーザー指示): スタンバイ区間
(06:00-09:00 / 17:00-22:00) では通常作業の新規 claim は従来どおり不可
(can_claim=false) だが、ユーザーのトーク指示が無いときに限り、軽作業専用の
ウォーミングアップ枠 (項目の "warmup": true) だけを warmup-claim で
1件ずつ取れる。条件: スタンバイ区間内であること、ウォーミングアップの
running が他に無いこと、使用量がその区間の終了境界の線 (line_end) 未満で
あること。ルーティン側の claim / check の候補にはウォーミングアップ枠を
混ぜない (枠の補充はルーティンが add --warmup で行う)。正本は
files/ROUTINE.md「スタンバイ時間帯のウォーミングアップ作業」節。
"""
import fcntl, json, math, re, subprocess, sys
from datetime import datetime, timedelta, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Tokyo")
HERE = Path(__file__).resolve().parent
QUEUE = HERE / "queue.json"
LEDGER = HERE / "routine-ledger.json"
TOKEN_MD = HERE.parent / "token-usage-management.md"
LOCK = HERE / ".queue.lock"
LOG = HERE / "log.md"
STALE_HOURS = 3
QUEUE_NOTE = ("fm27常時バックグラウンド作業キュー。優先順位(2026-12-11書き換え) "
    "1 2D試合分析を繰り返して新たな課題(番号分け)発見 "
    "2 トークルームの議論を予測して資料準備・データストック "
    "3 ストックからパフォーマンス分析(自チーム) "
    "4 ストックからスカウティング分析(同リーグ他チーム全て、次戦が枠内先頭) "
    "5 各資料の整合確認 6 補強分析(期間外少なめ) "
    "7 トレンド・議論・mod収集(modは公式更新直後と週1回・月曜のみ)。"
    "トークの依頼はキュー外で最優先。管理は queue.py 経由のみ"
    "(完了分は当時の順位のまま履歴)。"
    "ウォーミングアップ枠(warmup=true)はスタンバイ区間専用の軽作業で、"
    "warmup-claim でのみ取り、ルーティンの claim 候補には混ぜない"
    "(2026-12-15ユーザー指示)")
ALLOC = {"standby_morning": 1, "day": 5, "standby_evening": 3, "night": 5}  # 1ルーティン5が目安、残り4はトーク分
LABELS = {"standby_morning": "スタンバイ(朝)", "day": "昼ルーティン",
          "standby_evening": "スタンバイ(夕)", "night": "夜ルーティン"}
CATCHUP_MAX = 2          # 遅れ(未使用繰り越し)の回収は1ルーティン最大2ポイント
# 2026-12-16ユーザー指示(週次リセット当日): 昼ルーティンで17:00までに使用量
# 100%を使い切る(開始79%→100%、+21ポイント全量を昼で使う。夕スタンバイへの
# 配分は置かない)。この区間に限り、配分+回収上限の通常計算を上書きし、
# 天井とペース線(開始→100の直線)を100へ引く。不足分は優先順位の周回を
# 回し続けながら、特にサッカー知識リポジトリの検索・読み込みで受ける。
CEILING_OVERRIDES = {"2026-12-16/day": 100, "2026-12-17/day": 14}
# 2026-12-16 13:43ユーザー指示: 今日だけペース上限も外す(並行バッチの消費で
# 実測が本体のペース線を先行し、キューのclaimが止まったため)。この区間に
# 限りペース上限=天井とする。
PACE_CEILING_OVERRIDES = {"2026-12-16/day": 100}
INITIAL_PTS_PER_ITEM = 0.3   # 初期値の根拠は README「予測の初期値」
INITIAL_PTS_PER_HOUR = 0.625   # 1ルーティン5ポイント÷8時間

# 今週の累計目標 (token-usage-management.md: 2026-12-16 18:40開始0%,
# リセット2026-12-23 18:40, 部分日+通常日14ポイント。前週と同じ
# 形(部分日6→翌日17→以後+14)を7日ずらしたもの)。TARGETS[d] は
# d日22:00時点の累計の線として読む (2026-12-11配分し直し)。
WEEK_START = datetime(2026, 12, 16, 18, 40, tzinfo=TZ)
WEEK_RESET = datetime(2026, 12, 23, 18, 40, tzinfo=TZ)
TARGETS = {"2026-12-16": 6, "2026-12-17": 17, "2026-12-18": 31,
           "2026-12-19": 45, "2026-12-20": 59, "2026-12-21": 73,
           "2026-12-22": 87, "2026-12-23": 100}

def cumulative_target(now):
    key = now.strftime("%Y-%m-%d")
    if key in TARGETS and now < WEEK_RESET:
        return TARGETS[key]
    # リセット後: 新しい週をリセット時刻起点で1日14ポイントとして概算し、
    # 管理表が更新されたら TARGETS を書き換える(夜ルーティンの仕事)
    start = WEEK_RESET
    while now >= start + timedelta(days=7):
        start += timedelta(days=7)
    days = (now.date() - start.date()).days
    return min(100, 6 + 14 * days + (8 if days else 0))

def usage_pct():
    out = subprocess.run(["subscription-status", "status"],
                         capture_output=True, text=True, timeout=60).stdout
    m = re.search(r"Usage:\s*(\d+)%", out)
    if not m:
        raise SystemExit(f"使用量を確認できない。作業を始めない: {out[:200]}")
    return int(m.group(1))

def segment_of(now):
    """now が属する区間。夜ルーティンの日付は開始日(22時の日)。"""
    mins = now.hour * 60 + now.minute
    d = now.date()
    def at(date, h):
        return datetime.combine(date, dtime(h), TZ)
    if 6*60 <= mins < 9*60:
        kind, s, e = "standby_morning", at(d, 6), at(d, 9)
    elif 9*60 <= mins < 17*60:
        kind, s, e = "day", at(d, 9), at(d, 17)
    elif 17*60 <= mins < 22*60:
        kind, s, e = "standby_evening", at(d, 17), at(d, 22)
    elif mins >= 22*60:
        kind, s, e = "night", at(d, 22), at(d + timedelta(days=1), 6)
    else:
        d = d - timedelta(days=1)
        kind, s, e = "night", at(d, 22), at(d + timedelta(days=1), 6)
    t = cumulative_target(at(d, 12) if s < WEEK_RESET else s)
    line = {"standby_morning": (t-9, t-8), "day": (t-8, t-3),
            "standby_evening": (t-3, t), "night": (t, t+5)}[kind]
    if kind == "day" and d == WEEK_RESET.date():
        line = (line[0], 100)  # リセット当日: 昼で100まで使い切る(2026-12-16ユーザー指示)
    return {"key": f"{d.isoformat()}/{kind}", "kind": kind, "label": LABELS[kind],
            "date": d.isoformat(), "scheduled_start": s, "scheduled_end": e,
            "allocation_points": ALLOC[kind],
            "line_start": line[0], "line_end": min(line[1], 100),
            "cumulative_target_2200": t}

# 承認束マージンの変更の適用開始(2026-12-15ユーザー指示): この時刻に始まる
# 区間から、新規 claim の打ち切りは終了10分前。それ以前の区間は従来どおり
# 終了60分前(まとめ工程の開始)で打ち切る。
CLAIM_MARGIN_CHANGE = datetime(2026, 12, 15, 22, 0, tzinfo=TZ)

def can_claim_at(now, seg=None):
    seg = seg or segment_of(now)
    if seg["kind"] in ("day", "night"):
        # 最後の10分だけがまとめ工程(承認束マージン10分、2026-12-15ユーザー指示)。
        # 目標トークンを使い切るまで最終1時間もループを回す。適用は
        # 2026-12-15 22:00開始の夜ルーティンから(今日の昼ルーティンには適用しない)。
        margin = 10 if seg["scheduled_start"] >= CLAIM_MARGIN_CHANGE else 60
        return now < seg["scheduled_end"] - timedelta(minutes=margin)
    return False

# ---- ルーティン別記録 (routine-ledger.json が機械正本) ----
def load_ledger():
    if LEDGER.exists():
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    return {"note": "昼/夜ルーティンとスタンバイの区間別使用量記録。queue.py が境界の実測で自動記録する機械正本。表は token-usage-management.md へ自動生成",
            "segments": []}

def save_ledger(led):
    LEDGER.write_text(json.dumps(led, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sync_ledger_table(led)

def items_done_between(start, end):
    n = 0
    for it in load()["items"]:
        if it.get("done_at"):
            t = datetime.fromisoformat(it["done_at"])
            if start <= t < end:
                n += 1
    return n

def record_segment(now, used):
    """今の区間を台帳に確保し、前の区間が開いていれば境界の実測で閉じる。"""
    seg = segment_of(now)
    led = load_ledger()
    cur = next((s for s in led["segments"] if s["key"] == seg["key"]), None)
    changed = False
    for s in led["segments"]:
        if s["key"] != seg["key"] and s.get("end_pct") is None \
                and datetime.fromisoformat(s["scheduled_end"]) <= now:
            s["end_pct"] = used
            s["closed_at"] = now.isoformat()
            diff = used - s["start_pct"]
            s["consumed_points"] = diff if diff >= 0 else None
            if diff < 0:
                s["note"] = "週次リセットを跨いだため差分は出さない"
            s["items_done"] = items_done_between(
                datetime.fromisoformat(s["scheduled_start"]),
                datetime.fromisoformat(s["scheduled_end"]))
            changed = True
    if cur is None:
        # 前の区間と今の間に記録のない区間(スタンバイ等)があれば境界値で補う
        while led["segments"]:
            last = max(led["segments"], key=lambda x: x["scheduled_end"])
            le = datetime.fromisoformat(last["scheduled_end"])
            if le >= seg["scheduled_start"] or last.get("end_pct") is None:
                break
            mid = segment_of(le)
            if any(x["key"] == mid["key"] for x in led["segments"]):
                break
            only = mid["scheduled_end"] >= seg["scheduled_start"]
            led["segments"].append({
                "key": mid["key"], "kind": mid["kind"], "label": mid["label"],
                "date": mid["date"], "scheduled_start": mid["scheduled_start"].isoformat(),
                "scheduled_end": mid["scheduled_end"].isoformat(),
                "scheduled_hours": (mid["scheduled_end"]-mid["scheduled_start"]).total_seconds()/3600,
                "allocation_points": mid["allocation_points"],
                "line_start": mid["line_start"], "line_end": mid["line_end"],
                "start_pct": last["end_pct"], "start_observed_at": last.get("closed_at"),
                "end_pct": used if only else None,
                "consumed_points": (used-last["end_pct"]) if only and used >= last["end_pct"] else None,
                "items_done": items_done_between(mid["scheduled_start"], mid["scheduled_end"]),
                "closed_at": now.isoformat() if only else None,
                "note": "次のルーティン開始時の実測から補完" if only else "境界実測がなく配分不明"})
            changed = True
            if not only:
                break
        prev = next((x for x in led["segments"]
                     if datetime.fromisoformat(x["scheduled_end"]) == seg["scheduled_start"]
                     and x.get("end_pct") is not None), None)
        start_pct = prev["end_pct"] if prev else used
        cur = {"key": seg["key"], "kind": seg["kind"], "label": seg["label"],
               "date": seg["date"],
               "scheduled_start": seg["scheduled_start"].isoformat(),
               "scheduled_end": seg["scheduled_end"].isoformat(),
               "scheduled_hours": (seg["scheduled_end"] - seg["scheduled_start"]).total_seconds() / 3600,
               "allocation_points": seg["allocation_points"],
               "line_start": seg["line_start"], "line_end": seg["line_end"],
               "start_pct": start_pct, "start_observed_at": now.isoformat(),
               "end_pct": None, "consumed_points": None, "items_done": None}
        if prev is None and now - seg["scheduled_start"] > timedelta(hours=1):
            cur["note"] = "開始実測が境界から1時間以上遅れた(その分だけ開始%は概算)"
        led["segments"].append(cur)
        changed = True
    cur["last_pct"] = used
    cur["last_observed_at"] = now.isoformat()
    save_ledger(led)  # last_pct も毎回残す
    return seg, cur, led

def sync_ledger_table(led):
    if not TOKEN_MD.exists():
        return
    text = TOKEN_MD.read_text(encoding="utf-8")
    a, b = "<!-- ROUTINE-LEDGER:START -->", "<!-- ROUTINE-LEDGER:END -->"
    if a not in text or b not in text:
        return
    rows = ["| 区間 | 時間 | 配分 | 開始% | 終了% | 消費 | キュー完了 | 稼働 | 備考 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for s in led["segments"][-28:]:
        st = datetime.fromisoformat(s["scheduled_start"]); en = datetime.fromisoformat(s["scheduled_end"])
        f = lambda v, suf="": "—" if v is None else f"{v}{suf}"
        rows.append(f"| {s['date']} {s['label']} | {st:%H:%M}〜{en:%H:%M} | {s['allocation_points']} "
                    f"| {s['start_pct']}% | {f(s['end_pct'],'%')} | {f(s['consumed_points'])} "
                    f"| {f(s['items_done'],'件')} | {s['scheduled_hours']:g}時間 | {s.get('note','')} |")
    if len(rows) == 2:
        rows.append("| （記録開始前） | | | | | | | | 次の境界から自動で入る |")
    head, rest = text.split(a, 1); _, tail = rest.split(b, 1)
    TOKEN_MD.write_text(head + a + "\n" + "\n".join(rows) + "\n" + b + tail, encoding="utf-8")

def predict(led, kind):
    closed = [s for s in led["segments"] if s["kind"] in ("day", "night")
              and (s.get("consumed_points") or 0) > 0 and (s.get("items_done") or 0) > 0]
    same = [s for s in closed if s["kind"] == kind]
    pool, basis = (same, f"{LABELS.get(kind,kind)}の実績{len(same)}区間") if len(same) >= 2 \
        else (closed, f"昼夜合算の実績{len(closed)}区間") if closed else ([], "初期値(実績なし)")
    if not pool:
        return {"points_per_item": INITIAL_PTS_PER_ITEM, "points_per_hour": INITIAL_PTS_PER_HOUR,
                "basis": basis}
    pts = sum(s["consumed_points"] for s in pool)
    return {"points_per_item": round(pts / sum(s["items_done"] for s in pool), 3),
            "points_per_hour": round(pts / sum(s["scheduled_hours"] for s in pool), 3),
            "basis": basis}

def budget(now=None, used=None, record=True):
    now = now or datetime.now(TZ)
    used = usage_pct() if used is None else used
    if record:
        seg, cur, led = record_segment(now, used)
    else:
        seg, led = segment_of(now), load_ledger()
        cur = next((s for s in led["segments"] if s["key"] == seg["key"]),
                   {"start_pct": used})
    lag = seg["line_start"] - cur["start_pct"]     # 正=未使用の遅れ、負=先行
    catchup = min(max(lag, 0), CATCHUP_MAX) if seg["kind"] in ("day", "night") else 0
    ceiling = min(seg["line_end"], cur["start_pct"] + seg["allocation_points"] + catchup)
    if seg["key"] in CEILING_OVERRIDES:
        ceiling = CEILING_OVERRIDES[seg["key"]]   # 区間別の明示上書き(ユーザー指示)
    remaining = ceiling - used
    p = predict(led, seg["kind"])
    cutoff = seg["scheduled_end"] - timedelta(minutes=30)
    hours_left = max((cutoff - now).total_seconds() / 3600, 0)
    total = ceiling - cur["start_pct"]
    span = (seg["scheduled_end"] - seg["scheduled_start"]).total_seconds() / 3600
    elapsed = min(max((now - seg["scheduled_start"]).total_seconds() / 3600, 0), span)
    # ペース上限: 直線配分+2ポイントの先行まで。整数%の粒度では2未満だとすぐ詰まる
    pace_ceiling = cur["start_pct"] + min(total, math.floor(total * elapsed / span) + 2) if total > 0 else ceiling
    if seg["key"] in PACE_CEILING_OVERRIDES:
        pace_ceiling = PACE_CEILING_OVERRIDES[seg["key"]]   # 区間別の明示上書き(ユーザー指示)
    remaining_now = pace_ceiling - used
    items_needed = math.ceil(remaining / p["points_per_item"]) if remaining > 0 else 0
    # 逐次実行(2026-12-15ユーザー指示): claimは常に1件ずつ。items_this_run は
    # 「いま claim してよい件数」として 1 か 0 のみを返す(従来の並行件数・
    # 最大4件は廃止)。使い切るのに要る件数の予測は items_needed_to_use_up。
    # ペース上限は目安の線として報告するだけで、claimの門にはしない
    # (2026-12-16ユーザー指示「外す前提で組んでるから、上限に触れたら
    # すぐ外してほしい」)。claimを止めるのは区間の天井(ceiling)だけ。
    # 天井自体に届いた場合は止まり、承認へ回る。
    pace_lifted = bool(remaining >= 1 and remaining_now < 1)
    n = 1 if (can_claim_at(now, seg) and remaining >= 1) else 0
    return {"now_jst": now.strftime("%Y-%m-%d %H:%M"), "used_pct": used,
            "segment": seg["label"], "segment_key": seg["key"],
            "window": f"{seg['scheduled_start']:%H:%M}-{seg['scheduled_end']:%H:%M}",
            "cumulative_target_2200": seg["cumulative_target_2200"],
            "line_start": seg["line_start"], "line_end": seg["line_end"],
            "allocation_points": seg["allocation_points"],
            "segment_start_pct": cur["start_pct"],
            "carryover_lag_points": lag, "catchup_points": catchup,
            "background_ceiling": ceiling, "remaining_points": remaining,
            "prediction": {**p, "items_needed_to_use_up": items_needed,
                           "hours_to_claim_cutoff": round(hours_left, 2),
                           "pace_ceiling_now": pace_ceiling,
                           "remaining_at_pace": remaining_now,
                           "pace_ceiling_lifted": pace_lifted,
                           "wait_if_zero": None,
                           "note": "整数%実測のため消費には最大±1ポイントの丸めが乗る。天井到達で停止"},
            "items_this_run": n,
            "in_window": seg["kind"] in ("day", "night"),
            "can_claim": bool(can_claim_at(now, seg))}

def load():
    return json.loads(QUEUE.read_text(encoding="utf-8"))

def save(q):
    QUEUE.write_text(json.dumps(q, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def log(line):
    ts = datetime.now(TZ).strftime("%Y-%m-%d %H:%M")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"- {ts} {line}\n")

class Locked:
    def __enter__(self):
        self.f = LOCK.open("w"); fcntl.flock(self.f, fcntl.LOCK_EX); return self
    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()

def pending_sorted(q, now, frame="routine"):
    # 3時間以上 running のままのものは落ちた作業として pending へ戻す
    for it in q["items"]:
        if it["status"] == "running" and it.get("claimed_at"):
            t = datetime.fromisoformat(it["claimed_at"])
            if now - t > timedelta(hours=STALE_HOURS):
                it["status"] = "pending"; it["claimed_at"] = None
                it.setdefault("notes", []).append("stale running を自動で戻した")
    # 枠の分離(2026-12-15): ルーティンの候補は通常項目だけ、ウォーミング
    # アップ枠の候補は warmup=true の項目だけ。混ぜない。
    if frame == "warmup":
        pool = [i for i in q["items"] if i["status"] == "pending" and i.get("warmup")]
    else:
        pool = [i for i in q["items"] if i["status"] == "pending" and not i.get("warmup")]
    return sorted(pool, key=lambda i: (i["priority"], i["seq"]))

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    now = datetime.now(TZ)
    if cmd == "check":
        with Locked():
            b = budget(now)
            q = load(); nxt = pending_sorted(q, now); wu = pending_sorted(q, now, "warmup"); save(q)
        b["pending"] = len(nxt)
        b["next"] = [{"id": i["id"], "priority": i["priority"], "title": i["title"]}
                     for i in nxt[:5]]
        b["go"] = bool(b["can_claim"] and b["items_this_run"] and nxt)
        # ウォーミングアップ枠(2026-12-15): スタンバイ区間でのみ warmup_go が立つ
        seg_kind = segment_of(now)["kind"]
        wu_running = any(i["status"] == "running" and i.get("warmup") for i in q["items"])
        b["warmup_pending"] = len(wu)
        b["warmup_next"] = [{"id": i["id"], "priority": i["priority"], "title": i["title"]}
                            for i in wu[:3]]
        b["warmup_go"] = bool(seg_kind in ("standby_morning", "standby_evening")
                              and wu and not wu_running and b["used_pct"] < b["line_end"])
        print(json.dumps(b, ensure_ascii=False, indent=2))
    elif cmd == "claim":
        with Locked():
            b = budget(now)
            # 逐次実行: 引数で複数件を指定しても1件だけ取る(2026-12-15変更)
            n = min(1, b["items_this_run"])
            if not b["can_claim"] or n <= 0:
                print(json.dumps({"claimed": [], "budget": b}, ensure_ascii=False)); return
            q = load(); picked = pending_sorted(q, now)[:n]
            for it in picked:
                it["status"] = "running"; it["claimed_at"] = now.isoformat()
            save(q)
        for it in picked:
            log(f"claim {it['id']} P{it['priority']} {it['title']} ({b['segment']} 使用量{b['used_pct']}%/天井{b['background_ceiling']}%)")
        print(json.dumps({"claimed": picked, "budget": b}, ensure_ascii=False, indent=2))
    elif cmd == "finish":
        with Locked():
            used = usage_pct()
            seg, cur, led = record_segment(now, used)
            cur["end_pct"] = used; cur["closed_at"] = now.isoformat()
            diff = used - cur["start_pct"]
            cur["consumed_points"] = diff if diff >= 0 else None
            cur["items_done"] = items_done_between(seg["scheduled_start"], seg["scheduled_end"])
            if now < seg["scheduled_end"] - timedelta(minutes=30):
                cur["note"] = (cur.get("note", "") + " 予定より早く終了").strip()
            save_ledger(led)
        print(json.dumps(cur, ensure_ascii=False, indent=2))
    elif cmd == "ledger":
        led = load_ledger()
        print(json.dumps({"segments": led["segments"],
                          "prediction_day": predict(led, "day"),
                          "prediction_night": predict(led, "night")},
                         ensure_ascii=False, indent=2))
    elif cmd in ("complete", "release"):
        iid, note = sys.argv[2], " ".join(sys.argv[3:])
        with Locked():
            q = load()
            it = next(i for i in q["items"] if i["id"] == iid)
            it["status"] = "done" if cmd == "complete" else "pending"
            it["claimed_at"] = None
            if cmd == "complete":
                it["done_at"] = now.isoformat(); it["result"] = note
            elif note:
                it.setdefault("notes", []).append(note)
            save(q)
        log(f"{cmd} {iid} {note}")
        print(f"{cmd} {iid}")
    elif cmd == "add":
        args = sys.argv[2:]
        warmup = "--warmup" in args
        if warmup:
            args.remove("--warmup")
        with Locked():
            q = load(); seq = max([i["seq"] for i in q["items"]], default=0) + 1
            it = {"id": f"Q-{seq:03d}", "seq": seq, "priority": int(args[0]),
                  "title": args[1], "detail": " ".join(args[2:]),
                  "status": "pending", "claimed_at": None, "added": now.isoformat()}
            if warmup:
                it["warmup"] = True
            q["items"].append(it); save(q)
        log(f"add {it['id']} P{it['priority']} {it['title']}" + (" [ウォーミングアップ枠]" if warmup else ""))
        print(it["id"])
    elif cmd == "warmup-claim":
        # スタンバイ区間専用(2026-12-15ユーザー指示): ウォーミングアップ枠の
        # 軽作業を1件だけ取る。通常 claim の can_claim ゲートとは別で、条件は
        # スタンバイ区間内・枠の running が他に無い・使用量が区間の終了境界
        # の線未満。ユーザーのトーク指示が来たら即座に譲るのが前提で、取る
        # 側は1件を短く区切れる大きさに限る(正本は ROUTINE.md)。
        with Locked():
            b = budget(now)
            seg = segment_of(now)
            q = load()
            wu_running = [i for i in q["items"] if i["status"] == "running" and i.get("warmup")]
            picked = []
            reason = None
            if seg["kind"] not in ("standby_morning", "standby_evening"):
                reason = "スタンバイ区間ではない"
            elif wu_running:
                reason = f"ウォーミングアップ枠で {wu_running[0]['id']} が実施中(逐次実行のため次は取らない)"
            elif b["used_pct"] >= b["line_end"]:
                reason = "使用量が区間の終了境界の線に達している"
            else:
                cand = pending_sorted(q, now, "warmup")
                if cand:
                    picked = cand[:1]
                    for it in picked:
                        it["status"] = "running"; it["claimed_at"] = now.isoformat()
                else:
                    reason = "ウォーミングアップ枠に pending が無い"
            save(q)
        for it in picked:
            log(f"warmup-claim {it['id']} P{it['priority']} {it['title']} ({b['segment']} 使用量{b['used_pct']}%)")
        print(json.dumps({"claimed": picked, "reason": reason, "budget": b},
                         ensure_ascii=False, indent=2))
    elif cmd == "reprioritize":
        iid, pri, note = sys.argv[2], int(sys.argv[3]), " ".join(sys.argv[4:])
        with Locked():
            q = load(); q["note"] = QUEUE_NOTE
            it = next(i for i in q["items"] if i["id"] == iid)
            assert it["status"] != "done", "完了分は当時の順位のまま履歴に残す"
            old = it["priority"]; it["priority"] = pri
            if note: it.setdefault("notes", []).append(note)
            save(q)
        log(f"reprioritize {iid} P{old}->P{pri} {note}")
        print(f"reprioritize {iid} P{old}->P{pri}")
    elif cmd == "list":
        q = load()
        for i in sorted(q["items"], key=lambda i: (i["status"], i["priority"], i["seq"])):
            mark = " [WU]" if i.get("warmup") else ""
            print(f"{i['id']} P{i['priority']} {i['status']:8} {i['title']}{mark}")

if __name__ == "__main__":
    main()
