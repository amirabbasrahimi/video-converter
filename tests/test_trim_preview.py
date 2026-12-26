import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from videoconverter.web.app import TRIM_PREVIEW_ROOT, app


class TrimPreviewApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://127.0.0.1:8765")
        self.client.__enter__()
        self.temp_dir = tempfile.TemporaryDirectory(dir=Path.home())
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def _preview_directories(self):
        return set(TRIM_PREVIEW_ROOT.glob("*")) if TRIM_PREVIEW_ROOT.exists() else set()

    def _make_browser_incompatible_video(self):
        source = self.root / "source.mkv"
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=15",
                "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000",
                "-t", "2", "-c:v", "ffv1", "-c:a", "pcm_s16le", str(source),
            ],
            check=True,
        )
        return source

    def test_trim_preview_returns_authoritative_duration_and_browser_compatible_video(self):
        source = self._make_browser_incompatible_video()
        with source.open("rb") as stream:
            response = self.client.post(
                "/api/trim-preview",
                files={"file": ("source.mkv", stream, "video/x-matroska")},
            )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertRegex(payload["id"], r"^[a-f0-9]{32}$")
        self.assertAlmostEqual(payload["duration"], 2.0, delta=0.15)
        self.assertEqual(payload["preview_url"], f"/api/trim-preview/{payload['id']}")
        preview = self.client.get(payload["preview_url"])
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.headers["content-type"], "video/webm")
        preview_path = self.root / "preview.webm"
        preview_path.write_bytes(preview.content)
        probe = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=codec_name,codec_type,width,height",
                "-of", "json", str(preview_path),
            ],
            capture_output=True, text=True, check=True,
        )
        metadata = json.loads(probe.stdout)["streams"][0]
        self.assertEqual(metadata["codec_name"], "vp8")
        self.assertLessEqual(metadata["width"], 960)
        audio = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "a:0",
                "-show_entries", "stream=codec_name", "-of", "json", str(preview_path),
            ],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(audio.stdout)["streams"][0]["codec_name"], "opus")
        self.assertAlmostEqual(
            float(json.loads(subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(preview_path)],
                capture_output=True, text=True, check=True,
            ).stdout)["format"]["duration"]),
            2.0,
            delta=0.2,
        )
        deleted = self.client.delete(f"/api/trim-preview/{payload['id']}")
        self.assertEqual(deleted.status_code, 200, deleted.text)
        self.assertEqual(deleted.json()["status"], "deleted")
        self.assertEqual(self.client.get(payload["preview_url"]).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/trim-preview/{payload['id']}").status_code, 200)

    def test_trim_preview_rejects_invalid_media(self):
        before = self._preview_directories()
        response = self.client.post(
            "/api/trim-preview",
            files={"file": ("broken.mkv", b"not a video", "video/x-matroska")},
        )
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self._preview_directories(), before)

    def test_trim_preview_enforces_upload_limit_and_cleans_partial_files(self):
        before = self._preview_directories()
        with patch("videoconverter.web.app.MAX_TRIM_PREVIEW_BYTES", 4):
            response = self.client.post(
                "/api/trim-preview",
                files={"file": ("too-large.mkv", b"12345", "video/x-matroska")},
            )
        self.assertEqual(response.status_code, 413, response.text)
        self.assertEqual(self._preview_directories(), before)

    def test_trim_preview_rejects_unsupported_file_extension(self):
        response = self.client.post(
            "/api/trim-preview",
            files={"file": ("notes.txt", b"not a video", "text/plain")},
        )
        self.assertEqual(response.status_code, 400, response.text)


if __name__ == "__main__":
    unittest.main()
