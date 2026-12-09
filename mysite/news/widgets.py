"""
Современные виджеты выбора даты/времени для панели управления и форм ТМ «Сибсыр».

ModernDateTimePickerWidget — для полей DateTimeField (дата + время).
ModernDatePickerWidget     — для полей DateField (только дата).

Оба виджета включают:
  • фирменное оформление в стиле панели администратора ТМ «Сибсыр» (светлая и тёмная тема)
  • автоматическую подстановку текущего момента при создании новой записи (если allow_blank=False)
  • live-превью выбранного значения на русском языке с точным форматом и статусом публикации
  • панель быстрых пресетов (Сейчас / 09:00 / 14:00 / 18:00 / Вчера / Завтра / ±1 день)
"""

from django import forms
from django.utils import timezone
from django.utils.html import escape
from django.utils.safestring import mark_safe


# ---------------------------------------------------------------------------
# Общие стили (адаптированы под --admin-* токены светлой и тёмной темы + фронтенд)
# ---------------------------------------------------------------------------
_SHARED_CSS = """
<style id="sib-modern-datetime-picker-styles">
div.form-row:has(.modern-datetime-picker-wrapper) > div > .flex-container {
    align-items: start !important;
}
div.form-row:has(.modern-datetime-picker-wrapper) > div > .flex-container > label {
    padding-top: 12px !important;
}
.modern-datetime-picker-wrapper {
    display: flex;
    flex-direction: column;
    gap: 10px;
    max-width: 760px;
    width: 100%;
    padding: 12px 14px;
    margin: 2px 0 4px 0;
    border-radius: var(--admin-radius, 10px);
    background: var(--admin-card-header, #f8fafc);
    border: 1px solid var(--admin-border-color, #e2e8f0);
    box-sizing: border-box;
}
.mdp-top-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
}
.modern-datetime-picker-wrapper input.modern-datetime-input {
    font-family: inherit !important;
    font-size: 0.94rem !important;
    font-weight: 600 !important;
    line-height: 1.3 !important;
    padding: 8px 12px !important;
    min-height: 40px !important;
    height: auto !important;
    width: auto !important;
    min-width: 215px !important;
    max-width: 260px !important;
    border-radius: 8px !important;
    border: 1.5px solid var(--admin-input-border, #cbd5e1) !important;
    background: var(--admin-input-bg, #ffffff) !important;
    color: var(--admin-input-text, #0f172a) !important;
    box-shadow: var(--admin-shadow-sm, 0 1px 2px rgba(0, 0, 0, 0.05)) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
    color-scheme: light;
    cursor: pointer;
    box-sizing: border-box !important;
}
.modern-datetime-picker-wrapper input.modern-datetime-input[type="date"] {
    min-width: 175px !important;
    max-width: 215px !important;
}
.modern-datetime-picker-wrapper input.modern-datetime-input:hover {
    border-color: var(--admin-primary, #ff8400) !important;
}
.modern-datetime-picker-wrapper input.modern-datetime-input:focus {
    outline: none !important;
    border-color: var(--admin-primary, #ff8400) !important;
    box-shadow: 0 0 0 3px rgba(255, 132, 0, 0.18) !important;
}
html[data-theme="dark"] .modern-datetime-picker-wrapper input.modern-datetime-input,
body.theme-dark .modern-datetime-picker-wrapper input.modern-datetime-input {
    color-scheme: dark;
}
@media (prefers-color-scheme: dark) {
    html:not([data-theme="light"]) .modern-datetime-picker-wrapper input.modern-datetime-input {
        color-scheme: dark;
    }
}
.modern-datetime-picker-wrapper .datetime-live-preview {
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
    flex: 1 1 260px;
}
.mdp-chip {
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
.mdp-human {
    font-weight: 600;
    color: var(--admin-text-title, #0f172a);
}
.mdp-status {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    white-space: nowrap;
}
.mdp-status.is-published {
    background: var(--admin-success-soft, #ecfdf5);
    color: var(--admin-success, #10b981);
}
.mdp-status.is-scheduled {
    background: var(--admin-warning-soft, #fffbeb);
    color: var(--admin-warning, #f59e0b);
}
.mdp-status.is-muted {
    background: var(--admin-info-soft, #f0f9ff);
    color: var(--admin-info, #0ea5e9);
}
.mdp-status.is-error {
    background: var(--admin-danger-soft, #fef2f2);
    color: var(--admin-danger, #ef4444);
}
.modern-datetime-picker-wrapper .datetime-presets-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
}
.mdp-presets-label {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--admin-text-muted, #64748b);
    margin-right: 2px;
}
.mdp-presets-sep {
    width: 1px;
    height: 16px;
    background: var(--admin-border-color, #cbd5e1);
    margin: 0 2px;
    display: inline-block;
}
.mdp-preset-btn {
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
    line-height: 1.35;
    cursor: pointer;
    transition: all 0.15s ease;
    white-space: nowrap;
}
.mdp-preset-btn:hover {
    border-color: var(--admin-primary, #ff8400);
    color: var(--admin-primary, #ff8400);
    background: var(--admin-primary-soft, #fff7ed);
}
.mdp-preset-btn.is-primary {
    border-color: var(--admin-primary-border, #fed7aa);
    background: var(--admin-primary-soft, #fff7ed);
    color: var(--admin-primary, #ff8400);
}
.mdp-preset-btn.is-primary:hover {
    background: var(--admin-primary, #ff8400);
    border-color: var(--admin-primary, #ff8400);
    color: #ffffff;
}
.mdp-preset-btn.is-clear {
    border-style: dashed;
    color: var(--admin-text-muted, #64748b);
}
.mdp-preset-btn.is-clear:hover {
    border-color: var(--admin-danger, #ef4444);
    color: var(--admin-danger, #ef4444);
    background: var(--admin-danger-soft, #fef2f2);
}
@media (max-width: 640px) {
    .modern-datetime-picker-wrapper {
        padding: 10px 12px;
    }
    .modern-datetime-picker-wrapper input.modern-datetime-input {
        width: 100% !important;
        max-width: 100% !important;
    }
    .mdp-presets-sep {
        display: none;
    }
}
</style>
"""


