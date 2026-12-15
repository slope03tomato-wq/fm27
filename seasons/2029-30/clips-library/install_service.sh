#!/bin/bash
# clips-generation.service を /etc/systemd/system へ入れて有効化する。
# VM入れ替え等でユニットが消えた場合は、このスクリプトを再実行すれば復旧する
# （正本は clips-library/systemd/clips-generation.service）。
set -eu
SRC="$(cd "$(dirname "$0")" && pwd)/systemd/clips-generation.service"
cp "$SRC" /etc/systemd/system/clips-generation.service
systemctl daemon-reload
systemctl enable clips-generation.service
echo "installed and enabled: clips-generation.service"
