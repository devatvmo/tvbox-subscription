@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ==========================================
echo   IPv6 直播源实际播放测试
echo   请在支持 IPv6 的网络下运行（家里宽带 / 手机热点）
echo ==========================================
echo.
python ipv6_check.py --timeout 10 --workers 16
echo.
echo 测试结束。生成的文件在 docs 文件夹里。
pause
