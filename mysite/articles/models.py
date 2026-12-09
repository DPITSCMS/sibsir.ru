from datetime import date, datetime
from django.db import models
from django.templatetags.static import static
from django.utils import timezone
from tinymce.models import HTMLField
from main.upload_paths import CategoryDateUploadTo


RUSSIAN_MONTHS_GENITIVE = [
    "",
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]

RUSSIAN_WEEKDAYS = [
    "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье",
]

ARTICLE_DATE_INPUT_FORMATS = (
    "%d.%m.%Y",
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y.%m.%d",
    "%Y/%m/%d",
)


def get_default_article_date() -> str:
    """Возвращает текущую локальную дату в формате ДД.ММ.ГГГГ."""
    return timezone.localdate().strftime("%d.%m.%Y")


def parse_article_date(value):
    """
    Парсит дату статьи из строки (ДД.ММ.ГГГГ, ГГГГ-ММ-ДД и др.) или объекта date/datetime.
    Возвращает datetime.date или None, если распознать дату не удалось.
    """
    if not value:
        return None
    if isinstance(value, datetime):
        return timezone.localdate(value) if timezone.is_aware(value) else value.date()
    if isinstance(value, date):
        return value

    raw = str(value).strip()
    if not raw:
        return None

    for fmt in ARTICLE_DATE_INPUT_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def normalize_article_date_str(value, fallback_dt=None) -> str:
    """
    Нормализует отображаемую дату статьи к единому формату ДД.ММ.ГГГГ.
    Если значение пустое — автоматически подставляет дату создания или текущую локальную дату.
    """
    parsed = parse_article_date(value)
    if parsed is not None:
        return parsed.strftime("%d.%m.%Y")

    raw = str(value).strip() if value is not None else ""
    if raw:
        return raw[:50]

    if fallback_dt:
        fallback_date = (
            timezone.localdate(fallback_dt)
            if isinstance(fallback_dt, datetime) and timezone.is_aware(fallback_dt)
            else (fallback_dt.date() if isinstance(fallback_dt, datetime) else fallback_dt)
        )
        return fallback_date.strftime("%d.%m.%Y")

    return get_default_article_date()


