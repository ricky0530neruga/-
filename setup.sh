#!/usr/bin/env bash
# 好日子集團資料治理 LAB：Ubuntu 環境安裝
# 用法：bash setup.sh
set -euo pipefail

echo "==> 安裝工具（python3、sqlite3、jq、csvkit）"
sudo apt-get update -y
sudo apt-get install -y python3 python3-pip python3-venv sqlite3 jq csvkit unzip

echo "==> 建立 Python 虛擬環境（選用 pandas）"
LAB="$HOME/dg_lab"
mkdir -p "$LAB"
python3 -m venv "$LAB/.venv"
"$LAB/.venv/bin/pip" install -q pandas || echo "（pandas 安裝失敗也沒關係，標準函式庫即可完成全部題目）"

echo "==> 複製資料"
HERE="$(cd "$(dirname "$0")" && pwd)"
cp -r "$HERE"/level1 "$HERE"/level2 "$HERE"/level3 "$LAB"/
cp "$HERE"/self_check.py "$LAB"/
mkdir -p "$LAB/work"

echo "==> 檢查"
python3 --version
sqlite3 --version
jq --version
ls -R "$LAB" | head -30

cat <<EOF

完成！資料在 $LAB
  啟用 pandas 環境：source $LAB/.venv/bin/activate
  自我檢查：       python3 $LAB/self_check.py answers_level1.json
EOF
