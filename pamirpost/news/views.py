import math

from django.core.cache import cache
from django.db.models import Avg, Count, F, Q, Sum
from django.http import HttpResponse, Http404
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .models import (Article, Category, Comment, ContactMessage, DailyMetric,
                     Donation, GalleryPhoto, Podcast, Rating, Subscriber, Tag)
from .models import staff_role

PAGE_SIZE = 9
ARCHIVE_SIZE = 9


def pub():
    """فقط خبرهای منتشرشده — پایهٔ همهٔ کوئری‌های عمومی سایت."""
    return Article.objects.filter(status='published')


def lang_guard(view):
    from functools import wraps

    @wraps(view)
    def _w(request, lang, *args, **kwargs):
        if lang not in ('fa', 'en'):
            return render(request, 'news/404.html', status=404)
        return view(request, lang, *args, **kwargs)

    return _w


def is_partial(request):
    """True for direct htmx swaps (not boosted full-page navigations)."""
    hx = request.headers.get('HX-Request')
    boosted = request.headers.get('HX-Boosted')
    return bool(hx) and not boosted


# ---------- ضد اسپم: محدودیت نرخ + honeypot ----------

def client_ip(request):
    """IP واقعی کاربر — پشت پراکسی پیش‌نمایش از X-Forwarded-For."""
    xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return (xff.split(',')[0].strip() or request.META.get('REMOTE_ADDR', '?'))


def throttled(request, bucket, limit, window):
    """اگر این IP در بازهٔ window بیشتر از limit درخواست POST به این bucket
    زده باشد True — درخواست اضافی رد می‌شود."""
    key = f'pp-thr:{bucket}:{client_ip(request)}'
    n = cache.get(key, 0)
    if n >= limit:
        return True
    cache.set(key, n + 1, window)
    return False


def is_bot(request):
    """honeypot: فیلد مخفی «website» فقط توسط ربات‌ها پر می‌شود.
    درسته که کاربر واقعی نمی‌تواند آن را ببیند (خارج از صفحه است)، ولی درسته
    که پر بودنش یعنی ربات — پاسخ جعلی می‌دهیم و چیزی ذخیره نمی‌کنیم."""
    return bool((request.POST.get('website') or '').strip())


def _page(request):
    try:
        return max(1, int(request.GET.get('page', 1)))
    except (TypeError, ValueError):
        return 1


def _pg_window(current, total):
    """Compact page-number window: [1, 2, '…', 7, 8, 9, '…', 20]."""
    out = []
    for p in range(1, total + 1):
        if p in (1, 2, total - 1, total) or abs(p - current) <= 1:
            out.append(p)
        elif out and out[-1] != '…':
            out.append('…')
    return out


def _pag_ctx(qs, size, page):
    """Slice a queryset into page `page` plus everything the pagination
    bar needs (total pages, prev/next, number window)."""
    count = qs.count()
    pages = max(1, math.ceil(count / size))
    page = min(page, pages)
    return {
        'items': list(qs[(page - 1) * size: page * size]),
        'pg_total': pages,
        'pg_current': page,
        'pg_window': _pg_window(page, pages),
        'pg_prev': page - 1 if page > 1 else None,
        'pg_next': page + 1 if page < pages else None,
        'count': count,
    }


def _rating_ctx(article, request):
    agg = article.ratings.aggregate(avg=Avg('stars'), n=Count('id'))
    my = None
    sk = request.session.session_key
    if sk:
        row = Rating.objects.filter(article=article, session_key=sk).first()
        my = row.stars if row else None
    return {'r_avg': agg['avg'] or 0, 'r_count': agg['n'], 'my_stars': my,
            'r_avg_int': round(agg['avg'] or 0)}


def _donate_ctx():
    agg = Donation.objects.aggregate(total=Sum('amount'), n=Count('id'))
    return {
        'd_total': agg['total'] or 0,
        'd_count': agg['n'],
        'd_recent': Donation.objects.all()[:6],
    }


