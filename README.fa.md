# VideoConverter — مبدل و فشرده‌ساز ویدیو رایگان و متن‌باز

[فارسی](README.fa.md) · [English](README.md)

**VideoConverter** یک نرم‌افزار رایگان و متن‌باز برای تبدیل فرمت و کاهش حجم ویدیو است که با FFmpeg کار می‌کند. نسخه‌های دسکتاپ و Web از رابط کاربری و API پردازش یکسان استفاده می‌کنند. نسخه دسکتاپ در پنجره مستقل Qt WebEngine اجرا می‌شود و مرورگر خارجی باز نمی‌کند. پردازش فایل‌ها به‌صورت محلی انجام می‌شود.

اگر به دنبال **نرم‌افزار کاهش حجم فیلم، مبدل ویدیو MP4، فشرده‌ساز ویدیو آفلاین، تبدیل MKV به MP4 یا Video Compressor رایگان برای لینوکس و ویندوز** هستید، VideoConverter یک گزینه محلی و چندسکویی است.

## نسخه‌های برنامه

| نسخه | سیستم‌عامل / روش اجرا | نوع رابط |
|---|---|---|
| Linux | بسته نصب `.deb` برای Ubuntu 24.04 و معماری x86_64 | برنامه دسکتاپ مستقل با رابط مشترک |
| Windows Installer | فایل نصب `.exe` برای Windows x64 | برنامه دسکتاپ Native |
| Windows Portable | فایل ZIP قابل‌حمل برای Windows x64 | برنامه دسکتاپ مستقل، بدون نصب |
| macOS | فایل DMG یا ZIP برای Intel و Apple Silicon | برنامه دسکتاپ Native |
| Web | نصب مستقیم Python و اجرای محلی | رابط مرورگری روی `127.0.0.1` |
| Docker Web | Docker Compose | رابط مرورگری محلی |

**توجه:** نسخه دسکتاپ در پنجره مستقل اجرا می‌شود و مرورگر خارجی باز نمی‌کند. سرویس API محلی را روی Port تصادفی Loopback اجرا می‌کند و هنگام بستن برنامه متوقف می‌کند. نسخه Web همچنان از طریق مرورگر اجرا می‌شود. Docker فقط برای نسخه Web در نظر گرفته شده است.

## امکانات

### امکانات مشترک Desktop و Web

- رابط کاربری، کنترل‌ها و جریان کاری یکسان در تمام نسخه‌ها؛
- افزودن چند ویدیو، Drag & Drop و واردکردن پوشه؛
- تغییر نام فایل خروجی و انتخاب پوشه مقصد با مرورگر پوشه داخلی برنامه؛
- برش بصری ویدیو با پلیر و Timeline و تعیین نقاط شروع و پایان؛
- فرمت‌های MP4، MKV، MOV، AVI و WebM؛
- کدک‌های H.264، H.265/HEVC و VP9 در صورت پشتیبانی نسخه نصب‌شده FFmpeg؛
- تنظیم کیفیت CRF و سرعت Encoding؛
- تخمین بازه‌ای حجم خروجی و تعیین حجم هدف با Two-pass Encoding؛
- صف پردازش گروهی، نمایش Progress/ETA، لغو پردازش، لاگ‌ها و Diagnostics؛
- پردازش محلی با FFmpeg، بدون آپلود ویدیو به Cloud.

### تفاوت روش اجرا

- Desktop: پنجره مستقل Qt WebEngine؛ مرورگر خارجی باز نمی‌کند و API محلی فقط روی Loopback اجرا می‌شود.
- Web: همان رابط در مرورگر خارجی و روی `127.0.0.1` اجرا می‌شود.
- Docker: همان نسخه Web است، اما دسترسی فایل‌ها به مسیرهای Mount شده محدود می‌شود.

## دانلود VideoConverter

فایل‌های نصب و قابل‌حمل از صفحه رسمی انتشار در GitHub قابل دریافت هستند:

