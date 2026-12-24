# Contributing

1. Open an issue describing the problem or proposed change.
2. Keep changes focused and add regression tests for new behavior.
3. Run:
   ~~~bash
   python -m unittest discover -s tests -v
   python -m compileall -q video_converter.py tests
   ruff check .
   ~~~
4. Submit a pull request with the platform, Python version, FFmpeg version and reproduction steps for reported bugs.

Do not commit videos, personal media, credentials or generated output files.
