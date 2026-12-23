@echo off
setlocal
cd /d "%~dp0.."
where py >nul 2>nul
if errorlevel 1 goto missing
py -3.10 -c "import sys; assert sys.maxsize > 2**32" >nul 2>nul
if errorlevel 1 goto missing
if not exist ".engine\Scripts\python.exe" (
  py -3.10 -m venv .engine
  if errorlevel 1 goto failed
)
set "PY=.engine\Scripts\python.exe"
"%PY%" -m pip install "pip<24.1" "setuptools<70" wheel
if errorlevel 1 goto failed
echo Installing NVIDIA CUDA 12.1 PyTorch. A large download is required.
"%PY%" -m pip install torch==2.1.2 torchaudio==2.1.2 --index-url https://download.pytorch.org/whl/cu121
if errorlevel 1 goto failed
"%PY%" -m pip install "numpy<2" "rvc-python==0.1.4" sounddevice scipy
if errorlevel 1 goto failed
"%PY%" -c "import torch, sounddevice, rvc_python; print('CUDA:', torch.cuda.is_available())"
if errorlevel 1 goto failed
echo Engine installed. Start MILA and select a trusted RVC model.
pause
exit /b 0
:missing
echo Install 64-bit Python 3.10 with the Python launcher first.
pause
exit /b 1
:failed
echo Engine installation failed. See the error above.
pause
exit /b 1