# ---------------------------------------------------------------------------
# Общий JavaScript (инициализируется один раз на странице)
# ---------------------------------------------------------------------------
_SHARED_JS = """
<script>
if (typeof window._mdpInitialized === "undefined") {
    window._mdpInitialized = true;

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

    function _toInputValue(d, withTime) {
        const base = d.getFullYear() + "-" + _pad(d.getMonth() + 1) + "-" + _pad(d.getDate());
        return withTime ? base + "T" + _pad(d.getHours()) + ":" + _pad(d.getMinutes()) : base;
    }

    function _parseLocalValue(val, withTime) {
        if (!val) return null;
        const s = String(val).trim();
        if (withTime) {
            const m = /^(\\d{4})-(\\d{2})-(\\d{2})[T ](\\d{2}):(\\d{2})/.exec(s);
            if (!m) return null;
            const y = Number(m[1]), mo = Number(m[2]) - 1, da = Number(m[3]);
            const h = Number(m[4]), mi = Number(m[5]);
            const d = new Date(y, mo, da, h, mi, 0, 0);
            if (d.getFullYear() !== y || d.getMonth() !== mo || d.getDate() !== da) return null;
            return d;
        }
        const m = /^(\\d{4})-(\\d{2})-(\\d{2})$/.exec(s);
        if (!m) return null;
        const y = Number(m[1]), mo = Number(m[2]) - 1, da = Number(m[3]);
        const d = new Date(y, mo, da, 0, 0, 0, 0);
        if (d.getFullYear() !== y || d.getMonth() !== mo || d.getDate() !== da) return null;
        return d;
    }

    function _pluralDays(n) {
        const abs = Math.abs(n);
        const mod10 = abs % 10;
        const mod100 = abs % 100;
        if (mod10 === 1 && mod100 !== 11) return abs + " день";
        if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return abs + " дня";
        return abs + " дней";
    }

    function _formatPreview(d, withTime) {
        const day = d.getDate();
        const month = _MONTHS[d.getMonth()];
        const year = d.getFullYear();
        const weekday = _WEEKDAYS[d.getDay()];
        const shortDate = _pad(day) + "." + _pad(d.getMonth() + 1) + "." + year;

        if (!withTime) {
            const today = new Date();
            const todayMid = new Date(today.getFullYear(), today.getMonth(), today.getDate());
            const selMid = new Date(year, d.getMonth(), day);
            const diffDays = Math.round((selMid.getTime() - todayMid.getTime()) / 86400000);
            let badge = "";
            if (diffDays === 0) {
                badge = '<span class="mdp-status is-published">✓ Сегодня</span>';
            } else if (diffDays === -1) {
                badge = '<span class="mdp-status is-muted">Вчера</span>';
            } else if (diffDays === 1) {
                badge = '<span class="mdp-status is-scheduled">⏳ Завтра</span>';
            } else if (diffDays < 0) {
                badge = '<span class="mdp-status is-muted">' + _pluralDays(diffDays) + ' назад</span>';
            } else {
                badge = '<span class="mdp-status is-scheduled">⏳ Через ' + _pluralDays(diffDays) + '</span>';
            }
            return (
                '<span class="mdp-chip"><i class="bi bi-calendar3"></i>' + shortDate + '</span>' +
                '<span class="mdp-human">' + day + ' ' + month + ' ' + year + ' г. (' + weekday + ')</span>' +
                badge
            );
        }

        const h = _pad(d.getHours()), m = _pad(d.getMinutes());
        const now = new Date();
        const isFuture = d.getTime() > now.getTime() + 60000;
        const badge = isFuture
            ? '<span class="mdp-status is-scheduled"><i class="bi bi-hourglass-split"></i>Запланировано</span>'
            : '<span class="mdp-status is-published"><i class="bi bi-check-circle-fill"></i>Опубликовано</span>';

        return (
            '<span class="mdp-chip"><i class="bi bi-calendar-event"></i>' + shortDate + ' · ' + h + ':' + m + '</span>' +
            '<span class="mdp-human">' + day + ' ' + month + ' ' + year + ' г. (' + weekday + ')</span>' +
            badge
        );
    }

    window.mdpUpdatePreview = function(fieldId, withTime) {
        const input = document.getElementById(fieldId);
        const preview = document.getElementById("preview_" + fieldId);
        if (!input || !preview) return;
        const val = input.value;
        if (!val) {
            preview.innerHTML = '<span class="mdp-status is-muted"><i class="bi bi-calendar-x"></i>Дата не указана</span>';
            return;
        }
        const d = _parseLocalValue(val, withTime);
        if (!d) {
            preview.innerHTML = '<span class="mdp-status is-error"><i class="bi bi-exclamation-circle"></i>Неверный формат</span>';
            return;
        }
        preview.innerHTML = _formatPreview(d, withTime);
    };

    window.mdpApplyPreset = function(fieldId, preset, withTime) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        const now = new Date();
        let t = new Date();
        if (preset === "now") t = now;
        else if (preset === "today_9") t.setHours(9, 0, 0, 0);
        else if (preset === "today_14") t.setHours(14, 0, 0, 0);
        else if (preset === "today_18") t.setHours(18, 0, 0, 0);
        else if (preset === "yesterday") t.setDate(t.getDate() - 1);
        else if (preset === "tomorrow") t.setDate(t.getDate() + 1);
        input.value = _toInputValue(t, withTime);
        input.dispatchEvent(new Event("change", { bubbles: true }));
    };

    // Алиас обратной совместимости для старых вызовов и тестов
    window.applyDateTimePreset = function(fieldId, preset) {
        window.mdpApplyPreset(fieldId, preset, true);
    };

    window.mdpAdjustDays = function(fieldId, delta, withTime) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        let cur = _parseLocalValue(input.value, withTime) || new Date();
        cur.setDate(cur.getDate() + delta);
        input.value = _toInputValue(cur, withTime);
        input.dispatchEvent(new Event("change", { bubbles: true }));
    };

    window.mdpClearValue = function(fieldId, withTime) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        input.value = "";
        input.dispatchEvent(new Event("change", { bubbles: true }));
    };

    // Автоподстановка «Сейчас» для пустых полей при загрузке страницы
    window.mdpAutoFill = function(fieldId, withTime) {
        const input = document.getElementById(fieldId);
        if (!input) return;
        if (!input.value) {
            input.value = _toInputValue(new Date(), withTime);
            input.dispatchEvent(new Event("change", { bubbles: true }));
        }
    };
}
</script>
"""