**[دانلود نسخه‌های Linux، Windows و macOS](https://github.com/amirabbasrahimi/video-converter/releases)**

در هر Release فایل `SHA256SUMS` برای بررسی صحت دانلود ارائه می‌شود.

## نصب روی Ubuntu و Linux

فایل `video-converter_<version>_amd64.deb` را از GitHub Releases دریافت کنید و در پوشه دانلود اجرا کنید:

```bash
sudo apt install ./video-converter_<version>_amd64.deb
```

سپس برنامه را از فهرست Applications با نام **VideoConverter** اجرا کنید یا در ترمینال بنویسید:

```bash
video-converter
```

این بسته نسخه دسکتاپ Native را نصب می‌کند؛ Python، Qt و Qt WebEngine داخل برنامه بسته‌بندی شده‌اند و APT وابستگی‌های سیستمی و FFmpeg را نصب می‌کند. این بسته برای Ubuntu 24.04 و معماری x86_64 ساخته می‌شود.

حذف برنامه:

```bash
sudo apt remove video-converter
```

## نصب روی Windows

- نسخه Installer: فایل `VideoConverter-Setup-<version>.exe` را اجرا کنید.
- نسخه Portable: فایل `VideoConverter-Portable-Windows-x64.zip` را استخراج کرده و `VideoConverter.exe` را از داخل پوشه اجرا کنید.

در هر دو روش باید FFmpeg و FFprobe نصب باشند و در متغیر `PATH` قرار گرفته باشند. در PowerShell بررسی کنید:

```powershell
ffmpeg -version
ffprobe -version
```

## نصب روی macOS

نسخه متناسب با معماری سیستم را انتخاب کنید:

- Apple Silicon: فایل `VideoConverter-macOS-arm64.dmg` یا ZIP؛
- Intel: فایل `VideoConverter-macOS-x86_64.dmg` یا ZIP.

macOS 14 یا جدیدتر لازم است. ابتدا FFmpeg را نصب کنید:

```bash
brew install ffmpeg
```

برنامه را از DMG به پوشه Applications منتقل کنید و از Finder اجرا کنید. نسخه‌های فعلی macOS امضا و Notarize نشده‌اند؛ پیش از اجرا صحت SHA256 را بررسی کنید.

## اجرای نسخه Web بدون Docker

پیش‌نیازها: Python 3.10 یا جدیدتر، FFmpeg و FFprobe.

```bash
sudo apt update
sudo apt install -y ffmpeg python3 python3-venv
git clone https://github.com/amirabbasrahimi/video-converter.git
cd video-converter
./install-web.sh
./run-web.sh
```

سپس آدرس زیر را در مرورگر باز کنید:

```text
http://127.0.0.1:8765
```

برای توقف برنامه در ترمینال `Ctrl+C` را بزنید.

## اجرای نسخه Web با Docker

Docker Engine و Docker Compose Plugin باید نصب باشند:

```bash
mkdir -p input output logs
export VIDEO_UID="$(id -u)" VIDEO_GID="$(id -g)"
docker compose -f docker-compose.web.yml up --build -d
```

آدرس محلی:

```text
http://127.0.0.1:8765
```

توقف:

```bash
docker compose -f docker-compose.web.yml down
```

در حالت Docker، انتخاب پوشه فقط به مسیرهای Mount شده و قابل‌نوشتن در `/output` محدود است. این محدودیت برای جلوگیری از دسترسی ناخواسته Container به فایل‌های میزبان اعمال شده است.

## راهنمای بیشتر

- [راهنمای نصب و استفاده به زبان فارسی](docs/INSTALLATION.fa.md)
- [Installation and usage — English](docs/INSTALLATION.md)
- [نقشه راه و تحقیق رقبا](docs/COMPETITIVE_RESEARCH_2026-12-25.md)
- [گزارش تغییرات نسخه 0.5.2](docs/RELEASE_NOTES_v0.5.2.fa.md)
- [Release notes — English](docs/RELEASE_NOTES_v0.5.2.md)
- [سیاست امنیتی](SECURITY.md)
- [مشارکت در توسعه](CONTRIBUTING.md)

## مجوز

کد اصلی VideoConverter تحت مجوز MIT منتشر می‌شود. مجوز FFmpeg، Qt/PySide6 و سایر وابستگی‌ها مستقل است و در [Third-party notices](docs/THIRD_PARTY_NOTICES.md) توضیح داده شده است.
