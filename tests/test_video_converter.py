import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from video_converter import EncodeSettings, build_ffmpeg_command, format_bytes, output_path_for


class VideoConverterTests(unittest.TestCase):
    def test_builds_h264_mp4_command(self):
        command = build_ffmpeg_command("ffmpeg", Path("input.mkv"), Path("output.mp4"), EncodeSettings())
        self.assertIn("libx264", command)
        self.assertIn("+faststart", command)
        self.assertIn("0:a?", command)
        self.assertEqual(command[-1], "output.mp4")

    def test_builds_h265_command(self):
        command = build_ffmpeg_command(
            "ffmpeg", Path("input.mov"), Path("output.mp4"),
            EncodeSettings(codec="h265", quality=28),
        )
        self.assertIn("libx265", command)
        self.assertIn("28", command)

    def test_rejects_invalid_codec_and_quality(self):
        with self.assertRaises(ValueError):
            build_ffmpeg_command("ffmpeg", Path("a"), Path("b"), EncodeSettings(codec="vp9"))
        with self.assertRaises(ValueError):
            build_ffmpeg_command("ffmpeg", Path("a"), Path("b"), EncodeSettings(quality=52))

    def test_output_path_avoids_overwrite(self):
        with TemporaryDirectory() as folder:
            first = output_path_for(Path("clip.mkv"), Path(folder))
            self.assertEqual(first.name, "clip_compressed.mp4")
            first.touch()
            second = output_path_for(Path("clip.mkv"), Path(folder))
            self.assertEqual(second.name, "clip_compressed_2.mp4")

    def test_format_bytes(self):
        self.assertEqual(format_bytes(1024), "1.0 KB")
        self.assertEqual(format_bytes(0), "0.0 B")


if __name__ == "__main__":
    unittest.main()
