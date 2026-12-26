# Third-party components and distribution notes

VideoConverter application code is licensed under MIT. This license does not replace or relicense bundled third-party components.

## FFmpeg

FFmpeg is a separate executable dependency and is not bundled in the downloadable desktop packages. The Ubuntu DEB declares FFmpeg as a package dependency so APT installs the distribution-maintained build. Windows users install FFmpeg separately and place `ffmpeg` and `ffprobe` on `PATH`. macOS users install it with Homebrew.

FFmpeg is generally LGPL 2.1-or-later, but optional GPL components change the licensing of the corresponding build. The license and obligations depend on the exact build configuration. VideoConverter does not relicense FFmpeg. See the [FFmpeg legal and licensing page](https://ffmpeg.org/legal.html).

## PySide6 / Qt for Python

The desktop bundles use PySide6 Essentials, PySide6 Addons and PySide6 WebEngine. The current pinned build is PySide6 6.12.1 and PySide6-WebEngine 6.12.1.140 (Qt WebEngine 6.140.1). Qt for Python is offered under LGPLv3/GPLv3 or a commercial Qt license. The release follows the LGPL option and ships the complete LGPL texts in `licenses/LGPL-2.1.txt` and `licenses/LGPL-3.0.txt` inside each desktop bundle.

The release bundle also includes `licenses/QtWebEngine-Licensing.html` and `licenses/Qt-Third-Party-Licenses.html`, which identify Qt WebEngine's Chromium-based third-party components and their license terms. These notices must be retained with every redistributed desktop build. See the [official Qt for Python licensing information](https://doc.qt.io/qtforpython-6/), [Qt WebEngine licensing](https://doc.qt.io/qt-6/qtwebengine-licensing.html), and [Qt third-party licenses](https://doc.qt.io/qt-6/licenses-used-in-qt.html).

The app does not modify Qt or Chromium libraries. Qt shared libraries are dynamically linked in the PyInstaller onedir bundle so users can replace compatible LGPL libraries. The corresponding upstream source is available from [Qt WebEngine 6.140.1](https://code.qt.io/cgit/qt/qtwebengine.git/tree/?h=6.140.1) and [PySide6 6.12.1](https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=6.12.1). The LGPL texts and Qt's third-party license catalog are included in each desktop bundle.

The Linux DEB bundles the desktop application under `/opt/video-converter`; its Qt runtime remains dynamically linked to system libraries declared as APT dependencies. FFmpeg is installed separately by APT.

## Qt WebEngine / Chromium

Qt WebEngine is based on Chromium and includes additional third-party components with their own license terms. The Qt WebEngine licensing page and Qt third-party license catalog are bundled with each desktop application. The Qt WebEngine runtime files are bundled from the pinned PySide6-WebEngine wheel; the app does not download browser binaries at runtime. Because Chromium security fixes are delivered through Qt WebEngine releases, the pinned WebEngine version must be reviewed and updated regularly, followed by a full cross-platform smoke test.

## Python and PyInstaller

- The bundled Python runtime is covered by the Python Software Foundation License 2.0. Its text is included as `licenses/Python-LICENSE.txt` and `licenses/Python-PSF-2.0.txt`. Python also incorporates components with separate notices; see the [official Python licensing page](https://docs.python.org/3/license.html).
- PyInstaller is used to package desktop applications. PyInstaller uses GPLv2-or-later with a bootloader exception and Apache-2.0 for selected files. Its official exception permits distributing generated bundles under the application's license; see the [PyInstaller licensing documentation](https://www.pyinstaller.org/en/stable/license.html).

## Web edition

FastAPI, Starlette, Uvicorn, Pydantic and python-multipart are shared local API dependencies used by both desktop and Web entry points. Docker images for the Web edition install FFmpeg and Python dependencies inside the container.
