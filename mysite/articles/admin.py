from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from main.admin_mixins import RichTextAdminMixin
from .forms import ArticleAdminForm
from .models import Article, get_default_article_date


@admin.register(Article)
class ArticleAdmin(RichTextAdminMixin, admin.ModelAdmin):
    form = ArticleAdminForm
    rich_text_fields = ("content",)
    list_display = ("order", "image_thumbnail", "title", "display_date_badge", "related_products_count", "related_categories_count", "views_count", "is_published", "created_at")
    list_display_links = ("title",)
    list_editable = ("order", "is_published", "views_count")
    list_filter = ("is_published", "created_at", "related_categories")
    search_fields = ("title", "date_str", "snippet", "content")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at",)
    filter_horizontal = ("related_products", "related_categories")

    fieldsets = (
        ("Статья", {
            "fields": ("title", "slug", "date_str", "snippet", "content")
        }),
        ("Прикрепление к каталогу (Товары и Категории)", {
            "fields": ("related_products", "related_categories"),
            "description": "Прикрепите статью к конкретным товарам или целым категориям каталога. Статья будет отображаться на страницах выбранных товаров и категорий, а сами товары будут показаны в статье."
        }),
        ("Изображение и параметры", {
            "fields": ("image", "views_count", "order", "is_published", "created_at")
        }),
        ("Поисковая оптимизация (SEO)", {
            "fields": ("meta_title", "meta_description", "meta_keywords"),
            "description": "Поисковые мета-теги для статьи в Яндекс и Google. Генерируются автоматически на основе заголовка и краткого описания."
        }),
    )

    actions = ["set_today_date", "generate_seo_selected", "make_published", "make_unpublished"]

    @admin.action(description="📅 Установить сегодняшнюю отображаемую дату")
    def set_today_date(self, request, queryset):
        today_str = get_default_article_date()
        count = queryset.update(date_str=today_str)
        self.message_user(request, f"Отображаемая дата обновлена на {today_str} для {count} статей.")

    @admin.action(description="⚡ Сгенерировать SEO-теги для выбранных статей")
    def generate_seo_selected(self, request, queryset):
        count = 0
        for article in queryset:
            article.generate_seo(overwrite=True)
            article.save()
            count += 1
        self.message_user(request, f"SEO-теги успешно сгенерированы для {count} статей.")

    @admin.action(description="Опубликовать выбранные статьи")
    def make_published(self, request, queryset):
        count = queryset.update(is_published=True)
        self.message_user(request, f"Опубликовано статей: {count}.")

    @admin.action(description="Снять с публикации выбранные статьи")
    def make_unpublished(self, request, queryset):
        count = queryset.update(is_published=False)
        self.message_user(request, f"Снято с публикации статей: {count}.")

    @admin.display(description="Отображаемая дата", ordering="created_at")
    def display_date_badge(self, obj):
        today = timezone.localdate()
        is_future = obj.published_date_obj > today
        status_dot = "⏳" if is_future else "🟢"
        return format_html(
            '<div style="font-size: 0.85rem; font-weight: 600; white-space: nowrap;">'
            '{} {}<br><small style="font-weight: 400; color: var(--admin-text-muted, #64748b);">{}</small></div>',
            status_dot,
            obj.display_date,
            obj.formatted_date,
        )

    def image_thumbnail(self, obj):
        url = obj.image_url
        if url:
            return format_html(
                '<img src="{}" style="width: 50px; height: 35px; object-fit: cover; border-radius: 4px;" />',
                url
            )
        return "-"
    image_thumbnail.short_description = "Превью"

    @admin.display(description="Товары")
    def related_products_count(self, obj):
        cnt = obj.related_products.count()
        if cnt:
            return format_html('<span style="background: #e0f2fe; color: #0369a1; padding: 2px 7px; border-radius: 4px; font-weight: 600; font-size: 11px;">{} тов.</span>', cnt)
        return "—"

    @admin.display(description="Категории")
    def related_categories_count(self, obj):
        cnt = obj.related_categories.count()
        if cnt:
            return format_html('<span style="background: #fef3c7; color: #b45309; padding: 2px 7px; border-radius: 4px; font-weight: 600; font-size: 11px;">{} кат.</span>', cnt)
        return "—"
