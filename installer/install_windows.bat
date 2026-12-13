@echo off
chcp 65001 >nul
setlocal EnableExtensions

set "SCRIPT_DIR=%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"

where python >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    python -c "import sys; assert sys.version_info >= (3, 8)" >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        python -B "%SCRIPT_DIR%install.py" %*
        set "EXIT_CODE=%ERRORLEVEL%"
        goto :FINISH
    )
)

where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    py -3 -c "import sys; assert sys.version_info >= (3, 8)" >nul 2>nul
    if %ERRORLEVEL% EQU 0 (
        py -3 -B "%SCRIPT_DIR%install.py" %*
        set "EXIT_CODE=%ERRORLEVEL%"
        goto :FINISH
    )
)

echo [ERROR] 未检测到可用的 Python 3.8+ 环境，请先安装 Python 3 并勾选 Add to PATH。
set "EXIT_CODE=1"

:FINISH
echo %* | findstr /i "\-y \-\-yes" >nul
if %ERRORLEVEL% NEQ 0 (
    echo %CMDCMDLINE% | findstr /i "/c" >nul
    if %ERRORLEVEL% EQU 0 (
        echo.
        pause
    )
)
exit /b %EXIT_CODE%
