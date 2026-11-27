$ErrorActionPreference = "Stop"
$GatewayDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Push-Location $GatewayDir
try {
    Write-Host "=== SuSu AI 独立 API Gateway 部署 ===" -ForegroundColor Cyan
    Write-Host "官网 Worker 与 API Worker 分开部署；本脚本只部署 susu-ai-api。"

    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "缺少 Node.js 20 LTS 或更新版本。" }
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "缺少 npm。" }

    & npx --yes wrangler@latest whoami *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "请在浏览器中登录 Cloudflare..."
        & npx --yes wrangler@latest login
        if ($LASTEXITCODE -ne 0) { throw "Cloudflare 登录失败。" }
    }
    & npx --yes wrangler@latest whoami
    if ($LASTEXITCODE -ne 0) { throw "Cloudflare 账号验证失败。" }

    $ConfigPath = Join-Path $GatewayDir "wrangler.toml"
    $Config = Get-Content -Raw -Encoding UTF8 $ConfigPath
    $Match = [regex]::Match($Config, 'database_id\s*=\s*"([^"]+)"')
    $CurrentId = if ($Match.Success -and $Match.Groups[1].Value -ne "REPLACE_WITH_YOUR_D1_DATABASE_ID") { $Match.Groups[1].Value } else { "" }
    if ($CurrentId) {
        $InputId = Read-Host "D1 Database ID（回车保留当前值 $CurrentId）"
        if (-not $InputId) { $InputId = $CurrentId }
    } else {
        $InputId = Read-Host "请输入 Cloudflare D1 数据库 susu-ai-api 的完整 Database ID"
    }
    if ($InputId -notmatch '^[0-9a-fA-F-]{20,}$') { throw "Database ID 格式不正确，请从 Cloudflare D1 数据库详情页复制完整 ID。" }

    $Config = [regex]::Replace($Config, '(database_id\s*=\s*)"[^"]+"', ('$1"' + $InputId + '"'), 1)
    [System.IO.File]::WriteAllText($ConfigPath, $Config, (New-Object System.Text.UTF8Encoding($false)))

    Write-Host "应用 D1 migrations..."
    & npx --yes wrangler@latest d1 migrations apply susu-ai-api --remote
    if ($LASTEXITCODE -ne 0) { throw "D1 migration 执行失败；请检查 Cloudflare D1 数据库 ID 和迁移状态。" }

    Write-Host "设置管理员令牌（仅用于管理页面）..."
    & npx --yes wrangler@latest secret put ADMIN_TOKEN
    if ($LASTEXITCODE -ne 0) { throw "ADMIN_TOKEN 设置失败。" }

    Write-Host "设置加密主密钥。已有上游密钥数据时必须沿用原值，不能随意更换。"
    & npx --yes wrangler@latest secret put MASTER_ENCRYPTION_KEY
    if ($LASTEXITCODE -ne 0) { throw "MASTER_ENCRYPTION_KEY 设置失败。" }

    Write-Host "部署独立 API Worker..."
    & npx --yes wrangler@latest deploy
    if ($LASTEXITCODE -ne 0) { throw "Worker 部署失败。" }

    Write-Host "部署命令已完成。请从 Wrangler 输出复制 susu-ai-api 的 workers.dev 地址。" -ForegroundColor Green
    Write-Host "API 管理中心填写该地址（不要填官网 susu-ai-website 地址）；客户端 Base URL 为该地址 + /v1。"
}
finally {
    Pop-Location
}
