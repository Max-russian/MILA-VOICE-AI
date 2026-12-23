# MILA VOICE AI

Windows desktop voice studio with a glass-inspired interface, built-in pitch presets, local voice library and an experimental streaming RVC backend.

## Quick start

Open the app, select a built-in voice preset and press Start. Change presets while audio is running. Built-in presets shift pitch locally and require no downloads. Select **RVC · нейросеть** for a neural model, which requires the separate setup below.

## Start on Windows (RVC)

1. Download the Windows artifact from **Actions → Build MILA VOICE AI for Windows**, extract the entire archive and open the application folder.
2. Install 64-bit Python 3.10 with the Python launcher. Install a current NVIDIA driver if using CUDA.
3. Run **scripts\\setup_engine.bat**. This installs the separate RVC environment into **.engine** beside the application folder contents. Downloads can be several GB. Keep the folder in a writable location.
4. Launch **MILA-VOICE-AI.exe**. Add a trusted RVC **.pth** model, select it in the voice library and choose your microphone and output in **Аудиоустройства**.
5. Press **Запустить преобразование**. The first run downloads RVC base models and warms up the network. Press **Остановить** to stop.

For an existing engine environment, use **Настроить Python для RVC** to select its python.exe. If setup fails, check the terminal output and ensure Python 3.10 and the NVIDIA driver are installed. The setup script installs CUDA PyTorch. CPU inference is possible with a separately configured compatible environment, but may be too slow for streaming.

## Audio routing

Use headphones to avoid feedback. For Discord or games, install a virtual audio cable, select its playback endpoint as MILA's output and its recording endpoint as the microphone in the other application. The virtual cable is not included.

The streaming prototype uses a 48 kHz duplex stream and half-second chunks with context. Both devices must support mono 48 kHz. Latency and dropouts depend on inference speed and device drivers. GTX 1660 Super 6 GB is a target, not a performance guarantee. The current mode uses the PM pitch extractor and does not use optional FAISS index files.

## Development

The UI uses PySide6 and sounddevice. Install requirements and run with `python -m mila_voice` after installing the project. The separate engine setup is in `scripts/setup_engine.bat`. The Windows workflow builds the portable UI and includes the worker and setup script. RVC dependencies and voice models are downloaded or installed separately.

Use only models you trust and have permission to use. RVC checkpoints can contain Python serialized objects. Do not use voice conversion to deceive or impersonate people.
