import re
from django import forms
from .models import (
    Article,
    get_default_article_date,
    parse_article_date,
)
from .widgets import ArticleDisplayDateWidget


_NUMERIC_DATE_LIKE_RE = re.compile(r"^[\d./-]+$")


class ArticleAdminForm(forms.ModelForm):
    """Форма редактирования статьи с автоматической датой и календарным пикером."""

    date_str = forms.CharField(
        label="Отображаемая дата",
        required=False,
        max_length=50,
        initial=get_default_article_date,
        widget=ArticleDisplayDateWidget(),
        help_text=(
            "Подставляется автоматически (текущая дата в формате ДД.ММ.ГГГГ). "
            "Можно выбрать любую дату через календарь или оставить пустым — тогда при сохранении подставится сегодняшняя дата."
        ),
    )

    class Meta:
        model = Article
        fields = "__all__"

    def clean_date_str(self):
        raw = (self.cleaned_data.get("date_str") or "").strip()
        if not raw:
            return get_default_article_date()

        parsed = parse_article_date(raw)
        if parsed is not None:
            return parsed.strftime("%d.%m.%Y")

        if _NUMERIC_DATE_LIKE_RE.match(raw):
            raise forms.ValidationError(
                "Некорректная дата. Выберите дату в календаре или введите её в формате ДД.ММ.ГГГГ (например, 09.12.2026)."
            )

        return raw
