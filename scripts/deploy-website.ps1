<#
  Deploy the website to Vercel, pointing at the backend's current public address.
  The backend runs on this PC behind a Cloudflare quick tunnel (scripts\start-public-demo.ps1), whose
  address changes on every restart. Run this again after each restart, with the new tunnel link.

  Once:   npm i -g vercel   and   vercel login
  Then:   powershell -ExecutionPolicy Bypass -File scripts\deploy-website.ps1 -Backend https://xxxx.trycloudflare.com

  The backend must allow the Vercel site: start it with CORS_ORIGIN_REGEX set (start-public-demo.ps1 does this).
#>
param(
  [Parameter(Mandatory = $true)][string]$Backend
)
$ErrorActionPreference = "Stop"
$Backend = $Backend.TrimEnd("/")
if ($Backend -notmatch '^https://') { throw "Backend must be the https://... address of the tunnel" }

Write-Host "Checking the backend at $Backend ..." -ForegroundColor Cyan
try { Invoke-WebRequest "$Backend/api/live" -UseBasicParsing -TimeoutSec 20 | Out-Null }
catch { throw "The backend does not answer at $Backend/api/live. Is start-public-demo.ps1 running?" }

$frontend = Resolve-Path (Join-Path $PSScriptRoot "..\frontend")
Push-Location $frontend
try {
  Write-Host "Deploying the website to Vercel (production)..." -ForegroundColor Cyan
  vercel deploy --prod --yes --build-env "VITE_API_BASE=$Backend"
  if ($LASTEXITCODE -ne 0) { throw "Vercel deploy failed" }
} finally { Pop-Location }
Write-Host "Done. Open the https://....vercel.app address shown above." -ForegroundColor Green