@lang_guard
def home(request, lang):
    featured = list(pub().filter(featured=True).order_by('-published_at')[:6])
    if len(featured) < 4:
        featured = list(pub().order_by('-published_at')[:6])
    ctx = {
        'slider': featured,
        'latest': list(pub()[:6]),
        'most_read': list(pub().order_by('-views')[:5]),
        'sections': [
            {'cat': c, 'items': list(c.articles.filter(status='published')[:3])}
            for c in Category.objects.all() if c.slug != 'afghanistan'
        ],
        'afghan_items': [],  # «افغانستان» دیگر دستهٔ مستقل نیست (۲۳ دسامبر ۲۰۲۶)
        'podcasts': list(Podcast.objects.all()[:3]),
        'tags': list(Tag.objects
                     .annotate(n=Count('articles', filter=Q(articles__status='published')))
                     .filter(n__gt=0).order_by('-n')[:12]),
        **_donate_ctx(),
    }
    return render(request, 'news/home.html', ctx)


@lang_guard
def archive(request, lang):
    qs = pub()
    page = _page(request)
    if is_partial(request):
        items = list(qs[(page - 1) * ARCHIVE_SIZE: page * ARCHIVE_SIZE])
        if not items:
            return HttpResponse('')
        return render(request, 'partials/load_more.html', {
            'items': items, 'next_page': page + 1,
            'has_next': page * ARCHIVE_SIZE < qs.count(),
            'base_url': f'/{lang}/latest/', 'grid_id': '',
        })
    pg = _pag_ctx(qs, ARCHIVE_SIZE, page)
    ctx = {
        'items': pg['items'],
        'pg': pg,
        'base_url': f'/{lang}/latest/',
        'total': pg['count'],
    }
    return render(request, 'news/archive.html', ctx)


@lang_guard
def category(request, lang, slug):
    try:
        cat = Category.objects.get(slug=slug)
    except Category.DoesNotExist:
        return _not_found(request, lang)
    qs = cat.articles.filter(status='published')
    page = _page(request)
    if is_partial(request):
        items = list(qs[(page - 1) * PAGE_SIZE: page * PAGE_SIZE])
        if not items:
            return HttpResponse('')
        return render(request, 'partials/load_more.html', {
            'items': items, 'next_page': page + 1,
            'has_next': page * PAGE_SIZE < qs.count(),
            'base_url': f'/{lang}/category/{cat.slug}/', 'grid_id': '',
        })
    pg = _pag_ctx(qs, PAGE_SIZE, page)
    ctx = {
        'cat': cat,
        'items': pg['items'],
        'pg': pg,
        'base_url': f'/{lang}/category/{cat.slug}/',
        'total': pg['count'],
    }
    return render(request, 'news/category.html', ctx)


@lang_guard
def tag(request, lang, slug):
    try:
        tag_obj = Tag.objects.get(slug=slug)
    except Tag.DoesNotExist:
        return _not_found(request, lang)
    ctx = {
        'tag': tag_obj,
        'items': list(tag_obj.articles.filter(status='published')[:24]),
        'total': tag_obj.articles.filter(status='published').count(),
    }
    return render(request, 'news/tag.html', ctx)


@lang_guard
def article(request, lang, slug):
    a = Article.objects.select_related('category').filter(slug=slug).first()
    published = a is not None and a.status == 'published'
    if a is None:
        return _not_found(request, lang)
    # پیش‌نمایش پیش از انتشار: سردبیر همهٔ خبرها و گزارشگر فقط خبرِ خودش
    if not published:
        role = staff_role(request.user)
        allowed = role == 'editor' or (role == 'reporter' and a.author_id == request.user.id)
        if not allowed:
            return _not_found(request, lang)
    if published:
        Article.objects.filter(pk=a.pk).update(views=F('views') + 1)
        a.refresh_from_db(fields=['views'])
        DailyMetric.track()

    if not request.session.session_key:
        request.session.create()

    related = list(a.category.articles.filter(status='published').exclude(pk=a.pk)[:3])
    if len(related) < 3:
        extra = pub().exclude(pk__in=[a.pk] + [x.pk for x in related])[:3 - len(related)]
        related += list(extra)

    ctx = {
        'a': a,
        'paras': a.body_fa_list() if lang == 'fa' else a.body_en_list(),
        'related': related,
        'comments': list(a.comments.filter(approved=True)),
        **_rating_ctx(a, request),
    }
    return render(request, 'news/article.html', ctx)


