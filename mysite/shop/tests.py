from decimal import Decimal
import json
import zipfile
import io

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from shop.models import Category, Product, Promotion, PromoCode, Order, OrderItem, Review
from shop.utils import amount_in_words, count_items_in_words, plural_form
from shop.price_list_generator import generate_wholesale_price_list_xlsx
from main.models import SiteSettings

User = get_user_model()


class ShopUtilsTest(TestCase):
    def test_plural_form(self):
        forms = ("рубль", "рубля", "рублей")
        self.assertEqual(plural_form(1, forms), "рубль")
        self.assertEqual(plural_form(2, forms), "рубля")
        self.assertEqual(plural_form(5, forms), "рублей")
        self.assertEqual(plural_form(11, forms), "рублей")
        self.assertEqual(plural_form(21, forms), "рубль")
        self.assertEqual(plural_form(24, forms), "рубля")

    def test_amount_in_words(self):
        res = amount_in_words(1540.50)
        self.assertIn("Одна тысяча пятьсот сорок рублей", res)
        self.assertIn("50 копеек", res)

        zero = amount_in_words(0)
        self.assertIn("Ноль рублей 00 копеек", zero)

    def test_count_items_in_words(self):
        self.assertEqual(count_items_in_words(1), "один")
        self.assertEqual(count_items_in_words(3), "три")
        self.assertEqual(count_items_in_words(12), "двенадцать")


class CategoryModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Полутвердые сыры",
            slug="polutverdye-syry",
            description="Натуральные полутвердые сыры из коровьего молока.",
            order=1,
            is_active=True,
        )

    def test_str_and_urls(self):
        self.assertEqual(str(self.category), "Полутвердые сыры")
        self.assertEqual(self.category.get_absolute_url(), "/catalog/?cat=polutverdye-syry")
        self.assertIn("/catalog/?cat=polutverdye-syry", self.category.get_canonical_url())

    def test_seo_generation(self):
        self.category.generate_seo(overwrite=True)
        self.assertIn("Полутвердые сыры", self.category.get_meta_title())
        self.assertIn("ТМ «Сибсыр»", self.category.get_meta_title())
        self.assertTrue(len(self.category.get_meta_description()) > 0)
        self.assertTrue(len(self.category.get_meta_keywords()) > 0)


class ProductModelTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Рассольные сыры",
            slug="rassolnye-syry",
            order=1
        )
        self.product = Product.objects.create(
            category=self.category,
            title="Сыр Сулугуни",
            slug="suluguni",
            price_display="450 ₽",
            price_numeric=450,
            wholesale_price_display="380 ₽",
            wholesale_price_numeric=380,
            wholesale_min_qty="от 5 кг",
            fat_content="45%",
            unit_weight="0.5 кг",
            shelf_life="60 суток",
            is_active=True,
        )

    def test_str_and_url(self):
        self.assertIn("Сыр Сулугуни", str(self.product))
        self.assertEqual(self.product.get_absolute_url(), reverse("main:product_detail", kwargs={"slug": "suluguni"}))

    def test_effective_pricing_without_discount(self):
        self.assertEqual(self.product.effective_price_numeric, 450)
        self.assertEqual(self.product.effective_price_display, "450 ₽")
        self.assertEqual(self.product.effective_wholesale_price_display, "380 ₽")
        self.assertFalse(self.product.has_discount)

    def test_effective_pricing_with_direct_discount(self):
        self.product.discount_percent = 10
        self.product.save()
        self.assertTrue(self.product.has_discount)
        self.assertEqual(self.product.effective_price_numeric, 405)
        self.assertEqual(self.product.effective_badge, "-10%")

    def test_price_sync_in_save(self):
        self.product.price_display = "520 ₽"
        self.product.save()
        self.product.refresh_from_db()
        self.assertEqual(self.product.price_numeric, 520)


