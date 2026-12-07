from decimal import Decimal, InvalidOperation
from urllib.parse import quote
from django.shortcuts import render, get_object_or_404, redirect
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.dateparse import parse_date
from main.models import SiteSettings
from .models import (
    Order,
    OrderItem,
    Product,
    PromoCode,
    Promotion,
    WholesaleContract,
    WholesaleContractItem,
    WholesaleContractTemplate,
)
from .contract_service import (
    CONTRACT_PLACEHOLDERS,
    build_word_doc_html,
    render_contract_parts,
)
import json


def get_document_context(order, current_doc='receipt', token=None):
    """Формирует полный контекст для документов с расчетами."""
    site_settings = SiteSettings.get_solo()
    items = order.get_order_items()
    total_amount = order.calculate_total_amount()
    items_count = len(items)
    total_quantity = sum(getattr(i, 'quantity', i.get('quantity', 1) if isinstance(i, dict) else 1) for i in items)

    return {
        "order": order,
        "site_settings": site_settings,
        "items": items,
        "total_amount": total_amount,
        "items_count": items_count,
        "total_quantity": total_quantity,
        "total_in_words": order.get_total_in_words(),
        "items_count_words": order.get_items_count_in_words(),
        "current_doc": current_doc,
        "token": token or order.order_token,
    }


def render_order_document(request, order, doc_type, token=None):
    if doc_type == "contract":
        contract = WholesaleContract.get_or_create_for_order(order)
        return _render_contract_document(request, contract, token=token or order.order_token)

    templates = {
        "receipt": "documents/receipt.html",
        "waybill": "documents/waybill.html",
        "torg12": "documents/torg12.html",
        "bill": "documents/bill.html",
    }
    template_name = templates.get(doc_type, "documents/receipt.html")
    context = get_document_context(order, current_doc=doc_type, token=token)
    return render(request, template_name, context)


def order_document_by_id(request, order_id, doc_type="receipt"):
    """
    Просмотр документа по ID заказа.
    Доступен сотрудникам магазина либо клиенту, если передан валидный token в GET-параметрах.
    """
    order = get_object_or_404(Order, id=order_id)
    provided_token = request.GET.get("token")

    if not request.user.is_staff and provided_token != order.order_token:
        if not (request.user.is_authenticated and order.user_id == request.user.id):
            return HttpResponseForbidden("Доступ к документу ограничен. Укажите корректный токен заказа.")

    return render_order_document(request, order, doc_type, token=provided_token or order.order_token)


def order_document_by_token(request, token, doc_type="receipt"):
    """
    Публичный просмотр документов заказа по безопасному токену.
    """
    order = get_object_or_404(Order, order_token=token)
    return render_order_document(request, order, doc_type, token=token)


def order_receipt(request, order_id):
    return order_document_by_id(request, order_id, "receipt")


def order_waybill(request, order_id):
    return order_document_by_id(request, order_id, "waybill")


def order_torg12(request, order_id):
    return order_document_by_id(request, order_id, "torg12")


def order_bill(request, order_id):
    return order_document_by_id(request, order_id, "bill")


def _can_view_contract(request, contract, provided_token=None):
    if request.user.is_staff:
        return True
    if provided_token:
        if provided_token == contract.access_token:
            return True
        if contract.order_id and provided_token == contract.order.order_token:
            return True
    if request.user.is_authenticated:
        if contract.buyer_user_id == request.user.id:
            return True
        if contract.order_id and contract.order.user_id == request.user.id:
            return True
    return False


def _can_edit_contract(request, contract):
    if not request.user.is_authenticated:
        return False
    if request.user.is_staff:
        return True
    is_owner = (
        contract.buyer_user_id == request.user.id
        or (contract.order_id and contract.order.user_id == request.user.id)
    )
    return bool(is_owner and contract.status == "draft")


def _render_contract_document(request, contract, token=None):
    site_settings = SiteSettings.get_solo()
    body_html, spec_html, contract_ctx = render_contract_parts(contract)
    context = {
        "contract": contract,
        "order": contract.order,
        "site_settings": site_settings,
        "contract_body_html": body_html,
        "contract_spec_html": spec_html,
        "contract_ctx": contract_ctx,
        "current_doc": "contract",
        "token": token or (contract.order.order_token if contract.order_id else contract.access_token),
        "can_edit": _can_edit_contract(request, contract),
    }
    return render(request, "documents/contract.html", context)


