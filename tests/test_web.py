from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from videoconverter.web.app import app, validate_output_directory


class LocalWebTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://127.0.0.1:8765")
        self.client.__enter__()
        self.temp_dir = tempfile.TemporaryDirectory(dir=Path.home())
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def test_home_and_health_are_available(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("VideoConverter", page.text)
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.json()["local_only"])
        self.assertIn("ffmpeg_available", health.json())
        self.assertIn("ffprobe_available", health.json())

    def test_directory_browser_rejects_nonexistent_paths(self):
        missing = str(self.root / "missing-directory")
        response = self.client.get("/api/directories", params={"path": missing})
        self.assertEqual(response.status_code, 400)

    @unittest.skipIf(os.name == "nt", "Windows drive roots are intentionally browseable.")
    def test_output_directory_must_be_writable(self):
        with self.assertRaises(ValueError):
            validate_output_directory("/etc")

    def test_native_output_directory_can_be_outside_home_when_writable(self):
        outside_home = Path(tempfile.mkdtemp(prefix="video-converter-output-"))
        try:
            with patch.dict(os.environ, {"VIDEO_CONVERTER_DOCKER": "0"}):
                self.assertEqual(validate_output_directory(str(outside_home)), outside_home.resolve())
                response = self.client.get("/api/directories", params={"path": str(outside_home)})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertTrue(response.json()["writable"])
        finally:
            outside_home.rmdir()

    def test_host_header_is_restricted_to_loopback(self):
        response = self.client.get("/", headers={"host": "example.com"})
        self.assertEqual(response.status_code, 403)

    def test_cross_origin_mutations_are_rejected(self):
        response = self.client.post(
            "/api/open-output",
            headers={"origin": "http://attacker.example"},
            json={"path": str(Path.home())},
        )
        self.assertEqual(response.status_code, 403)

    def test_docker_output_browser_exposes_only_writable_output_mounts(self):
        output_root = self.root / "docker-output"
        input_root = self.root / "docker-input"
        output_root.mkdir()
        input_root.mkdir()
        environment = {
            "VIDEO_CONVERTER_DOCKER": "1",
            "VIDEO_CONVERTER_OUTPUT_ROOTS": str(output_root),
            "VIDEO_CONVERTER_ALLOWED_ROOTS": os.pathsep.join((str(input_root), str(output_root))),
        }
        with patch.dict(os.environ, environment):
            response = self.client.get("/api/directories")
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(Path(response.json()["current"]), output_root.resolve())
            self.assertTrue(response.json()["writable"])
            self.assertEqual(
                [Path(root["path"]) for root in response.json()["roots"]],
                [output_root.resolve()],
            )
            denied = self.client.get("/api/directories", params={"path": str(input_root)})
            self.assertEqual(denied.status_code, 403)
            self.assertEqual(validate_output_directory(str(output_root)), output_root.resolve())
            with self.assertRaises(ValueError):
                validate_output_directory(str(input_root))

    def test_browser_errors_are_recorded_in_local_diagnostics(self):
        response = self.client.post(
            "/api/logs/client",
            json={
                "level": "error",
                "message": "synthetic browser diagnostic failure",
                "stack": "at test (app.js:1)",
                "source": "test_web.py",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        logs = self.client.get("/api/logs").json()["lines"]
        self.assertTrue(
            any("synthetic browser diagnostic failure" in line for line in logs),
            logs[-20:],
        )

    def test_probe_failure_includes_external_tool_diagnostics_in_logs(self):
        source = self.root / "broken-source.mp4"
        output = self.root / "broken-output"
        output.mkdir()
        source.write_bytes(b"not a valid MP4 stream")
        with source.open("rb") as stream:
            response = self.client.post(
                "/api/jobs",
                data={
                    "output_dir": str(output),
                    "output_names": '["broken-output"]',
                    "codec": "h264",
                    "quality": "30",
                    "preset": "ultrafast",
                },
                files={"files": ("broken-source.mp4", stream, "video/mp4")},
            )
        self.assertEqual(response.status_code, 200, response.text)
        job_id = response.json()["id"]
        result = None
        for _ in range(100):
            result = self.client.get(f"/api/jobs/{job_id}").json()
            if result["status"] in {"completed_with_errors", "failed", "completed"}:
                break
            time.sleep(0.1)
        self.assertEqual(result["status"], "completed_with_errors", result)
        logs = self.client.get("/api/logs").json()["lines"]
        self.assertTrue(
            any("External tool diagnostics for broken-source.mp4" in line for line in logs),
            logs[-30:],
        )

    def test_per_file_visual_trim_selection_reaches_ffmpeg(self):
        source = self.root / "trim-source.mkv"
        output = self.root / "trim-output"
        output.mkdir()
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=15",
                "-t", "3", "-c:v", "libx264", "-preset", "ultrafast", str(source),
            ],
            check=True,
        )
        with source.open("rb") as stream:
            response = self.client.post(
                "/api/jobs",
                data={
                    "output_dir": str(output),
                    "output_names": '["trimmed-video"]',
                    "trim_ranges": json.dumps([{"start": 0.5, "end": 1.5}]),
                    "codec": "h264",
                    "quality": "30",
                    "preset": "ultrafast",
                },
                files={"files": ("trim-source.mkv", stream, "video/x-matroska")},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["files"][0]["trim_start"], 0.5)
        self.assertEqual(response.json()["files"][0]["trim_end"], 1.5)
        job_id = response.json()["id"]

        result = None
        for _ in range(120):
            result = self.client.get(f"/api/jobs/{job_id}").json()
            if result["status"] in {"completed", "completed_with_errors", "failed", "cancelled"}:
                break
            time.sleep(0.1)
        self.assertIsNotNone(result)
        self.assertEqual(result["status"], "completed", result)
        output_file = output / "trimmed-video.mp4"
        self.assertTrue(output_file.is_file())
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "json", str(output_file),
            ],
            capture_output=True, text=True, check=True,
        )
        duration = float(json.loads(probe.stdout)["format"]["duration"])
        self.assertAlmostEqual(duration, 1.0, delta=0.2)

    def test_smart_quality_reencodes_when_full_video_misses_threshold(self):
        source = self.root / "smart-source.mkv"
        output = self.root / "smart-output"
        output.mkdir()
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30",
                "-t", "6", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "0",
                str(source),
            ],
            check=True,
        )
        with source.open("rb") as stream, patch(
            "videoconverter.web.app.measure_output_ssim", side_effect=[0.9939, 0.9972],
        ) as measure:
            response = self.client.post(
                "/api/jobs",
                data={
                    "output_dir": str(output),
                    "output_names": '["smart-quality-test"]',
                    "codec": "h264",
                    "quality": "23",
                    "preset": "ultrafast",
                    "mode": "smart",
                    "quality_threshold": "0.995",
                },
                files={"files": ("smart-source.mkv", stream, "video/x-matroska")},
            )
            self.assertEqual(response.status_code, 200, response.text)
            job_id = response.json()["id"]
            result = None
            for _ in range(600):
                result = self.client.get(f"/api/jobs/{job_id}").json()
                if result["status"] in {"completed", "completed_with_errors", "failed", "cancelled"}:
                    break
                time.sleep(0.1)

        self.assertIsNotNone(result)
        self.assertEqual(result["status"], "completed", result)
        item = result["files"][0]
        self.assertEqual(item["quality_validation_attempts"], 2)
        self.assertEqual(item["quality_full_score"], 0.9972)
        self.assertLess(item["optimized_quality"], 51)
        self.assertEqual(measure.call_count, 2)
        self.assertTrue((output / "smart-quality-test.mp4").is_file())

    def test_upload_and_real_ffmpeg_conversion(self):
        source = self.root / "sample.mkv"
        output = self.root / "output"
        output.mkdir()
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=15",
                "-t", "1", "-c:v", "libx264", str(source),
            ],
            check=True,
        )
        with source.open("rb") as stream:
            response = self.client.post(
                "/api/jobs",
                data={
                    "output_dir": str(output),
                    "output_names": '["web-smoke-test"]',
                    "codec": "h264",
                    "quality": "28",
                    "preset": "ultrafast",
                },
                files={"files": ("sample.mkv", stream, "video/x-matroska")},
            )
        self.assertEqual(response.status_code, 200, response.text)
        job_id = response.json()["id"]
        self.assertNotIn("source", response.json()["files"][0])

        result = None
        for _ in range(120):
            result = self.client.get(f"/api/jobs/{job_id}").json()
            if result["status"] in {"completed", "completed_with_errors", "failed", "cancelled"}:
                break
            time.sleep(0.1)

        self.assertIsNotNone(result)
        self.assertEqual(result["status"], "completed", result)
        output_file = output / "web-smoke-test.mp4"
        self.assertTrue(output_file.is_file())
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=codec_name,width,height", "-of", "json",
                str(output_file),
            ],
            capture_output=True, text=True, check=True,
        )
        self.assertIn('"codec_name": "h264"', probe.stdout)
        self.assertIn('"width": 160', probe.stdout)


if __name__ == "__main__":
    unittest.main()
