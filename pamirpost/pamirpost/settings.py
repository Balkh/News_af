from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# ---------- امنیت: کلید مخفی ----------
# ترتیب: متغیر محیطی ← فایل .secret_key (خارج از گیت) ← تولید خودکار.
# کلید پیش‌فرضِ هاردکد هرگز نباید باقی بماند؛ چون در مخزن عمومی دیده می‌شود
# و می‌توان با آن کوکی نشست جعل کرد.
def _load_secret_key():
    import secrets as _secrets
    env = os.environ.get('DJANGO_SECRET_KEY')
    if env:
        return env
    key_file = BASE_DIR / '.secret_key'
    try:
        data = key_file.read_text().strip()
        if len(data) >= 32:
            return data
    except OSError:
        pass
    key = _secrets.token_urlsafe(64)
    try:
        key_file.write_text(key)
        os.chmod(key_file, 0o600)
    except OSError:
        pass
    return key

SECRET_KEY = _load_secret_key()

DEBUG = False

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '.space-z.ai']

# Preview gateway serves the app from *.space-z.ai — trust it for CSRF Origin checks
CSRF_TRUSTED_ORIGINS = [
    'https://*.space-z.ai',
    'http://*.space-z.ai',
    'http://127.0.0.1:3000',
    'http://localhost:3000',
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'news',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'news.middleware.AdminLoginThrottleMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'news.middleware.FreshHTMLMiddleware',
]

ROOT_URLCONF = 'pamirpost.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.template.context_processors.static',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'news.context_processors.site_ctx',
            ],
        },
    },
]

WSGI_APPLICATION = 'pamirpost.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 10}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'fa'

TIME_ZONE = 'Asia/Kabul'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'

STATICFILES_DIRS = [BASE_DIR / 'static']

STATIC_ROOT = BASE_DIR / 'staticfiles'

# whitenoise بدون نیاز به collectstatic، مستقیم از STATICFILES_DIRS سرو می‌کند
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True  # در سندباکس فایل‌ها ممکن است عوض شوند

# ---------- امنیت: نشست و کوکی ----------
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7        # یک هفته، به‌جای دو هفته
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = True   # کوکی نشست فقط روی HTTPS — نقطهٔ ورود عمومی (پیش‌نمایش https) سالم می‌ماند
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = True      # کوکی CSRF فقط روی HTTPS (JS آن را از document.cookie می‌خواند؛ Secure مشکلی ایجاد نمی‌کند)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin'
# هشدار: SECURE_SSL_REDIRECT و SECURE_HSTS_SECONDS فقط بعد از فعال‌شدن HTTPS
# (مثلاً پشت Cloudflare) تنظیم شوند؛ در غیر این صورت سایت از دسترس خارج می‌شود.

# ---------- Media (uploads: podcast audio, gallery photos) ----------
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ---------- Newsletter / email ----------
# Real SMTP when EMAIL_HOST is provided (production), otherwise the file
# backend writes each outgoing email into sent_emails/ (development demo).
if os.environ.get('EMAIL_HOST'):
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.environ['EMAIL_HOST']
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
    EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', '1') == '1'
    EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', '0') == '1'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    EMAIL_FILE_PATH = BASE_DIR / 'sent_emails'

SITE_URL = os.environ.get('SITE_URL', 'http://127.0.0.1:3000')
FROM_EMAIL = os.environ.get('FROM_EMAIL', 'Pamir Post <digest@pamirpost.af>')
