"""Pamir Post — daily morning digest.

Picks the freshest stories and emails a bilingual digest to every active
subscriber (each in their own language, fa/en).

Usage:
    python manage.py send_digest                # send to everyone
    python manage.py send_digest --email x@y.z  # send only to one address (test)
    python manage.py send_digest --dry-run      # render, do not send

Delivery backend comes from settings: real SMTP when EMAIL_HOST is set,
otherwise the file backend writes each email into sent_emails/ so the
digest can be inspected in development.
"""
import datetime

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.utils import timezone

from news.helpers import full_date
from news.models import Article, Subscriber


def pick_articles(n=6):
    """Last 24 hours first; fall back to latest stories so the demo always has content."""
    since = timezone.now() - datetime.timedelta(hours=24)
    fresh = list(Article.objects.filter(status='published', published_at__gte=since)
                 .order_by('-published_at')[:n])
    if fresh:
        return fresh, True
    return list(Article.objects.filter(status='published').order_by('-published_at')[:5]), False


def prepare(articles, lang):
    items = []
    for a in articles:
        title = a.title_fa if lang == 'fa' else a.title_en
        lead = (a.excerpt_fa if lang == 'fa' else a.excerpt_en) or ''
        if len(lead) > 190:
            lead = lead[:187].rsplit(' ', 1)[0] + '…'
        items.append({
            'slug': a.slug,
            'title': title,
            'lead': lead,
            'breaking': a.breaking,
            'category_label': a.category.name_fa if lang == 'fa' else a.category.name_en,
        })
    return items


class Command(BaseCommand):
    help = 'Send the morning news digest to all active subscribers.'

    def add_arguments(self, parser):
        parser.add_argument('--email', help='send only to this subscriber (test mode)')
        parser.add_argument('--dry-run', action='store_true', help='render only, do not send')
        parser.add_argument('--limit', type=int, default=0, help='cap number of recipients (0 = all)')

    def handle(self, *args, **opts):
        articles, from_last_24h = pick_articles()
        subs = Subscriber.objects.filter(active=True)
        if opts['email']:
            subs = subs.filter(email=opts['email'].lower())
        if opts['limit']:
            subs = subs[:opts['limit']]
        subs = list(subs)
        if not subs:
            self.stdout.write(self.style.WARNING('No active subscribers — nothing to send.'))
            return

        now = timezone.localtime()
        today_fa = full_date(now, 'fa').split(' — ')[0]
        today_en = full_date(now, 'en').split(' — ')[0]
        subject_fa = f'گزیدهٔ صبحِ پامیر پست — {today_fa}'
        subject_en = f'Pamir Post Morning Digest — {today_en}'

        sent = 0
        for s in subs:
            lang = s.lang if s.lang in ('fa', 'en') else 'fa'
            html = render_to_string('emails/digest.html', {
                'lang': lang,
                'dir': 'rtl' if lang == 'fa' else 'ltr',
                'align': 'right' if lang == 'fa' else 'left',
                'align_opp': 'left' if lang == 'fa' else 'right',
                'articles': prepare(articles, lang),
                'today_fa': today_fa,
                'today_en': today_en,
                'site_url': settings.SITE_URL.rstrip('/'),
                'token': s.token,
            })
            text = '\n\n'.join(f'{a["title"]} -> {settings.SITE_URL}/{lang}/article/{a["slug"]}/'
                               for a in prepare(articles, lang))
            msg = EmailMultiAlternatives(
                subject_fa if lang == 'fa' else subject_en,
                text,
                settings.FROM_EMAIL,
                [s.email],
                alternatives=[(html, 'text/html')],
            )
            if opts['dry_run']:
                self.stdout.write(f'[dry-run] would send to {s.email} ({lang}) — {len(html)} bytes of HTML')
            else:
                msg.send()
                sent += 1
                self.stdout.write(f'sent to {s.email} ({lang})')

        scope = 'last 24h' if from_last_24h else 'latest stories (no fresh ones in 24h)'
        self.stdout.write(self.style.SUCCESS(
            f'{sent or 0} email(s) {"rendered (dry-run)" if opts["dry_run"] else "sent"} · '
            f'{len(articles)} story(ies) from {scope} · {len(subs)} subscriber(s)'))
