# راهنمای نصب و استفاده از VideoConverter

[فارسی](INSTALLATION.fa.md) · [English](INSTALLATION.md)

VideoConverter دو روش اجرای رابط مشترک دارد: برنامه دسکتاپ مستقل برای Linux، Windows و macOS و نسخه Web که در مرورگر اجرا می‌شود. نسخه دسکتاپ همان Frontend و Backend نسخه Web را در پنجره مستقل Qt WebEngine نمایش می‌دهد و مرورگر خارجی باز نمی‌کند. Docker فقط برای نسخه Web است.

## دریافت فایل‌ها

آخرین نسخه و فایل‌های نصب را از [صفحه Releases در GitHub](https://github.com/amirabbasrahimi/video-converter/releases) دریافت کنید. برای هر نسخه فایل `SHA256SUMS` نیز وجود دارد تا صحت دانلود بررسی شود.

| سیستم‌عامل | فایل | نوع برنامه |
|---|---|---|
| Ubuntu 24.04 x86_64 | `video-converter_<version>_amd64.deb` | دسکتاپ Native |
| Windows x64 | `VideoConverter-Setup-<version>.exe` | Installer دسکتاپ |
| Windows x64 | `VideoConverter-Portable-Windows-x64.zip` | Portable دسکتاپ |
| macOS Apple Silicon | `VideoConverter-macOS-arm64.dmg` یا ZIP | دسکتاپ Native |
| macOS Intel | `VideoConverter-macOS-x86_64.dmg` یا ZIP | دسکتاپ Native |

## نصب روی Ubuntu 24.04

1. فایل DEB متناسب با معماری x86_64 را دانلود کنید.
2. وارد پوشه دانلود شوید و دستور زیر را اجرا کنید:

```bash
sudo apt install ./video-converter_<version>_amd64.deb
```

3. از فهرست برنامه‌های دسکتاپ، **VideoConverter** را باز کنید. همچنین می‌توانید از ترمینال اجرا کنید:

```bash
video-converter
```

این نسخه یک برنامه دسکتاپ مستقل مبتنی بر Qt WebEngine است؛ مرورگر خارجی باز نمی‌کند. برای استفاده از همان Frontend و Backend نسخه Web، یک API محلی را روی پورت تصادفی و فقط روی `127.0.0.1` اجرا می‌کند و هنگام بستن پنجره آن را متوقف می‌کند. سرویس روی LAN در دسترس نیست. Python و Qt WebEngine همراه برنامه بسته‌بندی شده‌اند؛ APT، FFmpeg و کتابخانه‌های سیستمی موردنیاز را نصب می‌کند.

حذف:

```bash
sudo apt remove video-converter
```

## نصب Windows — نسخه نصبی

1. FFmpeg و FFprobe را نصب کنید و مسیر آن‌ها را به `PATH` اضافه کنید.
2. در PowerShell بررسی کنید:

```powershell
ffmpeg -version
ffprobe -version
```

3. فایل `VideoConverter-Setup-<version>.exe` را اجرا کنید.
4. برنامه را از Start Menu یا Shortcut دسکتاپ اجرا کنید.

## نصب Windows — نسخه Portable

1. فایل `VideoConverter-Portable-Windows-x64.zip` را دانلود کنید.
2. تمام پوشه برنامه را Extract کنید.
3. FFmpeg و FFprobe را نصب و به `PATH` اضافه کنید.
4. فایل `VideoConverter.exe` را از داخل پوشه استخراج‌شده اجرا کنید.

فایل اجرایی را از پوشه خودش جدا نکنید؛ کتابخانه‌ها و منابع برنامه در همان پوشه قرار دارند.

## نصب macOS

نسخه مناسب معماری را دریافت کنید:

- Apple Silicon (M1/M2/M3/M4): `arm64`
- Intel: `x86_64`

macOS 14 Sonoma یا جدیدتر لازم است. FFmpeg را با Homebrew نصب کنید:

```bash
brew install ffmpeg
ffmpeg -version
ffprobe -version
```

فایل DMG را باز کنید و VideoConverter.app را به Applications منتقل کنید. از Finder یا Launchpad اجرا کنید.

نسخه‌های فعلی macOS امضا و Notarize نشده‌اند. قبل از اجرا SHA256 فایل را با `SHA256SUMS` مقایسه کنید. در صورت نمایش هشدار Gatekeeper، فقط پس از اطمینان از اصالت فایل از Finder روی برنامه Control-click و سپس Open را انتخاب کنید.

## نسخه Web — نصب مستقیم بدون Docker

این نسخه با برنامه دسکتاپ تفاوت دارد و داخل مرورگر اجرا می‌شود. پیش‌نیازها Python 3.10+، FFmpeg و FFprobe هستند.

روی Ubuntu:

```bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
```

مرورگر را روی آدرس زیر باز کنید:

```text
http://127.0.0.1:8765
```

برای توقف سرویس `Ctrl+C` را در ترمینال فشار دهید.

## نسخه Web — نصب با Docker

Docker Engine و Docker Compose Plugin را نصب کنید. سپس در ریشه Repository:

```bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
```

سپس `http://127.0.0.1:8765` را باز کنید. برای توقف:

```bash
docker compose -f docker-compose.web.yml down
```

در Docker، File Browser فقط مسیرهای Mount شده و قابل‌نوشتن در `/output` را نمایش می‌دهد. دسترسی مستقیم به کل فایل‌سیستم میزبان داده نمی‌شود.

## تفاوت اجرای Desktop و Web

امکانات، Frontend، API، Visual Trim، فرمت‌ها، کدک‌ها، CRF، Target Size، تخمین حجم، صف پردازش، Progress/ETA و Diagnostics در هر دو روش اجرا مشترک هستند. تفاوت فقط در میزبان رابط کاربری است: نسخه Desktop رابط را در پنجره Qt WebEngine نمایش می‌دهد؛ نسخه Web آن را در مرورگر خارجی باز می‌کند. در نسخه Docker دسترسی فایل‌ها به مسیرهای Mount شده محدود است.

## عیب‌یابی

- **FFmpeg پیدا نمی‌شود:** خروجی `ffmpeg -version` و `ffprobe -version` را بررسی کنید و مطمئن شوید برنامه همان `PATH` را می‌بیند.
- **برنامه Linux باز نمی‌شود:** آن را از ترمینال با `video-converter` اجرا کنید تا خطای Qt یا کتابخانه‌های سیستمی دیده شود.
- **نسخه Portable ویندوز اجرا نمی‌شود:** ZIP را کامل Extract کنید و فقط فایل EXE را جابه‌جا نکنید.
- **macOS برنامه را مسدود می‌کند:** ابتدا SHA256 را بررسی کنید. نسخه فعلی امضا/Notarize نشده است.
- **پورت Web اشغال است:** نسخه Web را با `python run_web.py --port 8766` اجرا کنید.
- **مسیر خروجی قابل انتخاب نیست:** پوشه مقصد باید از قبل وجود داشته و برای کاربر قابل‌نوشتن باشد. در Docker مسیر باید زیر `/output` Mount شده باشد.

## حریم خصوصی و امنیت

پردازش ویدیو به‌صورت محلی انجام می‌شود. نسخه Web فقط روی Loopback اجرا می‌شود و نباید بدون طراحی جداگانه احراز هویت، مجوز دسترسی و TLS روی شبکه یا اینترنت منتشر شود. در Docker فقط Mountهای صریح قابل دسترسی هستند.
