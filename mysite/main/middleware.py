"""
Middleware для перенаправлений (301/302) устаревших, альтернативных и ошибочных URL.
"""
from django.http import HttpResponsePermanentRedirect


# Карта постоянных 301-перенаправлений для типовых старых/ошибочных адресов
PERMANENT_REDIRECTS = {
    "/index.html": "/",
    "/index.htm": "/",
    "/index.php": "/",
    "/home": "/",
    "/home/": "/",
    "/main": "/",
    "/main/": "/",
    "/shop": "/catalog/",
    "/shop/": "/catalog/",
    "/products": "/catalog/",
    "/products/": "/catalog/",
    "/katalog": "/catalog/",
    "/katalog/": "/catalog/",
    "/category": "/categories/",
    "/category/": "/categories/",
    "/contact": "/contacts/",
    "/contact/": "/contacts/",
    "/kontakty": "/contacts/",
    "/kontakty/": "/contacts/",
    "/dostavka": "/delivery/",
    "/dostavka/": "/delivery/",
    "/o-kompanii": "/about/",
    "/o-kompanii/": "/about/",
    "/company": "/about/",
    "/company/": "/about/",
    "/otzyvy": "/reviews/",
    "/otzyvy/": "/reviews/",
    "/novosti": "/news/",
    "/novosti/": "/news/",
    "/stati": "/articles/",
    "/stati/": "/articles/",
    "/login": "/accounts/login/",
    "/login/": "/accounts/login/",
    "/signin": "/accounts/login/",
    "/signin/": "/accounts/login/",
    "/register": "/accounts/register/",
    "/register/": "/accounts/register/",
    "/signup": "/accounts/register/",
    "/signup/": "/accounts/register/",
    "/profile": "/accounts/profile/",
    "/profile/": "/accounts/profile/",
    "/cabinet": "/accounts/profile/",
    "/cabinet/": "/accounts/profile/",
    "/lk": "/accounts/profile/",
    "/lk/": "/accounts/profile/",
    "/logout": "/accounts/logout/",
    "/logout/": "/accounts/logout/",
    "/cart": "/catalog/",
    "/cart/": "/catalog/",
    "/basket": "/catalog/",
    "/basket/": "/catalog/",
}


class UrlRedirectMiddleware:
    """
    Выполняет 301-перенаправление для известных устаревших адресов и частых опечаток,
    сохраняя query string (например, UTM-метки или ?next=...).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        target = PERMANENT_REDIRECTS.get(path) or PERMANENT_REDIRECTS.get(path.lower())
        if target and target != path:
            query_string = request.META.get("QUERY_STRING", "")
            if query_string:
                target = f"{target}?{query_string}"
            return HttpResponsePermanentRedirect(target)

        return self.get_response(request)


NOINDEX_NOFOLLOW_PREFIXES = (
    "/admin/",
    "/admin-backups/",
    "/admin-tinymce-upload/",
    "/tinymce/",
    "/accounts/",
    "/shop/",
    "/api/",
    "/captcha/",
    "/errors/",
    "/order/",
    "/callback/",
    "/reviews/create/",
    "/news/add/",
)


class SeoHeadersMiddleware:
    """
    Добавляет HTTP-заголовки для поисковых роботов (Googlebot, YandexBot):
    - X-Robots-Tag: noindex, nofollow для служебных, приватных разделов и ответов с ошибками (4xx/5xx).
    - X-Robots-Tag: noindex, follow для страницы внутреннего поиска (/search/).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if "X-Robots-Tag" in response:
            return response

        path = request.path
        if response.status_code >= 400:
            response["X-Robots-Tag"] = "noindex, nofollow"
        elif path.startswith("/search/"):
            response["X-Robots-Tag"] = "noindex, follow"
        elif any(path.startswith(prefix) for prefix in NOINDEX_NOFOLLOW_PREFIXES) or (
            path.startswith("/news/") and path.endswith("/edit/")
        ):
            response["X-Robots-Tag"] = "noindex, nofollow"

        return response
