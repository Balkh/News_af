"""پنل مدیریت «پامیر پست» — ادمین خود جنگو با فارسی‌سازی کامل و برند اختصاصی."""
import re
from io import StringIO

from django.contrib import admin
from django.core.management import call_command
from django.db.models import Count, Sum
from django.http import HttpResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import path
from django.utils import timezone
from django.utils.html import format_html

from .dashboard import dashboard_data
from .helpers import fa_num, short_jalali
from .models import (Article, Category, Comment, ContactMessage, DailyMetric,
                     Donation, GalleryPhoto, Podcast, Rating, Subscriber, Tag)


# ------------------------------------------------------------------
# سایت ادمین سفارشی: نام، برند و آمار پیشخوان
# ------------------------------------------------------------------
class PamirAdminSite(admin.AdminSite):
    site_title = 'پامیر پست'
    site_header = 'پامیر پست — پنل مدیریت'
    index_title = 'داشبورد پامیر پست'
    site_url = '/'  # لینک «مشاهدهٔ سایت» در بالای صفحه
    index_template = 'admin/dashboard.html'

    def index(self, request, extra_context=None):
        extra = dict(extra_context or {})
        extra.update(dashboard_data())
        return super().index(request, extra_context=extra)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('digest/send/', self.admin_view(self.digest_send_view), name='digest_send'),
            path('comment/<int:pk>/moderate/', self.admin_view(self.comment_moderate_view),
                 name='comment_moderate'),
        ]
        return custom + urls

    def comment_moderate_view(self, request, pk):
        """تأیید/پنهان‌کردن نظر از صف داشبورد — پاسخ، جدول به‌روزشدهٔ HTMX است."""
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        comment = get_object_or_404(Comment, pk=pk)
        action = request.POST.get('action')
        if action == 'approve':
            comment.approved = True
        elif action == 'hide':
            comment.approved = False
        comment.save(update_fields=['approved'])
        html = render_to_string('admin/_queue.html',
                                {'queue': dashboard_data()['queue']},
                                request=request)
        return HttpResponse(html)

    def digest_send_view(self, request):
        """ارسال فوری گزیدهٔ خبری به همهٔ مشترکان فعال — خلاصهٔ فارسی برمی‌گردد."""
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        out = StringIO()
        call_command('send_digest', stdout=out)
        text = out.getvalue().strip()
        m = re.search(r'(\d+) email\(s\).*?(\d+) story\(ies\).*?(\d+) subscriber', text)
        if m:
            sent_n, story_n, sub_n = (fa_num(g) for g in m.groups())
            summary = f'{sent_n} ایمیل ارسال شد · گزیده از {story_n} خبر · {sub_n} مشترک'
        elif 'No active subscribers' in text:
            summary = 'مشترک فعالی وجود ندارد — چیزی ارسال نشد.'
        else:
            lines = [l for l in text.splitlines() if l.strip()]
            summary = lines[-1] if lines else '—'
        html = render_to_string('admin/_digest_result.html',
                                {'summary': summary},
                                request=request)
        return HttpResponse(html)


admin_site = PamirAdminSite(name='admin')


# ------------------------------------------------------------------
# دسته‌بندی و برچسب
# ------------------------------------------------------------------
@admin.register(Category, site=admin_site)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('pp_color', 'name_fa', 'name_en', 'slug', 'order', 'n_articles')
    list_editable = ('order',)
    prepopulated_fields = {'slug': ('name_en',)}
    search_fields = ('name_fa', 'name_en', 'slug')

    @admin.display(description='رنگ')
    def pp_color(self, obj):
        return format_html('<span style="display:inline-block;width:18px;height:18px;'
                           'border-radius:6px;background:{};box-shadow:0 1px 3px rgba(0,0,0,.3);"></span>',
                           obj.color)

    @admin.display(description='تعداد خبرها')
    def n_articles(self, obj):
        return fa_num(obj.articles.count())


