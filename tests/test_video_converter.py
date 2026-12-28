import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from videoconverter.core import (
    EncodeSettings,
    build_ffmpeg_command,
    build_two_pass_commands,
    find_binary,
    format_bytes,
    output_path_for,
    safe_output_stem,
    target_video_bitrate,
)


class VideoConverterCoreTests(unittest.TestCase):
    def test_finds_ffmpeg_in_macports_prefix(self):
        with (
            patch("videoconverter.core.sys.platform", "darwin"),
            patch("videoconverter.core.shutil.which", return_value=None),
            patch(
                "videoconverter.core.Path.is_file",
                autospec=True,
                side_effect=lambda path: path.as_posix().startswith("/opt/local/bin/ffmpeg"),
            ),
        ):
            executable = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
            expected = str(Path("/opt/local/bin") / executable)
            self.assertEqual(find_binary("ffmpeg"), expected)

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

    def test_rejects_invalid_codec_quality_and_preset(self):
        for settings in (
            EncodeSettings(codec="vp9"),
            EncodeSettings(quality=52),
            EncodeSettings(preset="invalid"),
        ):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                build_ffmpeg_command("ffmpeg", Path("a"), Path("b"), settings)

    def test_output_path_avoids_existing_and_reserved_names(self):
        with TemporaryDirectory() as folder:
            output_dir = Path(folder)
            first = output_path_for(Path("clip.mkv"), output_dir)
            self.assertEqual(first.name, "clip_compressed.mp4")
            first.touch()
            second = output_path_for(Path("clip.mkv"), output_dir)
            self.assertEqual(second.name, "clip_compressed_2.mp4")
            reserved = {second}
            third = output_path_for(Path("clip.mkv"), output_dir, reserved=reserved)
            self.assertEqual(third.name, "clip_compressed_3.mp4")

    def test_custom_name_and_default_name(self):
        with TemporaryDirectory() as folder:
            output_dir = Path(folder)
            source = Path("my video.mov")
            self.assertEqual(output_path_for(source, output_dir, "final cut").name, "final cut.mp4")
            self.assertEqual(output_path_for(source, output_dir).name, "my video_compressed.mp4")
            self.assertEqual(output_path_for(source, output_dir, "").suffix, ".mp4")

    def test_sanitizes_custom_names(self):
        self.assertEqual(safe_output_stem("../bad:name", "fallback"), "bad_name")
        self.assertEqual(safe_output_stem("  ", "fallback"), "fallback")
        self.assertEqual(safe_output_stem("movie.mp4", "fallback"), "movie")
        self.assertEqual(safe_output_stem("CON", "fallback"), "_CON")

    def test_never_overwrites_source(self):
        with TemporaryDirectory() as folder:
            output_dir = Path(folder)
            source = output_dir / "movie.mp4"
            source.touch()
            destination = output_path_for(source, output_dir, "movie")
            self.assertNotEqual(source.resolve(), destination.resolve())
            self.assertEqual(destination.name, "movie_2.mp4")

    def test_container_and_trim_are_applied(self):
        settings = EncodeSettings(container="mkv", trim_start=5, trim_end=12)
        command = build_ffmpeg_command("ffmpeg", Path("input.mp4"), Path("output.mkv"), settings)
        self.assertIn("output.mkv", command)
        self.assertEqual(command[command.index("-ss") + 1], "5.000")
        self.assertEqual(command[command.index("-t") + 1], "7.000")

    def test_webm_requires_vp9(self):
        with self.assertRaises(ValueError):
            build_ffmpeg_command("ffmpeg", Path("input.mp4"), Path("output.webm"), EncodeSettings(container="webm"))

    def test_target_bitrate_and_two_pass_commands(self):
        bitrate = target_video_bitrate(100, 60)
        self.assertGreater(bitrate, 80_000)
        settings = EncodeSettings(target_video_bitrate=bitrate)
        first, second = build_two_pass_commands(
            "ffmpeg", Path("input.mp4"), Path("output.mp4"), settings, Path("passlog")
        )
        self.assertIn("1", first[first.index("-pass") + 1:])
        self.assertIn("2", second[second.index("-pass") + 1:])
        self.assertIn("-b:v", second)

    def test_estimate_output_size_range_respects_trim(self):
        from videoconverter.core import estimate_output_size_range
        low, high = estimate_output_size_range(100_000_000, 100, "h264", 25, 75)
        self.assertLess(low, high)
        self.assertGreater(low, 0)

    def test_estimate_output_size_range_scales_with_crf_and_preset(self):
        from videoconverter.core import estimate_output_size_range
        high_quality = estimate_output_size_range(
            100_000_000, 100, "h264", quality=18, preset="medium"
        )
        smaller_quality = estimate_output_size_range(
            100_000_000, 100, "h264", quality=30, preset="medium"
        )
        fast_preset = estimate_output_size_range(
            100_000_000, 100, "h264", quality=23, preset="ultrafast"
        )
        slow_preset = estimate_output_size_range(
            100_000_000, 100, "h264", quality=23, preset="slower"
        )
        self.assertGreater(high_quality[0], smaller_quality[0])
        self.assertGreater(high_quality[1], smaller_quality[1])
        self.assertGreater(fast_preset[0], slow_preset[0])
        self.assertGreater(fast_preset[1], slow_preset[1])
        with self.assertRaises(ValueError):
            estimate_output_size_range(
                100_000_000, 100, "h264", trim_start=0, trim_end=float("nan")
            )

    def test_format_bytes(self):
        self.assertEqual(format_bytes(1024), "1.0 KB")
        self.assertEqual(format_bytes(0), "0.0 B")


if __name__ == "__main__":
    unittest.main()
