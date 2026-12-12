from django.test import TestCase, Client
from django.urls import reverse
from articles.models import Article
from shop.models import Category, Product
from main.models import SiteSettings, FooterStatBanner


class CatalogPaginationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.cat = Category.objects.create(name="Тестовые сыры", slug="test-cheese", is_active=True)
        # Create 20 products
        for i in range(1, 21):
            Product.objects.create(
                category=self.cat,
                title=f"Продукт {i}",
                slug=f"product-{i}",
                price_display=f"{100 * i} ₽",
                price_numeric=100 * i,
                is_active=True,
                order=i,
            )

    def test_catalog_page_1(self):
        res = self.client.get(reverse("main:catalog"), HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["page_size"], 9)
        self.assertEqual(res.context["current_page"], 1)
        self.assertEqual(res.context["total_pages"], 3)  # 20 items / 9 = 3 pages
        self.assertEqual(res.context["start_product_idx"], 1)
        self.assertEqual(res.context["end_product_idx"], 9)
        html = res.content.decode("utf-8")
        self.assertIn("catalogPaginationNav", html)
        self.assertIn("9 товаров на страницу", html)
        self.assertIn("goToPage", html)
        self.assertIn("ITEMS_PER_PAGE = 9", html)

    def test_catalog_page_2(self):
        res = self.client.get(reverse("main:catalog") + "?page=2", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["current_page"], 2)
        self.assertEqual(res.context["start_product_idx"], 10)
        self.assertEqual(res.context["end_product_idx"], 18)

    def test_catalog_page_3(self):
        res = self.client.get(reverse("main:catalog") + "?page=3", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context["current_page"], 3)
        self.assertEqual(res.context["start_product_idx"], 19)
        self.assertEqual(res.context["end_product_idx"], 20)

    def test_catalog_category_filtering(self):
        res_cat = self.client.get(reverse("main:catalog") + "?cat=test-cheese", HTTP_HOST="127.0.0.1")
        self.assertEqual(res_cat.status_code, 200)
        self.assertEqual(res_cat.context["selected_cat"], "test-cheese")

        res_category = self.client.get(reverse("main:catalog") + "?category=test-cheese", HTTP_HOST="127.0.0.1")
        self.assertEqual(res_category.status_code, 200)
        self.assertEqual(res_category.context["selected_cat"], "test-cheese")


class CoreSiteEndpointsTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_favicon_ico(self):
        res = self.client.get("/favicon.ico", HTTP_HOST="127.0.0.1")
        self.assertIn(res.status_code, [200, 302])

    def test_robots_txt(self):
        res = self.client.get("/robots.txt", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertIn("User-agent", res.content.decode("utf-8"))

    def test_sitemap_xml(self):
        res = self.client.get("/sitemap.xml", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertIn("urlset", res.content.decode("utf-8"))

    def test_google_verification_file(self):
        res = self.client.get("/google70ba8bfb8c55d9f9.html", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            res.content.decode("utf-8").strip(),
            "google-site-verification: google70ba8bfb8c55d9f9.html",
        )

    def test_google_verification_nonexistent_returns_404(self):
        res = self.client.get("/googlenonexistent123456.html", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 404)

    def test_yandex_verification_file(self):
        res = self.client.get("/yandex_2481be1b37f5b18c.html", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        self.assertIn("2481be1b37f5b18c", res.content.decode("utf-8"))

    def test_yandex_verification_nonexistent_returns_404(self):
        res = self.client.get("/yandex_nonexistent123456.html", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 404)


class FooterStatBannerTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_stat_banner_rendering_in_footer(self):
        # 1. Создаем активный баннер-информер с HTML кодом
        banner_code = FooterStatBanner.objects.create(
            name="Яндекс Метрика Информер",
            banner_type=FooterStatBanner.BANNER_TYPE_HTML,
            html_code='<a id="ym-informer" href="https://metrika.yandex.ru"><img src="https://informer.yandex.ru/informer" alt="Яндекс.Метрика" /></a>',
            order=1,
            is_active=True
        )

        # 2. Создаем активный графический баннер со ссылкой
        banner_img = FooterStatBanner.objects.create(
            name="LiveInternet",
            banner_type=FooterStatBanner.BANNER_TYPE_IMAGE,
            url="https://www.liveinternet.ru/click",
            alt_text="LiveInternet: число просмотров за 24 часа",
            order=2,
            is_active=True
        )

        # 3. Создаем неактивный баннер (не должен отображаться)
        banner_hidden = FooterStatBanner.objects.create(
            name="Скрытый баннер",
            banner_type=FooterStatBanner.BANNER_TYPE_HTML,
            html_code='<span id="hidden-counter">Hidden</span>',
            order=3,
            is_active=False
        )

        # Запрашиваем страницу сайта
        res = self.client.get(reverse("main:index"), HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        
        # Проверяем, что контекст-процессор передал список баннеров
        banners_in_context = res.context["footer_stat_banners"]
        self.assertEqual(len(banners_in_context), 2)
        self.assertIn(banner_code, banners_in_context)
        self.assertIn(banner_img, banners_in_context)
        self.assertNotIn(banner_hidden, banners_in_context)

        # Проверяем HTML-вывод в подвале
        content = res.content.decode("utf-8")
        self.assertIn('ym-informer', content)
        self.assertIn('https://www.liveinternet.ru/click', content)
        self.assertIn('LiveInternet: число просмотров за 24 часа', content)
        self.assertNotIn('hidden-counter', content)


class ArticlesPaginationTest(TestCase):
    def setUp(self):
        self.client = Client()
        for i in range(1, 21):
            Article.objects.create(
                title=f"Статья о сыре {i}" if i <= 11 else f"Материал производства {i}",
                slug=f"article-test-{i}",
                snippet=f"Краткое описание {i}",
                content=f"<p>Содержимое {i}</p>",
                is_published=True,
                order=i,
            )

    def test_articles_pagination_9_per_page(self):
        url = reverse("main:articles")

        res_p1 = self.client.get(url, HTTP_HOST="127.0.0.1")
        self.assertEqual(res_p1.status_code, 200)
        self.assertEqual(res_p1.context["total_count"], 20)
        self.assertEqual(len(res_p1.context["articles"]), 9)
        self.assertEqual(res_p1.context["page_obj"].number, 1)
        self.assertEqual(res_p1.context["page_obj"].paginator.num_pages, 3)
        html_p1 = res_p1.content.decode("utf-8")
        self.assertIn("9 статей на страницу", html_p1)
        self.assertIn("?page=2", html_p1)

        res_p2 = self.client.get(url, {"page": 2}, HTTP_HOST="127.0.0.1")
        self.assertEqual(res_p2.status_code, 200)
        self.assertEqual(len(res_p2.context["articles"]), 9)
        self.assertEqual(res_p2.context["page_obj"].number, 2)

        res_p3 = self.client.get(url, {"page": 3}, HTTP_HOST="127.0.0.1")
        self.assertEqual(res_p3.status_code, 200)
        self.assertEqual(len(res_p3.context["articles"]), 2)
        self.assertEqual(res_p3.context["page_obj"].number, 3)

        # Проверка сохранения поискового запроса в ссылках пагинации
        res_q = self.client.get(url, {"q": "сыре"}, HTTP_HOST="127.0.0.1")
        self.assertEqual(res_q.status_code, 200)
        self.assertEqual(res_q.context["total_count"], 11)
        self.assertEqual(len(res_q.context["articles"]), 9)
        self.assertIn("page=2", res_q.content.decode("utf-8"))
        self.assertIn("q=", res_q.content.decode("utf-8"))


class ImageUploadPathTest(TestCase):
    def test_build_image_upload_path_format(self):
        from datetime import datetime
        from django.utils import timezone
        from main.upload_paths import build_image_upload_path

        dt = timezone.make_aware(datetime(2026, 11, 27, 10, 30, 0))
        path = build_image_upload_path("products", "My Photo.PNG", now=dt)
        self.assertEqual(path, "products/2026/11/27/sibsir-ru_products_2026-11-27.png")

    def test_model_image_uploads_use_category_date_structure(self):
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from django.utils import timezone

        now = timezone.localtime(timezone.now())
        y, m, d = now.strftime("%Y"), now.strftime("%m"), now.strftime("%d")
        date_str = now.strftime("%Y-%m-%d")

        tiny_gif = (
            b"GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        )

        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                cat = Category.objects.create(name="Сыры", slug="cheeses-upload-test")
                prod = Product.objects.create(
                    category=cat,
                    title="Тестовый сыр",
                    slug="test-cheese-upload",
                    price_display="500 ₽",
                    price_numeric=500,
                    image=SimpleUploadedFile("cheese.gif", tiny_gif, content_type="image/gif"),
                )
                expected_prefix = f"products/{y}/{m}/{d}/sibsir-ru_products_{date_str}"
                self.assertTrue(prod.image.name.startswith(expected_prefix), prod.image.name)
                self.assertTrue(prod.image.name.endswith(".gif"), prod.image.name)

                article = Article.objects.create(
                    title="Тестовая статья",
                    slug="test-article-upload",
                    snippet="Анонс",
                    content="<p>Текст</p>",
                    image=SimpleUploadedFile("cover.gif", tiny_gif, content_type="image/gif"),
                )
                expected_art_prefix = f"articles/{y}/{m}/{d}/sibsir-ru_articles_{date_str}"
                self.assertTrue(article.image.name.startswith(expected_art_prefix), article.image.name)

    def test_tinymce_image_upload_format_and_collision_handling(self):
        import json
        import tempfile
        from django.contrib.auth import get_user_model
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings
        from django.utils import timezone

        now = timezone.localtime(timezone.now())
        y, m, d = now.strftime("%Y"), now.strftime("%m"), now.strftime("%d")
        date_str = now.strftime("%Y-%m-%d")

        User = get_user_model()
        staff = User.objects.create_user(username="staff_uploader", password="pw", is_staff=True)
        self.client.force_login(staff)

        tiny_gif = (
            b"GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        )

        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                res1 = self.client.post(
                    reverse("tinymce_image_upload"),
                    {"file": SimpleUploadedFile("first.gif", tiny_gif, content_type="image/gif")},
                    HTTP_HOST="127.0.0.1",
                )
                self.assertEqual(res1.status_code, 200)
                loc1 = json.loads(res1.content)["location"]
                self.assertIn(f"/media/editor_uploads/{y}/{m}/{d}/sibsir-ru_editor_uploads_{date_str}.gif", loc1)

                res2 = self.client.post(
                    reverse("tinymce_image_upload"),
                    {"file": SimpleUploadedFile("second.gif", tiny_gif, content_type="image/gif")},
                    HTTP_HOST="127.0.0.1",
                )
                self.assertEqual(res2.status_code, 200)
                loc2 = json.loads(res2.content)["location"]
                self.assertNotEqual(loc1, loc2)
                self.assertIn(f"/media/editor_uploads/{y}/{m}/{d}/sibsir-ru_editor_uploads_{date_str}_", loc2)
                self.assertTrue(loc2.endswith(".gif"))


class ErrorPagesAndRedirectsTest(TestCase):
    def setUp(self):
        self.client = Client()

    def test_custom_404_page_with_debug_false(self):
        from django.test import override_settings

        with override_settings(DEBUG=False):
            res = self.client.get("/non-existent-cheese-page-xyz/", HTTP_HOST="127.0.0.1")
            self.assertEqual(res.status_code, 404)
            html = res.content.decode("utf-8")
            self.assertIn("Такой страницы у нас нет", html)
            self.assertIn("noindex, nofollow", html)
            self.assertIn("errorRedirectBox", html)
            self.assertIn("error404SearchInput", html)

    def test_error_403_anonymous_and_authenticated(self):
        from django.contrib.auth import get_user_model

        # Гость — предлагаем войти в аккаунт
        res_anon = self.client.get("/errors/403/", HTTP_HOST="127.0.0.1")
        self.assertEqual(res_anon.status_code, 403)
        html_anon = res_anon.content.decode("utf-8")
        self.assertIn("Войти в аккаунт", html_anon)
        self.assertIn("noindex, nofollow", html_anon)
        self.assertIn("errorRedirectBox", html_anon)

        # Авторизованный пользователь — предлагаем сменить профиль
        User = get_user_model()
        user = User.objects.create_user(username="regular_client", password="pw")
        self.client.force_login(user)
        res_auth = self.client.get("/errors/403/", HTTP_HOST="127.0.0.1")
        self.assertEqual(res_auth.status_code, 403)
        html_auth = res_auth.content.decode("utf-8")
        self.assertIn("Переключиться на другой профиль", html_auth)
        self.assertIn("regular_client", html_auth)

    def test_server_error_pages_500_502_503(self):
        for code, expected_phrase in [
            (500, "Мы уже знаем о сбое и чиним сайт"),
            (502, "Сайт на минуту перезапускается"),
            (503, "Проводим короткие технические работы"),
        ]:
            res = self.client.get(f"/errors/{code}/", HTTP_HOST="127.0.0.1")
            self.assertEqual(res.status_code, code)
            html = res.content.decode("utf-8")
            self.assertIn(expected_phrase, html)
            self.assertIn("8 (3812) 43-35-36", html)
            self.assertIn("sibs@list.ru", html)
            self.assertIn("errorRedirectBox", html)
            if code == 503:
                self.assertEqual(res.headers.get("Retry-After"), "300")

            # Предпросмотр возвращает 200 OK
            res_preview = self.client.get(f"/errors/{code}/?preview=1", HTTP_HOST="127.0.0.1")
            self.assertEqual(res_preview.status_code, 200)

    def test_url_redirect_middleware(self):
        cases = [
            ("/index.html", "/"),
            ("/home/", "/"),
            ("/shop/", "/catalog/"),
            ("/katalog/?utm_source=test", "/catalog/?utm_source=test"),
            ("/contact/", "/contacts/"),
            ("/login/", "/accounts/login/"),
            ("/profile/", "/accounts/profile/"),
        ]
        for source, expected_target in cases:
            res = self.client.get(source, HTTP_HOST="127.0.0.1")
            self.assertEqual(res.status_code, 301, f"Expected 301 for {source}")
            self.assertEqual(res.headers["Location"], expected_target)

    def test_logout_safe_next_redirect(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        user = User.objects.create_user(username="switch_user", password="pw")
        self.client.force_login(user)

        # Безопасный локальный next
        res = self.client.get("/accounts/logout/?next=/accounts/login/", HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.headers["Location"], "/accounts/login/")

        # Внешний опасный next отклоняется -> редирект на главную
        self.client.force_login(user)
        res_evil = self.client.get("/accounts/logout/?next=https://evil.example/phish", HTTP_HOST="127.0.0.1")
        self.assertEqual(res_evil.status_code, 302)
        self.assertEqual(res_evil.headers["Location"], "/")


class QuickOrderCatalogTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.cat = Category.objects.create(name="Рассольные сыры", slug="quick-order-cat", is_active=True)
        self.p1 = Product.objects.create(
            category=self.cat,
            title="Сыр Сулугуни классический",
            slug="quick-suluguni",
            price_display="450 ₽",
            price_numeric=450,
            unit_weight="0,5 кг",
            is_active=True,
            order=1,
        )
        self.p2 = Product.objects.create(
            category=self.cat,
            title="Сыр Адыгейский свежий",
            slug="quick-adygeisky",
            price_display="300 ₽",
            price_numeric=300,
            unit_weight="0,4 кг",
            is_active=True,
            order=2,
        )
        self.p_inactive = Product.objects.create(
            category=self.cat,
            title="Скрытый сыр",
            slug="quick-hidden",
            price_display="999 ₽",
            price_numeric=999,
            is_active=False,
            order=3,
        )

    def test_catalog_renders_adaptive_quick_order_button_and_two_field_modal(self):
        import re

        res = self.client.get(reverse("main:catalog"), HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        html = res.content.decode("utf-8")

        # Адаптивная кнопка быстрого заказа на карточке каталога
        self.assertIn("btn-card-quick-order", html)
        self.assertIn(f"openCatalogQuickOrder({self.p1.id})", html)
        self.assertIn("Быстрый заказ", html)

        # Модальное окно и элементы управления товарами и их количеством
        self.assertIn('id="quickOrderModal"', html)
        self.assertIn('id="quickOrderItemsList"', html)
        self.assertIn('id="qoTogglePickerBtn"', html)
        self.assertIn('id="qoProductPickerWrap"', html)
        self.assertIn('id="quickOrderTotalBar"', html)

        # Проверяем, что в форме быстрого заказа ровно 2 контактных поля: ФИО и Номер телефона
        form_match = re.search(r'<form[^>]*id="quickOrderForm"[^>]*>(.*?)</form>', html, re.S)
        self.assertIsNotNone(form_match)
        form_html = form_match.group(1)
        self.assertIn('id="quickOrderNameInput"', form_html)
        self.assertIn('name="name"', form_html)
        self.assertIn("ФИО", form_html)
        self.assertIn('id="quickOrderPhoneInput"', form_html)
        self.assertIn('name="phone"', form_html)
        self.assertIn("Номер телефона", form_html)

        # Лишних полей (email, комментарий, юрлицо/ИНН) в форме быстрого заказа быть не должно
        self.assertNotIn('name="email"', form_html)
        self.assertNotIn('name="comment"', form_html)
        self.assertNotIn('name="company_name"', form_html)
        self.assertNotIn('name="inn"', form_html)

    def test_quick_products_api_lists_and_filters_active_products(self):
        url = reverse("main:quick_products_api")
        res = self.client.get(url, HTTP_HOST="127.0.0.1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["count"], 2)
        titles = [p["title"] for p in data["products"]]
        self.assertIn("Сыр Сулугуни классический", titles)
        self.assertIn("Сыр Адыгейский свежий", titles)
        self.assertNotIn("Скрытый сыр", titles)

        # Кириллический регистронезависимый поиск
        res_q = self.client.get(url, {"q": "сулугуни"}, HTTP_HOST="127.0.0.1")
        self.assertEqual(res_q.status_code, 200)
        data_q = res_q.json()
        self.assertEqual(data_q["count"], 1)
        self.assertEqual(data_q["products"][0]["id"], self.p1.id)

    def test_quick_order_single_and_multiple_products_with_quantities(self):
        import json
        from decimal import Decimal
        from shop.models import Order

        settings_obj = SiteSettings.get_solo()
        settings_obj.captcha_enabled = False
        settings_obj.save()

        # 1. Один товар с количеством 3 шт.
        res1 = self.client.post(
            reverse("main:create_order"),
            {
                "order_source": "quick_order",
                "customer_type": "individual",
                "name": "Иванов Иван Иванович",
                "phone": "+7 (913) 111-22-33",
                "cart_items_json": json.dumps([
                    {"id": self.p1.id, "title": self.p1.title, "numPrice": 450, "count": 3}
                ]),
            },
            HTTP_HOST="127.0.0.1",
        )
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()
        self.assertTrue(data1["success"])
        self.assertEqual(data1["items_count"], 1)
        self.assertEqual(data1["total_quantity"], 3)
        self.assertEqual(data1["total_price"], 1350.0)

        order1 = Order.objects.get(id=data1["order_id"])
        self.assertEqual(order1.name, "Иванов Иван Иванович")
        self.assertEqual(order1.phone, "+7 (913) 111-22-33")
        self.assertEqual(order1.total_price, Decimal("1350.00"))
        self.assertIn("x 3 шт.", order1.product_choice)
        self.assertEqual(order1.items.count(), 1)
        item1 = order1.items.first()
        self.assertEqual(item1.product_id, self.p1.id)
        self.assertEqual(item1.quantity, 3)
        self.assertEqual(item1.price, Decimal("450.00"))

        # 2. Несколько товаров с разным количеством и серверной проверкой цены каталога
        res2 = self.client.post(
            reverse("main:create_order"),
            {
                "order_source": "quick_order",
                "customer_type": "individual",
                "name": "Петрова Анна Сергеевна",
                "phone": "+7 (900) 555-66-77",
                "cart_items_json": json.dumps([
                    {"id": self.p1.id, "title": self.p1.title, "numPrice": 1, "count": 2},
                    {"id": self.p2.id, "title": self.p2.title, "numPrice": 1, "count": 4},
                ]),
            },
            HTTP_HOST="127.0.0.1",
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertTrue(data2["success"])
        self.assertEqual(data2["items_count"], 2)
        self.assertEqual(data2["total_quantity"], 6)
        self.assertEqual(data2["total_price"], 2100.0)  # 2*450 + 4*300

        order2 = Order.objects.get(id=data2["order_id"])
        self.assertEqual(order2.items.count(), 2)
        self.assertEqual(order2.total_price, Decimal("2100.00"))

    def test_quick_order_validation_errors(self):
        import json

        settings_obj = SiteSettings.get_solo()
        settings_obj.captcha_enabled = False
        settings_obj.save()

        # Пустые ФИО/телефон
        res_missing = self.client.post(
            reverse("main:create_order"),
            {
                "order_source": "quick_order",
                "name": "",
                "phone": "+7 (913) 111-22-33",
                "cart_items_json": json.dumps([{"id": self.p1.id, "title": self.p1.title, "count": 1}]),
            },
            HTTP_HOST="127.0.0.1",
        )
        self.assertEqual(res_missing.status_code, 400)
        self.assertFalse(res_missing.json()["success"])

        # Некорректный телефон
        res_bad_phone = self.client.post(
            reverse("main:create_order"),
            {
                "order_source": "quick_order",
                "name": "Иванов Иван",
                "phone": "---",
                "cart_items_json": json.dumps([{"id": self.p1.id, "title": self.p1.title, "count": 1}]),
            },
            HTTP_HOST="127.0.0.1",
        )
        self.assertEqual(res_bad_phone.status_code, 400)
        self.assertFalse(res_bad_phone.json()["success"])

        # Пустой список товаров для быстрого заказа
        res_empty_items = self.client.post(
            reverse("main:create_order"),
            {
                "order_source": "quick_order",
                "name": "Иванов Иван",
                "phone": "+7 (913) 111-22-33",
                "cart_items_json": "[]",
            },
            HTTP_HOST="127.0.0.1",
        )
        self.assertEqual(res_empty_items.status_code, 400)
        self.assertFalse(res_empty_items.json()["success"])


class SeoIndexingFoundationTest(TestCase):
    """Тесты базовой SEO-инфраструктуры для Яндекса и Google."""

    def setUp(self):
        self.client = Client()
        self.settings_obj = SiteSettings.get_solo()
        self.settings_obj.site_base_url = "https://sibsir.ru"
        self.settings_obj.is_indexing_enabled = True
        self.settings_obj.robots_txt_content = ""
        self.settings_obj.save()

        self.category = Category.objects.create(
            name="Рассольные сыры",
            slug="rassolnye-syry",
            is_active=True,
        )
        self.product = Product.objects.create(
            category=self.category,
            title="Сыр Сулугуни",
            slug="suluguni-test",
            price_display="650 ₽/кг",
            price_numeric=650,
            is_active=True,
        )
        self.zero_product = Product.objects.create(
            category=self.category,
            title="Товар без цены",
            slug="zero-price-test",
            price_display="По запросу",
            price_numeric=0,
            is_active=True,
        )
        self.article = Article.objects.create(
            title="Как выбрать натуральный сулугуни",
            slug="kak-vybrat-suluguni",
            snippet="Советы сыроделов",
            content="<p>Подробный разбор состава настоящего сыра.</p>",
            is_published=True,
        )

    def test_robots_txt_yandex_and_google_directives(self):
        res = self.client.get("/robots.txt", HTTP_HOST="sibsir.ru")
        self.assertEqual(res.status_code, 200)
        body = res.content.decode("utf-8")
        self.assertIn("User-agent: *", body)
        self.assertIn("User-agent: Yandex", body)
        self.assertIn("Host: https://sibsir.ru", body)
        self.assertIn("Sitemap: https://sibsir.ru/sitemap.xml", body)
        self.assertIn("Clean-param:", body)
        self.assertIn("ysclid", body)
        self.assertIn("Disallow: /shop/", body)
        self.assertIn("Disallow: /search/", body)
        self.assertIn("Disallow: /admin-backups/", body)

    def test_x_robots_tag_headers(self):
        res_home = self.client.get("/", HTTP_HOST="sibsir.ru")
        self.assertEqual(res_home.status_code, 200)
        self.assertNotIn("X-Robots-Tag", res_home)

        res_search = self.client.get("/search/?q=сыр", HTTP_HOST="sibsir.ru")
        self.assertEqual(res_search.status_code, 200)
        self.assertEqual(res_search["X-Robots-Tag"], "noindex, follow")
        self.assertIn(b'content="noindex, follow"', res_search.content)

        res_login = self.client.get("/accounts/login/", HTTP_HOST="sibsir.ru")
        self.assertEqual(res_login.status_code, 200)
        self.assertEqual(res_login["X-Robots-Tag"], "noindex, nofollow")
        self.assertIn(b'content="noindex, nofollow"', res_login.content)

        res_404 = self.client.get("/definitely-missing-seo-url/", HTTP_HOST="sibsir.ru")
        self.assertEqual(res_404.status_code, 404)
        self.assertEqual(res_404["X-Robots-Tag"], "noindex, nofollow")

    def test_canonical_urls_use_site_base_url(self):
        res_cat = self.client.get("/catalog/?cat=rassolnye-syry", HTTP_HOST="www.sibsir.ru")
        self.assertEqual(res_cat.status_code, 200)
        self.assertIn(
            '<link rel="canonical" href="https://sibsir.ru/catalog/?cat=rassolnye-syry">',
            res_cat.content.decode("utf-8"),
        )

        res_prod = self.client.get(self.product.get_absolute_url(), HTTP_HOST="www.sibsir.ru")
        self.assertEqual(res_prod.status_code, 200)
        prod_html = res_prod.content.decode("utf-8")
        self.assertIn(
            f'<link rel="canonical" href="https://sibsir.ru{self.product.get_absolute_url()}">',
            prod_html,
        )
        self.assertNotIn("aggregateRating", prod_html)

        res_art = self.client.get(self.article.get_absolute_url(), HTTP_HOST="www.sibsir.ru")
        self.assertEqual(res_art.status_code, 200)
        art_html = res_art.content.decode("utf-8")
        self.assertIn(
            f'<link rel="canonical" href="https://sibsir.ru{self.article.get_absolute_url()}">',
            art_html,
        )
        self.assertNotIn("/static/images/logo.png", art_html)

    def test_yandex_yml_feed(self):
        import xml.etree.ElementTree as ET

        res = self.client.get("/yml.xml", HTTP_HOST="sibsir.ru")
        self.assertEqual(res.status_code, 200)
        self.assertIn("xml", res["Content-Type"])
        root = ET.fromstring(res.content)
        self.assertEqual(root.tag, "yml_catalog")

        offers = root.findall("./shop/offers/offer")
        offer_ids = {o.attrib["id"] for o in offers}
        self.assertIn(str(self.product.id), offer_ids)
        self.assertNotIn(str(self.zero_product.id), offer_ids)

    def test_geo_meta_and_search_action(self):
        res = self.client.get("/", HTTP_HOST="sibsir.ru")
        self.assertEqual(res.status_code, 200)
        html = res.content.decode("utf-8")
        self.assertIn('<meta name="geo.region" content="RU-OMS">', html)
        self.assertIn("https://sibsir.ru/search/?q={search_term_string}", html)

    def test_sitemap_image_caption_and_title_length_limit(self):
        import tempfile
        import xml.etree.ElementTree as ET
        from django.core.files.uploadedfile import SimpleUploadedFile
        from django.test import override_settings

        tiny_gif = b"GIF89a\x01\x00\x01\x00\x00\xff\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        long_text = "Очень длинное описание сыра " * 20

        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                Product.objects.create(
                    category=self.category,
                    title="Сыр с длинным описанием " * 10,
                    slug="long-caption-test",
                    price_display="700 ₽/кг",
                    price_numeric=700,
                    meta_description=long_text,
                    image=SimpleUploadedFile("cheese.gif", tiny_gif, content_type="image/gif"),
                    is_active=True,
                )
                res = self.client.get("/sitemap.xml", HTTP_HOST="sibsir.ru")
                self.assertEqual(res.status_code, 200)
                root = ET.fromstring(res.content)
                ns = {"img": "http://www.google.com/schemas/sitemap-image/1.1"}
                for elem in root.findall(".//img:caption", ns):
                    self.assertLessEqual(len(elem.text or ""), 200)
                for elem in root.findall(".//img:title", ns):
                    self.assertLessEqual(len(elem.text or ""), 200)

    def test_rss_feeds_structure_and_namespaces(self):
        import xml.etree.ElementTree as ET

        for url in ("/rss/", "/feed/", "/rss/news/", "/rss/articles/", "/news/rss/", "/articles/rss/"):
            res = self.client.get(url, HTTP_HOST="127.0.0.1:8880")
            self.assertEqual(res.status_code, 200, url)
            self.assertIn("rss+xml", res["Content-Type"], url)
            xml_text = res.content.decode("utf-8")
            self.assertIn('<?xml-stylesheet href="/static/rss.xsl"', xml_text, url)
            root = ET.fromstring(res.content)
            self.assertEqual(root.tag, "rss", url)
            channel = root.find("channel")
            self.assertIsNotNone(channel, url)
            languages = channel.findall("language")
            self.assertEqual(len(languages), 1, url)
            self.assertEqual(languages[0].text, "ru-RU", url)



