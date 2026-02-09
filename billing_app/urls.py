from django.urls import path
from . import views

urlpatterns = [
    path("", views.billing_page, name="billing_page"),
    path("bill/<int:purchase_id>/", views.bill_detail, name="bill_detail"),
    path("purchases/", views.purchase_list, name="purchase_list"),
    path("purchases/<int:purchase_id>/", views.purchase_detail, name="purchase_detail"),
]
