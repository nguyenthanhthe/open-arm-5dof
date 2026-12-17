@echo off
rem Bat relay camera A03s cho trang dieu khien open-arm-control.vercel.app
rem Dup chuot file nay. Cua so phai mo suot luc dung camera. Dong cua so = tat.
chcp 65001 >nul
title A03s camera relay
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [LOI] Chua cai Python. Cai Python 3 tu https://www.python.org roi chay lai.
  pause
  exit /b 1
)

python -c "import cv2, numpy, win32pipe" >nul 2>nul
if errorlevel 1 (
  echo Dang cai thu vien Python: opencv-python numpy pywin32 ...
  python -m pip install -q opencv-python numpy pywin32
  if errorlevel 1 (
    echo [LOI] Khong cai duoc thu vien Python.
    pause
    exit /b 1
  )
)

python -c "import a03s_camera as a, os, sys; sys.exit(0 if os.path.isfile(a.SCRCPY_EXE) else 1)" >nul 2>nul
if errorlevel 1 (
  echo [LOI] Chua cai scrcpy. Mo PowerShell va chay:  winget install Genymobile.scrcpy
  pause
  exit /b 1
)
python -c "import a03s_camera as a, os, sys; sys.exit(0 if os.path.isfile(a.FFMPEG_EXE) else 1)" >nul 2>nul
if errorlevel 1 (
  echo [LOI] Chua cai ffmpeg. Mo PowerShell va chay:  winget install Gyan.FFmpeg
  pause
  exit /b 1
)

rem --wifi: noi dien thoai qua Wi-Fi sau lan cam cap dau tien (cap chap chon khong lam dut hinh);
rem khong noi duoc thi tu quay ve cap USB.
python a03s_relay.py --enhance --wifi %*
pause
