#!/usr/bin/env bash
# Bloodstrike 竞品动态看板 —— 一键刷新。
# 用法：./update.sh    （重新生成 briefings.json → 提交 → 推送 → GitHub Pages 自动发布）
set -euo pipefail
cd "$(dirname "$0")"

# 确保 git 走代理 + HTTP/1.1（国内直连 github.com 会超时；curl 能通但 git 直连会挂起）
git config http.proxy http://127.0.0.1:7890
git config https.proxy http://127.0.0.1:7890
git config http.version HTTP/1.1

echo "==> 重新生成 briefings.json ..."
python3 build_briefings.py

UPDATED=$(python3 -c "import json;print(json.load(open('briefings.json'))['updated_at'])")
MSG="更新竞品动态数据（至 ${UPDATED}）"

if git diff --quiet && git diff --cached --quiet; then
  echo "==> 无变更，跳过提交。"
  exit 0
fi

echo "==> 提交：${MSG}"
git add -A
git commit -q -m "$MSG"

echo "==> 推送 ..."
git push origin main

echo "✅ 完成：https://rena-shin-alt.github.io/bsm-competitor-briefing/"
