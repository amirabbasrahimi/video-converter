# Third-party components and distribution notes

VideoConverter application code is licensed under MIT.

- FFmpeg is an external executable dependency. Its licensing depends on the exact build configuration and enabled libraries. The project does not relicense FFmpeg. Any redistributed FFmpeg binaries must ship with the corresponding license notices and comply with the applicable LGPL/GPL and source-code obligations for that exact build.
- PySide6 / Qt for Python is distributed under LGPLv3/GPLv3 or a commercial Qt license. The Windows packaging workflow bundles Qt libraries; review and include the applicable Qt notices and LGPL compliance materials before publishing installer binaries.
- PyInstaller is used as a build-time tool and is not required on end-user systems.

The Windows workflow currently creates reviewable CI artifacts. Do not publish those artifacts as a public release until the exact FFmpeg build provenance, Qt notices and corresponding source/compliance materials have been verified.
