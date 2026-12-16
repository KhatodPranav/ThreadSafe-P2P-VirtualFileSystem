@echo off
title ThreadSafe P2P-VFS Server Suite
echo ========================================================
echo       THREADSAFE P2P-VFS: STARTING ALL SERVERS
echo ========================================================
echo Starting:
echo   - TCP Socket Server on Port 5000
echo   - Web Node 1 (Admin & Primary) on Port 8000
echo   - Web Node 2 (Editor Node) on Port 8001
echo ========================================================
python run_all_servers.py
pause
