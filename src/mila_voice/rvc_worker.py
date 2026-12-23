"""Streaming RVC worker. Run with the dedicated engine Python environment."""
import argparse
import contextlib
import json
import math
import queue
import sys
import threading
import traceback


def notify(kind, message=""):
    print("MILA:" + json.dumps({"kind": kind, "message": message}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--input", type=int, required=True)
    parser.add_argument("--output", type=int, required=True)
    args = parser.parse_args()
    import numpy as np
    import sounddevice as sd
    from scipy.signal import resample_poly
    import torch
    from rvc_python.infer import RVCInference

    # Only load trusted local models. RVC checkpoints use Python serialization.
    with contextlib.redirect_stdout(sys.stderr):
        checkpoint = torch.load(args.model, map_location="cpu", weights_only=False)
        version = checkpoint.get("version", "v1")
        del checkpoint
        if version not in ("v1", "v2"):
            raise ValueError("Unsupported RVC model version")
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        engine = RVCInference(device=device, model_path=args.model, version=version)
        engine.set_params(f0method="pm", index_rate=0, rms_mix_rate=1)
    vc = engine.vc
    # A common clock is required for a full-duplex stream.
    rate = 48000
    block = 24000
    context = 24000
    overlap = 2400
    incoming = queue.Queue(maxsize=4)
    outgoing = queue.Queue(maxsize=4)
    stopped = threading.Event()
    pending = np.zeros(0, dtype=np.float32)

    def callback(indata, outdata, frames, timing, status):
        nonlocal pending
        outdata.fill(0)
        if frames != block:
            return
        try:
            incoming.put_nowait(indata[:, 0].copy())
        except queue.Full:
            try:
                incoming.get_nowait()
            except queue.Empty:
                pass
            try:
                incoming.put_nowait(indata[:, 0].copy())
            except queue.Full:
                pass
        if len(pending) < frames:
            try:
                pending = np.concatenate((pending, outgoing.get_nowait()))
            except queue.Empty:
                pass
        count = min(frames, len(pending))
        outdata[:count, 0] = pending[:count]
        pending = pending[count:]

    def convert(audio):
        mono = resample_poly(audio, 1, 3).astype(np.float32)
        with contextlib.redirect_stdout(sys.stderr), torch.inference_mode():
            if vc.hubert_model is None:
                from rvc_python.modules.vc.utils import load_hubert
                vc.hubert_model = load_hubert(engine.config, engine.lib_dir)
            result = vc.pipeline.pipeline(
                vc.hubert_model, vc.net_g, 0, mono, "", [0, 0, 0],
                0, "pm", "", 0, vc.if_f0, 3, vc.tgt_sr, 0, 1,
                vc.version, 0.33, None
            )
        result = np.asarray(result, dtype=np.float32) / 32768
        divisor = math.gcd(int(vc.tgt_sr), rate)
        return resample_poly(result, rate // divisor, int(vc.tgt_sr) // divisor)

    def process():
        history = np.zeros(context, dtype=np.float32)
        tail = None
        try:
            while not stopped.is_set():
                try:
                    chunk = incoming.get(timeout=0.2)
                except queue.Empty:
                    continue
                window = np.concatenate((history, chunk))
                converted = convert(window)
                if len(converted) < block + overlap:
                    raise RuntimeError("RVC returned insufficient audio")
                segment = converted[-(block + overlap):].copy()
                if tail is not None:
                    fade = np.linspace(0, 1, overlap, dtype=np.float32)
                    segment[:overlap] = tail * (1 - fade) + segment[:overlap] * fade
                tail = segment[-overlap:].copy()
                audio = np.clip(segment[:-overlap], -0.98, 0.98)
                history = window[-context:]
                try:
                    outgoing.put_nowait(audio)
                except queue.Full:
                    try:
                        outgoing.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        outgoing.put_nowait(audio)
                    except queue.Full:
                        pass
        except Exception:
            traceback.print_exc(file=sys.stderr)
            notify("error", "Ошибка обработки RVC. Подробности в журнале.")
            stopped.set()

    # Warm up the content encoder and pitch pipeline before opening the devices.
    convert(np.zeros(context + block, dtype=np.float32))
    sd.check_input_settings(device=args.input, channels=1, samplerate=rate, dtype="float32")
    sd.check_output_settings(device=args.output, channels=1, samplerate=rate, dtype="float32")
    with sd.Stream(device=(args.input, args.output), samplerate=rate, blocksize=block,
                   channels=(1, 1), dtype="float32", callback=callback):
        thread = threading.Thread(target=process, daemon=True)
        thread.start()
        notify("ready", "Аудиопоток открыт")
        while not stopped.wait(0.2):
            pass
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        notify("error", str(exc))
        sys.exit(1)
