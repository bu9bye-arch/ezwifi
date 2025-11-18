@echo off
title WiFi密码破解器 - 管理员权限运行

REM 检查是否以管理员身份运行
net session >nul 2>&1
if %errorLevel% == 0 (
    echo 已获取管理员权限，正在启动程序...
    echo.
    python main.py
) else (
    echo 正在请求管理员权限...
    powershell -Command "Start-Process -FilePath 'python' -ArgumentList 'main.py' -Verb RunAs"
)

pause
