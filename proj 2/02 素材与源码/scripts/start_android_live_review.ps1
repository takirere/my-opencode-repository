$ErrorActionPreference = "Stop"

$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$sourceRoot = Resolve-Path (Join-Path $scriptRoot "..")
$adminPath = Join-Path $sourceRoot "admin-web"
$androidStudioPath = "D:\application\android studio"

function Get-FreePort {
  param(
    [int]$Start = 5173,
    [int]$End = 5200
  )

  for ($p = $Start; $p -le $End; $p++) {
    $listener = $null
    try {
      $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $p)
      $listener.Start()
      $listener.Stop()
      return $p
    } catch {
      if ($listener -ne $null) {
        try { $listener.Stop() } catch {}
      }
    }
  }

  throw "No free port found in range $Start-$End"
}

Write-Host "Preparing Android live review workflow..." -ForegroundColor Cyan

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
  throw "npm not found in PATH"
}

if (-not $env:JAVA_HOME) {
  $candidateJavaHome = Join-Path $androidStudioPath "jbr"
  if (Test-Path (Join-Path $candidateJavaHome "bin\java.exe")) {
    $env:JAVA_HOME = $candidateJavaHome
    $env:Path = "$($env:JAVA_HOME)\bin;$($env:Path)"
    Write-Host "JAVA_HOME not set, using: $($env:JAVA_HOME)" -ForegroundColor Yellow
  }
}

if (-not (Get-Command adb -ErrorAction SilentlyContinue)) {
  $defaultAdb = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
  if (Test-Path $defaultAdb) {
    $env:Path = "$($env:Path);$([System.IO.Path]::GetDirectoryName($defaultAdb))"
    Write-Host "adb not in PATH, using: $defaultAdb" -ForegroundColor Yellow
  } else {
    Write-Host "adb not found in PATH. Install Android SDK Platform-Tools and add to PATH." -ForegroundColor Yellow
  }
}

if (-not (Test-Path (Join-Path $adminPath "capacitor.config.json"))) {
  throw "Capacitor is not initialized. Please run setup in admin-web first."
}

$vitePort = Get-FreePort
Write-Host "Selected Vite port: $vitePort" -ForegroundColor Green

Write-Host "[1/4] Starting Vite mobile dev server (host 0.0.0.0)..." -ForegroundColor Cyan
$devCmd = "Set-Location -Path '$adminPath'; npm run dev:mobile -- --port $vitePort"
Start-Process powershell -ArgumentList @("-NoExit", "-Command", $devCmd) -WindowStyle Normal

Write-Host "[2/4] Waiting dev server to warm up..." -ForegroundColor Cyan
$devOk = $false
for ($i = 0; $i -lt 30; $i++) {
  try {
    $res = Invoke-WebRequest -Uri "http://localhost:$vitePort" -UseBasicParsing -TimeoutSec 2
    if ($res.StatusCode -ge 200 -and $res.StatusCode -lt 500) {
      $devOk = $true
      break
    }
  } catch {
    Start-Sleep -Seconds 1
  }
}

if (-not $devOk) {
  throw "Vite dev server is not reachable on port $vitePort"
}

Write-Host "[3/4] Syncing Capacitor Android project..." -ForegroundColor Cyan
npm --prefix "$adminPath" run cap:sync:android

Write-Host "[4/4] Launching Android app with live reload..." -ForegroundColor Cyan
Write-Host "If multiple devices/emulators exist, use Android Studio Device Manager first." -ForegroundColor Yellow

$adbCmd = Get-Command adb -ErrorAction SilentlyContinue
$targetArg = ""
if ($adbCmd) {
  $adbLines = adb devices
  $targetLine = $adbLines | Where-Object { $_ -match "\sdevice$" } | Select-Object -First 1
  if ($targetLine) {
    $targetId = ($targetLine -split "\s+")[0]
    if ($targetId) {
      $targetArg = " --target $targetId"
      Write-Host "Using Android target: $targetId" -ForegroundColor Green
    }
  }
}

$runCmd = "Set-Location -Path '$adminPath'; npx cap run android -l --host 10.0.2.2 --port $vitePort --forwardPorts $vitePort`:$vitePort --forwardPorts 8000:8000$targetArg"
Start-Process powershell -ArgumentList @("-NoExit", "-Command", $runCmd) -WindowStyle Normal

Write-Host "Live reload URL: http://10.0.2.2:$vitePort" -ForegroundColor Green
