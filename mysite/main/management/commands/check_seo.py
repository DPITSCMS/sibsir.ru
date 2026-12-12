"""
Django management-команда для комплексного SEO-аудита сайта
под требования поисковых систем Яндекс и Google.
"""
from django.core.management.base import BaseCommand
from django.test import Client
from main.models import SiteSettings, Page
from shop.models import Category, Product
from articles.models import Article
from news.models import News


class Command(BaseCommand):
    help = "Проверяет готовность сайта к индексации в Яндекс и Google (robots.txt, sitemap.xml, yml.xml, метатеги)"

    def handle(self, *args, **options):
        settings = SiteSettings.get_solo()
        self.stdout.write(self.style.MIGRATE_HEADING("=== SEO-аудит sibsir.ru (Яндекс + Google) ==="))

        # 1. Настройки индексации
        if settings.is_indexing_enabled:
            self.stdout.write(self.style.SUCCESS("[OK] Индексация включена (is_indexing_enabled=True)"))
        else:
            self.stdout.write(self.style.ERROR("[FAIL] Индексация ОТКЛЮЧЕНА в SiteSettings!"))

        self.stdout.write(f"  Базовый URL: {settings.site_base_url or '(не задан)'}")
        self.stdout.write(f"  Яндекс.Вебмастер код: {'задан' if settings.yandex_verification_code else 'не задан (используется файл)'}")
        self.stdout.write(f"  Google Search Console код: {'задан' if settings.google_verification_code else 'не задан (используется файл)'}")
        self.stdout.write(f"  Яндекс.Метрика ID: {settings.yandex_metrika_id or '(не задан)'}")
        self.stdout.write(f"  IndexNow auto-submit: {settings.indexnow_auto_submit}")

        # 2. Проверка служебных эндпоинтов
        client = Client()
        for url in ("/robots.txt", "/sitemap.xml", "/yml.xml", "/rss/", "/"):
            resp = client.get(url, HTTP_HOST="sibsir.ru")
            status_ok = resp.status_code == 200
            style = self.style.SUCCESS if status_ok else self.style.ERROR
            self.stdout.write(style(f"  GET {url} -> HTTP {resp.status_code}"))

        # 3. Проверка заполненности мета-тегов
        products_no_meta = Product.objects.filter(is_active=True, meta_description="").count()
        articles_no_meta = Article.objects.filter(is_published=True, meta_description="").count()
        news_no_meta = News.objects.filter(is_published=True, meta_description="").count()
        pages_no_meta = Page.objects.filter(is_published=True, meta_description="").count()

        self.stdout.write(self.style.MIGRATE_HEADING("\n--- Заполненность meta_description (автогенерация работает, но ручные предпочтительнее) ---"))
        self.stdout.write(f"  Активных товаров без ручного meta_description: {products_no_meta}")
        self.stdout.write(f"  Опубликованных статей без ручного meta_description: {articles_no_meta}")
        self.stdout.write(f"  Опубликованных новостей без ручного meta_description: {news_no_meta}")
        self.stdout.write(f"  Опубликованных страниц без ручного meta_description: {pages_no_meta}")

        self.stdout.write(self.style.SUCCESS("\nSEO-аудит завершен."))
