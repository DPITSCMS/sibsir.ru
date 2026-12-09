"""
Современный виджет отображаемой даты для статей в панели администратора Django.

Особенности:
  • Автоматически подставляет текущую дату при создании новой статьи
  • Удобный выбор через нативный календарь (<input type="date">)
  • Live-превью: точный формат на сайте (ДД.ММ.ГГГГ), русская дата, день недели и статус
  • Быстрые пресеты: Сегодня, Вчера, Завтра, ±1 день, ±1 неделя
  • Полная поддержка светлой и тёмной темы панели управления ТМ «Сибсыр»
"""

from django import forms
from django.utils.html import escape
from django.utils.safestring import mark_safe
from .models import parse_article_date


_WIDGET_STYLE = """
<style id="sib-article-date-widget-styles">
.field-date_str > div > .flex-container {
    align-items: start !important;
}
.field-date_str > div > .flex-container > label {
    padding-top: 12px !important;
}
.sib-art-date-wrap {
    display: flex;
    flex-direction: column;
    gap: 10px;
    max-width: 680px;
    padding: 12px 14px;
    border-radius: var(--admin-radius, 10px);
    background: var(--admin-card-header, #f8fafc);
    border: 1px solid var(--admin-border-color, #e2e8f0);
    box-sizing: border-box;
}
.sib-art-date-top {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}
.sib-art-date-input {
    font-family: inherit !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    padding: 8px 12px !important;
    min-height: 40px !important;
    width: auto !important;
    min-width: 175px !important;
    max-width: 210px !important;
    border-radius: 8px !important;
    border: 1.5px solid var(--admin-input-border, #cbd5e1) !important;
    background: var(--admin-input-bg, #ffffff) !important;
    color: var(--admin-input-text, #0f172a) !important;
    box-shadow: var(--admin-shadow-sm, 0 1px 2px rgba(0, 0, 0, 0.05)) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
    color-scheme: light;
    cursor: pointer;
}
.sib-art-date-input:hover {
    border-color: var(--admin-primary, #ff8400) !important;
}
.sib-art-date-input:focus {
    outline: none !important;
    border-color: var(--admin-primary, #ff8400) !important;
    box-shadow: 0 0 0 3px rgba(255, 132, 0, 0.18) !important;
}
html[data-theme="dark"] .sib-art-date-input,
body.theme-dark .sib-art-date-input {
    color-scheme: dark;
}
@media (prefers-color-scheme: dark) {
    html:not([data-theme="light"]) .sib-art-date-input {
        color-scheme: dark;
    }
}
.sib-art-date-preview {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    padding: 7px 12px;
    min-height: 40px;
    border-radius: 8px;
    background: var(--admin-card-bg, #ffffff);
    border: 1px solid var(--admin-border-color, #e2e8f0);
    color: var(--admin-text-main, #1e293b);
    font-size: 0.84rem;
    line-height: 1.35;
    box-sizing: border-box;
    flex: 1 1 240px;
}
.sib-art-date-site-chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 8px;
    border-radius: 6px;
    background: var(--admin-primary-soft, #fff7ed);
    border: 1px solid var(--admin-primary-border, #fed7aa);
    color: var(--admin-primary, #ff8400);
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    font-size: 0.82rem;
    white-space: nowrap;
}
.sib-art-date-human {
    font-weight: 600;
    color: var(--admin-text-title, #0f172a);
}
.sib-art-date-status {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    white-space: nowrap;
}
.sib-art-date-status.is-today {
    background: var(--admin-success-soft, #ecfdf5);
    color: var(--admin-success, #10b981);
}
.sib-art-date-status.is-past {
    background: var(--admin-info-soft, #f0f9ff);
    color: var(--admin-info, #0ea5e9);
}
.sib-art-date-status.is-future {
    background: var(--admin-warning-soft, #fffbeb);
    color: var(--admin-warning, #f59e0b);
}
.sib-art-date-status.is-auto {
    background: var(--admin-purple-soft, #f5f3ff);
    color: var(--admin-purple, #8b5cf6);
}
.sib-art-date-presets {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
}
.sib-art-date-presets-label {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--admin-text-muted, #64748b);
    margin-right: 2px;
}
.sib-art-date-btn {
    appearance: none;
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid var(--admin-border-color, #cbd5e1);
    background: var(--admin-card-bg, #ffffff);
    color: var(--admin-text-main, #1e293b);
    font-family: inherit;
    font-size: 0.76rem;
    font-weight: 600;
    line-height: 1.3;
    cursor: pointer;
    transition: all 0.15s ease;
}
.sib-art-date-btn:hover {
    border-color: var(--admin-primary, #ff8400);
    color: var(--admin-primary, #ff8400);
    background: var(--admin-primary-soft, #fff7ed);
}
.sib-art-date-btn.is-primary {
    border-color: var(--admin-primary-border, #fed7aa);
    background: var(--admin-primary-soft, #fff7ed);
    color: var(--admin-primary, #ff8400);
}
.sib-art-date-btn.is-primary:hover {
    background: var(--admin-primary, #ff8400);
    border-color: var(--admin-primary, #ff8400);
    color: #ffffff;
}
</style>
"""


