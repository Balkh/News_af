from django.conf import settings
from django.urls import path, re_path, include
from django.views.static import serve as media_serve

from news import views
from news.admin import admin_site

urlpatterns = [
    path('admin/', admin_site.urls),
    path('', views.home, kwargs={'lang': 'fa'}),
    path('<str:lang>/', include('news.urls')),
]

# سرو فایل‌های آپلودی (صوت پادکست، تصاویر گالری) — مستقل از DEBUG تا با
# DEBUG=False هم پخش‌کنندهٔ پادکست کار کند؛ django.views.static.serve خودش
# جلوگیری از directory traversal را انجام می‌دهد.
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', media_serve, {'document_root': settings.MEDIA_ROOT}),
]
