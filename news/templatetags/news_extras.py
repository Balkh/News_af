import datetime

from django import template
from django.utils import timezone

from news.helpers import cover_svg, fa_num, full_date, kviews, rel_time

register = template.Library()


@register.filter
def cover(article):
    return cover_svg(article)


@register.filter
def fd(value, lang='fa'):
    return fa_num(value, lang)


@register.filter
def fld(value, lang='fa'):
    return full_date(value, lang)


@register.filter
def rt(value, lang='fa'):
    return rel_time(value, lang)


@register.filter
def kv(value, lang='fa'):
    return kviews(value, lang)


@register.filter
def localize(obj, lang):
    """article.title_fa / article.title_en via `obj|localize:lang` on field name prefix."""
    raise NotImplementedError


@register.filter
def fattr(obj, field):
    return getattr(obj, field, '')


@register.simple_tag
def ffield(article, base, lang):
    """Return article.<base>_<lang> e.g. ffield a 'title' 'fa'."""
    return getattr(article, f'{base}_{lang}', '')


@register.simple_tag
def iso_now():
    return timezone.now().isoformat()


@register.filter
def cname(cat, lang):
    return cat.name_fa if lang == 'fa' else cat.name_en


@register.filter
def tname(tag, lang):
    return tag.name_fa if lang == 'fa' else tag.name_en


@register.simple_tag
def date_today(lang):
    return full_date(timezone.now(), lang)


@register.simple_tag(takes_context=False)
def url_for(lang, kind, slug=''):
    base = '/fa/' if lang == 'fa' else '/en/'
    if not slug:
        return base if kind == 'home' else f'{base}{kind}/'
    return f'{base}{kind}/{slug}/'



@register.simple_tag
def year_now():
    y = timezone.localtime().year
    return fa_num(y)
