@echo off
rem VFX UnMult - 自动判断背景批处理
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul || (echo [错误] 未找到 Python，请安装 Python 3.11+ 并勾选 "Add to PATH" 后重试 & pause & exit /b)
python unmult.py --mode auto
pause
