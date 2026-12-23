"""Low-latency pitch effects for the built-in voice presets."""
import numpy as np
import sounddevice as sd

PRESETS = (
    ("Естественный", 0),
    ("Низкий", -3),
    ("Очень низкий", -6),
    ("Высокий", 3),
    ("Очень высокий", 6),
    ("Мультяшный", 9),
    ("Женский", 4),
)


class PitchShifter:
    def __init__(self, rate=48000):
        self.rate = rate
        self.buffer = np.zeros(rate * 2, dtype=np.float32)
        self.position = 0
        self.phase = 0.0
        self.semitones = 0
        taps = np.arange(257, dtype=np.float64) - 128
        kernel = np.sinc(2 * 350 / rate * taps) * np.hamming(257)
        self.lowpass = (kernel / kernel.sum()).astype(np.float32)
        self.eq_history = np.zeros(256, dtype=np.float32)

    def female_color(self, samples):
        extended = np.concatenate((self.eq_history, samples))
        low = np.convolve(extended, self.lowpass, mode="valid")
        dry = extended[128:128 + len(samples)]
        self.eq_history = extended[-256:].copy()
        return np.clip(dry * 1.08 - low * 0.38, -0.98, 0.98).astype(np.float32)

    def process(self, samples):
        samples = np.asarray(samples, dtype=np.float32)
        n = len(samples)
        if not n:
            return samples
        size = len(self.buffer)
        offsets = np.arange(n, dtype=np.float64)
        positions = (self.position + np.arange(n)) % size
        self.buffer[positions] = samples
        if self.semitones == 0:
            self.position = (self.position + n) % size
            return samples.copy()
        ratio = 2 ** (self.semitones / 12)
        span = self.rate * 0.045
        phase = (self.phase + offsets * (1 - ratio) / span) % 1
        second = (phase + 0.5) % 1
        def tap(p):
            read = (self.position + offsets - self.rate * 0.012 - p * span) % size
            left = np.floor(read).astype(np.int64)
            fraction = read - left
            return self.buffer[left] * (1 - fraction) + self.buffer[(left + 1) % size] * fraction
        weight = np.sin(np.pi * phase) ** 2
        result = tap(phase) * weight + tap(second) * (1 - weight)
        self.phase = float((self.phase + n * (1 - ratio) / span) % 1)
        self.position = (self.position + n) % size
        result = np.clip(result, -0.98, 0.98).astype(np.float32)
        return self.female_color(result) if self.semitones == 4 else result


class VoiceStream:
    def __init__(self):
        self.shifter = PitchShifter()
        self.stream = None

    def set_pitch(self, semitones):
        self.shifter.semitones = int(semitones)

    def start(self, input_device, output_device):
        def callback(indata, outdata, frames, timing, status):
            outdata[:, 0] = self.shifter.process(indata[:, 0])
        self.stream = sd.Stream(device=(input_device, output_device), samplerate=48000,
                                channels=1, dtype="float32", blocksize=512, callback=callback)
        try:
            self.stream.start()
        except Exception:
            self.stream.close()
            self.stream = None
            raise

    def stop(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
