"""پنل مدیریت «پامیر پست» — ادمین خود جنگو با فارسی‌سازی کامل و برند اختصاصی.

گردش‌کار تحریریه:
  گزارشگر → نوشتن خبرِ خودش و ارسال برای تأیید
  سردبیر/مدیر → بازبینی، ویرایش، تأیید و انتشار (یا برگشت با یادداشت)
"""
import re
from io import StringIO

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db.models import Count, Sum
from django.http import HttpResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.urls import path
from django.utils import timezone
from django.utils.html import format_html

from .dashboard import dashboard_data, reporter_data, review_queue
from .helpers import fa_num, short_jalali
from .models import (Article, Category, Comment, ContactMessage, DailyMetric,
                     Donation, GalleryPhoto, Podcast, Rating, StaffProfile,
                     Subscriber, Tag, staff_role)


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
        role = staff_role(request.user)
        if role == 'reporter':
            extra.update(reporter_data(request.user))
        else:
            extra.update(dashboard_data())
        extra['pp_role'] = role
        return super().index(request, extra_context=extra)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('digest/send/', self.admin_view(self.digest_send_view), name='digest_send'),
            path('comment/<int:pk>/moderate/', self.admin_view(self.comment_moderate_view),
                 name='comment_moderate'),
            path('article/<int:pk>/queue-action/', self.admin_view(self.article_queue_action_view),
                 name='article_queue_action'),
        ]
        return custom + urls

    def _editor_only(self, request):
        """اقدام‌های تحریری فقط برای سردبیر/مدیر."""
        if staff_role(request.user) != 'editor':
            raise PermissionDenied('فقط سردبیر اجازهٔ این اقدام را دارد.')

    def article_queue_action_view(self, request, pk):
        """انتشار/برگشت سریع خبر از صف تأیید داشبورد — پاسخ HTMX است."""
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        self._editor_only(request)
        a = get_object_or_404(Article, pk=pk)
        action = request.POST.get('action')
        if action == 'publish' and a.status != 'published':
            a.publish()
        elif action == 'reject' and a.status != 'rejected':
            a.reject(request.POST.get('note')
                     or 'برای بازبینی بیشتر به گزارشگر برگشت داده شد.')
        html = render_to_string('admin/_review_queue.html',
                                {'review_queue': review_queue()},
                                request=request)
        return HttpResponse(html)

    def comment_moderate_view(self, request, pk):
        """تأیید/پنهان‌کردن نظر از صف داشبورد — پاسخ، جدول به‌روزشدهٔ HTMX است."""
        if request.method != 'POST':
            return HttpResponseNotAllowed(['POST'])
        self._editor_only(request)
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
        self._editor_only(request)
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
# خبرها — گردش‌کار تحریریه
# ------------------------------------------------------------------
# فیلدست سردبیر/مدیر — همهٔ اختیارات + بخش گردش‌کار
EDITOR_FIELDSETS = (
    ('گردش‌کار تحریریه', {'fields': ('status', 'author',
                                    'submitted_at', 'reviewed_at', 'review_note')}),
    ('شناسه و دسته‌بندی', {'fields': ('slug', 'category', 'tags')}),
    ('محتوای فارسی', {'fields': ('title_fa', 'excerpt_fa', 'body_fa', 'author_fa')}),
    ('محتوای انگلیسی', {'fields': ('title_en', 'excerpt_en', 'body_en', 'author_en')}),
    ('جلد تصویری', {'fields': ('pattern', 'cover_from', 'cover_to', 'cover_seed')}),
    ('انتشار', {'fields': ('published_at', 'minutes', 'views', 'breaking', 'featured')}),
)

# فیلدست گزارشگر — فقط محتوا؛ وضعیت و انتشار دستِ او نیست
REPORTER_FIELDSETS = (
    ('شناسه و دسته‌بندی', {'fields': ('slug', 'category', 'tags')}),
    ('محتوای فارسی', {'fields': ('title_fa', 'excerpt_fa', 'body_fa', 'author_fa')}),
    ('محتوای انگلیسی', {'fields': ('title_en', 'excerpt_en', 'body_en', 'author_en')}),
    ('جلد تصویری', {'fields': ('pattern', 'cover_from', 'cover_to', 'cover_seed')}),
)


