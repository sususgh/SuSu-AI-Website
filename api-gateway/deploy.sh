#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/api-gateway"

echo "=== SuSu AI 独立 API Gateway 部署 ==="
echo "官网 Worker 与 API Worker 分开部署；本脚本只部署 susu-ai-api。"
command -v node >/dev/null || { echo "缺少 Node.js，请先安装 Node.js 20 LTS 或更新版本。"; exit 1; }
command -v npm >/dev/null || { echo "缺少 npm。"; exit 1; }
command -v python3 >/dev/null || { echo "缺少 Python 3（用于安全更新 wrangler.toml）。"; exit 1; }

if ! npx --yes wrangler@latest whoami >/dev/null 2>&1; then
  echo "请在浏览器中登录 Cloudflare..."
  npx --yes wrangler@latest login
fi
npx --yes wrangler@latest whoami

CURRENT_ID="$(awk -F '"' '/^[[:space:]]*database_id[[:space:]]*=/ {print $2; exit}' wrangler.toml)"
if [[ "$CURRENT_ID" == "REPLACE_WITH_YOUR_D1_DATABASE_ID" || -z "$CURRENT_ID" ]]; then CURRENT_ID=""; fi
if [[ -n "$CURRENT_ID" ]]; then
  read -r -p "D1 Database ID（回车保留当前值 $CURRENT_ID）: " DB_ID
  DB_ID="${DB_ID:-$CURRENT_ID}"
else
  read -r -p "请输入 Cloudflare D1 数据库 susu-ai-api 的 Database ID: " DB_ID
fi
if [[ ! "$DB_ID" =~ ^[0-9a-fA-F-]{20,}$ ]]; then
  echo "Database ID 格式看起来不正确；请从 Cloudflare D1 数据库详情页复制完整 ID。"
  exit 1
fi

python3 - "$DB_ID" <<'PY'
import pathlib, sys
p = pathlib.Path("wrangler.toml")
lines = p.read_text(encoding="utf-8").splitlines()
for i, line in enumerate(lines):
    if line.strip().startswith("database_id"):
        indent = line[:len(line) - len(line.lstrip())]
        lines[i] = indent + 'database_id = "' + sys.argv[1] + '"'
        break
else:
    raise SystemExit("无法在 wrangler.toml 中定位 database_id")
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY

echo
echo "将应用 migrations/ 下的 D1 迁移。首次运行会建立表并增加模型密钥绑定字段。"
npx --yes wrangler@latest d1 migrations apply susu-ai-api --remote

echo
echo "设置 Worker Secrets。"
echo "ADMIN_TOKEN：管理员令牌，稍后填入 API 管理中心；不要交给普通 API 用户。"
npx --yes wrangler@latest secret put ADMIN_TOKEN
echo "MASTER_ENCRYPTION_KEY：AES-GCM 加密主密钥。已有上游密钥数据时，必须沿用原来的值，绝不能随意更换。"
npx --yes wrangler@latest secret put MASTER_ENCRYPTION_KEY

echo
echo "部署独立 API Worker..."
npx --yes wrangler@latest deploy

echo
echo "部署命令已完成。请从上方 Wrangler 输出复制 susu-ai-api 的 workers.dev 地址。"
echo "API 管理中心填写该地址（不要填官网 susu-ai-website 地址），客户端 Base URL 使用该地址 + /v1。"
