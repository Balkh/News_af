import uuid

from django.contrib.auth.models import Group
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import F
from django.utils import timezone


# ------------------------------------------------------------------
# گردش‌کار تحریریه — نقش‌ها و وضعیت‌ها
# ------------------------------------------------------------------
GROUP_REPORTERS = 'گزارشگران'
GROUP_EDITORS = 'سردبیران'


def staff_role(user):
    """نقش کارمند: None (مجاز نیست) / 'reporter' / 'editor'.

    ابرکاربر همیشه سردبیر است؛ بقیه از پروفایلِ StaffProfile خوانده می‌شود.
    """
    if not getattr(user, 'is_authenticated', False) or not getattr(user, 'is_staff', False):
        return None
    if user.is_superuser:
        return 'editor'
    try:
        return user.staff_profile.role
    except AttributeError:  # کارمند بدون پروفایل — تا وقتی نقش ندارد، دسترسی ندارد
        return None


class Category(models.Model):
    slug = models.SlugField('شناسه (اسلاگ)', unique=True, max_length=80)
    name_fa = models.CharField('نام فارسی', max_length=80)
    name_en = models.CharField('نام انگلیسی', max_length=80)
    color = models.CharField('رنگ', max_length=16, help_text='کد رنگ، مثل #2A3D9B')
    blurb_fa = models.CharField('توضیح کوتاه فارسی', max_length=200, blank=True)
    blurb_en = models.CharField('توضیح کوتاه انگلیسی', max_length=200, blank=True)
    order = models.PositiveSmallIntegerField('ترتیب نمایش', default=0)

    class Meta:
        ordering = ['order']
        verbose_name = 'دسته‌بندی'
        verbose_name_plural = 'دسته‌بندی‌ها'

    def __str__(self):
        return f'{self.name_fa} ({self.slug})'


class Tag(models.Model):
    slug = models.SlugField('شناسه (اسلاگ)', unique=True, max_length=80)
    name_fa = models.CharField('نام فارسی', max_length=80)
    name_en = models.CharField('نام انگلیسی', max_length=80)

    class Meta:
        ordering = ['name_en']
        verbose_name = 'برچسب'
        verbose_name_plural = 'برچسب‌ها'

    def __str__(self):
        return self.name_fa


class Article(models.Model):
    PATTERNS = [
        ('mountains', 'کوه‌های پامیر'), ('stars', 'ستاره‌ها'), ('waves', 'موج‌ها'),
        ('sun', 'خورشید'), ('city', 'شهر'), ('mosaic', 'کاشی‌کاری'),
    ]

    STATUS = [
        ('draft', 'پیش‌نویس'),
        ('review', 'در انتظار تأیید'),
        ('rejected', 'برگشت‌خورده'),
        ('published', 'منتشرشده'),
    ]

    slug = models.SlugField('شناسه (اسلاگ)', unique=True, max_length=120)
    category = models.ForeignKey(Category, verbose_name='دسته‌بندی',
                                 on_delete=models.PROTECT, related_name='articles')
    tags = models.ManyToManyField(Tag, verbose_name='برچسب‌ها',
                                  blank=True, related_name='articles')

    title_fa = models.CharField('عنوان فارسی', max_length=250)
    title_en = models.CharField('عنوان انگلیسی', max_length=250)
    excerpt_fa = models.TextField('لید فارسی', help_text='خلاصهٔ دو-سه خطی که روی کارت‌ها نشان داده می‌شود')
    excerpt_en = models.TextField('لید انگلیسی')
    body_fa = models.TextField('متن کامل فارسی', help_text='پاراگراف‌ها را با یک خط خالی جدا کنید')
    body_en = models.TextField('متن کامل انگلیسی', help_text='پاراگراف‌ها را با یک خط خالی جدا کنید')

    author = models.ForeignKey('auth.User', verbose_name='نویسندهٔ داخلی',
                               on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='authored_articles',
                               help_text='کارمندی که این خبر را نوشته است')
    author_fa = models.CharField('نام نویسنده (فارسی)', max_length=100)
    author_en = models.CharField('نام نویسنده (انگلیسی)', max_length=100)

    status = models.CharField('وضعیت', max_length=12, choices=STATUS,
                              default='draft', db_index=True,
                              help_text='فقط خبرهای «منتشرشده» در سایت دیده می‌شوند')
    submitted_at = models.DateTimeField('زمان ارسال برای تأیید', null=True, blank=True)
    reviewed_at = models.DateTimeField('آخرین بررسی سردبیر', null=True, blank=True)
    review_note = models.TextField('یادداشت سردبیر', blank=True,
                                   help_text='در صورت برگشت خبر، برای گزارشگر نمایش داده می‌شود')

    pattern = models.CharField('الگوی جلد', max_length=16, choices=PATTERNS, default='mosaic')
    cover_from = models.CharField('رنگ شروع جلد', max_length=16, default='#2A3D9B')
    cover_to = models.CharField('رنگ پایان جلد', max_length=16, default='#F0C46C')
    cover_seed = models.PositiveSmallIntegerField('بذر طرح جلد', default=1,
                                                  help_text='عدد را عوض کنید تا طرح جلد تغییر کند')

    published_at = models.DateTimeField('زمان انتشار')
    minutes = models.PositiveSmallIntegerField('مدت مطالعه (دقیقه)', default=4)
    views = models.PositiveIntegerField('بازدید', default=0)
    breaking = models.BooleanField('خبر فوری', default=False)
    featured = models.BooleanField('در اسلایدر صفحهٔ اصلی', default=False)

    class Meta:
        ordering = ['-published_at']
        verbose_name = 'خبر'
        verbose_name_plural = 'خبرها'
        permissions = [
            ('publish_article', 'می‌تواند خبر را منتشر کند'),
        ]

    def __str__(self):
        return self.title_fa

    # --- گردش‌کار -------------------------------------------------
    def is_editable_by(self, user):
        """گزارشگر فقط خبرِ خودش و فقط وقتی در پیش‌نویس/برگشت‌خورده است."""
        role = staff_role(user)
        if role == 'editor':
            return True
        if role == 'reporter':
            return self.author_id == user.id and self.status in ('draft', 'rejected')
        return False

    def is_viewable_by(self, user):
        """دسترسی مشاهدهٔ صفحهٔ ادمین: سردبیر همه، گزارشگر فقط خودش."""
        role = staff_role(user)
        if role == 'editor':
            return True
        if role == 'reporter':
            return self.author_id == user.id
        return False

    def submit_for_review(self):
        self.status = 'review'
        self.submitted_at = timezone.now()
        self.review_note = ''
        self.save(update_fields=['status', 'submitted_at', 'review_note'])

    def publish(self):
        self.status = 'published'
        self.reviewed_at = timezone.now()
        self.published_at = timezone.now()
        self.save(update_fields=['status', 'reviewed_at', 'published_at'])

    def reject(self, note=''):
        self.status = 'rejected'
        self.reviewed_at = timezone.now()
        if note:
            self.review_note = note
        self.save(update_fields=['status', 'reviewed_at', 'review_note'])

    def unpublish(self):
        self.status = 'draft'
        self.reviewed_at = timezone.now()
        self.save(update_fields=['status', 'reviewed_at'])

    def body_fa_list(self):
        return [p.strip() for p in self.body_fa.split('\n\n') if p.strip()]

    def body_en_list(self):
        return [p.strip() for p in self.body_en.split('\n\n') if p.strip()]


