@echo off
rem Real mode: analyse each upload with the validated pose model, form detector
rem and local vision-language coach. Requires a CUDA GPU and the live stack:
rem   python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
rem   python -m pip install -r webapp\backend\requirements-live.txt
rem The Qwen2-VL-7B-Instruct weights download once on first use, then stay cached.
setlocal
cd /d "%~dp0"

set "AGON_MODE=real"
set "AGON_VLM=qwen"
set "AGON_VLM_ON=every-rep"
set "AGON_DEVICE=0"
set "AGON_LIVE_DEVICE=0"
rem transformers 5.x otherwise tries to fetch CUDA kernels that need Triton,
rem which is not available on Windows. The plain PyTorch path works fine.
set "USE_HUB_KERNELS=0"

rem Find a Python interpreter. Prefer the Windows py launcher.
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo Python 3.11+ was not found on PATH.
    echo Install it from https://www.python.org/downloads/ and tick
    echo "Add python.exe to PATH", then run this file again.
    echo.
    pause
    exit /b 1
)

rem Prefer an interpreter that can actually see the GPU. Some machines have a
rem system Python without the CUDA stack and another one that has it.
%PY% -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>nul
if errorlevel 1 (
    python -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>nul
    if not errorlevel 1 set "PY=python"
)

%PY% -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>nul
if errorlevel 1 (
    echo.
    echo Real mode needs a CUDA build of PyTorch and an NVIDIA GPU.
    echo Install the CUDA build first:
    echo   python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
    echo   python -m pip install -r webapp\backend\requirements-live.txt
    echo.
    echo To review the interface without a GPU, use start.cmd ^(replay mode^).
    echo.
    pause
    exit /b 1
)

echo.
echo Starting FORMA in REAL mode. Uploads are analysed on this machine's GPU.
echo The first run downloads the coach model once, which can take several minutes.
echo.
%PY% "start.py"
echo.
echo The service has stopped.
pause