_WIDGET_JS = """
<script>
if (typeof window._sibArtDateInit === "undefined") {
    window._sibArtDateInit = true;

    const _MONTHS = [
        "января", "февраля", "марта", "апреля", "мая", "июня",
        "июля", "августа", "сентября", "октября", "ноября", "декабря"
    ];
    const _WEEKDAYS = [
        "Воскресенье", "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота"
    ];

    function _pad(n) {
        return String(n).padStart(2, "0");
    }

    function _todayLocal() {
        const now = new Date();
        return new Date(now.getFullYear(), now.getMonth(), now.getDate());
    }

    function _toIso(d) {
        return d.getFullYear() + "-" + _pad(d.getMonth() + 1) + "-" + _pad(d.getDate());
    }

    function _toRu(d) {
        return _pad(d.getDate()) + "." + _pad(d.getMonth() + 1) + "." + d.getFullYear();
    }

    function _parseIsoLocal(val) {
        const m = /^(\\d{4})-(\\d{2})-(\\d{2})$/.exec((val || "").trim());
        if (!m) return null;
        const y = Number(m[1]), mo = Number(m[2]) - 1, da = Number(m[3]);
        const d = new Date(y, mo, da);
        if (d.getFullYear() !== y || d.getMonth() !== mo || d.getDate() !== da) return null;
        return d;
    }

    function _escapeHtml(str) {
        return String(str)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    function _pluralDays(n) {
        const abs = Math.abs(n);
        const mod10 = abs % 10;
        const mod100 = abs % 100;
        if (mod10 === 1 && mod100 !== 11) return abs + " день";
        if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return abs + " дня";
        return abs + " дней";
    }

    window.sibArtDateUpdatePreview = function(fieldId) {
        const input = document.getElementById(fieldId);
        const preview = document.getElementById("preview_" + fieldId);
        const todayBtn = document.getElementById("btn_today_" + fieldId);
        if (!input || !preview) return;

        const today = _todayLocal();
        const val = (input.value || "").trim();

        if (!val) {
            const todayRu = _toRu(today);
            preview.innerHTML =
                '<span class="sib-art-date-site-chip"><i class="bi bi-magic"></i>Авто: ' + todayRu + '</span>' +
                '<span class="sib-art-date-status is-auto">⚡ Подставится при сохранении</span>';
            if (todayBtn) todayBtn.classList.remove("is-primary");
            return;
        }

        const d = _parseIsoLocal(val);
        if (!d) {
            preview.innerHTML =
                '<span class="sib-art-date-site-chip"><i class="bi bi-calendar3"></i>' + _escapeHtml(val) + '</span>' +
                '<span class="sib-art-date-status is-past">Ручной формат</span>';
            if (todayBtn) todayBtn.classList.remove("is-primary");
            return;
        }

        const ruDate = _toRu(d);
        const humanDate = d.getDate() + " " + _MONTHS[d.getMonth()] + " " + d.getFullYear() + " г. (" + _WEEKDAYS[d.getDay()] + ")";
        const diffDays = Math.round((d.getTime() - today.getTime()) / 86400000);

        let statusHtml = "";
        if (diffDays === 0) {
            statusHtml = '<span class="sib-art-date-status is-today">✓ Сегодня (авто)</span>';
        } else if (diffDays === -1) {
            statusHtml = '<span class="sib-art-date-status is-past">Вчера</span>';
        } else if (diffDays === 1) {
            statusHtml = '<span class="sib-art-date-status is-future">⏳ Завтра</span>';
        } else if (diffDays < 0) {
            statusHtml = '<span class="sib-art-date-status is-past">' + _pluralDays(diffDays) + ' назад</span>';
        } else {
            statusHtml = '<span class="sib-art-date-status is-future">⏳ Через ' + _pluralDays(diffDays) + '</span>';
        }

        preview.innerHTML =
            '<span class="sib-art-date-site-chip" title="Так дата отобразится на сайте">' +
                '<i class="bi bi-calendar3"></i>На сайте: ' + ruDate +
            '</span>' +
            '<span class="sib-art-date-human">' + humanDate + '</span>' +
            statusHtml;

        if (todayBtn) {
            todayBtn.classList.toggle("is-primary", diffDays === 0);
        }
    };

    window.sibArtDateSetPreset = function(fieldId, preset) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        const target = _todayLocal();
        if (preset === "yesterday") target.setDate(target.getDate() - 1);
        else if (preset === "tomorrow") target.setDate(target.getDate() + 1);
        input.value = _toIso(target);
        input.dispatchEvent(new Event("change", { bubbles: true }));
    };

    window.sibArtDateAdjust = function(fieldId, deltaDays) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        const base = _parseIsoLocal(input.value) || _todayLocal();
        base.setDate(base.getDate() + deltaDays);
        input.value = _toIso(base);
        input.dispatchEvent(new Event("change", { bubbles: true }));
    };

    window.sibArtDateAutoFill = function(fieldId) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        if (!input.value) {
            input.value = _toIso(_todayLocal());
        }
        window.sibArtDateUpdatePreview(fieldId);
    };
}
</script>
"""


