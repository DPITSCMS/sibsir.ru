from django.urls import path
from . import views

app_name = "shop"

urlpatterns = [
    # Документы по ID
    path("order/<int:order_id>/receipt/", views.order_receipt, name="order_receipt"),
    path("order/<int:order_id>/waybill/", views.order_waybill, name="order_waybill"),
    path("order/<int:order_id>/torg12/", views.order_torg12, name="order_torg12"),
    path("order/<int:order_id>/bill/", views.order_bill, name="order_bill"),
    path("order/<int:order_id>/contract/", views.order_contract, name="order_contract"),
    path("order/<int:order_id>/contract/edit/", views.order_contract_edit, name="order_contract_edit"),
    path("order/<int:order_id>/contract/download/", views.order_contract_download, name="order_contract_download"),

    # Оптовые договоры поставки (отдельные и привязанные к заказам)
    path("contract/new/", views.contract_create_view, name="contract_create"),
    path("contract/<int:contract_id>/", views.contract_detail_view, name="contract_detail"),
    path("contract/<int:contract_id>/edit/", views.contract_edit_view, name="contract_edit"),
    path("contract/<int:contract_id>/download/", views.contract_download_word, name="contract_download"),
    path("contract/doc/<str:token>/", views.contract_by_token_view, name="contract_token_detail"),
    path("contract/doc/<str:token>/download/", views.contract_by_token_download, name="contract_token_download"),

    # Документы по токену (для клиентов после оформления)
    path("doc/<str:token>/<str:doc_type>/", views.order_document_by_token, name="order_token_doc"),

    # API промокодов и скидок
    path("api/promocode/apply/", views.apply_promocode_api, name="apply_promocode_api"),
]