class Article(models.Model):
    title = models.CharField(max_length=255, verbose_name="Заголовок статьи")
    slug = models.SlugField(max_length=255, unique=True, verbose_name="Слаг (URL)")
    date_str = models.CharField(
        max_length=50,
        blank=True,
        default=get_default_article_date,
        verbose_name="Отображаемая дата",
        help_text=(
            "Подставляется автоматически (текущая дата в формате ДД.ММ.ГГГГ). "
            "Можно выбрать любую дату через календарь или оставить пустым для автоподстановки."
        ),
    )
    snippet = models.TextField(verbose_name="Краткий анонс статьи")
    content = HTMLField(verbose_name="Полный текст (HTML / абзацы)")
    image = models.ImageField(upload_to=CategoryDateUploadTo("articles"), blank=True, null=True, verbose_name="Изображение статьи")
    views_count = models.PositiveIntegerField(default=120, verbose_name="Просмотры")
    is_published = models.BooleanField(default=True, verbose_name="Опубликовано")
    order = models.PositiveIntegerField(default=0, verbose_name="Порядок сортировки")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    # Связи с каталогом (товары и категории)
    related_products = models.ManyToManyField(
        "shop.Product",
        blank=True,
        related_name="articles",
        verbose_name="Прикрепленные товары",
        help_text="Товары каталога, связанные с этой статьей"
    )
    related_categories = models.ManyToManyField(
        "shop.Category",
        blank=True,
        related_name="articles",
        verbose_name="Прикрепленные категории",
        help_text="Категории каталога, связанные с этой статьей"
    )

    # SEO поля
    meta_title = models.CharField(
        max_length=255, 
        blank=True, 
        verbose_name="SEO Заголовок (Meta Title)",
        help_text="Если пусто, создается автоматически: «Заголовок — Блог сыроварни Сибсыр»"
    )
    meta_description = models.TextField(
        blank=True, 
        verbose_name="SEO Описание (Meta Description)",
        help_text="Сниппет для поисковых систем (140-180 символов). Если пусто, создается из анонса статьи"
    )
    meta_keywords = models.CharField(
        max_length=255, 
        blank=True, 
        verbose_name="SEO Ключевые слова (Keywords)",
        help_text="Через запятую. Если пусто, создается автоматически"
    )

    class Meta:
        verbose_name = "Статья о сыре"
        verbose_name_plural = "Статьи и полезные материалы"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse
        if self.slug:
            return reverse("main:article_detail", kwargs={"slug": self.slug})
        return reverse("main:articles")

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        return static("images/hero_cheese.jpg")

    @property
    def published_date_obj(self):
        """Возвращает datetime.date для отображаемой даты (с фолбэком на created_at или сегодня)."""
        parsed = parse_article_date(self.date_str)
        if parsed is not None:
            return parsed
        if self.created_at:
            return timezone.localdate(self.created_at) if timezone.is_aware(self.created_at) else self.created_at.date()
        return timezone.localdate()

    @property
    def display_date(self) -> str:
        """Гарантированно непустая отображаемая дата в формате ДД.ММ.ГГГГ."""
        raw = (self.date_str or "").strip()
        if raw:
            return raw
        return self.published_date_obj.strftime("%d.%m.%Y")

    @property
    def date_iso(self) -> str:
        """Дата в формате ISO 8601 (ГГГГ-ММ-ДД) для Schema.org и HTML5 date input."""
        return self.published_date_obj.strftime("%Y-%m-%d")

    @property
    def weekday_name(self) -> str:
        """День недели на русском языке (например: Среда)."""
        return RUSSIAN_WEEKDAYS[self.published_date_obj.weekday()]

    @property
    def formatted_date(self) -> str:
        """Читаемая дата на русском (например: 9 декабря 2026)."""
        d = self.published_date_obj
        return f"{d.day} {RUSSIAN_MONTHS_GENITIVE[d.month]} {d.year}"

    @property
    def formatted_date_full(self) -> str:
        """Полная дата с днём недели (например: 9 декабря 2026 г., Среда)."""
        return f"{self.formatted_date} г. ({self.weekday_name})"

    def generate_seo(self, overwrite=False):
        """Автоматическая генерация SEO-тегов для статьи."""
        import re
        title = self.title.strip()
        if not self.meta_title or overwrite:
            gen_title = f"{title} — Блог сыроварни «Сибсыр»"
            self.meta_title = gen_title[:250]

        if not self.meta_description or overwrite:
            raw_text = self.snippet or self.content or ""
            clean_snippet = re.sub(r'<[^>]+>', '', raw_text).replace('&nbsp;', ' ').strip()
            if clean_snippet:
                words = clean_snippet.split()
                clean_snippet = " ".join(words[:20])
                if not clean_snippet.endswith('.'):
                    clean_snippet += "."
            else:
                clean_snippet = "Полезный материал о сыроделии, культуре употребления сыров и рецептах."
            
            gen_desc = f"{clean_snippet} Читайте полезные статьи и советы сыроделов на официальном сайте ТМ «Сибсыр»."
            self.meta_description = gen_desc[:280]

        if not self.meta_keywords or overwrite:
            clean_title = title.lower()
            kw_list = [clean_title, "статьи о сыре", "сибсыр", "сыроварня омск", "производство сыра", "сыр рецепты", "сыроделие", "натуральные сыры"]
            self.meta_keywords = ", ".join(dict.fromkeys(kw_list))[:250]

        if overwrite and self.pk:
            self.save(update_fields=["meta_title", "meta_description", "meta_keywords"])

    def get_meta_title(self):
        if self.meta_title:
            return self.meta_title
        return f"{self.title} — Блог сыроварни «Сибсыр»"

    def get_meta_description(self):
        if self.meta_description:
            return self.meta_description
        if self.snippet:
            import re
            clean = re.sub(r'<[^>]+>', '', self.snippet).replace('&nbsp;', ' ').strip()
            return f"{clean[:150]}... ТМ «Сибсыр»."
        return f"{self.title} — читайте статью экспертов сыродельного производства ТМ «Сибсыр»."

    def get_meta_keywords(self):
        if self.meta_keywords:
            return self.meta_keywords
        return f"{self.title.lower()}, статьи о сыре, сибсыр, блог сыродела"

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if update_fields is None or "date_str" in update_fields or not (self.date_str or "").strip():
            self.date_str = normalize_article_date_str(self.date_str, fallback_dt=self.created_at)
        if not self.meta_title or not self.meta_description or not self.meta_keywords:
            self.generate_seo(overwrite=False)
        super().save(*args, **kwargs)
