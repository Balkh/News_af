"""Bilingual helpers: deterministic SVG cover art, Persian digits, relative time."""
import datetime
from django.utils import timezone
from django.utils.safestring import mark_safe

FA_DIGITS = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def fa_num(value, lang='fa'):
    s = str(value)
    return s.translate(FA_DIGITS) if lang == 'fa' else s


def _rng(seed):
    s = int(seed) % 2147483647
    if s <= 0:
        s += 2147483646
    while True:
        s = (s * 16807) % 2147483647
        yield (s - 1) / 2147483646.0


def cover_svg(article):
    """Deterministic generative cover art (ported from the original Cover component)."""
    pattern = article.pattern
    from_c, to_c = article.cover_from, article.cover_to
    seed = article.cover_seed or 1
    uid = f'c{seed}{pattern}{article.pk or ""}'
    r = _rng(seed * 97 + 13)

    parts = [
        f'<svg viewBox="0 0 800 450" preserveAspectRatio="xMidYMid slice" aria-hidden="true" '
        f'class="pp-cover"><defs><linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{from_c}"/><stop offset="100%" stop-color="{to_c}"/>'
        f'</linearGradient></defs>',
        f'<rect width="800" height="450" fill="url(#{uid}-bg)"/>',
    ]

    if pattern == 'mountains':
        parts += [
            '<path d="M0,300 L120,180 L230,280 L340,150 L470,290 L590,190 L700,270 L800,210 L800,450 L0,450 Z" fill="rgba(255,255,255,0.14)"/>',
            '<path d="M0,360 L150,240 L280,340 L420,220 L560,350 L680,260 L800,330 L800,450 L0,450 Z" fill="rgba(255,255,255,0.22)"/>',
            '<path d="M0,410 L170,320 L320,400 L480,300 L640,395 L800,320 L800,450 L0,450 Z" fill="rgba(10,15,40,0.30)"/>',
            '<circle cx="640" cy="110" r="46" fill="rgba(255,255,255,0.35)"/>',
        ]
    elif pattern == 'stars':
        cells = []
        for row in range(4):
            for col in range(7):
                x = 70 + col * 115 + (row % 2) * 55
                y = 70 + row * 105
                s = 26 + int(next(r) * 10)
                op = 0.16 + next(r) * 0.14
                cells.append(
                    f'<g transform="translate({x},{y}) rotate(45)" opacity="{op:.2f}">'
                    f'<rect x="{-s}" y="{-s}" width="{s * 2}" height="{s * 2}" fill="none" '
                    f'stroke="rgba(255,255,255,0.9)" stroke-width="5"/></g>'
                )
        parts += ['<g opacity="0.9">', *cells, '<circle cx="660" cy="360" r="60" fill="rgba(255,255,255,0.25)"/></g>']
    elif pattern == 'waves':
        cells = []
        for i in range(6):
            y = 90 + i * 60
            amp = 18 + next(r) * 22
            cells.append(
                f'<path d="M-20,{y:.0f} C 180,{y - amp:.0f} 340,{y + amp:.0f} 520,{y:.0f} '
                f'S 760,{y - amp:.0f} 830,{y:.0f}" stroke="rgba(255,255,255,0.28)" '
                f'stroke-width="{10 - i}" fill="none" stroke-linecap="round"/>'
            )
        parts += [*cells, '<circle cx="120" cy="80" r="34" fill="rgba(255,255,255,0.3)"/>']
    elif pattern == 'sun':
        parts += [
            '<circle cx="400" cy="330" r="150" fill="rgba(255,255,255,0.18)"/>',
            '<circle cx="400" cy="330" r="100" fill="rgba(255,255,255,0.30)"/>',
            '<circle cx="400" cy="330" r="58" fill="rgba(255,250,235,0.92)"/>',
            '<path d="M0,360 L160,300 L320,352 L500,290 L660,345 L800,305 L800,450 L0,450 Z" fill="rgba(10,15,40,0.35)"/>',
        ]
    elif pattern == 'city':
        cells = []
        for i in range(12):
            w = 50 + int(next(r) * 40)
            h = 120 + int(next(r) * 180)
            x = i * 68 - 10
            fill = 'rgba(255,255,255,0.20)' if i % 2 else 'rgba(255,255,255,0.10)'
            cells.append(f'<rect x="{x}" y="{450 - h}" width="{w}" height="{h}" fill="{fill}" rx="6"/>')
            n_win = h // 44
            for j in range(n_win):
                op = 0.4 + next(r) * 0.5
                cells.append(
                    f'<rect x="{x + 10}" y="{450 - h + 14 + j * 40}" width="{w - 20}" height="12" '
                    f'rx="3" fill="rgba(255,246,225,0.35)" opacity="{op:.2f}"/>'
                )
        parts += ['<g>', *cells, '</g>']
    elif pattern == 'mosaic':
        cells = []
        for row in range(5):
            for col in range(8):
                x = 50 + col * 100
                y = 50 + row * 90
                kind = int(next(r) * 3)
                op = 0.14 + next(r) * 0.16
                if kind == 0:
                    shape = f'<rect x="{x}" y="{y}" width="62" height="62" rx="14" fill="rgba(255,255,255,0.85)"/>'
                elif kind == 1:
                    shape = f'<circle cx="{x + 31}" cy="{y + 31}" r="31" fill="rgba(255,255,255,0.85)"/>'
                else:
                    shape = (f'<path d="M{x + 31},{y} L{x + 62},{y + 31} L{x + 31},{y + 62} L{x},{y + 31} Z" '
                             f'fill="rgba(255,255,255,0.85)"/>')
                cells.append(f'<g opacity="{op:.2f}">{shape}</g>')
        parts += ['<g opacity="0.95">', *cells, '</g>']

    parts.append('</svg>')
    return mark_safe(''.join(parts))


