"""داشبورد اختصاصی پامیر پست — محاسبهٔ شاخص‌ها و ساخت نمودارهای سبک (بدون وابستگی).

همهٔ نمودارها با HTML/CSS ساخته می‌شوند (نه JS و نه کتابخانهٔ بیرونی) تا
داشبورد سریع، در حالت تاریک/روشن و در RTL هم بی‌نقص باشد.
"""
from datetime import timedelta

from django.db.models import Avg, Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from .helpers import fa_num, full_date, short_jalali
from .models import Article, Comment, DailyMetric, Donation, Rating, Subscriber

WINDOW = 14  # پنجرهٔ نمودارها: ۱۴ روز


# ------------------------------------------------------------------
# قالب‌بندی اعداد فارسی
# ------------------------------------------------------------------
def fa_th(n):
    """۱۲٬۲۰۰ — جداساز هزارگان فارسی."""
    return fa_num(f'{int(n or 0):,}').replace(',', '٬')


# ------------------------------------------------------------------
# سری‌های زمانی ۱۴ روزه
# ------------------------------------------------------------------
def _series(qs, date_field):
    """تعداد رکورد به تفکیک روزِ محلی، برای آخرین ۱۴ روز: [(date, count)]."""
    start = timezone.localdate() - timedelta(days=WINDOW - 1)
    rows = (qs.filter(**{f'{date_field}__gte': start})
              .annotate(d=TruncDate(date_field))
              .values('d')
              .annotate(n=Count('id')))
    counts = {r['d']: r['n'] for r in rows}
    return [(start + timedelta(days=i), counts.get(start + timedelta(days=i), 0))
            for i in range(WINDOW)]


def column_chart(series, color='#2a3d9b'):
    """دادهٔ نمودار ستونی ۱۴ روزه برای قالب (ارتفاع به درصد)."""
    maxv = max((c for _, c in series), default=0)
    scale = maxv if maxv > 0 else 1
    cols = [{
        'label': fa_num(f'{d.day}/{d.month}'),
        'n': c,
        'n_fa': fa_th(c),
        'h': round(8 + 92 * c / scale),
        'is_today': d == timezone.localdate(),
    } for d, c in series]
    return {
        'cols': cols,
        'color': color,
        'max_fa': fa_th(maxv),
        'total_fa': fa_th(sum(c for _, c in series)),
        'has_data': maxv > 0,
    }


def views_chart():
    """روند بازدید روزانه — داده‌ها از امروز شروع به جمع شدن می‌شوند."""
    start = timezone.localdate() - timedelta(days=WINDOW - 1)
    rows = DailyMetric.objects.filter(date__gte=start)
    counts = {r.date: r.views for r in rows}
    series = [(start + timedelta(days=i), counts.get(start + timedelta(days=i), 0))
              for i in range(WINDOW)]
    return column_chart(series, color='#c97f1e')


# ------------------------------------------------------------------
# شاخص‌های کلیدی
# ------------------------------------------------------------------
def _kpi(label, value_fa, hint_fa, tone='lapis', link=None, query=''):
    return {'label': label, 'value': value_fa, 'hint': hint_fa, 'tone': tone,
            'link': link, 'query': query}


def kpis():
    now = timezone.localtime()
    today = now.date()
    yesterday = today - timedelta(days=1)

    art_today = Article.objects.filter(published_at__date=today).count()
    art_yesterday = Article.objects.filter(published_at__date=yesterday).count()
    cmt_today = Comment.objects.filter(created_at__date=today).count()
    cmt_pending = Comment.objects.filter(approved=False).count()
    views_today = DailyMetric.objects.filter(date=today).values_list('views', flat=True).first() or 0
    views_total = Article.objects.aggregate(s=Sum('views'))['s'] or 0
    rating = Rating.objects.aggregate(avg=Avg('stars'), n=Count('id'))
    subs_active = Subscriber.objects.filter(active=True).count()
    subs_total = Subscriber.objects.count()
    don = Donation.objects.aggregate(total=Sum('amount'), n=Count('id'))
    breaking_n = Article.objects.filter(breaking=True).count()
    review_n = Article.objects.filter(status='review').count()

    art_delta = art_today - art_yesterday
    if art_delta > 0:
        art_hint = f'▲ {fa_num(art_delta)} بیشتر از دیروز'
    elif art_delta < 0:
        art_hint = f'▼ {fa_num(-art_delta)} کمتر از دیروز'
    else:
        art_hint = 'برابرِ دیروز'

    return [
        _kpi('در انتظار تأیید', fa_num(review_n), 'صف بررسی سردبیر',
             'saffron' if review_n else 'lapis',
             'admin:news_article_changelist', '?status__exact=review'),
        _kpi('خبرهای امروز', fa_num(art_today), art_hint, 'lapis', 'admin:news_article_changelist'),
        _kpi('بازدید امروز', fa_num(views_today), f'کل: {fa_th(views_total)}', 'saffron', None),
        _kpi('نظرهای امروز', fa_num(cmt_today), f'{fa_num(cmt_pending)} در انتظار تأیید', 'rose' if cmt_pending else 'lapis', 'admin:news_comment_changelist'),
        _kpi('میانگین امتیاز', fa_num(f'{(rating["avg"] or 0):.1f}') + ' ★', f'از {fa_num(rating["n"])} رأی', 'saffron', 'admin:news_rating_changelist'),
        _kpi('مشترکان خبرنامه', fa_num(subs_active), f'مجموع: {fa_num(subs_total)}', 'green', 'admin:news_subscriber_changelist'),
        _kpi('حمایت‌های مالی', fa_th(don['total'] or 0) + ' ؏', f'{fa_num(don["n"])} حامی', 'green', 'admin:news_donation_changelist'),
        _kpi('خبرهای فوری', fa_num(breaking_n), 'علامت‌گذاری‌شده', 'rose', 'admin:news_article_changelist'),
    ]