class PromotionModelTest(TestCase):
    def setUp(self):
        self.promo = Promotion.objects.create(
            title="Весенняя скидка",
            slug="vesna-promo",
            badge_text="-15%",
            discount_percent=15,
            applies_to="all",
            is_active=True,
        )

    def test_is_currently_active(self):
        self.assertTrue(self.promo.is_currently_active())
        promo_map = Promotion.get_active_promotions_map()
        self.assertEqual(promo_map["all"].id, self.promo.id)


class PromoCodeModelTest(TestCase):
    def setUp(self):
        self.promocode = PromoCode.objects.create(
            code="welcome10",
            title="Скидка 10% новичкам",
            discount_type="percent",
            discount_value=Decimal("10.00"),
            min_order_amount=Decimal("500.00"),
            applies_to="all",
            is_active=True,
        )

    def test_clean_and_uppercase(self):
        self.assertEqual(self.promocode.code, "WELCOME10")
        self.assertTrue(self.promocode.is_currently_active())

    def test_calculate_discount_valid(self):
        cart_items = [
            {"title": "Сыр Российский", "numPrice": 300, "count": 2}
        ]
        res = self.promocode.calculate_discount_for_cart(cart_items)
        self.assertTrue(res["is_valid"])
        self.assertEqual(res["discount_amount"], Decimal("60.00"))
        self.assertEqual(res["subtotal"], Decimal("600.00"))
        self.assertEqual(res["total"], Decimal("540.00"))

    def test_calculate_discount_below_min_order(self):
        cart_items = [
            {"title": "Сыр Российский", "numPrice": 200, "count": 1}
        ]
        res = self.promocode.calculate_discount_for_cart(cart_items)
        self.assertFalse(res["is_valid"])
        self.assertIn("Минимальная сумма заказа", res["error"])


class OrderModelTest(TestCase):
    def setUp(self):
        self.order = Order.objects.create(
            customer_type="individual",
            name="Иван Петров",
            phone="+7 (999) 111-22-33",
            subtotal_price=Decimal("1000.00"),
            discount_amount=Decimal("100.00"),
            total_price=Decimal("900.00"),
            product_choice="Сыр Российский x 2 шт.",
        )
        self.item = OrderItem.objects.create(
            order=self.order,
            title="Сыр Российский",
            unit="шт.",
            quantity=2,
            price=Decimal("500.00")
        )

    def test_order_properties_and_methods(self):
        self.assertTrue(len(self.order.order_token) > 0)
        self.assertEqual(self.order.clean_phone, "+79991112233")
        self.assertIn("1 000.00 ₽", self.order.formatted_subtotal_price)
        self.assertIn("900.00 ₽", self.order.formatted_total_price)
        self.assertEqual(self.order.get_items_count(), 1)
        self.assertEqual(self.order.get_items_count_in_words(), "один")
        self.assertIn("Девятьсот рублей", self.order.get_total_in_words())

    def test_order_item_total(self):
        self.assertEqual(self.item.total, Decimal("1000.00"))

    def test_order_item_auto_populate_price_and_title(self):
        prod = Product.objects.create(
            title="Тестовый Сыр Моцарелла",
            slug="test-mozzarella",
            price_numeric=350,
            price_display="350 ₽"
        )
        # Позиция без явного указания цены и наименования
        item = OrderItem.objects.create(
            order=self.order,
            product=prod,
            quantity=3
        )
        self.assertEqual(item.title, "Тестовый Сыр Моцарелла")
        self.assertEqual(item.price, Decimal("350.00"))
        self.assertEqual(item.total, Decimal("1050.00"))

    def test_order_item_custom_editable_price(self):
        prod = Product.objects.create(
            title="Тестовый Сыр Чеддер",
            slug="test-cheddar",
            price_numeric=400,
            price_display="400 ₽"
        )
        # Пользователь вручную отредактировал цену
        item = OrderItem.objects.create(
            order=self.order,
            product=prod,
            title="Чеддер особый",
            quantity=2,
            price=Decimal("320.50")
        )
        self.assertEqual(item.title, "Чеддер особый")
        self.assertEqual(item.price, Decimal("320.50"))
        self.assertEqual(item.total, Decimal("641.00"))


