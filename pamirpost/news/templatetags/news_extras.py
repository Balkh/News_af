import datetime

from django import template
from django.utils import timezone
from django.utils.safestring import mark_safe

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


# ---------------------------------------------------------------------------
# per-category line icons (inner SVG for a 24x24 stroke="currentColor" svg)
# ---------------------------------------------------------------------------
_CAT_ICONS = {
    # Pamir/Hindu-Kush mountain mark — brand icon for the Afghanistan section
    'afghanistan': '<path d="M4 19 9.5 9l4 6.5L16 12l4 7Z" stroke-linejoin="round"/>',
    # government / landmark building
    'politics': (
        '<path d="M12 3.5 3.5 9h17L12 3.5Z" stroke-linejoin="round"/>'
        '<path d="M5.2 12v5m4.5-5v5m4.6-5v5m4.5-5v5"/>'
        '<path d="M3.5 17h17M3 20.5h18"/>'
    ),
    # rising chart
    'economy': (
        '<path d="M4 4v16h16"/>'
        '<path d="m7 14.5 3.5-3.5 3 3L19 8.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M15.5 8.5H19V12"/>'
    ),
    # trophy
    'sports': (
        '<path d="M7 3.5h10V8a5 5 0 0 1-10 0Z" stroke-linejoin="round"/>'
        '<path d="M7 5H4.2A3.2 3.2 0 0 0 7.4 8.6M17 5h2.8a3.2 3.2 0 0 1-3.2 3.6"/>'
        '<path d="M12 13v3.8M8.5 20.5h7M10 16.8h4l.8 3.7H9.2Z" stroke-linejoin="round"/>'
    ),
    # group of people
    'society': (
        '<circle cx="9" cy="8.3" r="3.1"/>'
        '<path d="M3.4 20c.3-3.2 2.7-5.3 5.6-5.3s5.3 2.1 5.6 5.3"/>'
        '<path d="M15.6 5.5a3.1 3.1 0 0 1 0 5.6M16.8 14.9c2.3.7 3.8 2.6 4 5.1"/>'
    ),
    # venus symbol
    'women': (
        '<circle cx="12" cy="8.6" r="5.1"/>'
        '<path d="M12 13.7v7M8.4 17.4h7.2"/>'
    ),
    # globe
    'world': (
        '<circle cx="12" cy="12" r="8.4"/>'
        '<path d="M3.6 12h16.8"/>'
        '<path d="M12 3.6c2.9 2.8 2.9 14 0 16.8M12 3.6c-2.9 2.8-2.9 14 0 16.8"/>'
    ),
    # microphone — podcast section
    'podcast': (
        '<rect x="9" y="2.8" width="6" height="11.2" rx="3"/>'
        '<path d="M5.5 11.2a6.5 6.5 0 0 0 13 0" stroke-linecap="round"/>'
        '<path d="M12 17.7V21M8.7 21h6.6" stroke-linecap="round"/>'
    ),
    # clock — latest news section
    'latest': (
        '<circle cx="12" cy="12" r="8.4"/>'
        '<path d="M12 7.4V12l3.3 2.1" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
}


@register.simple_tag
def cicon(slug):
    """Distinct icon per news category; falls back to the mountain mark."""
    return mark_safe(_CAT_ICONS.get(slug, _CAT_ICONS['afghanistan']))