def rel_time(dt, lang='fa'):
    """Server-rendered relative time (JS keeps it fresh afterwards)."""
    now = timezone.now()
    if timezone.is_aware(dt):
        delta = now - dt
    else:
        delta = timezone.make_aware(dt, datetime.timezone.utc) - now
    sec = int(delta.total_seconds())
    sec = max(sec, 1)
    if sec < 90:
        return 'همین حالا' if lang == 'fa' else 'just now'
    minutes = sec // 60
    hours = minutes // 60
    days = hours // 24
    if lang == 'fa':
        if minutes < 60:
            return f'{fa_num(minutes)} دقیقه پیش'
        if hours < 24:
            return f'{fa_num(hours)} ساعت پیش'
        if days < 7:
            return f'{fa_num(days)} روز پیش'
        return full_date(dt, 'fa')
    else:
        if minutes < 60:
            return f'{minutes} minute{"s" if minutes != 1 else ""} ago'
        if hours < 24:
            return f'{hours} hour{"s" if hours != 1 else ""} ago'
        if days < 7:
            return f'{days} day{"s" if days != 1 else ""} ago'
        return full_date(dt, 'en')


_MONTHS_FA = ['جنوری', 'فبروری', 'مارچ', 'اپریل', 'می', 'جون', 'جولای', 'اگست',
              'سپتمبر', 'اکتوبر', 'نومبر', 'دسمبر']

# Afghan (Hijri Shamsi) month names — official calendar of Afghanistan
_MONTHS_JALALI = ['حمل', 'ثور', 'جوزا', 'سرطان', 'اسد', 'سنبله',
                  'میزان', 'عقرب', 'قوس', 'جدی', 'دلو', 'حوت']
_WEEKDAYS_FA = ['دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه',
                'جمعه', 'شنبه', 'یکشنبه']


def to_jalali(gy, gm, gd):
    """Gregorian -> Hijri Shamsi (Jalali). Standard algorithm, no deps."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100)
            + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1])
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def full_date(dt, lang='fa'):
    local = timezone.localtime(dt)
    if lang == 'fa':
        jy, jm, jd = to_jalali(local.year, local.month, local.day)
        wd = _WEEKDAYS_FA[local.weekday()]
        return (f'{wd} {fa_num(jd)} {_MONTHS_JALALI[jm - 1]} {fa_num(jy)}'
                f' — {fa_num(f"{local.hour:02d}")}:{fa_num(f"{local.minute:02d}")}')
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
              'August', 'September', 'October', 'November', 'December']
    ampm = 'AM' if local.hour < 12 else 'PM'
    h12 = local.hour % 12 or 12
    return (f'{months[local.month - 1]} {local.day}, {local.year}'
            f' — {h12}:{local.minute:02d} {ampm}')


def short_jalali(dt):
    """«۲۴ قوس ۱۴۰۵» — compact Shamsi date for admin lists."""
    local = timezone.localtime(dt)
    jy, jm, jd = to_jalali(local.year, local.month, local.day)
    return fa_num(f'{jd} {_MONTHS_JALALI[jm - 1]} {jy}')


def kviews(n, lang='fa'):
    v = round(n / 100) / 10
    if lang == 'fa':
        return f'{fa_num(f"{v:.1f}")} هزار بازدید'
    return f'{v:.1f}k views'