@admin.register(Article, site=admin_site)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('pp_title', 'pp_status', 'pp_category', 'pp_author', 'pp_date',
                    'pp_views', 'pp_breaking', 'pp_featured', 'n_comments')
    list_filter = ('status', 'category', 'breaking', 'featured')
    search_fields = ('title_fa', 'title_en', 'slug', 'excerpt_fa', 'excerpt_en',
                     'author__username', 'author__first_name')
    prepopulated_fields = {'slug': ('title_en',)}
    filter_horizontal = ('tags',)
    list_select_related = ('category', 'author')
    list_per_page = 25
    change_form_template = 'admin/article_change_form.html'

    # --- پرس‌وجو و فرم‌ها ---------------------------------------
    def get_queryset(self, request):
        qs = (super().get_queryset(request)
              .select_related('category', 'author')
              .annotate(_n_comments=Count('comments')))
        if staff_role(request.user) == 'reporter':
            qs = qs.filter(author=request.user)
        return qs

    def get_fieldsets(self, request, obj=None):
        if staff_role(request.user) == 'reporter':
            return REPORTER_FIELDSETS
        return EDITOR_FIELDSETS

    def get_inlines(self, request, obj=None):
        if staff_role(request.user) == 'reporter':
            return []  # گزارشگر مدیریتی روی نظرها ندارد
        return [CommentInline]

    def get_prepopulated_fields(self, request, obj=None):
        # وقتی خبر قفل است فرم خالی می‌شود؛ ارجاعِ slug باید برداشته شود
        if staff_role(request.user) == 'reporter' and obj \
                and obj.status in ('review', 'published'):
            return {}
        return {'slug': ('title_en',)}

    def get_readonly_fields(self, request, obj=None):
        role = staff_role(request.user)
        if role == 'editor':
            return ('views', 'submitted_at', 'reviewed_at')
        if role == 'reporter':
            # خبرِ در انتظار تأیید یا منتشرشده → فقط دیدن، نه ویرایش
            if obj and obj.status in ('review', 'published'):
                fields = set()
                for name, opts in self.get_fieldsets(request, obj):
                    fields.update(opts['fields'])
                return tuple(fields)
            return ()
        return ('views',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'author' and staff_role(request.user) == 'editor':
            kwargs['queryset'] = User.objects.filter(is_staff=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    # --- سطح دسترسی --------------------------------------------
    def has_add_permission(self, request):
        return staff_role(request.user) in ('reporter', 'editor')

    def has_change_permission(self, request, obj=None):
        role = staff_role(request.user)
        if role == 'editor':
            return True
        if role == 'reporter':
            return obj is None or obj.author_id == request.user.id
        return False

    def has_view_permission(self, request, obj=None):
        role = staff_role(request.user)
        if role == 'editor':
            return True
        if role == 'reporter':
            return obj is None or obj.author_id == request.user.id
        return False

    def has_delete_permission(self, request, obj=None):
        return staff_role(request.user) == 'editor'

    # --- ذخیره --------------------------------------------------
    def save_model(self, request, obj, form, change):
        role = staff_role(request.user)
        if role == 'reporter':
            obj.author = request.user
            if not change:
                obj.status = 'draft'
                if obj.published_at is None:
                    obj.published_at = timezone.now()
        elif not change and not obj.author_id:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    # --- دکمه‌های گردش‌کار در صفحهٔ ویرایش ---------------------
    def _apply_workflow(self, request, obj):
        """دکمه‌ای که فرم با آن ارسال شده را اجرا می‌کند (بعد از ذخیرهٔ عادی فرم)."""
        role = staff_role(request.user)
        if role == 'reporter' and '_submit_review' in request.POST \
                and obj.status in ('draft', 'rejected'):
            obj.submit_for_review()
            self.message_user(request,
                              f'«{obj.title_fa}» برای تأیید به مدیریت ارسال شد.',
                              messages.SUCCESS)
        elif role == 'editor' and '_publish' in request.POST and obj.status != 'published':
            obj.publish()
            self.message_user(request,
                              f'«{obj.title_fa}» در سایت منتشر شد.',
                              messages.SUCCESS)
        elif role == 'editor' and '_reject' in request.POST and obj.status != 'rejected':
            obj.reject()  # یادداشت از خودِ فرم ذخیره شده است
            self.message_user(request,
                              f'«{obj.title_fa}» همراه یادداشت به گزارشگر برگشت داده شد.',
                              messages.WARNING)
        elif role == 'editor' and '_unpublish' in request.POST and obj.status == 'published':
            obj.unpublish()
            self.message_user(request,
                              f'«{obj.title_fa}» از انتشار خارج شد و پیش‌نویس شد.',
                              messages.WARNING)

    def response_add(self, request, obj, post_url_continue=None):
        self._apply_workflow(request, obj)
        return super().response_add(request, obj, post_url_continue)

    def response_change(self, request, obj):
        self._apply_workflow(request, obj)
        return super().response_change(request, obj)

    # --- پرچم‌های قالب دکمه‌ها و بنر وضعیت --------------------
    def render_change_form(self, request, context, add=False, change=False,
                           form_url='', obj=None):
        role = staff_role(request.user)
        obj = obj if obj is not None else context.get('original')
        context['pp_role'] = role
        context['pp_can_submit'] = bool(
            role == 'reporter' and (obj is None or obj.status in ('draft', 'rejected')))
        context['pp_can_publish'] = bool(
            role == 'editor' and obj and obj.status in ('review', 'draft', 'rejected'))
        context['pp_can_reject'] = bool(
            role == 'editor' and obj and obj.status == 'review')
        context['pp_can_unpublish'] = bool(
            role == 'editor' and obj and obj.status == 'published')
        locked = bool(role == 'reporter' and obj
                      and obj.status in ('review', 'published'))
        context['pp_locked'] = locked
        context['pp_submitted_fa'] = short_jalali(obj.submitted_at) if obj and obj.submitted_at else ''
        context['pp_reviewed_fa'] = short_jalali(obj.reviewed_at) if obj and obj.reviewed_at else ''
        return super().render_change_form(request, context, add, change, form_url, obj)

    # --- اقدام‌های جمعی ---------------------------------------
    def get_actions(self, request):
        actions = super().get_actions(request)
        role = staff_role(request.user)
        if role == 'reporter':
            return {name: fn for name, fn in actions.items() if name == 'send_for_review'}
        if role != 'editor':
            return {}
        return actions

    @admin.action(description='ارسال خبرهای انتخاب‌شده برای تأیید به مدیریت')
    def send_for_review(self, request, queryset):
        n = (queryset.filter(author=request.user, status__in=('draft', 'rejected'))
             .update(status='review', submitted_at=timezone.now(), review_note=''))
        self.message_user(request, f'{fa_num(n)} خبر برای تأیید ارسال شد.',
                          messages.SUCCESS)

    @admin.action(description='انتشار خبرهای انتخاب‌شده (نمایش روی سایت)')
    def make_published(self, request, queryset):
        n = queryset.exclude(status='published').update(
            status='published', reviewed_at=timezone.now(), published_at=timezone.now())
        self.message_user(request, f'{fa_num(n)} خبر منتشر شد.', messages.SUCCESS)

    @admin.action(description='برگرداندن خبرهای انتخاب‌شده به پیش‌نویس')
    def return_to_draft(self, request, queryset):
        n = queryset.exclude(status='draft').update(
            status='draft', reviewed_at=timezone.now())
        self.message_user(request, f'{fa_num(n)} خبر پیش‌نویس شد.', messages.WARNING)

    # --- ستون‌های فهرست ---------------------------------------
    @admin.display(description='عنوان', ordering='title_fa')
    def pp_title(self, obj):
        return format_html('<b>{}</b>', obj.title_fa)

    @admin.display(description='وضعیت', ordering='status')
    def pp_status(self, obj):
        return format_html('<span class="pp-status {}">{}</span>',
                           obj.status, obj.get_status_display())

    @admin.display(description='نویسنده', ordering='author')
    def pp_author(self, obj):
        if not obj.author:
            return '—'
        name = obj.author.first_name or obj.author.username
        return format_html('<span dir="auto">{}</span>', name)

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


# ------------------------------------------------------------------
# کارکنان تحریریه — کاربرها و نقش‌ها (فقط ابرکاربر)
# ------------------------------------------------------------------
class StaffProfileInline(admin.StackedInline):
    model = StaffProfile
    verbose_name = 'نقش کارمند'
    verbose_name_plural = 'نقش کارمند (سطح دسترسی تحریریه)'
    extra = 0
    max_num = 1


@admin.register(StaffProfile, site=admin_site)
class StaffProfileAdmin(admin.ModelAdmin):
    """فهرست نقش کارکنان — فقط ابرکاربر."""
    list_display = ('pp_username', 'pp_full_name', 'pp_role', 'pp_since')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__first_name')

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    @admin.display(description='نام کاربری', ordering='user__username')
    def pp_username(self, obj):
        return format_html('<span dir="ltr">{}</span>', obj.user.username)

    @admin.display(description='نام', ordering='user__first_name')
    def pp_full_name(self, obj):
        return obj.user.first_name or '—'

    @admin.display(description='نقش', ordering='role')
    def pp_role(self, obj):
        return format_html('<span class="pp-status {}">{}</span>',
                           'published' if obj.role == 'editor' else 'review',
                           obj.get_role_display())

    @admin.display(description='تاریخ ثبت', ordering='user__date_joined')
    def pp_since(self, obj):
        return short_jalali(obj.user.date_joined)


@admin.register(User, site=admin_site)
class PamirUserAdmin(DjangoUserAdmin):
    """مدیریت کارکنان — فقط ابرکاربر اجازهٔ ورود به این بخش را دارد."""
    list_display = ('username', 'pp_full_name', 'pp_role', 'pp_email',
                    'is_active', 'is_staff', 'is_superuser')
    inlines = (StaffProfileInline,)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    @admin.display(description='نام')
    def pp_full_name(self, obj):
        return obj.first_name or '—'

    @admin.display(description='نقش')
    def pp_role(self, obj):
        try:
            role = obj.staff_profile.role
        except Exception:
            return '—'
        label = dict(StaffProfile.ROLES).get(role, '—')
        return format_html('<span class="pp-status {}">{}</span>',
                           'published' if role == 'editor' else 'review', label)

    @admin.display(description='ایمیل')
    def pp_email(self, obj):
        return obj.email or '—'
