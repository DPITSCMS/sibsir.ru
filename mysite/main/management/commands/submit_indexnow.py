"""
Django management-команда для массовой отправки всех активных URL сайта
в поисковые системы Яндекс и Bing через протокол IndexNow.
"""
from django.core.management.base import BaseCommand
from main.indexnow import collect_all_site_urls, submit_urls_to_indexnow


class Command(BaseCommand):
    help = "Отправляет все публичные URL сайта (или указанные URL) в Яндекс и Bing через IndexNow"

    def add_arguments(self, parser):
        parser.add_argument(
            "--url",
            action="append",
            dest="urls",
            help="Конкретный URL для отправки (можно указать несколько раз). Если не задан — отправляются все URL сайта.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Показать список URL без фактической отправки в IndexNow.",
        )

    def handle(self, *args, **options):
        custom_urls = options.get("urls")
        urls = custom_urls if custom_urls else collect_all_site_urls()

        self.stdout.write(f"Найдено URL для отправки: {len(urls)}")
        if options.get("dry_run"):
            for u in urls:
                self.stdout.write(f"  - {u}")
            self.stdout.write(self.style.SUCCESS("Dry-run завершен."))
            return

        results = submit_urls_to_indexnow(urls, async_req=False)
        for endpoint, res in results.items():
            if isinstance(res, dict) and res.get("success"):
                self.stdout.write(self.style.SUCCESS(f"[OK] {endpoint}: HTTP {res.get('status_code')}"))
            else:
                self.stdout.write(self.style.WARNING(f"[WARN] {endpoint}: {res}"))
