@echo off
setlocal EnableDelayedExpansion

set "TARGET_PATH=%~1"
if "%TARGET_PATH%"=="" (
    for %%I in ("%~dp0..\..") do set "TARGET_PATH=%%~fI"
)
:TRIM_SLASH
if "%TARGET_PATH:~-1%"=="\" (
    set "TARGET_PATH=%TARGET_PATH:~0,-1%"
    goto :TRIM_SLASH
)

set "HELPER_DIR=%~dp0"
if "%HELPER_DIR:~-1%"=="\" set "HELPER_DIR=%HELPER_DIR:~0,-1%"
set "JSON_OUT=%HELPER_DIR%\exclusion.json"
set "STATUS_OUT=%HELPER_DIR%\excmgr_status.txt"
set "DONE_FLAG=%HELPER_DIR%\excmgr_done.flag"

if exist "%JSON_OUT%" (
    findstr /I /C:"matLauncher" "%JSON_OUT%" >nul 2>&1
    if !errorlevel! equ 0 (
        > "%STATUS_OUT%" echo already_excluded
        > "%DONE_FLAG%" echo done
        exit /b 0
    )
)

net session >nul 2>&1
if %errorlevel% neq 0 (
    set "BAT_PATH=%~f0"
    set "ARG_TARGET=%TARGET_PATH%"
    powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command ^
        "$bat = ($env:BAT_PATH -replace '''', '''''');" ^
        "$tgt = ($env:ARG_TARGET -replace '''', '''''');" ^
        "$p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', ('\"\"' + $bat + '\" \"' + $tgt + '\"\"')) -Verb RunAs -PassThru;" ^
        "if ($null -eq $p) { exit 1 }" ^
        "try { Wait-Process -Id $p.Id -ErrorAction SilentlyContinue } finally { Stop-Process -Id $PID -Force -ErrorAction SilentlyContinue }"
    exit /b 1
)

call :MAIN
set "MAIN_RC=%errorlevel%"
> "%DONE_FLAG%" echo done
exit /b %MAIN_RC%

:MAIN
set "TMP_PS=%TEMP%\mat_excl_check_%RANDOM%.ps1"
del /q "%TMP_PS%" >nul 2>&1
set "SKIP_LINES=0"
for /f "usebackq tokens=1 delims=:" %%A in (`findstr /n "^:::PS:::" "%~f0"`) do set "SKIP_LINES=%%A"
if %SKIP_LINES% gtr 0 (
    more +%SKIP_LINES% "%~f0" > "%TMP_PS%"
)

:CHECK_EXCLUSIONS
cls
echo ========================================================
echo matLauncher Antivirus Exclusion Manager
echo Target: %TARGET_PATH%
echo ========================================================
echo.
echo Current Defender ExclusionPath entries:
echo.

set "TMP_LIST=%TEMP%\mat_excl_list_%RANDOM%.txt"
set "TMP_FOUND=%TEMP%\mat_excl_found_%RANDOM%.txt"
del /q "%TMP_LIST%" "%TMP_FOUND%" >nul 2>&1

powershell -NoProfile -ExecutionPolicy Bypass -File "%TMP_PS%" -TargetPath "%TARGET_PATH%" -OutList "%TMP_LIST%" -OutMatch "%TMP_FOUND%"
set "FOUND_RC=%errorlevel%"
echo.

if %FOUND_RC% equ 0 (
    set "MATCHED_PATH="
    if exist "%TMP_FOUND%" set /p MATCHED_PATH=<"%TMP_FOUND%"
    if "!MATCHED_PATH!"=="" set "MATCHED_PATH=%TARGET_PATH%"
    set "MAT_JSON_OUT=%JSON_OUT%"
    set "MAT_EXCL_PATH=!MATCHED_PATH!"
    set "MAT_EXCL_STATE=already_excluded"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "@{ exclusion_path = $env:MAT_EXCL_PATH; status = $env:MAT_EXCL_STATE } | ConvertTo-Json | Out-File -LiteralPath $env:MAT_JSON_OUT -Encoding utf8" >nul 2>&1
    > "%STATUS_OUT%" echo already_excluded
    del /q "%TMP_LIST%" "%TMP_FOUND%" "%TMP_PS%" >nul 2>&1
    echo matLauncher is already excluded.
    echo.
    pause
    exit /b 0
)

del /q "%TMP_LIST%" "%TMP_FOUND%" >nul 2>&1

:PROMPT_ADD
set "REPLY="
set /p "REPLY=matLauncher was not found in exclusions. Add it? [y/N] (ENTER = Yes): "
if /I "%REPLY%"=="N" goto :FAIL_NO_RETRY
if /I "%REPLY%"=="NO" goto :FAIL_NO_RETRY
if "%REPLY%"=="" goto :DO_ADD
if /I "%REPLY%"=="Y" goto :DO_ADD
if /I "%REPLY%"=="YES" goto :DO_ADD
goto :PROMPT_ADD

:DO_ADD
echo.
echo Adding exclusion for %TARGET_PATH% ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-MpPreference -ExclusionPath '%TARGET_PATH%' -ErrorAction Stop" >nul 2>&1

cls
echo ========================================================
echo matLauncher Antivirus Exclusion Manager (After Add)
echo ========================================================
echo.