def _word_download_response(contract):
    doc_html = build_word_doc_html(contract)
    safe_num = (contract.contract_number or str(contract.id)).replace("/", "-").replace("\\", "-")
    filename = f"Договор_поставки_ИП_Нахшкарян_{safe_num}.doc"
    response = HttpResponse(doc_html.encode("utf-8"), content_type="application/msword; charset=utf-8")
    response["Content-Disposition"] = f"attachment; filename=\"contract_{contract.id}.doc\"; filename*=UTF-8''{quote(filename)}"
    return response


def order_contract(request, order_id):
    return order_document_by_id(request, order_id, "contract")


def order_contract_download(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    provided_token = request.GET.get("token")
    if not request.user.is_staff and provided_token != order.order_token:
        if not (request.user.is_authenticated and order.user_id == request.user.id):
            return HttpResponseForbidden("Доступ к документу ограничен.")
    contract = WholesaleContract.get_or_create_for_order(order)
    return _word_download_response(contract)


@login_required
def order_contract_edit(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if not request.user.is_staff and order.user_id != request.user.id:
        return HttpResponseForbidden("Нет прав для редактирования договора по этому заказу.")
    contract = WholesaleContract.get_or_create_for_order(order)
    return redirect("shop:contract_edit", contract_id=contract.id)


def contract_detail_view(request, contract_id):
    contract = get_object_or_404(WholesaleContract.objects.select_related("order", "template", "buyer_user"), id=contract_id)
    provided_token = request.GET.get("token")
    if not _can_view_contract(request, contract, provided_token=provided_token):
        return HttpResponseForbidden("Доступ к договору ограничен.")
    return _render_contract_document(request, contract, token=provided_token)


def contract_download_word(request, contract_id):
    contract = get_object_or_404(WholesaleContract.objects.select_related("order", "template"), id=contract_id)
    provided_token = request.GET.get("token")
    if not _can_view_contract(request, contract, provided_token=provided_token):
        return HttpResponseForbidden("Доступ к договору ограничен.")
    return _word_download_response(contract)


def contract_by_token_view(request, token):
    contract = get_object_or_404(WholesaleContract.objects.select_related("order", "template"), access_token=token)
    return _render_contract_document(request, contract, token=token)


def contract_by_token_download(request, token):
    contract = get_object_or_404(WholesaleContract.objects.select_related("order", "template"), access_token=token)
    return _word_download_response(contract)


@login_required
def contract_create_view(request):
    """Создает новый договор поставки для оптового покупателя или по указанному заказу."""
    profile = getattr(request.user, "profile", None)
    if not request.user.is_staff and not (profile and profile.is_legal):
        return HttpResponseForbidden("Создание оптовых договоров доступно юридическим лицам, ИП и менеджерам.")

    order_id = request.GET.get("order_id")
    if order_id:
        order = get_object_or_404(Order, id=order_id)
        if not request.user.is_staff and order.user_id != request.user.id:
            return HttpResponseForbidden("Нет доступа к выбранному заказу.")
        contract = WholesaleContract.get_or_create_for_order(order)
        return redirect("shop:contract_edit", contract_id=contract.id)

    contract = WholesaleContract(
        buyer_user=request.user if not request.user.is_staff else None,
    )
    if not request.user.is_staff and profile:
        contract.populate_from_profile(profile, overwrite=True)
    contract.save()
    messages.success(request, f"Создан новый договор поставки № {contract.contract_number}. Заполните реквизиты и спецификацию.")
    return redirect("shop:contract_edit", contract_id=contract.id)


@login_required
def contract_edit_view(request, contract_id):
    """Интерактивный редактор договора поставки и Спецификации №1 (авто из заказа + каталог + ручной ввод)."""
    contract = get_object_or_404(
        WholesaleContract.objects.select_related("order", "template", "buyer_user"),
        id=contract_id,
    )
    if not _can_edit_contract(request, contract):
        return HttpResponseForbidden("Редактирование этого договора недоступно.")

    site_settings = SiteSettings.get_solo()
    is_staff = request.user.is_staff
    templates_qs = WholesaleContractTemplate.objects.filter(is_active=True)

    if request.method == "POST":
        action = request.POST.get("action", "save")

        # 1. Быстрые действия
        if action == "sync_order_items" and contract.order_id:
            count = contract.sync_items_from_order(replace=True)
            messages.success(request, f"Товары из заказа #{contract.order_id} автоматически перенесены в спецификацию ({count} поз.).")
            return redirect("shop:contract_edit", contract_id=contract.id)

        if action == "refresh_supplier" and is_staff:
            contract.populate_from_settings(site_settings=site_settings, overwrite=True)
            contract.save()
            messages.success(request, "Юридические и банковские реквизиты Поставщика обновлены из настроек сайта.")
            return redirect("shop:contract_edit", contract_id=contract.id)

        if action == "refresh_buyer":
            if contract.order_id:
                contract.populate_from_order(contract.order, overwrite=True)
            elif contract.buyer_user_id and hasattr(contract.buyer_user, "profile"):
                contract.populate_from_profile(contract.buyer_user.profile, overwrite=True)
            contract.save()
            messages.success(request, "Реквизиты Покупателя обновлены из заказа / профиля.")
            return redirect("shop:contract_edit", contract_id=contract.id)

        if action == "reset_template":
            tpl_id = request.POST.get("template_id")
            tpl = templates_qs.filter(id=tpl_id).first() if tpl_id else (contract.template or WholesaleContractTemplate.get_default())
            if tpl:
                contract.template = tpl
                contract.custom_body_html = tpl.body_html
                contract.custom_specification_html = tpl.specification_html
                contract.save()
                messages.info(request, f"Текст договора и спецификации сброшен к образцу «{tpl.name}».")
            return redirect("shop:contract_edit", contract_id=contract.id)

        # 2. Сохранение основных полей договора
        contract.contract_number = request.POST.get("contract_number", contract.contract_number).strip()
        raw_date = request.POST.get("contract_date", "").strip()
        parsed_date = parse_date(raw_date) if raw_date else None
        if parsed_date:
            contract.contract_date = parsed_date
        contract.city = request.POST.get("city", contract.city).strip() or "г. Омск"
        contract.valid_until = request.POST.get("valid_until", contract.valid_until).strip()
        contract.shipment_address = request.POST.get("shipment_address", contract.shipment_address).strip()
        try:
            contract.specification_number = max(1, int(request.POST.get("specification_number", contract.specification_number) or 1))
        except (ValueError, TypeError):
            pass

        if is_staff:
            new_status = request.POST.get("status", contract.status)
            if new_status in dict(WholesaleContract.STATUS_CHOICES):
                contract.status = new_status
            # Привязка к заказу по ID (если менеджер указал)
            order_id_val = request.POST.get("order_id", "").strip()
            if order_id_val.isdigit():
                linked_order = Order.objects.filter(id=int(order_id_val)).first()
                if linked_order and linked_order.id != contract.order_id:
                    contract.order = linked_order
                    contract.populate_from_order(linked_order, overwrite=False)
            elif order_id_val == "":
                contract.order = None

            # Реквизиты поставщика (только для сотрудников)
            supplier_fields = [
                "supplier_full_name", "supplier_short_name", "supplier_representative",
                "supplier_basis", "supplier_legal_address", "supplier_actual_address",
                "supplier_inn", "supplier_ogrn", "supplier_account",
                "supplier_corr_account", "supplier_bik", "supplier_bank",
                "supplier_phone", "supplier_signatory",
            ]
            for f in supplier_fields:
                if f in request.POST:
                    setattr(contract, f, request.POST.get(f, "").strip())

            contract.notes = request.POST.get("notes", contract.notes).strip()

        # Реквизиты покупателя (доступны и сотрудникам, и оптовому покупателю в черновике)
        buyer_fields = [
            "buyer_name", "buyer_representative", "buyer_basis", "buyer_signatory",
            "buyer_inn", "buyer_kpp", "buyer_ogrn",
            "buyer_legal_address", "buyer_actual_address",
            "buyer_bank_name", "buyer_bik", "buyer_account_number", "buyer_corr_account",
            "buyer_phone", "buyer_email",
        ]
        for f in buyer_fields:
            if f in request.POST:
                setattr(contract, f, request.POST.get(f, "").strip())

        # Редактируемый текст договора и Приложения №1
        if "custom_body_html" in request.POST:
            body_val = request.POST.get("custom_body_html", "").strip()
            if body_val:
                contract.custom_body_html = body_val
        if "custom_specification_html" in request.POST:
            spec_val = request.POST.get("custom_specification_html", "").strip()
            if spec_val:
                contract.custom_specification_html = spec_val

        contract.save()

        # 3. Сохранение позиций Спецификации №1 (из каталога и/или добавленных вручную)
        item_titles = request.POST.getlist("item_title[]")
        item_products = request.POST.getlist("item_product_id[]")
        item_units = request.POST.getlist("item_unit[]")
        item_qtys = request.POST.getlist("item_quantity[]")
        item_prices = request.POST.getlist("item_price[]")

        contract.items.all().delete()
        sort_idx = 1
        for i in range(len(item_titles)):
            title = (item_titles[i] or "").strip()
            if not title:
                continue
            prod_id_raw = item_products[i] if i < len(item_products) else ""
            product = Product.objects.filter(id=int(prod_id_raw)).first() if str(prod_id_raw).isdigit() else None
            unit = (item_units[i] if i < len(item_units) else "шт.").strip() or "шт."
            try:
                qty = Decimal(str(item_qtys[i] if i < len(item_qtys) else "1").replace(",", "."))
                if qty <= 0:
                    qty = Decimal("1")
            except (InvalidOperation, ValueError):
                qty = Decimal("1")
            try:
                price = Decimal(str(item_prices[i] if i < len(item_prices) else "0").replace(",", "."))
                if price < 0:
                    price = Decimal("0.00")
            except (InvalidOperation, ValueError):
                price = Decimal("0.00")

            WholesaleContractItem.objects.create(
                contract=contract,
                product=product,
                title=title,
                unit=unit,
                quantity=qty,
                price=price,
                sort_order=sort_idx,
            )
            sort_idx += 1

        if action == "save_and_preview":
            messages.success(request, "Договор и спецификация успешно сохранены.")
            return redirect("shop:contract_detail", contract_id=contract.id)
        if action == "save_and_download":
            return _word_download_response(contract)

        messages.success(request, "Изменения в договоре и спецификации сохранены.")
        return redirect("shop:contract_edit", contract_id=contract.id)

    # GET: данные каталога для удобного выбора товаров
    products_catalog = []
    for p in Product.objects.filter(is_active=True).select_related("category").order_by("category__order", "order", "title"):
        ws_price = p.wholesale_price_numeric or p.effective_price_numeric or p.price_numeric or 0
        products_catalog.append({
            "id": p.id,
            "title": p.title,
            "category": p.category.name if p.category else "Без категории",
            "weight": p.unit_weight or "",
            "price": float(ws_price),
            "retail_price": float(p.effective_price_numeric or p.price_numeric or 0),
            "wholesale_price": float(p.wholesale_price_numeric or 0),
            "unit": "кг" if ("кг" in (p.unit_weight or "").lower() and "0," not in (p.unit_weight or "")) else "шт.",
        })

    available_orders = []
    if is_staff:
        available_orders = Order.objects.all().order_by("-created_at")[:50]
    else:
        available_orders = Order.objects.filter(user=request.user).order_by("-created_at")[:30]

    context = {
        "contract": contract,
        "items": contract.items.all().order_by("sort_order", "id"),
        "site_settings": site_settings,
        "is_staff": is_staff,
        "templates_list": templates_qs,
        "placeholders": CONTRACT_PLACEHOLDERS,
        "products_catalog_json": json.dumps(products_catalog, ensure_ascii=False),
        "products_catalog": products_catalog,
        "available_orders": available_orders,
        "total_amount": contract.calculate_total(),
        "total_in_words": contract.get_total_in_words(),
    }
    return render(request, "documents/contract_editor.html", context)


@require_POST
def apply_promocode_api(request):
    """
    AJAX проверка и применение промокода для корзины покупателя.
    Принимает JSON: {"code": "...", "items": [{"title": "...", "numPrice": 450, "count": 2}, ...]}
    """
    try:
        data = json.loads(request.body.decode("utf-8")) if request.body else request.POST
    except Exception:
        data = request.POST

    code_raw = data.get("code", "").strip()
    items = data.get("items", [])

    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            items = []

    if not code_raw:
        return JsonResponse({"success": False, "error": "Пожалуйста, введите промокод."})

    promocode = PromoCode.objects.filter(code__iexact=code_raw).first()
    if not promocode:
        return JsonResponse({
            "success": False, 
            "error": f"Промокод «{code_raw.upper()}» не найден. Проверьте правильность ввода."
        })

    result = promocode.calculate_discount_for_cart(items)
    if not result.get("is_valid"):
        return JsonResponse({
            "success": False,
            "error": result.get("error", "Промокод не может быть применен к текущему заказу.")
        })

    discount_amount = result["discount_amount"]
    subtotal = result["subtotal"]
    total = result["total"]

    return JsonResponse({
        "success": True,
        "code": promocode.code,
        "title": promocode.title,
        "discount_type": promocode.discount_type,
        "discount_value": float(promocode.discount_value),
        "discount_amount": float(discount_amount),
        "discount_display": f"{int(discount_amount)} ₽",
        "subtotal": float(subtotal),
        "subtotal_display": f"{int(subtotal):,} ₽".replace(",", " "),
        "total": float(total),
        "total_display": f"{int(total):,} ₽".replace(",", " "),
        "message": f"Промокод «{promocode.code}» успешно применен! Ваша скидка: {int(discount_amount)} ₽"
    })

