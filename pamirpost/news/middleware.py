from django.contrib.auth.signals import user_login_failed, user_logged_in
from django.core.cache import cache
from django.dispatch import receiver
from django.http import HttpResponse

LOCK_AFTER = 5          # حداکثر ورود ناموفق پشت سر هم
COOLOFF_SECONDS = 15 * 60  # ۱۵ دقیقه قفل

LOCKOUT_FA = ('<div style="font-family:Vazirmatn,sans-serif;max-width:32rem;margin:4rem auto;'
              'padding:2rem;border:1px solid #e2b65a;border-radius:12px;background:#fffaf0;'
              'color:#5a4a1f;text-align:center;line-height:2">'
              '<h2 style="color:#2A3D9B">تلاش‌های ناموفق زیاد</h2>'
              'به دلیل ۵ ورود ناموفق پشت سر هم، ورود به پنل از این آدرس ۱۵ دقیقه قفل شد.'
              '<br>لطفاً بعداً دوباره تلاش کنید.</div>')
LOCKOUT_EN = ('<div style="font-family:Vazirmatn,sans-serif;max-width:32rem;margin:4rem auto;'
              'padding:2rem;border:1px solid #e2b65a;border-radius:12px;background:#fffaf0;'
              'color:#5a4a1f;text-align:center;line-height:2">'
              '<h2 style="color:#2A3D9B">Too many failed attempts</h2>'
              'Admin login from this address is locked for 15 minutes after 5 failed tries.'
              '<br>Please try again later.</div>')


def _client_ip(request):
    """IP واقعی کاربر — پشت پراکسی پیش‌نمایش از X-Forwarded-For خوانده می‌شود."""
    xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return (xff.split(',')[0].strip() or request.META.get('REMOTE_ADDR', '?'))


def _fail_key(request):
    return f'pp-login-fail:{_client_ip(request)}'


@receiver(user_login_failed)
def _count_failed_login(sender, credentials=None, request=None, **kwargs):
    if request is None:
        return
    key = _fail_key(request)
    cache.set(key, cache.get(key, 0) + 1, COOLOFF_SECONDS)


@receiver(user_logged_in)
def _reset_failed_logins(sender, request=None, user=None, **kwargs):
    if request is not None:
        cache.delete(_fail_key(request))


class AdminLoginThrottleMiddleware:
    """ضد ضربات متوالی (brute-force) روی ورود پنل مدیریت:
    بعد از ۵ ورود ناموفق از یک IP، پست‌های بعدی به /admin/login ۱۵ دقیقه رد می‌شوند.
    قفل فقط IP مهاجم را می‌بندد، نه حساب ادمین را."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (request.path.startswith('/admin/login') and request.method == 'POST'
                and cache.get(_fail_key(request), 0) >= LOCK_AFTER):
            return HttpResponse(LOCKOUT_EN, status=429, content_type='text/html; charset=utf-8')
        return self.get_response(request)


class FreshHTMLMiddleware:
    """HTML must always be revalidated so cache-busted static (?v=...) reach
    the visitor's browser immediately; otherwise an old cached page keeps
    loading stale JS/CSS (e.g. the back-to-top button 'not appearing').
    Static assets themselves stay cached thanks to the ?v= version param."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        ctype = response.get('Content-Type', '')
        if ctype.startswith('text/html'):
            response['Cache-Control'] = 'no-cache'
        return response
