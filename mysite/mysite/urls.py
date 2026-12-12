"""
URL configuration for mysite project.
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static

from main.views import tinymce_image_upload
from main import error_views
from main.seo_views import (
    robots_txt_view,
    sitemap_xml_view,
    sitemap_html_view,
    yandex_yml_view,
    favicon_view,
    yandex_verification_view,
    google_verification_view,
    indexnow_key_view,
)
from main.feeds import LatestEntriesFeed, NewsFeed, ArticlesFeed

urlpatterns = [
    path('favicon.ico', favicon_view, name='favicon'),
    path('robots.txt', robots_txt_view, name='robots_txt'),
    path('sitemap.xml', sitemap_xml_view, name='sitemap_xml'),
    path('sitemap/', sitemap_html_view, name='sitemap_html'),
    path('yml.xml', yandex_yml_view, name='yandex_yml'),
    path('export/yml.xml', yandex_yml_view, name='yandex_yml_export'),
    re_path(r'^(?P<key>[0-9a-fA-F]{16,64})\.txt$', indexnow_key_view, name='indexnow_key_file'),
    path('rss/', LatestEntriesFeed(), name='rss_feed'),
    path('feed/', LatestEntriesFeed(), name='feed_alias'),
    path('rss/news/', NewsFeed(), name='news_rss_feed'),
    path('rss/articles/', ArticlesFeed(), name='articles_rss_feed'),
    path('yandex_2481be1b37f5b18c.html', yandex_verification_view, name='yandex_verification_file'),
    re_path(r'^(?P<filename>yandex_[a-zA-Z0-9]+\.html)$', yandex_verification_view, name='yandex_verification_any'),
    path('google70ba8bfb8c55d9f9.html', google_verification_view, name='google_verification_file'),
    re_path(r'^(?P<filename>google[a-zA-Z0-9]+\.html)$', google_verification_view, name='google_verification_any'),
    path('admin/', admin.site.urls),
    path('tinymce/', include('tinymce.urls')),
    path('admin-tinymce-upload/', tinymce_image_upload, name='tinymce_image_upload'),
    path('shop/', include('shop.urls')),
    path('accounts/', include('accounts.urls')),
    path('news/', include('news.urls')),
    # Страницы ошибок (прямые маршруты для проверки и веб-сервера)
    path('errors/403/', error_views.error_403, name='error_403'),
    path('errors/404/', error_views.error_404, name='error_404'),
    path('errors/500/', error_views.error_500, name='error_500'),
    path('errors/502/', error_views.error_502, name='error_502'),
    path('errors/503/', error_views.error_503, name='error_503'),
    path('', include('main.urls')),
]

handler403 = "main.error_views.error_403"
handler404 = "main.error_views.error_404"
handler500 = "main.error_views.error_500"

from django.contrib.staticfiles.urls import staticfiles_urlpatterns

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
    if hasattr(settings, 'MEDIA_ROOT'):
        urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