def _not_found(request, lang):
    return render(request, 'news/404.html', status=404)


@require_POST
def comment_post(request, lang, slug):
    a = pub().filter(slug=slug).first()
    if a is None:
        return HttpResponse('', status=404)
    if throttled(request, 'comment', 10, 3600):
        return render(request, 'partials/comments_block.html', {
            'a': a, 'comments': list(a.comments.filter(approved=True)),
            'error': ('تعداد نظرات شما زیاد بود؛ کمی بعد دوباره تلاش کنید.' if lang == 'fa'
                      else 'You have posted too many comments — please try again later.'),
            'thanks': False, 'form_data': {},
        })
    if is_bot(request):
        return render(request, 'partials/comments_block.html', {
            'a': a, 'comments': list(a.comments.filter(approved=True)),
            'error': None, 'thanks': True, 'form_data': {},
        })
    name = (request.POST.get('name') or '').strip()
    email = (request.POST.get('email') or '').strip()
    body = (request.POST.get('body') or '').strip()
    error = None
    if len(name) < 2:
        error = ('لطفاً نام خود را بنویسید (حداقل ۲ حرف).' if lang == 'fa'
                 else 'Please enter your name (at least 2 characters).')
    elif len(body) < 3:
        error = ('متن نظر خیلی کوتاه است.' if lang == 'fa'
                 else 'Your comment is too short.')
    if error is None:
        Comment.objects.create(article=a, name=name[:80], email=email, body=body)
        thanks = True
    else:
        thanks = False
    comments = list(a.comments.filter(approved=True))
    return render(request, 'partials/comments_block.html', {
        'a': a, 'comments': comments, 'error': error, 'thanks': thanks,
        'form_data': {'name': name, 'email': email, 'body': '' if not error else body},
    })


@require_POST
def rate_post(request, lang, slug):
    a = pub().filter(slug=slug).first()
    if a is None:
        return HttpResponse('', status=404)
    if throttled(request, 'rate', 30, 3600) or is_bot(request):
        stars = 0
    else:
        try:
            stars = int(request.POST.get('stars', 0))
        except (TypeError, ValueError):
            stars = 0
    if not request.session.session_key:
        request.session.create()
    if 1 <= stars <= 5:
        Rating.objects.update_or_create(
            article=a, session_key=request.session.session_key,
            defaults={'stars': stars},
        )
    ctx = {'a': a, **_rating_ctx(a, request), 'just_rated': 1 <= stars <= 5}
    return render(request, 'partials/rating.html', ctx)


def _validate_email(email):
    import re
    return re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]{2,}$', email or '')


@require_POST
def newsletter_post(request, lang):
    email = (request.POST.get('email') or '').strip().lower()
    state, msg = None, ''
    if throttled(request, 'newsletter', 5, 3600):
        state, msg = 'error', ('درخواست‌های زیادی از سمت شما؛ لطفاً کمی بعد تلاش کنید.' if lang == 'fa'
                               else 'Too many requests from you — please try again later.')
    elif is_bot(request):
        state, msg = 'ok', ('عضویت شما ثبت شد! گزیدهٔ خبرها هر صبح به ایمیلت می‌رسد.' if lang == 'fa'
                            else 'You are in! The morning digest will land in your inbox.')
    elif not _validate_email(email):
        state, msg = 'error', ('ایمیل معتبر نیست؛ لطفاً دوباره تلاش کن.' if lang == 'fa'
                               else 'That email does not look valid — please try again.')
    elif Subscriber.objects.filter(email=email).exists():
        state, msg = 'info', ('شما قبلاً در خبرنامهٔ پامیر پست عضو شده‌اید. 💙' if lang == 'fa'
                              else 'You are already subscribed to the Pamir Post newsletter.')
    else:
        Subscriber.objects.create(email=email, lang=lang)
        state, msg = 'ok', ('عضویت شما ثبت شد! گزیدهٔ خبرها هر صبح به ایمیلت می‌رسد.' if lang == 'fa'
                            else 'You are in! The morning digest will land in your inbox.')
    return render(request, 'partials/nl_form.html', {'nl_state': state, 'nl_msg': msg})


