import queue
import threading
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
    ("Женский", 5),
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
        return self.female_color(result) if self.semitones == 5 else result


class StreamingResampler:
    """Linear interpolation with continuous position across audio blocks."""
    def __init__(self, source_rate, target_rate):
        self.step = source_rate / target_rate
        self.position = 0.0
        self.previous = None
        self.bypass = source_rate == target_rate

    def process(self, samples):
        samples = np.asarray(samples, dtype=np.float32)
        if self.bypass or not len(samples):
            return samples
        extended = samples if self.previous is None else np.concatenate(([self.previous], samples))
        origin = 0 if self.previous is None else 1
        positions = np.arange(self.position, len(samples) - 1, self.step)
        if len(positions):
            result = np.interp(positions + origin, np.arange(len(extended)), extended).astype(np.float32)
            next_position = positions[-1] + self.step
        else:
            result = np.empty(0, dtype=np.float32)
            next_position = self.position
        self.position = next_position - len(samples)
        self.previous = float(samples[-1])
        return result


def select_format(device, is_input):
    info = sd.query_devices(device, "input" if is_input else "output")
    maximum = int(info["max_input_channels" if is_input else "max_output_channels"])
    if maximum < 1:
        raise ValueError("Устройство не поддерживает выбранное направление.")
    rates = list(dict.fromkeys([int(info["default_samplerate"]), 48000, 44100, 32000, 16000]))
    check = sd.check_input_settings if is_input else sd.check_output_settings
    last_error = None
    for rate in rates:
        if rate <= 0:
            continue
        for channels in range(1, min(maximum, 2) + 1):
            try:
                check(device=device, channels=channels, samplerate=rate, dtype="float32")
                return rate, channels
            except Exception as exc:
                last_error = exc
    raise RuntimeError(f"Не удалось подобрать формат для {info['name']}: {last_error}")


class VoiceStream:
    """Independent input/output streams support different Windows audio hosts."""
    def __init__(self):
        self.shifter = PitchShifter()
        self.semitones = 0
        self.stream = None
        self.output_stream = None
        self.error = None
        self.level = 0.0
        self.blocks = None
        self.pending = np.empty(0, dtype=np.float32)

    def set_pitch(self, semitones):
        self.semitones = int(semitones)
        self.shifter.semitones = self.semitones

    def start(self, input_device, output_device):
        self.stop()
        self.error = None
        input_rate, input_channels = select_format(input_device, True)
        output_rate, output_channels = select_format(output_device, False)
        self.shifter = PitchShifter(input_rate)
        self.shifter.semitones = self.semitones
        resampler = StreamingResampler(input_rate, output_rate)
        self.blocks = queue.Queue(maxsize=12)
        self.pending = np.empty(0, dtype=np.float32)

        def capture(indata, frames, timing, status):
            try:
                mono = indata[:, 0].copy()
                self.level = float(np.sqrt(np.mean(mono * mono)))
                audio = resampler.process(self.shifter.process(mono))
                if not len(audio):
                    return
                try:
                    self.blocks.put_nowait(audio)
                except queue.Full:
                    try:
                        self.blocks.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        self.blocks.put_nowait(audio)
                    except queue.Full:
                        pass
            except Exception as exc:
                self.error = f"Ошибка обработки микрофона: {exc}"

        def playback(outdata, frames, timing, status):
            outdata.fill(0)
            try:
                pieces = [self.pending]
                count = len(self.pending)
                while count < frames:
                    try:
                        part = self.blocks.get_nowait()
                    except queue.Empty:
                        break
                    pieces.append(part)
                    count += len(part)
                data = np.concatenate(pieces) if len(pieces) > 1 else pieces[0]
                take = min(frames, len(data))
                outdata[:take, :] = data[:take, None]
                self.pending = data[take:]
            except Exception as exc:
                self.error = f"Ошибка вывода звука: {exc}"

        try:
            self.output_stream = sd.OutputStream(device=output_device, samplerate=output_rate,
                channels=output_channels, dtype="float32", callback=playback)
            self.stream = sd.InputStream(device=input_device, samplerate=input_rate,
                channels=input_channels, dtype="float32", callback=capture)
            self.output_stream.start()
            self.stream.start()
        except Exception as exc:
            self.stop()
            raise RuntimeError(
                f"Не удалось открыть аудио ({input_rate} → {output_rate} Гц). "
                f"Проверь доступ к микрофону в Windows и выбранные устройства. {exc}"
            ) from exc

    def running_error(self):
        if self.error:
            return self.error
        if self.stream is not None and not self.stream.active:
            return "Поток микрофона остановился."
        if self.output_stream is not None and not self.output_stream.active:
            return "Поток вывода остановился."
        return None

    def stop(self):
        for stream in (self.stream, self.output_stream):
            if stream is not None:
                try:
                    stream.stop()
                except Exception:
                    pass
                finally:
                    try:
                        stream.close()
                    except Exception:
                        pass
        self.stream = None
        self.output_stream = None
