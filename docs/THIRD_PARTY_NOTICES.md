# Third-party components and distribution notes

VideoConverter application code is licensed under MIT.

## FFmpeg

FFmpeg is a separate executable dependency and is not bundled in the downloadable Windows or macOS app packages. The Ubuntu .deb declares FFmpeg as a package dependency so APT installs the distribution-maintained build. Windows users install FFmpeg separately and place ffmpeg and ffprobe on PATH. macOS users install it with Homebrew.

FFmpeg is generally LGPL 2.1-or-later, but optional GPL components change the licensing of the corresponding build. The license and obligations depend on the exact build configuration. VideoConverter does not relicense FFmpeg. See the [FFmpeg legal and licensing page](https://ffmpeg.org/legal.html).

## PySide6 / Qt

The downloadable cross-platform release uses the local Web interface and does not bundle Qt or PySide6. The optional native PySide6 GUI remains available when building from source. PySide6 / Qt for Python is available under LGPLv3/GPLv3 or a commercial Qt license; see the [official Qt for Python licensing information](https://doc.qt.io/qtforpython-6/).

## Other build/runtime components

- FastAPI, Starlette, Uvicorn, Pydantic and python-multipart are runtime dependencies of the Web interface. Windows/macOS bundles include a generated license manifest and license files shipped by installed wheels where available.
- PyInstaller is used to package the Windows and macOS launchers. PyInstaller uses GPLv2-or-later with a bootloader exception and Apache-2.0 for selected files. Its official exception permits distributing generated bundles under the application's license; see the [PyInstaller licensing documentation](https://www.pyinstaller.org/en/stable/license.html).
- The bundled Python runtime is covered by the Python Software Foundation License 2.0; its text is included in the Windows/macOS bundle. Python also incorporates components with separate notices; see the [official Python licensing page](https://docs.python.org/3/license.html).

The release workflow installs FFmpeg from the platform package manager only for validation; it does not redistribute those FFmpeg binaries in Windows or macOS assets.
