"""Exercise visual-trim conversion through the packaged native desktop API."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path


def _multipart(fields: dict[str, str], filename: str, payload: bytes) -> tuple[bytes, str]:
    boundary = "----VideoConverterNativeTrimSmokeBoundary"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend([
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            value.encode(),
            b"\r\n",
        ])
    chunks.extend([
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'.encode(),
        b"Content-Type: video/x-matroska\r\n\r\n",
        payload,
        b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ])
    return b"".join(chunks), boundary


def _request(url: str, *, data: bytes | None = None, content_type: str | None = None) -> dict:
    headers = {}
    if content_type:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=data, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=10) as response:
        return json.load(response)


def run(app_path: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="video-converter-native-trim-") as temporary:
        root = Path(temporary)
        output = root / "output"
        logs = root / "logs"
        jobs = root / "jobs"
        output.mkdir()
        logs.mkdir()
        sample = root / "source.mkv"
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=15",
                "-t", "2", "-c:v", "libx264", "-preset", "ultrafast", str(sample),
            ],
            check=True,
        )
        environment = os.environ.copy()
        environment.update({
            "QT_QPA_PLATFORM": "xcb",
            "QTWEBENGINE_DISABLE_SANDBOX": "1",
            "QTWEBENGINE_CHROMIUM_FLAGS": "--disable-gpu --disable-dev-shm-usage --no-proxy-server",
            "VIDEO_CONVERTER_LOG_DIR": str(logs),
            "VIDEO_CONVERTER_WEB_JOB_DIR": str(jobs),
            "VIDEO_CONVERTER_ALLOWED_ROOTS": str(root),
        })
        if shutil.which("xvfb-run"):
            launch_command = ["xvfb-run", "-a", str(app_path)]
        elif environment.get("DISPLAY"):
            launch_command = [str(app_path)]
        else:
            raise RuntimeError("A display server or xvfb-run is required for the native desktop smoke test.")
        process = subprocess.Popen(
            launch_command,
            env=environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            log_file = logs / "application.log"
            base_url = None
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"Native desktop exited during startup: {process.returncode}")
                if log_file.exists():
                    match = re.search(
                        r"Embedded local API ready at (http://127\.0\.0\.1:\d+)/",
                        log_file.read_text(encoding="utf-8", errors="replace"),
                    )
                    if match:
                        base_url = match.group(1)
                        break
                time.sleep(0.2)
            if not base_url:
                raise RuntimeError("The packaged desktop API did not become ready within 30 seconds.")

            health = _request(f"{base_url}/api/health")
            if health.get("status") != "ok" or not health.get("ffmpeg_available"):
                raise RuntimeError(f"Native desktop API health check failed: {health}")

            body, boundary = _multipart(
                {
                    "output_dir": str(output),
                    "output_names": json.dumps(["native-trim-smoke"]),
                    "trim_ranges": json.dumps([{"start": 0.2, "end": 1.8}]),
                    "codec": "h264",
                    "quality": "28",
                    "preset": "ultrafast",
                    "container": "mp4",
                    "mode": "quality",
                },
                sample.name,
                sample.read_bytes(),
            )
            queued = _request(
                f"{base_url}/api/jobs",
                data=body,
                content_type=f"multipart/form-data; boundary={boundary}",
            )
            job_id = queued["id"]
            result = None
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                result = _request(f"{base_url}/api/jobs/{job_id}")
                if result.get("status") in {
                    "completed", "completed_with_errors", "failed", "cancelled",
                }:
                    break
                time.sleep(0.25)
            if not result or result.get("status") != "completed":
                raise RuntimeError(f"Native visual-trim job failed: {result}")

            output_file = output / "native-trim-smoke.mp4"
            if not output_file.is_file() or output_file.stat().st_size == 0:
                raise RuntimeError("Native visual-trim output is missing or empty.")
            probe = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "json", str(output_file),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            duration = float(json.loads(probe.stdout)["format"]["duration"])
            if abs(duration - 1.6) > 0.2:
                raise RuntimeError(
                    f"Native visual trim expected 1.6 seconds, received {duration:.3f} seconds."
                )
            print(
                "Native desktop API trim passed: "
                f"source=2.000s trim=0.200..1.800s output={duration:.3f}s "
                f"bytes={output_file.stat().st_size}"
            )
        finally:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=5)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app", type=Path, default=Path("/usr/bin/video-converter"))
    args = parser.parse_args()
    run(args.app.expanduser().resolve())


if __name__ == "__main__":
    main()
