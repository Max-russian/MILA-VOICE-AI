# MILA VOICE AI

Windows desktop app for real-time AI voice conversion, with a dark studio interface.

> **Current status:** the desktop interface and Windows build pipeline are in place. The RVC inference engine and actual neural voice conversion are not connected yet. Conversion controls remain disabled until the engine is available.

## Windows portable build (Python is not required on your PC)

1. Open the repository's **Actions** tab.
2. Select **Build MILA VOICE AI for Windows**.
3. Press **Run workflow** (or wait for the automatic build after a code update).
4. Open the completed run and download **MILA-VOICE-AI-Windows-x64** from Artifacts.
5. Extract the ZIP and run `MILA-VOICE-AI.exe` inside the extracted folder.

This is a portable application folder, not a single-file installer. Keep all extracted files together. Windows may show SmartScreen because the build is not code-signed.

## Developer setup

- Windows 10/11, 64-bit
- Python 3.11 for developers/builds
- PySide6 UI, sounddevice device enumeration
- PyInstaller Windows packaging

## Target hardware

GTX 1660 Super 6 GB VRAM and 16 GB RAM are optimization targets, not a guarantee of low-latency conversion. Performance depends on the RVC model, inference backend, drivers, audio buffer settings and CPU.

## Roadmap

- [x] Glass-inspired desktop studio UI
- [x] Local RVC .pth model library and import
- [x] Microphone and output device selection
- [x] Safe handling when audio devices cannot be enumerated
- [x] Automated Windows x64 portable build
- [ ] Audio capture and output streaming
- [ ] RVC inference backend (model import is available; inference is not connected)
- [ ] Virtual audio cable routing and latency tuning
- [ ] Signed installer

Use only voice models you are authorized to use. Do not use voice conversion to deceive, defraud, harass, or bypass identity checks.
