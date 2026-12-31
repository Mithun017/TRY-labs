@echo off
setlocal EnableExtensions DisableDelayedExpansion
title TRY labs
pushd "%~dp0" || exit /b 1

set "edge="
for %%D in ("%ProgramFiles(x86)%" "%ProgramFiles%" "%LocalAppData%") do (
    if not defined edge if exist "%%~D\Microsoft\Edge\Application\msedge.exe" set "edge=%%~D\Microsoft\Edge\Application\msedge.exe"
)
if not defined edge (
    echo Microsoft Edge was not found. Install Edge and try again.
    goto failed
)

where docker.exe >nul 2>&1
if errorlevel 1 (
    echo Install Docker Desktop and reopen this launcher.
    goto failed
)
echo Checking Docker Desktop...
docker info >nul 2>&1
if errorlevel 1 (
    echo Starting Docker Desktop...
    docker desktop start --timeout 180
    if errorlevel 1 (
        echo Please open Docker Desktop, wait for its engine to start and retry.
        goto failed
    )
)

echo Starting TRY labs. The first build may take a few minutes.
docker compose -f compose.yaml up -d --wait --wait-timeout 120 studio
if errorlevel 1 (
    echo TRY labs could not start. Check Docker Desktop and the port shown above.
    goto failed
)

powershell.exe -NoProfile -NonInteractive -Command ^
    "$ErrorActionPreference = 'Stop';" ^
    "$address = docker compose -f compose.yaml port studio 8719;" ^
    "if ($LASTEXITCODE -or $address -notmatch '^127[.]0[.]0[.]1:[0-9]+$') { throw 'No local TRY labs port found.' };" ^
    "$url = 'http://' + $address + '/';" ^
    "if ((Invoke-RestMethod ($url + 'health/ready') -TimeoutSec 10).ready -ne $true) { throw 'TRY labs is not ready.' };" ^
    "Write-Host 'Opening TRY labs in Microsoft Edge at' $url;" ^
    "Start-Process -FilePath $env:edge -ArgumentList $url"
if errorlevel 1 goto failed
popd
exit /b 0

:failed
popd
pause
exit /b 1
