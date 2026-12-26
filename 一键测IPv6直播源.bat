@echo off
chcp 936 >nul
set PYTHONIOENCODING=gbk
cd /d "%~dp0"
title IPv6 直播源实测
echo ==========================================
echo   IPv6 直播源实际播放测试
echo   请在支持 IPv6 的网络下运行（家里宽带/手机热点）
echo ==========================================
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 Python 3，请先安装并勾选 Add Python to PATH
  echo 当前目录：%cd%
  pause
  exit /b 1
)
if not exist "ipv6_check.py" (
  echo [错误] 当前目录缺少 ipv6_check.py
  echo 请把 zip 完整解压到同一个文件夹后再双击本文件
  echo 当前目录：%cd%
  pause
  exit /b 1
)
if not exist "docs\ipv6.m3u" (
  echo [错误] 缺少 docs\ipv6.m3u，请完整解压 zip
  echo 当前目录：%cd%
  pause
  exit /b 1
)
python ipv6_check.py --timeout 8 --workers 32
echo.
echo 测试结束。生成的文件在 docs 文件夹里。
pause