def _render_picker(name, value, attrs, field_id, with_time, fmt_value_fn, allow_blank=False):
    """Общий рендер пикера для DateTimeField и DateField."""
    input_type = "datetime-local" if with_time else "date"
    input_attrs = dict(attrs or {})
    input_attrs.setdefault("id", field_id)
    input_attrs["type"] = input_type
    input_attrs["name"] = name
    existing_cls = input_attrs.get("class", "")
    input_attrs["class"] = f"{existing_cls} modern-datetime-input".strip()

    input_value = fmt_value_fn(value) if value else ""
    safe_id = escape(field_id)

    attr_parts = []
    for k, v in input_attrs.items():
        if v is None or v is False or k == "value":
            continue
        if v is True:
            attr_parts.append(escape(k))
        else:
            attr_parts.append(f'{escape(k)}="{escape(v)}"')
    attr_str = " ".join(attr_parts)
    input_html = f'<input {attr_str} value="{escape(input_value)}">'

    with_time_js = "true" if with_time else "false"
    clear_btn_html = (
        f'<button type="button" class="mdp-preset-btn is-clear" '
        f'onclick="mdpClearValue(\'{safe_id}\',{with_time_js})" title="Очистить дату">'
        f'<i class="bi bi-x-lg"></i> Очистить</button>'
        if allow_blank else ""
    )

    if with_time:
        presets_html = f"""
        <div class="datetime-presets-bar">
            <span class="mdp-presets-label"><i class="bi bi-lightning-charge-fill"></i> Быстро:</span>
            <button type="button" class="mdp-preset-btn is-primary"
                    onclick="mdpApplyPreset('{safe_id}','now',true)">
                <i class="bi bi-clock"></i> Сейчас
            </button>
            <span class="mdp-presets-sep" aria-hidden="true"></span>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','today_9',true)">
                <i class="bi bi-sunrise"></i> 09:00
            </button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','today_14',true)">
                <i class="bi bi-sun"></i> 14:00
            </button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','today_18',true)">
                <i class="bi bi-sunset"></i> 18:00
            </button>
            <span class="mdp-presets-sep" aria-hidden="true"></span>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','yesterday',true)">
                <i class="bi bi-calendar-minus"></i> Вчера
            </button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','tomorrow',true)">
                <i class="bi bi-calendar-plus"></i> Завтра
            </button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',-1,true)">−1 день</button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',1,true)">+1 день</button>
            {clear_btn_html}
        </div>"""
    else:
        presets_html = f"""
        <div class="datetime-presets-bar">
            <span class="mdp-presets-label"><i class="bi bi-lightning-charge-fill"></i> Быстро:</span>
            <button type="button" class="mdp-preset-btn is-primary"
                    onclick="mdpApplyPreset('{safe_id}','now',false)">
                <i class="bi bi-calendar-check"></i> Сегодня
            </button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','yesterday',false)">
                <i class="bi bi-calendar-minus"></i> Вчера
            </button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpApplyPreset('{safe_id}','tomorrow',false)">
                <i class="bi bi-calendar-plus"></i> Завтра
            </button>
            <span class="mdp-presets-sep" aria-hidden="true"></span>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',-1,false)">−1 день</button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',1,false)">+1 день</button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',-7,false)">−1 нед.</button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',7,false)">+1 нед.</button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',-30,false)">−1 мес.</button>
            <button type="button" class="mdp-preset-btn"
                    onclick="mdpAdjustDays('{safe_id}',30,false)">+1 мес.</button>
            {clear_btn_html}
        </div>"""

    autofill_js = (
        "// allow_blank: auto-fill disabled for optional date"
        if allow_blank
        else "if (!inp.value) { mdpAutoFill(fid, wt); }"
    )

    html = f"""
{_SHARED_CSS}
{_SHARED_JS}
<div class="modern-datetime-picker-wrapper" id="wrap_{safe_id}">
    <div class="mdp-top-row">
        {input_html}
        <div class="datetime-live-preview" id="preview_{safe_id}">
            <span class="mdp-status is-muted">Загрузка даты...</span>
        </div>
    </div>
    {presets_html}
</div>
<script>
(function() {{
    const fid = "{safe_id}";
    const wt = {with_time_js};
    const inp = document.getElementById(fid);
    if (!inp) return;
    {autofill_js}
    inp.addEventListener("input", function() {{ mdpUpdatePreview(fid, wt); }});
    inp.addEventListener("change", function() {{ mdpUpdatePreview(fid, wt); }});
    mdpUpdatePreview(fid, wt);
}})();
</script>
"""
    return mark_safe(html)