@admin.register(Tag, site=admin_site)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name_fa', 'name_en', 'slug')
    prepopulated_fields = {'slug': ('name_en',)}
    search_fields = ('name_fa', 'name_en', 'slug')


# ------------------------------------------------------------------
# نظرها — اینلاین داخل صفحهٔ هر خبر
# ------------------------------------------------------------------
class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    fields = ('name', 'email', 'body', 'approved')
    show_change_link = True


# ------------------------------------------------------------------
# خبرها
# ------------------------------------------------------------------
@admin.register(Article, site=admin_site)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('pp_title', 'pp_category', 'pp_date', 'pp_views',
                    'pp_breaking', 'pp_featured', 'n_comments')
    list_filter = ('category', 'breaking', 'featured')
    search_fields = ('title_fa', 'title_en', 'slug', 'excerpt_fa', 'excerpt_en')
    prepopulated_fields = {'slug': ('title_en',)}
    filter_horizontal = ('tags',)
    readonly_fields = ('views',)
    list_per_page = 25
    inlines = [CommentInline]
    actions = ['make_breaking', 'unmake_breaking', 'make_featured', 'unmake_featured']

    fieldsets = (
        ('شناسه و دسته‌بندی', {'fields': ('slug', 'category', 'tags')}),
        ('محتوای فارسی', {'fields': ('title_fa', 'excerpt_fa', 'body_fa', 'author_fa')}),
        ('محتوای انگلیسی', {'fields': ('title_en', 'excerpt_en', 'body_en', 'author_en')}),
        ('جلد تصویری', {'fields': ('pattern', 'cover_from', 'cover_to', 'cover_seed')}),
        ('انتشار', {'fields': ('published_at', 'minutes', 'views', 'breaking', 'featured')}),
    )

    def get_queryset(self, request):
        return (super().get_queryset(request)
                .select_related('category')
                .annotate(_n_comments=Count('comments')))

    @admin.display(description='عنوان', ordering='title_fa')
    def pp_title(self, obj):
        return format_html('<b>{}</b>', obj.title_fa)

    @admin.display(description='دسته', ordering='category')
    def pp_category(self, obj):
        return format_html('<span style="color:{};font-weight:700;">{}</span>',
                           obj.category.color, obj.category.name_fa)

    @admin.display(description='تاریخ انتشار (شمسی)', ordering='published_at')
    def pp_date(self, obj):
        return short_jalali(obj.published_at)

    @admin.display(description='بازدید', ordering='views')
    def pp_views(self, obj):
        return fa_num(obj.views)

    @admin.display(description='فوری؟', ordering='breaking')
    def pp_breaking(self, obj):
        if obj.breaking:
            return format_html('<span style="background:#c2385a;color:#fff;padding:2px 10px;'
                               'border-radius:20px;font-size:.75rem;font-weight:700;">{}</span>', 'فوری')
        return '—'

    @admin.display(description='اسلایدر؟', ordering='featured')
    def pp_featured(self, obj):
        if obj.featured:
            return format_html('<span style="background:#c97f1e;color:#fff;padding:2px 10px;'
                               'border-radius:20px;font-size:.75rem;font-weight:700;">{}</span>', 'اسلایدر')
        return '—'

    @admin.display(description='نظرها', ordering='_n_comments')
    def n_comments(self, obj):
        return fa_num(obj._n_comments)

    @admin.action(description='علامت‌گذاری به‌عنوان خبر فوری')
    def make_breaking(self, request, queryset):
        queryset.update(breaking=True)

    @admin.action(description='برداشتن علامت فوری')
    def unmake_breaking(self, request, queryset):
        queryset.update(breaking=False)

    @admin.action(description='نمایش در اسلایدر صفحهٔ اصلی')
    def make_featured(self, request, queryset):
        queryset.update(featured=True)

    @admin.action(description='حذف از اسلایدر صفحهٔ اصلی')
    def unmake_featured(self, request, queryset):
        queryset.update(featured=False)


