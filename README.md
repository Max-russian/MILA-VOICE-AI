# MILA VOICE AI

Windows desktop voice-conversion application focused on real-time anime-style voice conversion.

> **Development status:** foundation / prototype. The UI and project setup are being built first. Real AI conversion requires a compatible RVC inference backend and an authorized voice model. The current prototype does not pretend that a pitch filter is AI conversion.

## Target setup
- Windows 10/11, Python 3.10–3.11
- NVIDIA GPU: CUDA-enabled PyTorch (GTX 1660 Super 6 GB is a target, not a guarantee of real-time performance)
- Microphone + headphones
- VB-CABLE or another virtual audio cable for routing processed output into games, Discord and Telegram

## Quick start
1. Install Python 3.10 or 3.11 (64-bit).
2. Run `scripts\\setup_windows.bat`.
3. Run `scripts\\run_windows.bat`.

The first setup installs CPU-compatible application dependencies. CUDA/PyTorch and the RVC backend will be configured separately after checking the exact driver and backend version. Do not paste API keys or private credentials into the repository.

## Roadmap
- [x] Initial repository and desktop UI foundation
- [x] Device selection and audio-routing guidance
- [ ] Microphone capture and output streaming
- [ ] RVC backend adapter and health checks
- [ ] Local voice model manager
- [ ] Virtual cable routing tests
- [ ] Windows installer

## Safety and licensing
Use voice models you own or are authorized to use. Do not impersonate real people or use voice conversion to deceive, defraud, harass, or bypass identity checks. Check each model's license before redistribution.
