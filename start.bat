@echo off
setlocal EnableExtensions
title Career Manager
cd /d "%~dp0"

rem ---------------------------------------------------------------------------
rem  Everything (uv, Python, libraries) is installed in the local runtime\
rem  folder: nothing is installed on the machine. Delete runtime\ to uninstall.
rem ---------------------------------------------------------------------------

set "UV_VERSION=0.13.10"
set "UV_SHA256=297b3881fe1adfb922becc2c1613202abb41dc83ea5ff43d472aa087ca1f8683"
set "UV_URL=https://github.com/astral-sh/uv/releases/download/%UV_VERSION%/uv-x86_64-pc-windows-msvc.zip"
set "PYTHON_VERSION=3.12.16"

set "RUNTIME=%~dp0runtime"
set "STAGING=%~dp0runtime.tmp"
set "PYTHON=%RUNTIME%\python\python.exe"

rem uv must not read or write anything outside the project
set "UV_NO_CONFIG=1"
set "UV_CACHE_DIR=%STAGING%\cache"

rem Reinstall when requirements.lock, Python or uv changes
call :sha256 "requirements.lock" || goto :fail
set "WANTED=%HASH%-%PYTHON_VERSION%-%UV_VERSION%"
set "INSTALLED="
if exist "%PYTHON%" if exist "%RUNTIME%\installed.txt" set /p INSTALLED=<"%RUNTIME%\installed.txt"
if not "%INSTALLED%"=="%WANTED%" call :install || goto :fail

echo [Career Manager] Starting the application...
"%PYTHON%" -I -X utf8 -m streamlit run app.py
if errorlevel 1 pause
exit /b 0


:install
echo.
echo [Career Manager] Installing dependencies in the runtime folder.
echo [Career Manager] This happens on first launch and after an update:
echo [Career Manager] about 150 MB to download, Internet required.
echo [Career Manager] Nothing is installed outside this folder.
echo.
where curl.exe >nul 2>nul || goto :missing_tools
where tar.exe >nul 2>nul || goto :missing_tools

rem A previous interrupted install is discarded
if exist "%STAGING%" rmdir /s /q "%STAGING%"
if exist "%STAGING%" exit /b 1
mkdir "%STAGING%\uv" || exit /b 1

echo [Career Manager] 1/3 Downloading the installer (uv %UV_VERSION%)...
curl.exe -fL# --retry 3 -o "%STAGING%\uv.zip" "%UV_URL%" || exit /b 1
call :sha256 "%STAGING%\uv.zip" || exit /b 1
if /i not "%HASH%"=="%UV_SHA256%" goto :bad_hash
tar.exe -xf "%STAGING%\uv.zip" -C "%STAGING%\uv" || exit /b 1
del "%STAGING%\uv.zip"
set "UV=%STAGING%\uv\uv.exe"

echo.
echo [Career Manager] 2/3 Downloading Python %PYTHON_VERSION%...
"%UV%" python install %PYTHON_VERSION% --no-bin --no-registry --install-dir "%STAGING%\pythons" || exit /b 1
move "%STAGING%\pythons\cpython-%PYTHON_VERSION%-windows-x86_64-none" "%STAGING%\python" >nul || exit /b 1
rmdir /s /q "%STAGING%\pythons"

echo.
echo [Career Manager] 3/3 Installing libraries...
"%UV%" pip install --python "%STAGING%\python\python.exe" --break-system-packages --link-mode copy --require-hashes -r requirements.lock || exit /b 1

rmdir /s /q "%STAGING%\cache"
>"%STAGING%\installed.txt" echo %WANTED%

rem The new runtime only replaces the old one once it is complete.
rem An antivirus scanning the new files (or a running copy of the
rem application) can lock them for a moment: retry for about 30 seconds.
set "TRIES=0"
:replace_runtime
if exist "%RUNTIME%" rmdir /s /q "%RUNTIME%" 2>nul
if not exist "%RUNTIME%" move "%STAGING%" "%RUNTIME%" >nul 2>nul
if exist "%RUNTIME%\installed.txt" if not exist "%STAGING%" goto :replaced
set /a TRIES+=1
if %TRIES% GEQ 15 goto :locked
if %TRIES%==1 echo [Career Manager] Files are in use (antivirus scan?), retrying...
ping -n 3 127.0.0.1 >nul
goto :replace_runtime

:replaced
echo.
echo [Career Manager] Dependencies installed.
echo.
exit /b 0

:locked
echo [Career Manager] Could not replace the runtime folder: files are still in use.
echo [Career Manager] Close any running Career Manager window, then run start.bat again.
set "REASON_SHOWN=1"
exit /b 1


:sha256
set "HASH="
for /f "skip=1 delims=" %%H in ('certutil -hashfile "%~1" SHA256') do if not defined HASH set "HASH=%%H"
if not defined HASH exit /b 1
set "HASH=%HASH: =%"
exit /b 0

:missing_tools
echo [Career Manager] curl.exe or tar.exe is missing: Windows 10 (1803) or later is required.
exit /b 1

:bad_hash
echo [Career Manager] The downloaded installer is not the expected file, it was not run.
exit /b 1

:fail
echo.
if defined REASON_SHOWN goto :fail_pause
echo [Career Manager] Installation failed. Check your Internet connection, or whether
echo [Career Manager] an antivirus blocked the download, then run start.bat again.
:fail_pause
pause
exit /b 1
