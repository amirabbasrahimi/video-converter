from __future__ import annotations

import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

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

    def test_directory_browser_rejects_paths_outside_allowed_roots(self):
        outside = "/etc" if os.name != "nt" else str(self.root / "missing-directory")
        response = self.client.get("/api/directories", params={"path": outside})
        self.assertIn(response.status_code, {400, 403})

    @unittest.skipIf(os.name == "nt", "Windows drive roots are intentionally browseable.")
    def test_output_directory_must_be_inside_user_or_mount_roots(self):
        with self.assertRaises(ValueError):
            validate_output_directory("/etc")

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