class ReviewModelTest(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            title="Сыр Гауда",
            slug="gauda",
            price_display="500 ₽",
            price_numeric=500,
            rating=Decimal("5.0"),
            reviews_count=0
        )
        self.review = Review.objects.create(
            product=self.product,
            author_name="Анна",
            city="Омск",
            rating=5,
            text="Отличный сыр, свежий и вкусный!",
            is_approved=True
        )

    def test_review_str_and_stars(self):
        self.assertIn("Анна", str(self.review))
        self.assertEqual(self.review.get_rating_stars(), "★★★★★")

    def test_product_rating_signal(self):
        self.product.refresh_from_db()
        self.assertEqual(self.product.reviews_count, 1)
        self.assertEqual(self.product.rating, Decimal("5.0"))


class ShopViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="testclient", password="password123")
        self.staff_user = User.objects.create_superuser(username="adminuser", password="password123")
        self.order = Order.objects.create(
            user=self.user,
            customer_type="individual",
            name="Иван",
            phone="+79990001122",
            subtotal_price=Decimal("500.00"),
            total_price=Decimal("500.00"),
        )
        self.promocode = PromoCode.objects.create(
            code="SALE20",
            title="Скидка 20%",
            discount_type="percent",
            discount_value=Decimal("20.00"),
            is_active=True
        )

    def test_document_by_token(self):
        for doc in ["receipt", "waybill", "torg12", "bill"]:
            url = reverse("shop:order_token_doc", kwargs={"token": self.order.order_token, "doc_type": doc})
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200)

    def test_document_by_id_permissions(self):
        receipt_url = reverse("shop:order_receipt", kwargs={"order_id": self.order.id})
        
        # Unauthorized without token -> 403 Forbidden
        resp = self.client.get(receipt_url)
        self.assertEqual(resp.status_code, 403)

        # Access with token -> 200 OK
        resp = self.client.get(f"{receipt_url}?token={self.order.order_token}")
        self.assertEqual(resp.status_code, 200)

        # Access by staff user -> 200 OK
        self.client.force_login(self.staff_user)
        resp = self.client.get(receipt_url)
        self.assertEqual(resp.status_code, 200)

    def test_apply_promocode_api(self):
        url = reverse("shop:apply_promocode_api")
        payload = {
            "code": "SALE20",
            "items": [{"title": "Сыр", "numPrice": 500, "count": 1}]
        }
        resp = self.client.post(url, data=json.dumps(payload), content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["discount_amount"], 100.0)


class PriceListGeneratorTest(TestCase):
    def test_generate_price_list_xlsx(self):
        content, filename = generate_wholesale_price_list_xlsx()
        self.assertTrue(len(content) > 0)
        self.assertTrue(filename.endswith(".xlsx"))
        
        # Verify valid zip package
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            names = z.namelist()
            self.assertIn("[Content_Types].xml", names)
            self.assertIn("xl/workbook.xml", names)
            self.assertIn("xl/styles.xml", names)
            self.assertIn("xl/worksheets/sheet1.xml", names)


