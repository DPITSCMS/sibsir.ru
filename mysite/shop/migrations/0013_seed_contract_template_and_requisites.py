from django.db import migrations


def seed_contract_template_and_requisites(apps, schema_editor):
    from shop.contract_service import DEFAULT_CONTRACT_BODY_HTML, DEFAULT_SPECIFICATION_HTML

    WholesaleContractTemplate = apps.get_model("shop", "WholesaleContractTemplate")
    if not WholesaleContractTemplate.objects.exists():
        WholesaleContractTemplate.objects.create(
            name="Договор поставки ИП Нахшкарян (основной бланк)",
            is_default=True,
            is_active=True,
            default_city="г. Омск",
            default_shipment_address="г. Омск, ул. Зелёная, д. 16",
            default_valid_until="« 31 » декабря 2026 года",
            body_html=DEFAULT_CONTRACT_BODY_HTML,
            specification_html=DEFAULT_SPECIFICATION_HTML,
        )

    SiteSettings = apps.get_model("main", "SiteSettings")
    for s in SiteSettings.objects.all():
        updated = False
        # Заменяем старые демо-реквизиты на официальные из нового бланка ИП Нахшкарян А.Л.
        demo_replacements = {
            "seller_inn": ("550119874521", "550306494105"),
            "seller_ogrn": ("318554300045612", "304550323600012"),
            "seller_bank": ("Омское отделение №8634 ПАО Сбербанк г. Омск", "Филиал «Центральный» Банка ВТБ (ПАО) г. Москва"),
            "seller_bik": ("045209673", "044525411"),
            "seller_account": ("40802810445000012345", "40802810812184213470"),
            "seller_corr_account": ("30101810900000000673", "30101810145250000411"),
            "seller_director": ("Нахшкарян А.Л.", "А. Л. Нахшкарян"),
            "seller_accountant": ("Нахшкарян А.Л.", "А. Л. Нахшкарян"),
        }
        for field, (old_demo, real_val) in demo_replacements.items():
            cur = getattr(s, field, "")
            if cur == old_demo or not cur:
                setattr(s, field, real_val)
                updated = True
        if not s.seller_full_name:
            s.seller_full_name = "Индивидуальный предприниматель Нахшкарян Ашот Лерникович"
            updated = True
        if not s.seller_representative:
            s.seller_representative = "Нахшкарян Ашота Лерниковича"
            updated = True
        if not s.seller_basis:
            s.seller_basis = "Свидетельства ЦН №75259 от 10.05.2001 г."
            updated = True
        if not s.seller_legal_address:
            s.seller_legal_address = "644006, г. Омск, ул. Братская, д. 11/1, кв. 12"
            updated = True
        if not s.seller_contract_phones:
            s.seller_contract_phones = "43-35-36, 40-94-94"
            updated = True
        if updated:
            s.save()


class Migration(migrations.Migration):

    dependencies = [
        ("main", "0018_sitesettings_seller_basis_and_more"),
        ("shop", "0012_wholesalecontracttemplate_wholesalecontract_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_contract_template_and_requisites, migrations.RunPython.noop),
    ]
