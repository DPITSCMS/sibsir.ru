"""
Обработчики страниц ошибок (403, 404, 500, 502, 503) для ТМ «Сибсыр».
- 404 и 403 используют базовый шаблон сайта (base.html) с фирменным дизайном и автоперенаправлением.
- 500, 502 и 503 полностью автономны (не зависят от БД и context processors), чтобы
  корректно отображаться даже при критических сбоях сервера или базы данных.
"""
from urllib.parse import quote
from django.shortcuts import render
from django.urls import reverse


DEFAULT_SUPPORT_CONTACTS = {
    "brand_name": "ТМ «Сибсыр»",
    "brand_short_name": "Сибсыр",
    "support_phone": "8 (3812) 43-35-36",
    "support_phone_href": "+73812433536",
    "support_email": "sibs@list.ru",
    "support_address": "г. Омск, ул. Зеленая, 16",
    "support_hours": "Пн–Пт 08:00–17:00, Сб 08:00–14:00 (Омск)",
}


def _get_safe_support_context():
    """
    Безопасно получает контакты поддержки из SiteSettings.
    При любых ошибках БД возвращает резервные значения по умолчанию.
    """
    ctx = dict(DEFAULT_SUPPORT_CONTACTS)
    try:
        from main.models import SiteSettings

        settings_obj = SiteSettings.get_solo()
        if settings_obj:
            if settings_obj.brand_name:
                ctx["brand_name"] = settings_obj.brand_name
            if settings_obj.brand_short_name:
                ctx["brand_short_name"] = settings_obj.brand_short_name
            if settings_obj.phone:
                ctx["support_phone"] = settings_obj.phone
                digits = "".join(ch for ch in settings_obj.phone if ch.isdigit())
                if len(digits) == 11 and digits.startswith("8"):
                    digits = "7" + digits[1:]
                if digits:
                    ctx["support_phone_href"] = f"+{digits}"
            if settings_obj.email:
                ctx["support_email"] = settings_obj.email
            if settings_obj.address:
                ctx["support_address"] = settings_obj.address
    except Exception:
        pass
    return ctx


def _resolve_status(request, default_status):
    """
    В режиме предпросмотра (?preview=1) позволяет вернуть 200 OK,
    во всех остальных случаях возвращает честный HTTP-код ошибки.
    """
    if request.GET.get("preview") == "1":
        return 200
    return default_status


def error_404(request, exception=None):
    """Страница 404 — страница не найдена."""
    status_code = _resolve_status(request, 404)
    context = {
        "error_code": 404,
        "requested_path": request.path,
        "redirect_url": reverse("main:index"),
        "redirect_label": "главную страницу",
        "redirect_delay": 15,
    }
    return render(request, "404.html", context, status=status_code)


def error_403(request, exception=None):
    """Страница 403 — доступ запрещен."""
    status_code = _resolve_status(request, 403)
    current_path = request.get_full_path()
    login_url = reverse("accounts:login")
    logout_url = reverse("accounts:logout")
    home_url = reverse("main:index")

    # Если страница открыта напрямую как /errors/403/, не зацикливаем next
    next_target = home_url if request.path.startswith("/errors/") else current_path
    login_with_next = f"{login_url}?next={quote(next_target, safe='/')}"
    switch_account_url = f"{logout_url}?next={quote(login_with_next, safe='/?=&')}"

    if getattr(request, "user", None) and request.user.is_authenticated:
        redirect_url = home_url
        redirect_label = "главную страницу"
    else:
        redirect_url = login_with_next
        redirect_label = "страницу входа"

    context = {
        "error_code": 403,
        "requested_path": request.path,
        "login_with_next": login_with_next,
        "switch_account_url": switch_account_url,
        "redirect_url": redirect_url,
        "redirect_label": redirect_label,
        "redirect_delay": 15,
    }
    return render(request, "403.html", context, status=status_code)


def error_500(request):
    """Страница 500 — внутренняя ошибка сервера (автономный шаблон)."""
    status_code = _resolve_status(request, 500)
    context = _get_safe_support_context()
    context.update({
        "error_code": 500,
        "redirect_url": "/",
        "redirect_label": "главную страницу",
        "redirect_delay": 20,
    })
    return render(request, "500.html", context, status=status_code)


def error_502(request):
    """Страница 502 — временный сбой шлюза / перезапуск сервера."""
    status_code = _resolve_status(request, 502)
    context = _get_safe_support_context()
    context.update({
        "error_code": 502,
        "redirect_url": "/",
        "redirect_label": "главную страницу",
        "redirect_delay": 15,
    })
    return render(request, "502.html", context, status=status_code)


def error_503(request):
    """Страница 503 — технические работы или временная перегрузка."""
    status_code = _resolve_status(request, 503)
    context = _get_safe_support_context()
    context.update({
        "error_code": 503,
        "redirect_url": "/",
        "redirect_label": "главную страницу",
        "redirect_delay": 20,
    })
    response = render(request, "503.html", context, status=status_code)
    if status_code == 503:
        response["Retry-After"] = "300"
    return response