class ArticleDisplayDateWidget(forms.Widget):
    """
    Виджет выбора отображаемой даты для Article.date_str.
    Преобразует хранимое значение формата «ДД.ММ.ГГГГ» в HTML5 <input type="date"> («ГГГГ-ММ-ДД»),
    показывает live-превью точного отображения на сайте и автоматически подставляет сегодняшнюю дату.
    """

    def format_iso_value(self, value):
        parsed = parse_article_date(value)
        if parsed is not None:
            return parsed.strftime("%Y-%m-%d")
        return None

    def render(self, name, value, attrs=None, renderer=None):
        input_attrs = dict(self.attrs or {})
        if attrs:
            input_attrs.update(attrs)

        field_id = input_attrs.get("id", f"id_{name}")
        iso_value = self.format_iso_value(value)
        raw_str = str(value).strip() if value is not None else ""

        # Если в старой записи оказался нестандартный не-датовый текст — бережно сохраняем его через text input
        if raw_str and iso_value is None:
            safe_id = escape(field_id)
            safe_name = escape(name)
            safe_val = escape(raw_str)
            return mark_safe(
                f'{_WIDGET_STYLE}{_WIDGET_JS}'
                f'<div class="sib-art-date-wrap">'
                f'  <div class="sib-art-date-top">'
                f'    <input type="text" id="{safe_id}" name="{safe_name}" value="{safe_val}" class="vTextField sib-art-date-input">'
                f'    <span class="sib-art-date-status is-past">Произвольный текстовый формат</span>'
                f'  </div>'
                f'</div>'
            )

        safe_id = escape(field_id)
        safe_name = escape(name)
        safe_val = escape(iso_value or "")

        extra_attrs = []
        for k, v in input_attrs.items():
            if k in ("id", "name", "type", "value", "class") or v is None or v is False:
                continue
            if v is True:
                extra_attrs.append(escape(k))
            else:
                extra_attrs.append(f'{escape(k)}="{escape(v)}"')
        extra_attr_str = (" " + " ".join(extra_attrs)) if extra_attrs else ""

        existing_cls = input_attrs.get("class", "")
        cls_attr = escape(f"{existing_cls} sib-art-date-input".strip())

        html = f"""
{_WIDGET_STYLE}
{_WIDGET_JS}
<div class="sib-art-date-wrap" id="wrap_{safe_id}">
    <div class="sib-art-date-top">
        <input type="date" id="{safe_id}" name="{safe_name}" value="{safe_val}" class="{cls_attr}"{extra_attr_str}>
        <div class="sib-art-date-preview" id="preview_{safe_id}">
            <span class="sib-art-date-status is-auto">Загрузка даты...</span>
        </div>
    </div>
    <div class="sib-art-date-presets">
        <span class="sib-art-date-presets-label"><i class="bi bi-lightning-charge-fill"></i> Быстро:</span>
        <button type="button" id="btn_today_{safe_id}" class="sib-art-date-btn is-primary"
                onclick="sibArtDateSetPreset('{safe_id}', 'today')">
            <i class="bi bi-calendar-check"></i> Сегодня
        </button>
        <button type="button" class="sib-art-date-btn"
                onclick="sibArtDateSetPreset('{safe_id}', 'yesterday')">
            <i class="bi bi-calendar-minus"></i> Вчера
        </button>
        <button type="button" class="sib-art-date-btn"
                onclick="sibArtDateSetPreset('{safe_id}', 'tomorrow')">
            <i class="bi bi-calendar-plus"></i> Завтра
        </button>
        <button type="button" class="sib-art-date-btn"
                onclick="sibArtDateAdjust('{safe_id}', -1)">−1 день</button>
        <button type="button" class="sib-art-date-btn"
                onclick="sibArtDateAdjust('{safe_id}', 1)">+1 день</button>
        <button type="button" class="sib-art-date-btn"
                onclick="sibArtDateAdjust('{safe_id}', -7)">−1 нед.</button>
        <button type="button" class="sib-art-date-btn"
                onclick="sibArtDateAdjust('{safe_id}', 7)">+1 нед.</button>
    </div>
</div>
<script>
(function() {{
    const fid = "{safe_id}";
    const inp = document.getElementById(fid);
    if (!inp) return;
    if (!inp.value) {{
        sibArtDateAutoFill(fid);
    }} else {{
        sibArtDateUpdatePreview(fid);
    }}
    inp.addEventListener("input", function() {{ sibArtDateUpdatePreview(fid); }});
    inp.addEventListener("change", function() {{ sibArtDateUpdatePreview(fid); }});
}})();
</script>
"""
        return mark_safe(html)
