#!/bin/bash
# 局面別クリップライブラリ生成の24時間継続ドライバ。
# targets.txt に書かれた順に generate_clips.py を回し続ける。
# generate_clips.py 自体が再開可能（timing.csv の完了分を飛ばす）なので、
# このドライバは何度落ちて再起動しても続きから再開する。
# 全ターゲットが完了したら targets.txt の追記を待ちながら待機し、
# 新しいハーフが追加されたら自動で着手する。
set -u
BASE="$(cd "$(dirname "$0")" && pwd)"
cd "$BASE"
LOG="$BASE/supervisor.log"

count_rows() { # $1=file -> データ行数（ヘッダ除く）。無ければ0
  if [ -f "$1" ]; then
    local n
    n=$(wc -l < "$1")
    if [ "$n" -gt 0 ]; then echo $((n - 1)); else echo 0; fi
  else
    echo 0
  fi
}

while true; do
  progressed=0
  while IFS= read -r target; do
    case "$target" in
      ''|\#*) continue ;;
    esac
    if [ ! -f "$BASE/$target/index.csv" ]; then
      echo "$(date '+%F %T') SKIP (index.csvなし): $target" >> "$LOG"
      continue
    fi
    total=$(count_rows "$BASE/$target/index.csv")
    done=$(count_rows "$BASE/$target/timing.csv")
    if [ "$done" -ge "$total" ]; then
      continue
    fi
    progressed=1
    echo "$(date '+%F %T') START $target ($done/$total)" >> "$LOG"
    before=$done
    t0=$(date +%s)
    python3 "$BASE/generate_clips.py" "$target" >> "$BASE/$target/generate.log" 2>&1
    rc=$?
    done=$(count_rows "$BASE/$target/timing.csv")
    echo "$(date '+%F %T') END $target rc=$rc ($done/$total)" >> "$LOG"
    if [ "$done" -le "$before" ] && [ $(( $(date +%s) - t0 )) -lt 120 ]; then
      # 進捗なしで即終了した場合は異常の可能性が高い。暴走ループを避けて待つ
      echo "$(date '+%F %T') WARN no progress on $target; sleep 300" >> "$LOG"
      sleep 300
    fi
  done < "$BASE/targets.txt"
  if [ "$progressed" = 0 ]; then
    # 全ターゲット完了。targets.txt への追記を待つ
    sleep 600
  fi
done
