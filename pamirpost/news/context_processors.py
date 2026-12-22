import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import jdatetime

from .models import Article, Category

_ASSET_FILES = (
    'static/css/app.css',
    'static/css/season.css',
    'static/js/app.js',
    'static/js/season.js',
)


def _asset_version():
    """mtime of newest static asset -> cache-busting ?v= for browsers."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        return str(max(int(os.path.getmtime(os.path.join(base, f))) for f in _ASSET_FILES))
    except OSError:
        return '1'

# Afghan month names, grouped by season
_SEASON_NAMES = {
    'spring': ('بهار', 'Spring'),
    'summer': ('تابستان', 'Summer'),
    'autumn': ('پاییز', 'Autumn'),
    'winter': ('زمستان', 'Winter'),
}

_SEASON_MONTHS = {
    'spring': ('حمل', 'ثور', 'جوزا'),
    'summer': ('سرطان', 'اسد', 'سنبله'),
    'autumn': ('میزان', 'عقرب', 'قوس'),
    'winter': ('جدی', 'دلو', 'حوت'),
}


def _shamsi_season(now=None):
    """Current Shamsi (Jalali) season, computed in Kabul local time."""
    now = now or datetime.now(ZoneInfo('Asia/Kabul'))
    j = jdatetime.date.fromgregorian(date=now.date())
    jm = j.month
    if 1 <= jm <= 3:
        key = 'spring'
    elif 4 <= jm <= 6:
        key = 'summer'
    elif 7 <= jm <= 9:
        key = 'autumn'
    else:
        key = 'winter'
    fa, en = _SEASON_NAMES[key]
    return {
        'key': key,
        'fa': fa,
        'en': en,
        'month_fa': _SEASON_MONTHS[key][(jm - 1) % 3],
        'jy': j.year,
        'jm': jm,
        'jd': j.day,
    }


def site_ctx(request):
    m = re.match(r'^/(fa|en)(/.*)?$', request.path)
    lang = m.group(1) if m else 'fa'
    other = 'en' if lang == 'fa' else 'fa'
    rest = request.path
    if m:
        rest = m.group(2) or '/'
    switch_url = f'/{other}{rest}'

    active_cat = None
    m2 = re.match(r'^/(?:fa|en)/category/([\w-]+)/', request.path)
    if m2:
        active_cat = m2.group(1)

    breaking = list(Article.objects.filter(breaking=True, status='published').order_by('-published_at'))
    if not breaking:
        breaking = list(Article.objects.filter(status='published').order_by('-published_at')[:4])
    ticker_slugs = [
        'afghan-cricket-zimbabwe-series', 'herat-saffron-record-2026',
        'trans-afghan-railway-talks', 'kandahar-solar-plant',
        'ai-summit-geneva', 'bamyan-winter-festival',
    ]
    ticker = list(Article.objects.filter(slug__in=ticker_slugs, status='published').order_by('-published_at'))
    for a in breaking:
        if a not in ticker:
            ticker.append(a)

    return {
        'lang': lang,
        'dir': 'rtl' if lang == 'fa' else 'ltr',
        'other_lang': other,
        'switch_url': switch_url,
        'nav_categories': list(Category.objects.all()),
        'active_cat': active_cat,
        'ticker_items': ticker[:8],
        'archive_count': Article.objects.filter(status='published').count(),
        'season': _shamsi_season(),
        'asset_v': _asset_version(),
    }