# ---------------------------------------------------------------------------
# Виджет для DateTimeField
# ---------------------------------------------------------------------------
class ModernDateTimePickerWidget(forms.DateTimeInput):
    """
    Современный пикер даты+времени для полей DateTimeField.
    • Фирменный стиль панели управления ТМ «Сибсыр» (светлая и тёмная тема).
    • Автозаполняет пустые поля текущим моментом (если allow_blank=False).
    • Live-превью на русском: «09.12.2026 · 14:00 | 9 декабря 2026 г. (Среда) | ✓ Опубликовано».
    • Быстрые пресеты: Сейчас, 09:00, 14:00, 18:00, Вчера, Завтра, ±1 день.
    """
    input_type = "datetime-local"

    def __init__(self, attrs=None, format="%Y-%m-%dT%H:%M", allow_blank=False):
        super().__init__(attrs=attrs or {}, format=format)
        self.allow_blank = allow_blank

    def format_value(self, value):
        if value is None:
            return ""
        if hasattr(value, "strftime"):
            if timezone.is_aware(value):
                value = timezone.localtime(value)
            return value.strftime("%Y-%m-%dT%H:%M")
        return str(value)

    def render(self, name, value, attrs=None, renderer=None):
        merged_attrs = dict(self.attrs or {})
        if attrs:
            merged_attrs.update(attrs)
        field_id = merged_attrs.get("id", f"id_{name}")
        return _render_picker(
            name=name,
            value=value,
            attrs=merged_attrs,
            field_id=field_id,
            with_time=True,
            fmt_value_fn=self.format_value,
            allow_blank=getattr(self, "allow_blank", False),
        )


