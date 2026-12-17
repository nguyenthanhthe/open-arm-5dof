@echo off
title open_arm_5dof - tay cam Xbox
cd /d "%~dp0"
python tools\open_arm_gamepad.py %*
if %ERRORLEVEL% NEQ 0 pause