# ------------------------------------------------------------------
# نظرها
# ------------------------------------------------------------------
@admin.register(Comment, site=admin_site)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('pp_article', 'name', 'pp_body', 'pp_approved', 'pp_date')
    list_filter = ('approved', 'article__category')
    search_fields = ('name', 'body', 'article__title_fa')
    list_select_related = ('article',)
    list_per_page = 30
    actions = ['approve', 'hide']

    @admin.display(description='خبر')
    def pp_article(self, obj):
        return obj.article.title_fa

    @admin.display(description='متن نظر')
    def pp_body(self, obj):
        return (obj.body[:60] + '…') if len(obj.body) > 60 else obj.body

    @admin.display(description='وضعیت', ordering='approved')
    def pp_approved(self, obj):
        if obj.approved:
            return format_html('<span style="background:#1d7a4f;color:#fff;padding:2px 10px;'
                               'border-radius:20px;font-size:.75rem;font-weight:700;">{}</span>', 'تأییدشده')
        return format_html('<span style="background:#8b8fa3;color:#fff;padding:2px 10px;'
                           'border-radius:20px;font-size:.75rem;font-weight:700;">{}</span>', 'پنهان')

    @admin.display(description='تاریخ (شمسی)', ordering='created_at')
    def pp_date(self, obj):
        return short_jalali(obj.created_at)

    @admin.action(description='تأیید نظرهای انتخاب‌شده (نمایش روی سایت)')
    def approve(self, request, queryset):
        queryset.update(approved=True)

    @admin.action(description='پنهان کردن نظرهای انتخاب‌شده')
    def hide(self, request, queryset):
        queryset.update(approved=False)


# ------------------------------------------------------------------
# امتیازها — فقط خواندنی
# ------------------------------------------------------------------
@admin.register(Rating, site=admin_site)
class RatingAdmin(admin.ModelAdmin):
    list_display = ('pp_article', 'pp_stars', 'pp_session', 'pp_date')
    list_filter = ('stars',)
    list_select_related = ('article',)
    readonly_fields = ('article', 'stars', 'session_key', 'created_at')

    def has_add_permission(self, request):
        return False

    @admin.display(description='خبر')
    def pp_article(self, obj):
        return obj.article.title_fa

    @admin.display(description='ستاره‌ها', ordering='stars')
    def pp_stars(self, obj):
        return format_html('<span style="color:#c97f1e;font-weight:800;">{}</span>',
                           '★' * obj.stars + '☆' * (5 - obj.stars))

    @admin.display(description='نشست بازدیدکننده')
    def pp_session(self, obj):
        return (obj.session_key[:12] + '…') if len(obj.session_key) > 12 else obj.session_key

    @admin.display(description='تاریخ (شمسی)', ordering='created_at')
    def pp_date(self, obj):
        return short_jalali(obj.created_at)


# ------------------------------------------------------------------
# مشترکان خبرنامه
# ------------------------------------------------------------------
@admin.register(Subscriber, site=admin_site)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'pp_lang', 'pp_active', 'pp_date')
    list_filter = ('lang', 'active')
    search_fields = ('email',)
    list_per_page = 30
    actions = ['activate', 'deactivate']

    @admin.display(description='زبان خبرنامه', ordering='lang')
    def pp_lang(self, obj):
        return 'فارسی' if obj.lang == 'fa' else 'English'

    @admin.display(description='وضعیت', ordering='active')
    def pp_active(self, obj):
        if obj.active:
            return format_html('<span style="background:#1d7a4f;color:#fff;padding:2px 10px;'
                               'border-radius:20px;font-size:.75rem;font-weight:700;">{}</span>', 'فعال')
        return format_html('<span style="background:#8b8fa3;color:#fff;padding:2px 10px;'
                           'border-radius:20px;font-size:.75rem;font-weight:700;">{}</span>', 'لغو‌شده')

    @admin.display(description='تاریخ عضویت (شمسی)', ordering='created_at')
    def pp_date(self, obj):
        return short_jalali(obj.created_at)

    @admin.action(description='فعال‌سازی دوبارهٔ اشتراک')
    def activate(self, request, queryset):
        queryset.update(active=True)

    @admin.action(description='لغو اشتراک')
    def deactivate(self, request, queryset):
        queryset.update(active=False)


