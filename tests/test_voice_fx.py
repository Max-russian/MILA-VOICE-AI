import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import numpy as np
from mila_voice.voice_fx import PitchShifter, StreamingResampler, VoiceStream, select_format


class AudioTests(unittest.TestCase):
    def test_resampling_is_continuous_across_blocks(self):
        signal = np.sin(np.arange(12000) * 0.02).astype(np.float32)
        whole = StreamingResampler(44100, 48000).process(signal)
        converter = StreamingResampler(44100, 48000)
        chunks = [converter.process(chunk) for chunk in np.array_split(signal, 23)]
        np.testing.assert_allclose(np.concatenate(chunks), whole, atol=2e-6)

    def test_pitch_presets_change_signal(self):
        signal = np.sin(np.arange(512) * 0.05).astype(np.float32)
        shifter = PitchShifter(48000)
        np.testing.assert_array_equal(shifter.process(signal), signal)
        shifter.semitones = 5
        result = np.concatenate([shifter.process(signal) for _ in range(12)])
        self.assertTrue(np.isfinite(result).all())
        self.assertLessEqual(np.max(np.abs(result)), 1)
        self.assertFalse(np.allclose(result[-512:], signal))

    def test_format_fallback(self):
        with patch("mila_voice.voice_fx.sd.query_devices", return_value={
            "name": "Mic", "max_input_channels": 2, "default_samplerate": 44100
        }), patch("mila_voice.voice_fx.sd.check_input_settings",
                  side_effect=lambda **kw: None if kw["samplerate"] == 48000 else
                  (_ for _ in ()).throw(ValueError("rate"))):
            self.assertEqual(select_format(1, True), (48000, 1))

    def test_failed_start_closes_both_streams(self):
        output = MagicMock()
        with patch("mila_voice.voice_fx.select_format", return_value=(48000, 1)), \
             patch("mila_voice.voice_fx.sd.OutputStream", return_value=output), \
             patch("mila_voice.voice_fx.sd.InputStream", side_effect=ValueError("device busy")):
            stream = VoiceStream()
            with self.assertRaises(RuntimeError):
                stream.start(1, 2)
            output.close.assert_called_once()
            self.assertIsNone(stream.stream)
            self.assertIsNone(stream.output_stream)


class WindowTests(unittest.TestCase):
    def test_window_opens_without_audio_devices(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from mila_voice.window import MainWindow
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            settings = QSettings(str(Path(folder) / "settings.ini"), QSettings.Format.IniFormat)
            settings.setValue("guide/seen", True)
            with patch("mila_voice.window.QSettings", return_value=settings), \
                 patch("mila_voice.window.sd.query_devices", return_value=[]), \
                 patch.object(MainWindow, "model_directory", return_value=Path(folder)):
                window = MainWindow()
                window.show()
                app.processEvents()
                self.assertIsNone(window.monitor_stream.stream)
                window.close()
                app.processEvents()


if __name__ == "__main__":
    unittest.main()