def category_bars():
    """بازدید به تفکیک دسته — نوار افقی با رنگ هر دسته."""
    rows = (Article.objects
            .values('category__name_fa', 'category__color')
            .annotate(v=Sum('views'), n=Count('id'))
            .order_by('-v'))
    data = list(rows)
    maxv = max((r['v'] or 0 for r in data), default=0) or 1
    return [{
        'name': r['category__name_fa'],
        'color': r['category__color'] or '#2a3d9b',
        'pct': round(100 * (r['v'] or 0) / maxv),
        'views_fa': fa_th(r['v'] or 0),
        'n_fa': fa_num(r['n']),
    } for r in data]


def top_articles():
    rows = (Article.objects
            .select_related('category')
            .annotate(avg_stars=Avg('ratings__stars'))
            .order_by('-views')[:6])
    return [{
        'title': a.title_fa,
        'cat': a.category.name_fa,
        'cat_color': a.category.color,
        'views_fa': fa_th(a.views),
        'stars_fa': fa_num(f'{a.avg_stars:.1f}') if a.avg_stars else '—',
        'date_fa': full_date(a.published_at, 'fa').split(' — ')[0],
    } for a in rows]


def moderation_queue():
    rows = (Comment.objects.select_related('article')
            .order_by('approved', '-created_at')[:8])  # ابتدا پنهان‌ها، سپس تازه‌ها
    return [{
        'id': c.pk,
        'name': c.name,
        'body': (c.body[:90] + '…') if len(c.body) > 90 else c.body,
        'article': c.article.title_fa,
        'approved': c.approved,
        'when_fa': full_date(c.created_at, 'fa').split(' — ')[0],
    } for c in rows]


def review_queue(limit=8):
    """خبرهای ارسال‌شده برای تأیید — صف کاری سردبیر (کهن‌ترین اول)."""
    rows = (Article.objects.filter(status='review')
            .select_related('category', 'author')
            .order_by('submitted_at')[:limit])
    return [{
        'id': a.pk,
        'title': a.title_fa,
        'excerpt': (a.excerpt_fa[:90] + '…') if len(a.excerpt_fa) > 90 else a.excerpt_fa,
        'author': (a.author.first_name or a.author.username) if a.author else '—',
        'cat': a.category.name_fa,
        'cat_color': a.category.color,
        'slug': a.slug,
        'when_fa': full_date(a.submitted_at, 'fa').split(' — ')[0] if a.submitted_at else '—',
    } for a in rows]


def reporter_data(user):
    """میز کار گزارشگر — شاخص‌ها و فهرست خبرهای خودش."""
    mine = (Article.objects.filter(author=user)
            .select_related('category').order_by('-published_at'))
    n_review = mine.filter(status='review').count()
    n_draft = mine.filter(status='draft').count()
    n_rejected = mine.filter(status='rejected').count()
    n_published = mine.filter(status='published').count()
    rows = [{
        'id': a.pk,
        'title': a.title_fa,
        'status': a.status,
        'status_fa': a.get_status_display(),
        'cat': a.category.name_fa,
        'cat_color': a.category.color,
        'when_fa': short_jalali(a.published_at),
        'locked': a.status in ('review', 'published'),
        'note': a.review_note if a.status == 'rejected' else '',
    } for a in mine[:10]]
    return {
        'today_fa': full_date(timezone.localtime(), 'fa'),
        'my_kpis': [
            _kpi('پیش‌نویس‌های من', fa_num(n_draft), 'در حال نوشتن', 'lapis'),
            _kpi('در انتظار تأیید', fa_num(n_review), 'در صف بررسی مدیریت', 'saffron'),
            _kpi('برگشت‌خورده', fa_num(n_rejected), 'نیازمند اصلاح و ارسال دوباره',
                 'rose' if n_rejected else 'lapis'),
            _kpi('منتشرشده', fa_num(n_published), 'روی سایت دیده می‌شود', 'green'),
        ],
        'mine': rows,
        'total_fa': fa_num(mine.count()),
        'notes': [r for r in rows if r['note']],
    }


def recent_activity():
    return {
        'donations': [{
            'name': d.name or 'ناشناس',
            'amount_fa': fa_th(d.amount) + ' ؏',
            'anon': d.anonymous,
            'when_fa': full_date(d.created_at, 'fa').split(' — ')[0],
        } for d in Donation.objects.all()[:5]],
        'subscribers': [{
            'email': s.email,
            'lang': 'فارسی' if s.lang == 'fa' else 'English',
            'active': s.active,
            'when_fa': full_date(s.created_at, 'fa').split(' — ')[0],
        } for s in Subscriber.objects.all()[:5]],
    }


# ------------------------------------------------------------------
# مجموعهٔ کامل دادهٔ داشبورد
# ------------------------------------------------------------------
def dashboard_data():
    now = timezone.localtime()
    views_total = Article.objects.aggregate(s=Sum('views'))['s'] or 0
    return {
        'today_fa': full_date(now, 'fa'),
        'views_total_fa': fa_th(views_total),
        'kpis': kpis(),
        'articles_chart': column_chart(_series(Article.objects.filter(status='published'), 'published_at'), '#2a3d9b'),
        'comments_chart': column_chart(_series(Comment.objects.all(), 'created_at'), '#1d7a4f'),
        'views_chart': views_chart(),
        'cat_bars': category_bars(),
        'top_articles': top_articles(),
        'queue': moderation_queue(),
        'review_queue': review_queue(),
        'review_n': Article.objects.filter(status='review').count(),
        'activity': recent_activity(),
    }
