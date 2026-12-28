# نسخه 0.5.2 نرم‌افزار VideoConverter

## تغییرات اصلی

- همگام‌سازی شماره نسخه در برنامه، بسته Python، Docker، نصب‌کننده Windows، خروجی macOS و بسته Debian روی نسخه 0.5.2.
- نسخه Desktop و Web از رابط کاربری و API پردازش یکسان استفاده می‌کنند؛ محدوده برش هر ویدیو از طریق `trim_ranges` به API ارسال و در خط پردازش مشترک FFmpeg اعمال می‌شود.
- بسته Linux از آخرین کد شاخه اصلی GitHub و پس از اصلاحات Qt WebEngine و تست Windows دوباره ساخته شده است.
- برنامه Linux در پنجره مستقل Qt WebEngine اجرا می‌شود و API فقط روی Loopback در دسترس است؛ مرورگر خارجی باز نمی‌شود.
- برش بصری و پیش‌نمایش ویدیو، تبدیل گروهی، تنظیم کیفیت CRF، حجم هدف و گزارش خطا در نسخه جدید وجود دارد.

## فایل‌های انتشار

- Ubuntu 24.04 x86_64: فایل `video-converter_0.5.2_amd64.deb`
- Windows x64: فایل نصب `VideoConverter-Setup-0.5.2.exe` و نسخه Portable
- macOS Apple Silicon: فایل‌های arm64 DMG و ZIP
- macOS Intel: فایل‌های x86_64 DMG و ZIP
- Docker Web: تصویر `video-converter-web:0.5.2`
- فایل `SHA256SUMS` برای بررسی صحت دانلود

## آزمون برش ویدیو

در خط انتشار، یک فایل آزمایشی دوثانیه‌ای از طریق API واقعی برنامه پردازش می‌شود. بازه ۰٫۵ تا ۱٫۵ ثانیه به آن اعمال شده و مدت خروجی با FFprobe بررسی می‌شود. بسته دسکتاپ Linux نیز پیش از انتشار، آزمون رابط Qt WebEngine و سلامت API داخلی را اجرا می‌کند.

## نکات نصب

- بسته DEB برای Ubuntu 24.04 با معماری x86_64 ساخته شده است.
- در Windows و macOS باید FFmpeg و FFprobe نصب باشند.
- فایل‌های Windows امضای کد ندارند و نسخه macOS نیز فعلاً Notarize نشده است.

## مستندات

- [صفحه اصلی فارسی](../README.fa.md)
- [راهنمای نصب فارسی](INSTALLATION.fa.md)
- [راهنمای نصب انگلیسی](INSTALLATION.md)