# ---------------------------------------------------------------------------
# Виджет для DateField (только дата, без времени)
# ---------------------------------------------------------------------------
class ModernDatePickerWidget(forms.DateInput):
    """
    Современный пикер только даты для полей DateField (start_date, end_date, valid_from и т.д.).
    • Фирменный стиль панели управления ТМ «Сибсыр» (светлая и тёмная тема).
    • Автозаполняет пустые поля сегодняшней датой (если allow_blank=False).
    • Live-превью на русском: «09.12.2026 | 9 декабря 2026 г. (Среда) | ✓ Сегодня».
    • Быстрые пресеты: Сегодня, Вчера, Завтра, ±1 день, ±1 нед., ±1 мес.
    """
    input_type = "date"

    def __init__(self, attrs=None, format="%Y-%m-%d", allow_blank=False):
        super().__init__(attrs=attrs or {}, format=format)
        self.allow_blank = allow_blank

    def format_value(self, value):
        if value is None:
            return ""
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        return str(value)

    def render(self, name, value, attrs=None, renderer=None):
        merged_attrs = dict(self.attrs or {})
        if attrs:
            merged_attrs.update(attrs)
        field_id = merged_attrs.get("id", f"id_{name}")
        return _render_picker(
            name=name,
            value=value,
            attrs=merged_attrs,
            field_id=field_id,
            with_time=False,
            fmt_value_fn=self.format_value,
            allow_blank=getattr(self, "allow_blank", False),
        )