class PriceManagerCatalogTest(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from shop.models import Category, Product
        User = get_user_model()
        self.admin_user = User.objects.create_superuser(
            username="admin_price",
            password="adminpassword123",
            email="admin_price@sibsir.ru"
        )
        self.category = Category.objects.create(name="Полутвердые сыры", slug="polutverdye-syry")
        self.product1 = Product.objects.create(
            title="Сыр Голландский 45%",
            category=self.category,
            price_numeric=400,
            price_display="400 ₽",
            wholesale_price_numeric=320,
            wholesale_price_display="320 ₽",
            wholesale_min_qty="от 10 шт.",
            is_active=True
        )
        self.product2 = Product.objects.create(
            title="Сыр Российский ТМ «Сибсыр»",
            category=self.category,
            price_numeric=450,
            price_display="450 ₽",
            wholesale_price_numeric=350,
            wholesale_price_display="350 ₽",
            wholesale_min_qty="от 5 шт.",
            is_active=True
        )

    def test_export_catalog_prices_xlsx(self):
        from shop.price_manager import export_catalog_prices_xlsx
        content, filename = export_catalog_prices_xlsx()
        self.assertTrue(len(content) > 0)
        self.assertTrue(filename.endswith(".xlsx"))

        # Verify OpenXML content
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            names = z.namelist()
            self.assertIn("xl/worksheets/sheet1.xml", names)
            sheet_xml = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
            # Must NOT include sheetProtection so that it is freely editable
            self.assertNotIn("<sheetProtection", sheet_xml)
            # Must include product titles and editable header
            self.assertIn("Сыр Голландский 45%", sheet_xml)
            self.assertIn("Сыр Российский ТМ «Сибсыр»", sheet_xml)
            self.assertIn("Наименование товара", sheet_xml)

    def test_roundtrip_export_and_import(self):
        from shop.price_manager import export_catalog_prices_xlsx, read_price_list_file, import_catalog_prices
        
        # 1. Export
        content, filename = export_catalog_prices_xlsx()
        
        # 2. Parse exported file
        items = read_price_list_file(content, filename=filename)
        self.assertEqual(len(items), 2)
        
        # 3. Modify title and prices in items
        for it in items:
            if "Голландский" in it["title"]:
                it["title"] = "Сыр Голландский Люкс 45%"
                it["retail_price_raw"] = "480 ₽"
                it["wholesale_price_raw"] = "390"
                it["wholesale_min_qty_raw"] = "от 20 шт."
        
        # 4. Dry run import
        dry_res = import_catalog_prices(items, dry_run=True)
        self.assertTrue(dry_res["dry_run"])
        self.assertEqual(dry_res["updated_count"], 1)
        self.assertEqual(dry_res["unchanged_count"], 1)
        
        # Ensure database not modified in dry run
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.price_numeric, 400)
        self.assertEqual(self.product1.title, "Сыр Голландский 45%")
        
        # 5. Real import
        real_res = import_catalog_prices(items, dry_run=False)
        self.assertEqual(real_res["updated_count"], 1)
        self.assertEqual(real_res["unchanged_count"], 1)
        
        # Verify changes saved including updated title
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.title, "Сыр Голландский Люкс 45%")
        self.assertEqual(self.product1.price_numeric, 480)
        self.assertEqual(self.product1.wholesale_price_numeric, 390)
        self.assertEqual(self.product1.wholesale_min_qty, "от 20 шт.")

    def test_import_with_csv(self):
        from shop.price_manager import read_price_list_file, import_catalog_prices
        from shop.models import Product
        
        csv_text = (
            "Наименование товара;Цена для обычных пользователей (₽);Цена оптом (₽);Количество для покупки оптом;ID товара\n"
            f"Сыр Голландский Люкс 45%;520;410;от 15 шт.;{self.product1.id}\n"
            "Новый экспериментальный сыр;600;500;от 5 шт.;\n"
            "Сыр с несуществующим ID;100;90;от 1 шт.;999999\n"
        )
        csv_bytes = csv_text.encode("utf-8")
        items = read_price_list_file(csv_bytes, filename="prices.csv")
        self.assertEqual(len(items), 3)
        
        res = import_catalog_prices(items, dry_run=False)
        self.assertEqual(res["updated_count"], 2)
        self.assertEqual(res["error_count"], 1)
        
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.title, "Сыр Голландский Люкс 45%")
        self.assertEqual(self.product1.price_numeric, 520)
        self.assertEqual(self.product1.wholesale_price_numeric, 410)
        self.assertEqual(self.product1.wholesale_min_qty, "от 15 шт.")
        
        # Verify new product was created
        new_prod = Product.objects.filter(title="Новый экспериментальный сыр").first()
        self.assertIsNotNone(new_prod)
        self.assertEqual(new_prod.price_numeric, 600)
        self.assertEqual(new_prod.wholesale_price_numeric, 500)

    def test_admin_price_views(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from shop.price_manager import export_catalog_prices_xlsx
        
        self.client.force_login(self.admin_user)
        
        # Export view
        export_url = reverse("admin:shop_product_export_price_list")
        resp = self.client.get(export_url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        self.assertIn("attachment", resp["Content-Disposition"])
        
        # Download template view
        tmpl_url = reverse("admin:shop_product_download_template")
        resp = self.client.get(tmpl_url)
        self.assertEqual(resp.status_code, 200)
        
        # Import view GET
        import_url = reverse("admin:shop_product_import_price_list")
        resp = self.client.get(import_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Экспорт и импорт прайс-листа")
        
        # Change price in DB so exported file has a difference when re-imported
        self.product1.price_numeric = 999
        self.product1.save()
        xlsx_bytes, filename = export_catalog_prices_xlsx()
        self.product1.price_numeric = 400
        self.product1.save()
        
        # Import view POST with generated xlsx (test dry run)
        upload = SimpleUploadedFile("prices.xlsx", xlsx_bytes, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp = self.client.post(import_url, {"price_file": upload, "dry_run": "1"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Тестовый запуск")
        
        # Test applying from pending session
        resp = self.client.post(import_url, {"apply_pending": "1"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "успешно применен")
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.price_numeric, 999)


class WholesaleContractTest(TestCase):
    def setUp(self):
        from shop.models import WholesaleContractTemplate, WholesaleContract, WholesaleContractItem
        self.WholesaleContractTemplate = WholesaleContractTemplate
        self.WholesaleContract = WholesaleContract
        self.WholesaleContractItem = WholesaleContractItem

        self.site_settings = SiteSettings.get_solo()
        self.site_settings.seller_full_name = "Индивидуальный предприниматель Нахшкарян Ашот Лерникович"
        self.site_settings.seller_inn = "550306494105"
        self.site_settings.seller_ogrn = "304550323600012"
        self.site_settings.seller_bank = "Филиал «Центральный» Банка ВТБ (ПАО) г. Москва"
        self.site_settings.seller_bik = "044525411"
        self.site_settings.seller_account = "40802810812184213470"
        self.site_settings.seller_corr_account = "30101810145250000411"
        self.site_settings.save()

        self.staff_user = User.objects.create_superuser("admin_contract", "admin@sibsir.ru", "pass12345")
        self.buyer_user = User.objects.create_user("opt_buyer", "opt@example.ru", "pass12345")
        self.buyer_user.profile.customer_type = "legal"
        self.buyer_user.profile.company_name = "ООО «Сибирский Продукт»"
        self.buyer_user.profile.inn = "5501234567"
        self.buyer_user.profile.kpp = "550101001"
        self.buyer_user.profile.ogrn = "1155543000111"
        self.buyer_user.profile.legal_address = "644000, г. Омск, ул. Ленина, д. 10"
        self.buyer_user.profile.bank_name = "ПАО Сбербанк"
        self.buyer_user.profile.bik = "045209673"
        self.buyer_user.profile.account_number = "40702810000000012345"
        self.buyer_user.profile.corr_account = "30101810900000000673"
        self.buyer_user.profile.director_representative = "директора Петрова Петра Петровича"
        self.buyer_user.profile.acting_basis = "Устава"
        self.buyer_user.profile.signatory_name = "П. П. Петров"
        self.buyer_user.profile.phone = "+7 (913) 111-22-33"
        self.buyer_user.profile.save()

        self.other_user = User.objects.create_user("other_user", "other@example.ru", "pass12345")

        self.category = Category.objects.create(name="Сыры", slug="syry-contract", is_active=True)
        self.product1 = Product.objects.create(
            category=self.category,
            title="Сыр Сулугуни",
            slug="suluguni-contract",
            price_numeric=450,
            wholesale_price_numeric=360,
            unit_weight="1 кг",
            is_active=True,
        )
        self.product2 = Product.objects.create(
            category=self.category,
            title="Масло сливочное ГОСТ",
            slug="maslo-contract",
            price_numeric=620,
            wholesale_price_numeric=510,
            unit_weight="0,5 кг",
            is_active=True,
        )

        self.order = Order.objects.create(
            user=self.buyer_user,
            customer_type="legal",
            name="Петров П.П.",
            phone="+7 (913) 111-22-33",
            email="opt@example.ru",
            company_name="ООО «Сибирский Продукт»",
            inn="5501234567",
            kpp="550101001",
            ogrn="1155543000111",
            legal_address="644000, г. Омск, ул. Ленина, д. 10",
            delivery_address="г. Омск, ул. 10 лет Октября, 50",
            bank_name="ПАО Сбербанк",
            bik="045209673",
            account_number="40702810000000012345",
            corr_account="30101810900000000673",
            total_price=Decimal("3600.00"),
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product1,
            title="Сыр Сулугуни",
            unit="кг",
            quantity=10,
            price=Decimal("360.00"),
        )

    def test_auto_contract_from_order_and_rendering(self):
        from shop.contract_service import render_contract_parts
        contract = self.WholesaleContract.get_or_create_for_order(self.order)
        self.assertEqual(contract.items.count(), 1)
        self.assertEqual(contract.supplier_inn, "550306494105")
        self.assertEqual(contract.buyer_name, "ООО «Сибирский Продукт»")
        self.assertEqual(contract.buyer_inn, "5501234567")
        self.assertEqual(contract.buyer_representative, "директора Петрова Петра Петровича")
        self.assertEqual(contract.buyer_basis, "Устава")
        self.assertEqual(contract.calculate_total(), Decimal("3600.00"))

        body_html, spec_html, ctx = render_contract_parts(contract)
        self.assertIn("Индивидуальный предприниматель Нахшкарян Ашот Лерникович", body_html)
        self.assertIn("550306494105", body_html)
        self.assertIn("40802810812184213470", body_html)
        self.assertIn("ООО «Сибирский Продукт»", body_html)
        self.assertIn("директора Петрова Петра Петровича", body_html)
        self.assertIn("Сыр Сулугуни", spec_html)
        self.assertIn("3 600,00", spec_html)
        self.assertIn("Три тысячи шестьсот рублей", spec_html)

    def test_order_contract_view_and_word_download(self):
        # Unauthorized user gets 403
        self.client.force_login(self.other_user)
        resp = self.client.get(reverse("shop:order_contract", args=[self.order.id]))
        self.assertEqual(resp.status_code, 403)

        # Token access works
        self.client.logout()
        resp = self.client.get(reverse("shop:order_token_doc", args=[self.order.order_token, "contract"]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Договор поставки")
        self.assertContains(resp, "Спецификация № 1")
        self.assertContains(resp, "Сыр Сулугуни")

        # Word .doc download
        self.client.force_login(self.buyer_user)
        dl = self.client.get(reverse("shop:order_contract_download", args=[self.order.id]))
        self.assertEqual(dl.status_code, 200)
        self.assertIn("application/msword", dl["Content-Type"])
        content = dl.content.decode("utf-8")
        self.assertIn("Филиал «Центральный» Банка ВТБ (ПАО)", content)
        self.assertIn("ООО «Сибирский Продукт»", content)
        self.assertIn("Сыр Сулугуни", content)

    def test_contract_editor_manual_and_catalog_items_and_permissions(self):
        contract = self.WholesaleContract.get_or_create_for_order(self.order)
        edit_url = reverse("shop:contract_edit", args=[contract.id])

        # Other user cannot edit
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(edit_url).status_code, 403)

        # Wholesale buyer can edit draft: add catalog item + manual item + buyer requisites
        # Supplier requisites must NOT be overwritten by non-staff buyer
        self.client.force_login(self.buyer_user)
        resp = self.client.get(edit_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Редактор договора поставки")

        post_data = {
            "action": "save",
            "contract_number": "77/2026",
            "contract_date": "2026-12-07",
            "city": "г. Омск",
            "valid_until": "« 31 » декабря 2027 года",
            "specification_number": "2",
            "shipment_address": "г. Омск, ул. Зелёная, д. 16",
            "buyer_name": "ООО «Сибирский Продукт Плюс»",
            "buyer_inn": "5501234567",
            "buyer_basis": "Устава (ред. 2026)",
            "supplier_inn": "999999999999",  # Should be ignored for non-staff!
            "item_product_id[]": [str(self.product2.id), ""],
            "item_title[]": ["Масло сливочное ГОСТ (0,5 кг)", "Тара транспортная возвратная"],
            "item_quantity[]": ["5", "2"],
            "item_unit[]": ["шт.", "уп."],
            "item_price[]": ["510.00", "150.00"],
        }
        resp = self.client.post(edit_url, post_data)
        self.assertEqual(resp.status_code, 302)

        contract.refresh_from_db()
        self.assertEqual(contract.contract_number, "77/2026")
        self.assertEqual(contract.buyer_name, "ООО «Сибирский Продукт Плюс»")
        self.assertEqual(contract.supplier_inn, "550306494105")  # Protected!
        self.assertEqual(contract.items.count(), 2)
        self.assertEqual(contract.calculate_total(), Decimal("2850.00"))

        # Sync back from order automatically restores order items
        resp = self.client.post(edit_url, {"action": "sync_order_items"})
        self.assertEqual(resp.status_code, 302)
        contract.refresh_from_db()
        self.assertEqual(contract.items.count(), 1)
        self.assertEqual(contract.calculate_total(), Decimal("3600.00"))

        # Staff CAN edit supplier requisites and status
        self.client.force_login(self.staff_user)
        resp = self.client.post(edit_url, {
            "action": "save",
            "contract_number": "77/2026",
            "status": "signed",
            "supplier_phone": "43-35-36, 40-94-94, +7-900-000-00-00",
            "item_product_id[]": [str(self.product1.id)],
            "item_title[]": ["Сыр Сулугуни"],
            "item_quantity[]": ["10"],
            "item_unit[]": ["кг"],
            "item_price[]": ["360.00"],
        })
        self.assertEqual(resp.status_code, 302)
        contract.refresh_from_db()
        self.assertEqual(contract.status, "signed")
        self.assertIn("+7-900-000-00-00", contract.supplier_phone)

        # Once signed, buyer can view but can no longer edit
        self.client.force_login(self.buyer_user)
        self.assertEqual(self.client.get(reverse("shop:contract_detail", args=[contract.id])).status_code, 200)
        self.assertEqual(self.client.get(edit_url).status_code, 403)

    def test_admin_change_form_passes_wholesale_catalog_and_recalc(self):
        contract = self.WholesaleContract.get_or_create_for_order(self.order)
        self.client.force_login(self.staff_user)
        admin_url = reverse("admin:shop_wholesalecontract_change", args=[contract.id])
        resp = self.client.get(admin_url)
        self.assertEqual(resp.status_code, 200)
        # Проверяем, что в админ-форму переданы оптовые цены для автоподстановки и скрипт перерасчета
        self.assertContains(resp, "360.00")
        self.assertContains(resp, "510.00")
        self.assertContains(resp, "recalculateContractTotal")
        self.assertContains(resp, "select2:select")



