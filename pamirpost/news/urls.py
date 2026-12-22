from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('latest/', views.archive, name='archive'),
    path('category/<slug:slug>/', views.category, name='category'),
    path('tag/<slug:slug>/', views.tag, name='tag'),
    path('article/<slug:slug>/', views.article, name='article'),
    path('article/<slug:slug>/comment/', views.comment_post, name='comment'),
    path('article/<slug:slug>/rate/', views.rate_post, name='rate'),
    path('search/', views.search, name='search'),
    path('newsletter/', views.newsletter_post, name='newsletter'),
    path('newsletter/form/', views.newsletter_form, name='newsletter_form'),
    path('newsletter/preview/', views.newsletter_preview, name='newsletter_preview'),
    path('newsletter/unsubscribe/<uuid:token>/', views.newsletter_unsubscribe, name='newsletter_unsubscribe'),
    path('donate/', views.donate, name='donate'),
    path('donate/give/', views.donate_post, name='donate_give'),
    path('donate/form/', views.donate_form, name='donate_form'),
    path('podcast/', views.podcast, name='podcast'),
    path('gallery/', views.gallery, name='gallery'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    path('contact/send/', views.contact_post, name='contact_post'),
    path('contact/form/', views.contact_form, name='contact_form'),
]
