import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from videoconverter.core import ConversionJob, EncodeSettings, probe_duration
from videoconverter.worker import ConversionWorker, parse_progress_seconds


class FFmpegProgressParserTests(unittest.TestCase):
    def test_parses_valid_microsecond_values(self):
        self.assertEqual(parse_progress_seconds("2500000"), 2.5)

    def test_ignores_not_available_and_invalid_values(self):
        self.assertIsNone(parse_progress_seconds("N/A"))
        self.assertIsNone(parse_progress_seconds(""))
        self.assertIsNone(parse_progress_seconds("-1"))


class ConversionWorkerIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def test_worker_converts_a_video_without_audio(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "source.mkv"
            output = root / "output"
            output.mkdir()
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=24",
                    "-t", "1.5", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-an", str(source),
                ],
                check=True,
                timeout=30,
            )
            worker = ConversionWorker(
                [ConversionJob(source, "native-worker-test")],
                output,
                EncodeSettings(codec="h264", quality=28, preset="ultrafast"),
            )
            failures: list[str] = []
            worker.file_failed.connect(
                lambda _index, error: failures.append(error),
                Qt.ConnectionType.DirectConnection,
            )
            worker.start()
            self.assertTrue(worker.wait(30_000), "FFmpeg worker timed out")
            self.assertEqual(failures, [])
            result = output / "native-worker-test.mp4"
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 0)
            self.assertAlmostEqual(probe_duration(result), 1.5, delta=0.25)


if __name__ == "__main__":
    unittest.main()