def newsletter_form(request, lang):
    return render(request, 'partials/nl_form.html', {})


def _digest_ctx(articles, lang):
    """Shared context for the digest email body (used by command + preview)."""
    from news.management.commands.send_digest import prepare
    from django.conf import settings as _s
    from django.utils import timezone as _tz
    from news.helpers import full_date as _fd
    now = _tz.localtime()
    return {
        'lang': lang,
        'dir': 'rtl' if lang == 'fa' else 'ltr',
        'align': 'right' if lang == 'fa' else 'left',
        'align_opp': 'left' if lang == 'fa' else 'right',
        'articles': prepare(list(articles), lang),
        'today_fa': _fd(now, 'fa').split(' — ')[0],
        'today_en': _fd(now, 'en').split(' — ')[0],
        'site_url': _s.SITE_URL.rstrip('/'),
    }


def newsletter_preview(request, lang):
    """Show exactly what the morning digest email looks like, in the browser."""
    from news.management.commands.send_digest import pick_articles
    articles, _ = pick_articles()
    html = render(request, 'emails/digest.html',
                  {**_digest_ctx(articles, lang), 'token': '00000000-0000-0000-0000-000000000000'})
    return HttpResponse(html.content)


def newsletter_unsubscribe(request, lang, token):
    from news.models import Subscriber as _S
    sub = _S.objects.filter(token=token).first()
    ctx = {
        'lang': lang, 'dir': 'rtl' if lang == 'fa' else 'ltr',
        'sub': sub,
    }
    if sub and not sub.active:
        ctx['state'] = 'already'
    elif sub:
        sub.active = False
        sub.save(update_fields=['active'])
        ctx['state'] = 'done'
    else:
        ctx['state'] = 'unknown'
    return render(request, 'news/unsubscribed.html', ctx)


@lang_guard
def donate(request, lang):
    ctx = {**_donate_ctx()}
    return render(request, 'news/donate.html', ctx)


@require_POST
def donate_post(request, lang):
    if throttled(request, 'donate', 10, 3600):
        return render(request, 'partials/donate_box.html', {
            **_donate_ctx(), 'state': 'error',
            'msg': ('درخواست‌های زیادی از سمت شما؛ لطفاً کمی بعد تلاش کنید.' if lang == 'fa'
                    else 'Too many requests from you — please try again later.'),
            'given': None, 'fa': lang == 'fa',
        })
    if is_bot(request):
        return render(request, 'partials/donate_box.html', {
            **_donate_ctx(), 'state': 'ok', 'msg': '',
            'given': 500, 'fa': lang == 'fa',
        })
    amount_raw = (request.POST.get('amount') or '').strip()
    amount = None
    try:
        amount = round(float(amount_raw), 2)
    except (TypeError, ValueError):
        pass
    name = (request.POST.get('name') or '').strip()
    email = (request.POST.get('email') or '').strip()
    message = (request.POST.get('message') or '').strip()
    anonymous = bool(request.POST.get('anonymous'))

    state = 'ok'
    msg = ''
    if amount is None or amount <= 0:
        state, msg = 'error', ('مبلغ معتبر نیست.' if lang == 'fa' else 'The amount is not valid.')
    if state == 'ok':
        Donation.objects.create(
            name='' if anonymous else name[:100],
            email=email, amount=amount, message=message[:500], anonymous=anonymous,
        )
    given = None
    if state == 'ok':
        given = int(amount) if float(amount).is_integer() else amount
    ctx = {**_donate_ctx(), 'state': state, 'msg': msg, 'given': given,
           'fa': lang == 'fa'}
    return render(request, 'partials/donate_box.html', ctx)


