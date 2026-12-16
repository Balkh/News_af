"""ساخت/به‌روزرسانی کارمند تحریریه پامیر پست.

مثال‌ها:
    python manage.py create_staff farid --role reporter --password S3cret! --name "فرید احمدی"
    python manage.py create_staff nazanin --role editor --password S3cret! --name "نازنین کریمی"

گزارشگر فقط خبرهای خودش را می‌نویسد و برای تأیید می‌فرستد؛
سردبیر همهٔ خبرها را ویرایش، منتشر یا حذف می‌کند.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from news.models import StaffProfile, staff_role


class Command(BaseCommand):
    help = 'ساخت یا به‌روزرسانی کارمند تحریریه با نقش گزارشگر/سردبیر'

    def add_arguments(self, parser):
        parser.add_argument('username', help='نام کاربری')
        parser.add_argument('--role', choices=['reporter', 'editor'],
                            default='reporter', help='نقش: reporter یا editor')
        parser.add_argument('--password', help='گذرواژه (اجباری برای کاربر جدید)')
        parser.add_argument('--name', default='', help='نام کامل فارسی')
        parser.add_argument('--email', default='')

    def handle(self, *args, **opts):
        U = get_user_model()
        user, created = U.objects.get_or_create(
            username=opts['username'],
            defaults={'email': opts['email']},
        )
        if created and not opts['password']:
            raise CommandError('برای کاربر جدید باید --password بدهید.')
        if opts['password']:
            user.set_password(opts['password'])
        if opts['email']:
            user.email = opts['email']
        if opts['name']:
            user.first_name = opts['name']
        user.is_staff = True
        user.is_active = True
        user.is_superuser = False
        user.save()

        prof, _ = StaffProfile.objects.get_or_create(
            user=user, defaults={'role': opts['role']})
        if prof.role != opts['role']:
            prof.role = opts['role']
            prof.save()  # ذخیره، خودش گروه دسترسی را هم‌گام می‌کند

        self.stdout.write(self.style.SUCCESS(
            f"{opts['username']} → {prof.get_role_display()} "
            f"({'ساخته شد' if created else 'به‌روزرسانی شد'}) — نقش فعال: {staff_role(user)}"
        ))
