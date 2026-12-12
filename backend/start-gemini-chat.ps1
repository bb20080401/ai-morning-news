$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$agyBin = Join-Path $env:USERPROFILE '.gemini\bin'
if ((Test-Path $agyBin) -and -not ($env:PATH -split ';' | Where-Object { $_ -eq $agyBin })) {
    $env:PATH = $agyBin + ';' + $env:PATH
}
$python = (Get-Command python3 -ErrorAction SilentlyContinue).Source
if (-not $python) {
    $python = (Get-Command py -ErrorAction SilentlyContinue).Source
    $pythonArgsPrefix = @('-3')
} else {
    $pythonArgsPrefix = @()
}
if (-not $python) { throw 'Python 3 executable not found.' }
$serverScript = Join-Path $PSScriptRoot 'gemini_chat_server.py'
$stdoutPath = Join-Path $env:TEMP 'ai-news-gemini-chat.stdout.log'
$stderrPath = Join-Path $env:TEMP 'ai-news-gemini-chat.stderr.log'

function Test-ChatReady {
    try {
        $response = Invoke-RestMethod -Uri 'http://127.0.0.1:8787/health' -Headers @{ Origin = 'https://bb20080401.github.io' } -TimeoutSec 3
        return ($response.ready -eq $true -and $response.engine -eq 'agy-gemini')
    } catch { return $false }
}

if (Test-ChatReady) { Write-Output 'Discussion 6 Gemini backend is already ready.'; exit 0 }

$existing = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    foreach ($conn in $existing) {
        if ($conn.OwningProcess -gt 0) {
            Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        }
    }
    Start-Sleep -Seconds 1
}

Start-Process -FilePath $python -ArgumentList ($pythonArgsPrefix + @($serverScript)) -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
$ready = $false
for ($attempt = 0; $attempt -lt 25; $attempt++) {
    Start-Sleep -Seconds 1
    $ready = Test-ChatReady
    if ($ready) { break }
}
if (-not $ready) { throw "Gemini chat backend did not start within 25 seconds. See $stderrPath" }
Write-Output 'Gemini chat backend started on 127.0.0.1:8787'