class Comment(models.Model):
    article = models.ForeignKey(Article, verbose_name='خبر',
                                on_delete=models.CASCADE, related_name='comments')
    name = models.CharField('نام فرستنده', max_length=80)
    email = models.EmailField('ایمیل (اختیاری)', blank=True)
    body = models.TextField('متن نظر')
    approved = models.BooleanField('تأییدشده (قابل نمایش)', default=True)
    created_at = models.DateTimeField('تاریخ ثبت', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'نظر'
        verbose_name_plural = 'نظرها'

    def __str__(self):
        return f'{self.name} on {self.article.slug}'


class Rating(models.Model):
    article = models.ForeignKey(Article, verbose_name='خبر',
                                on_delete=models.CASCADE, related_name='ratings')
    stars = models.PositiveSmallIntegerField('ستاره‌ها')
    session_key = models.CharField('شناسهٔ نشست بازدیدکننده', max_length=64)
    created_at = models.DateTimeField('تاریخ', auto_now_add=True)

    class Meta:
        unique_together = ['article', 'session_key']
        verbose_name = 'امتیاز'
        verbose_name_plural = 'امتیازها'

    def __str__(self):
        return f'{self.stars}★ {self.article.slug}'


class Subscriber(models.Model):
    email = models.EmailField('ایمیل', unique=True)
    lang = models.CharField('زبان خبرنامه', max_length=2, default='fa')
    token = models.UUIDField('کلید لغو اشتراک', default=uuid.uuid4, editable=False, unique=True)
    active = models.BooleanField('اشتراک فعال', default=True)
    created_at = models.DateTimeField('تاریخ عضویت', auto_now_add=True)

    class Meta:
        verbose_name = 'مشترک خبرنامه'
        verbose_name_plural = 'مشترکان خبرنامه'

    def __str__(self):
        return self.email


class Donation(models.Model):
    name = models.CharField('نام حامی', max_length=100, blank=True)
    email = models.EmailField('ایمیل', blank=True)
    amount = models.DecimalField('مبلغ (افغانی)', max_digits=10, decimal_places=2)
    message = models.TextField('پیام', blank=True)
    anonymous = models.BooleanField('نمایش ناشناس', default=False)
    created_at = models.DateTimeField('تاریخ', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'حمایت مالی'
        verbose_name_plural = 'حمایت‌های مالی'

    def __str__(self):
        return f'{self.amount} AFN by {self.name or "anonymous"}'


class DailyMetric(models.Model):
    """بازدیدِ هر روز سایت — مبنای نمودار روند بازدید در داشبورد."""
    date = models.DateField('تاریخ', unique=True)
    views = models.PositiveIntegerField('بازدید', default=0)

    class Meta:
        ordering = ['date']
        verbose_name = 'آمار روزانهٔ بازدید'
        verbose_name_plural = 'آمارهای روزانهٔ بازدید'

    def __str__(self):
        return f'{self.date}: {self.views} views'

    @classmethod
    def track(cls):
        today = timezone.localdate()
        cls.objects.get_or_create(date=today)
        cls.objects.filter(date=today).update(views=F('views') + 1)


class Podcast(models.Model):
    """قسمت‌های پادکست پامیر پست — صدا از آپلود ادمین یا فایل نمونهٔ seed."""
    slug = models.SlugField('شناسه (اسلاگ)', unique=True, max_length=120)
    number = models.PositiveSmallIntegerField('شمارهٔ قسمت', default=1)
    title_fa = models.CharField('عنوان فارسی', max_length=250)
    title_en = models.CharField('عنوان انگلیسی', max_length=250)
    excerpt_fa = models.TextField('لید فارسی', help_text='دو-سه خط دربارهٔ محتوای این قسمت')
    excerpt_en = models.TextField('لید انگلیسی')
    audio = models.FileField(
        'فایل صوتی', upload_to='podcast/', blank=True,
        validators=[FileExtensionValidator(
            allowed_extensions=['mp3', 'm4a', 'wav', 'ogg', 'mpeg'],
            message='فقط فایل‌های صوتی MP3، M4A، WAV یا OGG مجاز هستند.')],
        help_text='فایل MP3/M4A؛ خالی بودن یعنی پخش‌کنندهٔ در انتظار صدا')
    duration = models.PositiveSmallIntegerField('مدت (دقیقه)', default=10)
    host_fa = models.CharField('گویندهٔ فارسی', max_length=100, blank=True)
    host_en = models.CharField('گویندهٔ انگلیسی', max_length=100, blank=True)
    published_at = models.DateTimeField('زمان انتشار')

    class Meta:
        ordering = ['-published_at']
        verbose_name = 'قسمت پادکست'
        verbose_name_plural = 'پادکست'

    def __str__(self):
        return f'#{self.number} {self.title_fa}'


class GalleryPhoto(models.Model):
    """تصویرهای گالری پامیر پست — از ادمین آپلود می‌شوند."""
    image = models.ImageField('تصویر', upload_to='gallery/')
    title_fa = models.CharField('عنوان فارسی', max_length=150)
    title_en = models.CharField('عنوان انگلیسی', max_length=150)
    caption_fa = models.TextField('توضیح فارسی', blank=True, help_text='زیرنویس تصویر (اختیاری)')
    caption_en = models.TextField('توضیح انگلیسی', blank=True)
    order = models.PositiveSmallIntegerField('ترتیب نمایش', default=0)
    published_at = models.DateTimeField('زمان انتشار')

    class Meta:
        ordering = ['order', '-published_at']
        verbose_name = 'تصویر گالری'
        verbose_name_plural = 'گالری تصاویر'

    def __str__(self):
        return self.title_fa


class StaffProfile(models.Model):
    """نقش کارکنان تحریریه — سطح دسترسی به پنل مدیریت.

    گزارشگر: فقط خبرهای خودش را می‌نویسد و برای تأیید می‌فرستد.
    سردبیر: همهٔ خبرها را می‌بیند، ویرایش می‌کند، منتشر یا حذف می‌کند.
    """
    ROLE_REPORTER = 'reporter'
    ROLE_EDITOR = 'editor'
    ROLES = [
        ('reporter', 'گزارشگر'),
        ('editor', 'سردبیر'),
    ]

    user = models.OneToOneField('auth.User', verbose_name='کاربر',
                                on_delete=models.CASCADE, related_name='staff_profile')
    role = models.CharField('نقش', max_length=10, choices=ROLES, default='reporter')

    class Meta:
        verbose_name = 'نقش کارمند'
        verbose_name_plural = 'نقش کارکنان'

    def __str__(self):
        return f'{self.user.username} — {self.get_role_display()}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.sync_group()

    def sync_group(self):
        """مجموعهٔ دسترسی‌های هر نقش، همیشه از گروه جنگو پیروی می‌کند."""
        target, _ = Group.objects.get_or_create(name=GROUP_REPORTERS if self.role == 'reporter' else GROUP_EDITORS)
        other = Group.objects.filter(name__in=[GROUP_REPORTERS, GROUP_EDITORS]).exclude(pk=target.pk)
        self.user.groups.remove(*other)
        self.user.groups.add(target)


class ContactMessage(models.Model):
    """پیام‌های دریافتی از فرم «تماس با ما»."""
    name = models.CharField('نام فرستنده', max_length=100)
    email = models.EmailField('ایمیل')
    subject = models.CharField('موضوع', max_length=150)
    body = models.TextField('متن پیام')
    is_read = models.BooleanField('خوانده‌شده', default=False)
    created_at = models.DateTimeField('تاریخ دریافت', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'پیام تماس'
        verbose_name_plural = 'پیام‌های تماس با ما'

    def __str__(self):
        return f'{self.name}: {self.subject}'
