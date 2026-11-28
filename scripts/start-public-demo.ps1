<#
  Start the public demo from this PC (no hosting account or card needed):
    1. builds the website (skip with -SkipBuild),
    2. starts the app server on port 8000 in its own window (website + API together),
    3. opens a Cloudflare quick tunnel in this window and shows the public https://....trycloudflare.com link.

  Run from the project folder:   powershell -ExecutionPolicy Bypass -File scripts\start-public-demo.ps1
  Stop: close the server window and press Ctrl+C here. The link changes every time the tunnel restarts.
  Keep the PC plugged in and set to never sleep while the link is in use.
#>
param(
  [string]$Cloudflared = (Join-Path $PSScriptRoot "..\..\tools\cloudflared.exe"),
  [switch]$SkipBuild,
  # Start only the server (when ngrok provides the public address in its own window)
  [switch]$NoTunnel
)
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..")

if (-not $NoTunnel -and -not (Test-Path $Cloudflared)) {
  throw "cloudflared not found at $Cloudflared. Download cloudflared-windows-amd64.exe from https://github.com/cloudflare/cloudflared/releases and pass -Cloudflared <path>."
}

if (-not $SkipBuild) {
  Write-Host "Building the website..." -ForegroundColor Cyan
  npm --prefix (Join-Path $root "frontend") run build
  if ($LASTEXITCODE -ne 0) { throw "Website build failed" }
}

Write-Host "Starting the app server on http://127.0.0.1:8000 (own window)..." -ForegroundColor Cyan
$serverCmd = @"
`$env:TRUST_PROXY='true'; `$env:TRUSTED_PROXY_HOPS='1'; `$env:MAX_CONCURRENT_ANALYSES='2'
`$env:CORS_ORIGIN_REGEX='https://(fasal-nigehbaan|fieldsight)(-[a-z0-9-]+)?\.vercel\.app'
Set-Location '$root\backend'
& '.\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000
"@
Start-Process powershell -ArgumentList "-NoExit", "-Command", $serverCmd -WindowStyle Normal

# Wait until the server answers
$ok = $false
for ($i = 0; $i -lt 60; $i++) {
  try { Invoke-WebRequest "http://127.0.0.1:8000/api/live" -UseBasicParsing -TimeoutSec 2 | Out-Null; $ok = $true; break } catch { Start-Sleep 1 }
}
if (-not $ok) { throw "The server did not start; check its window for errors." }
Write-Host "Server is up. Sample fields are prepared in the background (about a minute)." -ForegroundColor Green
if ($NoTunnel) {
  Write-Host "No tunnel started here. With ngrok, run this in the ngrok folder:" -ForegroundColor Yellow
  Write-Host "  .\ngrok.exe http --url=https://condiment-sleek-badness.ngrok-free.dev 8000" -ForegroundColor Yellow
  return
}

Write-Host ""
Write-Host "Opening the public tunnel. Look for the line with  https://....trycloudflare.com  below:" -ForegroundColor Cyan
Write-Host "Share that link. Keep this window open; Ctrl+C stops the public link." -ForegroundColor Yellow
Write-Host "Vercel website too? In another window: scripts\deploy-website.ps1 -Backend <that link>" -ForegroundColor Yellow
& $Cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8000