# ------------------------------------------------------------------
# حمایت‌های مالی
# ------------------------------------------------------------------
@admin.register(Donation, site=admin_site)
class DonationAdmin(admin.ModelAdmin):
    list_display = ('pp_name', 'email', 'pp_amount', 'pp_message', 'pp_anon', 'pp_date')
    list_filter = ('anonymous',)
    search_fields = ('name', 'email', 'message')
    list_per_page = 30

    @admin.display(description='نام حامی')
    def pp_name(self, obj):
        return obj.name or 'ناشناس'

    @admin.display(description='مبلغ', ordering='amount')
    def pp_amount(self, obj):
        return format_html('<b style="color:#1d7a4f;">{} افغانی</b>', fa_num(obj.amount))

    @admin.display(description='پیام')
    def pp_message(self, obj):
        if not obj.message:
            return '—'
        return (obj.message[:50] + '…') if len(obj.message) > 50 else obj.message

    @admin.display(description='ناشناس؟', ordering='anonymous')
    def pp_anon(self, obj):
        return 'بله' if obj.anonymous else '—'

    @admin.display(description='تاریخ (شمسی)', ordering='created_at')
    def pp_date(self, obj):
        return short_jalali(obj.created_at)


# ------------------------------------------------------------------
# آمار روزانهٔ بازدید — فقط خواندنی
# ------------------------------------------------------------------
@admin.register(DailyMetric, site=admin_site)
class DailyMetricAdmin(admin.ModelAdmin):
    list_display = ('pp_date', 'pp_views')
    readonly_fields = ('date', 'views')

    def has_add_permission(self, request):
        return False

    @admin.display(description='تاریخ (شمسی)', ordering='date')
    def pp_date(self, obj):
        return fa_num(f'{obj.date.year}/{obj.date.month:02d}/{obj.date.day:02d}')

    @admin.display(description='بازدید', ordering='views')
    def pp_views(self, obj):
        return fa_num(obj.views)


# ------------------------------------------------------------------
# پادکست — قسمت‌های «صدای پامیر»
# ------------------------------------------------------------------
@admin.register(Podcast, site=admin_site)
class PodcastAdmin(admin.ModelAdmin):
    list_display = ('pp_number', 'pp_title', 'pp_host', 'pp_duration', 'pp_audio', 'pp_date')
    list_display_links = ('pp_title',)
    fieldsets = (
        ('شناسه', {'fields': ('slug', 'number', 'published_at')}),
        ('محتوای فارسی', {'fields': ('title_fa', 'excerpt_fa', 'host_fa')}),
        ('محتوای انگلیسی', {'fields': ('title_en', 'excerpt_en', 'host_en')}),
        ('صدا', {'fields': ('audio', 'duration')}),
    )
    date_hierarchy = 'published_at'
    search_fields = ('title_fa', 'title_en', 'excerpt_fa', 'excerpt_en')

    @admin.display(description='قسمت', ordering='number')
    def pp_number(self, obj):
        return fa_num(obj.number)

    @admin.display(description='عنوان', ordering='title_fa')
    def pp_title(self, obj):
        return obj.title_fa

    @admin.display(description='گوینده', ordering='host_fa')
    def pp_host(self, obj):
        return obj.host_fa or '—'

    @admin.display(description='مدت', ordering='duration')
    def pp_duration(self, obj):
        return f'{fa_num(obj.duration)} دقیقه'

    @admin.display(description='صدا')
    def pp_audio(self, obj):
        if obj.audio:
            return format_html('<span style="background:#0e7d57;color:#fff;border-radius:6px;padding:2px 9px;font-weight:700;">{}</span>', 'دارد')
        return format_html('<span style="background:#8a8fa8;color:#fff;border-radius:6px;padding:2px 9px;font-weight:700;">{}</span>', 'به‌زودی')

    @admin.display(description='تاریخ (شمسی)', ordering='published_at')
    def pp_date(self, obj):
        return short_jalali(obj.published_at)


