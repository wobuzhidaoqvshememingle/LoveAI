@echo off
rem ============================================================
rem  LoveAI v2.0 便携版一键启动 (2026-10-30)
rem  自动切目录 -> 检查 .venv -> 起网关 -> 等就绪 -> 起主程序
rem  出错时打印日志路径并暂停，不会一闪而过。
rem ============================================================
chcp 65001 >nul
setlocal enableextensions

rem ---- 0.5 提权（2026-11-02：wx_key 取密钥需管理员权限注入微信进程，非管理员会取不到 key）----
net session >nul 2>&1
if errorlevel 1 (
    echo [提示] 当前非管理员权限，取微信密钥会被系统拒绝。
    echo        正在请求管理员权限重新启动，请在 UAC 弹窗点"是" ...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b 0
)
echo [OK] 管理员权限已就绪

cd /d "%~dp0"

set "PY=.venv\Scripts\python.exe"
set "GW_PORT=8787"
set "LOGDIR=logs"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"

echo.
echo ============================================================
echo   LoveAI v2.0 便携版启动
echo   目录: %CD%
echo ============================================================
echo.

rem ---- 0. 检查 .venv（2026-11-01 P0-1：文件存在不够，必须探活；
rem        pyvenv.cfg 的 home 指向沙箱路径，换机即废；探活失败引导到自包含 exe）----
if not exist "%PY%" (
    echo [错误] 未找到 %PY%
    echo        便携版必须带 .venv 目录；如果解压后丢了，请重新解压整包。
    echo.
    pause
    exit /b 1
)
"%PY%" --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 找到 %PY% 但无法运行（.venv 的 home 路径已失效，换机后常见）。
    echo        请改用自包含版本: %~dp0dist\LoveAI_final\LoveAI\LoveAI.exe
    echo.
    pause
    exit /b 1
)
echo [OK] Python 探活通过: %PY%

rem ---- 1. 端口已占用则复用 ----
powershell -NoProfile -Command "try { $c=New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1',%GW_PORT%); $c.Close(); exit 0 } catch { exit 1 }"
if not errorlevel 1 (
    echo [1/3] 网关端口 %GW_PORT% 已在监听，复用已有进程。
    goto :gw_ready
)

rem ---- 2. 起网关 (后台新窗口) ----
echo [1/3] 启动网关 uvicorn 127.0.0.1:%GW_PORT% ...
start "LoveAI Gateway" cmd /k "cd /d ""%~dp0gateway"" && ""..\%PY%"" -m uvicorn app.main:app --host 127.0.0.1 --port %GW_PORT%"
if errorlevel 1 (
    echo [错误] 网关窗口拉起失败。
    pause
    exit /b 1
)

rem ---- 3. 等网关就绪 (最多 40 秒) ----
echo     等待网关就绪 ...
set /a TRIES=0
:wait_gw
powershell -NoProfile -Command "try { $c=New-Object Net.Sockets.TcpClient; $c.Connect('127.0.0.1',%GW_PORT%); $c.Close(); exit 0 } catch { exit 1 }"
if not errorlevel 1 goto :gw_ready
set /a TRIES+=1
if %TRIES% GEQ 40 (
    echo [警告] 40 秒后网关仍未监听 %GW_PORT%。
    echo        请查看 "LoveAI Gateway" 窗口里的报错。
    echo        日志目录: %CD%\%LOGDIR%
    echo.
    goto :run_main
)
ping -n 2 127.0.0.1 >nul
goto :wait_gw

:gw_ready
echo     网关就绪: http://127.0.0.1:%GW_PORT%/
echo.

:run_main
rem ---- 4. 起主程序 ----
echo [2/3] 启动主程序 main.py (PySide6 桌面端) ...
echo [3/3] 桌宠 WS 端口 9876，若 Electron 未随包会自动降级为无桌宠。
echo.
echo     关闭本窗口即结束主程序；网关请单独关闭其窗口。
echo.

"%PY%" main.py
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo 主程序已正常退出。
) else (
    echo [提示] 主程序退出码: %RC%
    echo        最近日志: %CD%\%LOGDIR%\loveai.log
)
echo.
pause
exit /b %RC%
