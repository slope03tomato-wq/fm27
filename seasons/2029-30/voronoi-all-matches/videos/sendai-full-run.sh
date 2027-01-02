#!/bin/bash
# 仙台戦フル試合ボロノイv9 1080p チャンク生成（進捗可視・再開可能）
cd ~/workspace/goals/fm27-tactics-and-recruitment/files/matches/2029-10-27-sendai
DATA=../../data/2029-30/fmlens/replay-2029-10-27-sendai.json
OUTDIR=../../voronoi-all-matches/videos/sendai-full-chunks
LOG=../../voronoi-all-matches/videos/sendai-full-progress.log
chunks=("0:00 10:00" "10:00 20:00" "20:00 30:00" "30:00 40:00" "40:00 50:00" "50:00 60:00" "60:00 70:00" "70:00 80:00" "80:00 90:00" "90:00 96:40")
i=0
for c in "${chunks[@]}"; do
  i=$((i+1))
  set -- $c
  f=$(printf "%s/chunk%02d.mp4" "$OUTDIR" $i)
  if [ -s "$f" ]; then echo "$(date '+%F %T') skip chunk $i ($1-$2) already exists" >> "$LOG"; continue; fi
  echo "$(date '+%F %T') start chunk $i ($1-$2)" >> "$LOG"; S0=$(date +%s)
  python3 make-replay-trial-voronoi-lines-1080p-v9.py "$DATA" "$f" --start "$1" --end "$2" >> "$LOG" 2>&1
  echo "$(date '+%F %T') done chunk $i elapsed $(( $(date +%s) - S0 ))s size $(stat -c%s "$f" 2>/dev/null)" >> "$LOG"
done
# 結合
cd ../../voronoi-all-matches/videos
for n in 01 02 03 04 05 06 07 08 09 10; do echo "file 'sendai-full-chunks/chunk$n.mp4'"; done > sendai-full-concat.txt
ffmpeg -y -v error -f concat -safe 0 -i sendai-full-concat.txt -c copy sendai-full-voronoi-v9-1080p.mp4
echo "$(date '+%F %T') ALL DONE final size $(stat -c%s sendai-full-voronoi-v9-1080p.mp4 2>/dev/null)" >> sendai-full-progress.log