set "TMP_VERIFY=%TEMP%\mat_excl_verify_%RANDOM%.txt"
set "TMP_VMATCH=%TEMP%\mat_excl_vmatch_%RANDOM%.txt"
del /q "%TMP_VERIFY%" "%TMP_VMATCH%" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File "%TMP_PS%" -TargetPath "%TARGET_PATH%" -OutList "%TMP_VERIFY%" -OutMatch "%TMP_VMATCH%"

if %errorlevel% equ 0 (
    set "MATCHED_PATH="
    if exist "%TMP_VMATCH%" set /p MATCHED_PATH=<"%TMP_VMATCH%"
    if "!MATCHED_PATH!"=="" set "MATCHED_PATH=%TARGET_PATH%"
    set "MAT_JSON_OUT=%JSON_OUT%"
    set "MAT_EXCL_PATH=!MATCHED_PATH!"
    set "MAT_EXCL_STATE=added"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "@{ exclusion_path = $env:MAT_EXCL_PATH; status = $env:MAT_EXCL_STATE } | ConvertTo-Json | Out-File -LiteralPath $env:MAT_JSON_OUT -Encoding utf8" >nul 2>&1
    > "%STATUS_OUT%" echo added
    del /q "%TMP_VERIFY%" "%TMP_VMATCH%" "%TMP_PS%" >nul 2>&1
    echo.
    echo Exclusion added and verified.
    echo.
    pause
    exit /b 0
)

del /q "%TMP_VERIFY%" "%TMP_VMATCH%" >nul 2>&1

:RETRY_ONCE
echo.
echo matLauncher was not found in exclusions or adding it failed.
set "RETRY="
set /p "RETRY=Retry adding exclusion once? [y/N]: "
if /I not "%RETRY%"=="Y" if /I not "%RETRY%"=="YES" goto :FAIL_NO_RETRY

echo.
echo Retrying exclusion for %TARGET_PATH% ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Add-MpPreference -ExclusionPath '%TARGET_PATH%' -ErrorAction Stop" >nul 2>&1

cls
echo ========================================================
echo matLauncher Antivirus Exclusion Manager (Retry Result)
echo ========================================================
echo.

set "TMP_RETRY=%TEMP%\mat_excl_retry_%RANDOM%.txt"
set "TMP_RMATCH=%TEMP%\mat_excl_rmatch_%RANDOM%.txt"
del /q "%TMP_RETRY%" "%TMP_RMATCH%" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File "%TMP_PS%" -TargetPath "%TARGET_PATH%" -OutList "%TMP_RETRY%" -OutMatch "%TMP_RMATCH%"

if %errorlevel% equ 0 (
    set "MATCHED_PATH="
    if exist "%TMP_RMATCH%" set /p MATCHED_PATH=<"%TMP_RMATCH%"
    if "!MATCHED_PATH!"=="" set "MATCHED_PATH=%TARGET_PATH%"
    set "MAT_JSON_OUT=%JSON_OUT%"
    set "MAT_EXCL_PATH=!MATCHED_PATH!"
    set "MAT_EXCL_STATE=added"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "@{ exclusion_path = $env:MAT_EXCL_PATH; status = $env:MAT_EXCL_STATE } | ConvertTo-Json | Out-File -LiteralPath $env:MAT_JSON_OUT -Encoding utf8" >nul 2>&1
    > "%STATUS_OUT%" echo added
    del /q "%TMP_RETRY%" "%TMP_RMATCH%" "%TMP_PS%" >nul 2>&1
    echo.
    echo Exclusion added and verified on retry.
    echo.
    pause
    exit /b 0
)

del /q "%TMP_RETRY%" "%TMP_RMATCH%" "%TMP_PS%" >nul 2>&1

:FAIL_NO_RETRY
del /q "%TMP_PS%" >nul 2>&1
> "%STATUS_OUT%" echo failed
echo.
echo Failed to add or verify the exclusion automatically.
echo Manual steps to add an exclusion in Windows Security:
echo   1. Open Windows Security ^> Virus ^& threat protection.
echo   2. Under "Virus ^& threat protection settings", select "Manage settings".
echo   3. Scroll to "Exclusions" and select "Add or remove exclusions".
echo   4. Click "Add an exclusion" ^> "Folder".
echo   5. Select matLauncher location: %TARGET_PATH%
echo.
pause
exit /b 1

:::PS:::
param([string]$TargetPath, [string]$OutList, [string]$OutMatch)
$target = [System.IO.Path]::GetFullPath($TargetPath).TrimEnd('\').ToLowerInvariant()
$list = @((Get-MpPreference).ExclusionPath | Where-Object { $_ })
if ($list.Count -eq 0) {
    Write-Host '  (none found or unable to list)'
} else {
    $list | ForEach-Object { Write-Host ('  - ' + $_) }
}
$list | Out-File -FilePath $OutList -Encoding utf8
$match = $list | Where-Object {
    try {
        $p = [System.IO.Path]::GetFullPath($_).TrimEnd('\').ToLowerInvariant()
        $target -eq $p -or $target.StartsWith($p + '\')
    } catch {
        $false
    }
} | Select-Object -First 1
if ($match) {
    $match | Out-File -FilePath $OutMatch -Encoding utf8
    exit 0
} else {
    exit 1
}
