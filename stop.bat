@echo off
title AIGovern Stop Script
echo Stopping AIGovern Agentic AI SaaS...

:: Kill processes running in windows with specific titles
taskkill /FI "WINDOWTITLE eq AIGovern Backend*" /T /F
taskkill /FI "WINDOWTITLE eq AIGovern Frontend*" /T /F

echo Stop complete.
pause
