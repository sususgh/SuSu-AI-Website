$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PublicDir = Join-Path $PSScriptRoot "public"

if (-not (Get-Command node -ErrorAction SilentlyContinue) -or -not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "请先安装 Node.js LTS（包含 npm），然后重新运行此脚本。"
}

New-Item -ItemType Directory -Force -Path $PublicDir | Out-Null

$Pages = @(
    "index.html",
    "login.html",
    "api-platform.html",
    "local-deploy.html",
    "ipv6-tunnel.html",
    "cdn-scanner.html",
    "keys.html",
    "playground.html",
    "superadmin.html",
    "research-center/mobile-scanner.html"
)

foreach ($RelativePath in $Pages) {
    $Source = Join-Path $RepoRoot $RelativePath
    if (-not (Test-Path $Source)) {
        throw "缺少网站页面：$Source"
    }
    $Destination = Join-Path $PublicDir $RelativePath
    $DestinationDirectory = Split-Path -Parent $Destination
    New-Item -ItemType Directory -Force -Path $DestinationDirectory | Out-Null
    Copy-Item -LiteralPath $Source -Destination $Destination -Force
}

Push-Location $PSScriptRoot
try {
    Write-Host "正在检查 Cloudflare Wrangler 登录状态..." -ForegroundColor Cyan
    & npx --yes wrangler@latest whoami
    if ($LASTEXITCODE -ne 0) {
        Write-Host "需要先登录 Cloudflare，请在浏览器中完成授权。" -ForegroundColor Yellow
        & npx --yes wrangler@latest login
        if ($LASTEXITCODE -ne 0) { throw "Cloudflare 登录失败。" }
    }

    Write-Host "正在部署 SuSu AI 官网与登录保护..." -ForegroundColor Cyan
    & npx --yes wrangler@latest deploy --config (Join-Path $PSScriptRoot "wrangler.toml")
    if ($LASTEXITCODE -ne 0) { throw "部署失败，请把终端完整错误信息发给我。" }

    Write-Host "部署命令已成功完成。" -ForegroundColor Green
    Write-Host "官网：https://susu-ai-website.2745653191.workers.dev/"
}
finally {
    Pop-Location
}