def donate_form(request, lang):
    return render(request, 'partials/donate_box.html', {**_donate_ctx()})


@lang_guard
def search(request, lang):
    q = (request.GET.get('q') or '').strip()
    results = []
    if q:
        results = list(pub().filter(
            models_q(q)
        ).order_by('-published_at')[:24])
    if is_partial(request):
        return render(request, 'partials/search_results.html', {'q': q, 'results': results})
    ctx = {'q': q, 'results': results, 'total': len(results)}
    return render(request, 'news/search.html', ctx)


def models_q(q):
    from django.db.models import Q
    return (Q(title_fa__icontains=q) | Q(title_en__icontains=q) |
            Q(excerpt_fa__icontains=q) | Q(excerpt_en__icontains=q) |
            Q(body_fa__icontains=q) | Q(body_en__icontains=q))


# ---------- پادکست / گالری / درباره ما / تماس با ما ----------

@lang_guard
def podcast(request, lang):
    ctx = {
        'episodes': list(Podcast.objects.all()[:30]),
        'total': Podcast.objects.count(),
    }
    return render(request, 'news/podcast.html', ctx)


@lang_guard
def gallery(request, lang):
    ctx = {
        'photos': list(GalleryPhoto.objects.all()[:60]),
        'total': GalleryPhoto.objects.count(),
    }
    return render(request, 'news/gallery.html', ctx)


@lang_guard
def about(request, lang):
    from news.models import Article as _A
    ctx = {
        'article_count': _A.objects.count(),
        'gallery_count': GalleryPhoto.objects.count(),
    }
    return render(request, 'news/about.html', ctx)


@lang_guard
def contact(request, lang):
    return render(request, 'news/contact.html', {})


@require_POST
@lang_guard
def contact_post(request, lang):
    if throttled(request, 'contact', 5, 3600):
        return render(request, 'partials/contact_form.html', {
            'state': 'error',
            'msg': ('درخواست‌های زیادی از سمت شما؛ لطفاً کمی بعد تلاش کنید.' if lang == 'fa'
                    else 'Too many requests from you — please try again later.'),
            'lang': lang,
        })
    if is_bot(request):
        return render(request, 'partials/contact_form.html', {
            'state': 'ok',
            'msg': ('پیام شما رسید! تیم پامیر پست خیلی زود پاسخ می‌دهد. 💙' if lang == 'fa'
                    else 'Message received! The Pamir Post team will reply soon.'),
            'lang': lang,
        })
    name = (request.POST.get('name') or '').strip()
    email = (request.POST.get('email') or '').strip()
    subject = (request.POST.get('subject') or '').strip()
    body = (request.POST.get('body') or '').strip()

    state, msg = 'ok', ''
    if not name or not subject or not body:
        state, msg = 'error', ('لطفاً نام، موضوع و متن پیام را کامل کنید.' if lang == 'fa'
                               else 'Please fill in your name, subject and message.')
    elif not _validate_email(email):
        state, msg = 'error', ('ایمیل معتبر نیست؛ لطفاً دوباره تلاش کن.' if lang == 'fa'
                               else 'That email does not look valid — please try again.')
    if state == 'ok':
        ContactMessage.objects.create(
            name=name[:100], email=email[:254],
            subject=subject[:150], body=body[:5000],
        )
        msg = ('پیام شما رسید! تیم پامیر پست خیلی زود پاسخ می‌دهد. 💙' if lang == 'fa'
               else 'Message received! The Pamir Post team will reply soon.')
    return render(request, 'partials/contact_form.html',
                  {'state': state, 'msg': msg, 'lang': lang})


def contact_form(request, lang):
    return render(request, 'partials/contact_form.html', {'lang': lang})
