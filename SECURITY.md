# Security Policy

Report security issues privately through GitHub's repository security advisory feature. Do not include private media files or personal data in public issue reports.

The local Web service binds to loopback only and checks Host/Origin headers. Do not expose it to a LAN, public Internet, reverse proxy or shared host without a separate authentication, authorization and transport-security design.

Non-Docker local mode can browse the filesystem and write to any existing directory permitted by the current OS user. Docker mode is restricted to explicit writable mounts. The application does not elevate privileges.

VideoConverter launches the local FFmpeg executable with an argument list (not a shell command). Only convert media files you trust; media parsers can contain vulnerabilities, so keep FFmpeg updated. FFmpeg and FFprobe are external dependencies on Windows and macOS and are installed from the platform's package manager or a trusted provider.
