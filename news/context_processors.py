import re

from .models import Article, Category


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
    }