# ------------------------------------------------------------------
# گالری تصاویر
# ------------------------------------------------------------------
@admin.register(GalleryPhoto, site=admin_site)
class GalleryPhotoAdmin(admin.ModelAdmin):
    list_display = ('pp_thumb', 'pp_title', 'pp_caption', 'pp_order', 'pp_date')
    list_display_links = ('pp_title',)
    fieldsets = (
        ('تصویر', {'fields': ('image',)}),
        ('فارسی', {'fields': ('title_fa', 'caption_fa')}),
        ('انگلیسی', {'fields': ('title_en', 'caption_en')}),
        ('نمایش', {'fields': ('order', 'published_at')}),
    )
    ordering = ('order', '-published_at')

    @admin.display(description='پیش‌نمایش')
    def pp_thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width:52px;height:40px;object-fit:cover;border-radius:7px;" alt=""/>', obj.image.url)
        return '—'

    @admin.display(description='عنوان', ordering='title_fa')
    def pp_title(self, obj):
        return obj.title_fa

    @admin.display(description='توضیح')
    def pp_caption(self, obj):
        c = obj.caption_fa or obj.caption_en
        return (c[:48] + '…') if len(c) > 50 else (c or '—')

    @admin.display(description='ترتیب', ordering='order')
    def pp_order(self, obj):
        return fa_num(obj.order)

    @admin.display(description='تاریخ (شمسی)', ordering='published_at')
    def pp_date(self, obj):
        return short_jalali(obj.published_at)


# ------------------------------------------------------------------
# پیام‌های تماس با ما
# ------------------------------------------------------------------
@admin.register(ContactMessage, site=admin_site)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('pp_sender', 'pp_subject', 'pp_body', 'pp_read', 'pp_date')
    list_display_links = ('pp_subject',)
    list_filter = ('is_read',)
    actions = ('mark_read', 'mark_unread')
    readonly_fields = ('name', 'email', 'subject', 'body', 'created_at')
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False  # پیام فقط از فرم سایت می‌آید

    @admin.display(description='فرستنده')
    def pp_sender(self, obj):
        return f'{obj.name} ({obj.email})'

    @admin.display(description='موضوع')
    def pp_subject(self, obj):
        return obj.subject

    @admin.display(description='پیام')
    def pp_body(self, obj):
        return (obj.body[:60] + '…') if len(obj.body) > 62 else obj.body

    @admin.display(description='وضعیت', ordering='is_read')
    def pp_read(self, obj):
        if obj.is_read:
            return format_html('<span style="background:#0e7d57;color:#fff;border-radius:6px;padding:2px 9px;font-weight:700;">{}</span>', 'خوانده‌شده')
        return format_html('<span style="background:#c2385a;color:#fff;border-radius:6px;padding:2px 9px;font-weight:700;">{}</span>', 'جدید')

    @admin.display(description='تاریخ (شمسی)', ordering='created_at')
    def pp_date(self, obj):
        return short_jalali(obj.created_at)

    @admin.action(description='علامت‌گذاری به‌عنوان خوانده‌شده')
    def mark_read(self, request, queryset):
        n = queryset.update(is_read=True)
        self.message_user(request, f'{fa_num(n)} پیام خوانده‌شده شد.')

    @admin.action(description='برگرداندن به وضعیت «جدید»')
    def mark_unread(self, request, queryset):
        n = queryset.update(is_read=False)
        self.message_user(request, f'{fa_num(n)} پیام جدید شد.')
