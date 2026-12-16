from django.urls import path, include

from news import views
from news.admin import admin_site

urlpatterns = [
    path('admin/', admin_site.urls),
    path('', views.home, kwargs={'lang': 'fa'}),
    path('<str:lang>/', include('news.urls')),
]
