from datetime import date
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from articles.forms import ArticleAdminForm
from articles.models import (
    Article,
    get_default_article_date,
    normalize_article_date_str,
    parse_article_date,
)

User = get_user_model()


class ArticleDateUtilsTests(TestCase):
    def test_default_article_date_matches_local_today(self):
        expected = timezone.localdate().strftime("%d.%m.%Y")
        self.assertEqual(get_default_article_date(), expected)
        self.assertNotEqual(get_default_article_date(), "24.07.2025")

    def test_parse_article_date_supports_multiple_formats(self):
        self.assertEqual(parse_article_date("09.12.2026"), date(2026, 12, 9))
        self.assertEqual(parse_article_date("2026-12-09"), date(2026, 12, 9))
        self.assertEqual(parse_article_date("9.12.2026"), date(2026, 12, 9))
        self.assertEqual(parse_article_date("09/12/2026"), date(2026, 12, 9))
        self.assertEqual(parse_article_date(date(2026, 11, 21)), date(2026, 11, 21))
        self.assertIsNone(parse_article_date(""))
        self.assertIsNone(parse_article_date("не дата"))

    def test_normalize_article_date_str(self):
        today_str = timezone.localdate().strftime("%d.%m.%Y")
        self.assertEqual(normalize_article_date_str(""), today_str)
        self.assertEqual(normalize_article_date_str("   "), today_str)
        self.assertEqual(normalize_article_date_str("2026-12-05"), "05.12.2026")
        self.assertEqual(normalize_article_date_str("5.12.2026"), "05.12.2026")
        self.assertEqual(normalize_article_date_str("Июль 2025"), "Июль 2025")


@patch("main.indexnow.submit_urls_to_indexnow", return_value={})
class ArticleModelDateTests(TestCase):
    def test_article_gets_today_date_automatically_on_create(self, _mock_indexnow):
        today = timezone.localdate()
        article = Article.objects.create(
            title="Тестовая статья о сыре",
            slug="test-article-auto-date",
            snippet="Краткий анонс",
            content="<p>Текст статьи</p>",
        )
        self.assertEqual(article.date_str, today.strftime("%d.%m.%Y"))
        self.assertEqual(article.display_date, today.strftime("%d.%m.%Y"))
        self.assertEqual(article.date_iso, today.strftime("%Y-%m-%d"))
        self.assertEqual(article.published_date_obj, today)

    def test_article_autofills_blank_date_str_on_save(self, _mock_indexnow):
        today_str = timezone.localdate().strftime("%d.%m.%Y")
        article = Article.objects.create(
            title="Статья с пустой датой",
            slug="test-article-blank-date",
            date_str="",
            snippet="Анонс",
            content="<p>Контент</p>",
        )
        self.assertEqual(article.date_str, today_str)

    def test_article_normalizes_iso_date_on_save(self, _mock_indexnow):
        article = Article.objects.create(
            title="Статья с ISO датой",
            slug="test-article-iso-date",
            date_str="2026-11-29",
            snippet="Анонс",
            content="<p>Контент</p>",
        )
        self.assertEqual(article.date_str, "29.11.2026")
        self.assertEqual(article.date_iso, "2026-11-29")
        self.assertEqual(article.formatted_date, "29 ноября 2026")
        self.assertEqual(article.weekday_name, "Воскресенье")


@patch("main.indexnow.submit_urls_to_indexnow", return_value={})
class ArticleAdminDateTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username="admin_date_tester",
            email="admin@example.com",
            password="testpassword123",
        )
        self.client.force_login(self.admin_user)

    def test_admin_add_page_autofills_today_date_and_renders_picker(self, _mock_indexnow):
        today_iso = timezone.localdate().strftime("%Y-%m-%d")
        url = reverse("admin:articles_article_add")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")

        self.assertIn('type="date"', html)
        self.assertIn(f'value="{today_iso}"', html)
        self.assertNotIn('value="24.07.2025"', html)
        self.assertIn("sib-art-date-wrap", html)
        self.assertIn("sibArtDateSetPreset", html)
        # Проверяем, что TinyMCE для поля content не сломался
        self.assertIn("tinymce", html.lower())

    def test_admin_add_post_normalizes_iso_date_to_dd_mm_yyyy(self, _mock_indexnow):
        url = reverse("admin:articles_article_add")
        response = self.client.post(
            url,
            {
                "title": "Новая статья через админку",
                "slug": "new-admin-article-iso",
                "date_str": "2026-12-03",
                "snippet": "Краткий анонс новой статьи",
                "content": "<p>Полный текст статьи</p>",
                "views_count": 120,
                "order": 0,
                "is_published": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        article = Article.objects.get(slug="new-admin-article-iso")
        self.assertEqual(article.date_str, "03.12.2026")

    def test_admin_add_post_blank_date_autofills_today(self, _mock_indexnow):
        today_str = timezone.localdate().strftime("%d.%m.%Y")
        url = reverse("admin:articles_article_add")
        response = self.client.post(
            url,
            {
                "title": "Статья без ручной даты",
                "slug": "new-admin-article-blank-date",
                "date_str": "",
                "snippet": "Анонс",
                "content": "<p>Текст</p>",
                "views_count": 120,
                "order": 0,
                "is_published": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        article = Article.objects.get(slug="new-admin-article-blank-date")
        self.assertEqual(article.date_str, today_str)

    def test_admin_change_page_preserves_existing_article_date(self, _mock_indexnow):
        article = Article.objects.create(
            title="Архивная статья",
            slug="archived-article-date",
            date_str="21.11.2026",
            snippet="Анонс",
            content="<p>Текст</p>",
        )
        url = reverse("admin:articles_article_change", args=[article.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn('value="2026-11-21"', html)

    def test_admin_form_rejects_invalid_numeric_date(self, _mock_indexnow):
        form = ArticleAdminForm(
            data={
                "title": "Ошибка даты",
                "slug": "bad-date-article",
                "date_str": "99.99.2026",
                "snippet": "Анонс",
                "content": "<p>Текст</p>",
                "views_count": 10,
                "order": 0,
                "is_published": True,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("date_str", form.errors)

    def test_admin_changelist_and_bulk_action_set_today_date(self, _mock_indexnow):
        today_str = timezone.localdate().strftime("%d.%m.%Y")
        article = Article.objects.create(
            title="Старая статья",
            slug="old-article-for-action",
            date_str="24.07.2025",
            snippet="Анонс",
            content="<p>Текст</p>",
        )
        changelist_url = reverse("admin:articles_article_changelist")
        resp_get = self.client.get(changelist_url)
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, "24.07.2025")
        self.assertContains(resp_get, "24 июля 2025")

        resp_post = self.client.post(
            changelist_url,
            {
                "action": "set_today_date",
                "_selected_action": [str(article.pk)],
            },
        )
        self.assertEqual(resp_post.status_code, 302)
        article.refresh_from_db()
        self.assertEqual(article.date_str, today_str)

    def test_frontend_article_detail_and_sitemap_render_dates(self, _mock_indexnow):
        article = Article.objects.create(
            title="Статья для проверки витрины",
            slug="frontend-date-check",
            date_str="07.12.2026",
            snippet="Анонс витрины",
            content="<p>Контент витрины</p>",
            is_published=True,
        )
        detail_resp = self.client.get(reverse("main:article_detail", kwargs={"slug": article.slug}))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, "07.12.2026")
        self.assertContains(detail_resp, '"datePublished": "2026-12-07"')

        sitemap_resp = self.client.get("/sitemap/")
        self.assertEqual(sitemap_resp.status_code, 200)
        self.assertContains(sitemap_resp, "07.12.2026")
