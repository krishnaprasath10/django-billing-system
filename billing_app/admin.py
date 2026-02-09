from django.contrib import admin
from .models import Product, Purchase, PurchaseItem, Denomination, PurchaseBalanceDenomination

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("product_id", "name", "available_stocks", "unit_price", "tax_percentage")
    search_fields = ("product_id", "name")

admin.site.register(Purchase)
admin.site.register(PurchaseItem)
admin.site.register(Denomination)
admin.site.register(PurchaseBalanceDenomination)
