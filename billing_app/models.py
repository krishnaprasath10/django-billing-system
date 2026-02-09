from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone

class Product(models.Model):
    name = models.CharField(max_length=255)
    product_id = models.CharField(max_length=50, unique=True)
    available_stocks = models.PositiveIntegerField(default=0)
    unit_price = models.FloatField(validators=[MinValueValidator(0.0)])
    tax_percentage = models.FloatField(validators=[MinValueValidator(0.0)])

    def __str__(self):
        return f"{self.product_id} - {self.name}"


class Purchase(models.Model):
    customer_email = models.EmailField()
    created_at = models.DateTimeField(default=timezone.now)
    total_without_tax = models.FloatField(default=0.0)
    total_tax = models.FloatField(default=0.0)
    net_price = models.FloatField(default=0.0)
    rounded_net_price = models.IntegerField(default=0)
    cash_paid = models.FloatField(default=0.0)
    balance_to_customer = models.FloatField(default=0.0)

    def __str__(self):
        return f"Purchase #{self.id} - {self.customer_email}"


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    unit_price = models.FloatField()
    quantity = models.PositiveIntegerField()
    purchase_price = models.FloatField()
    tax_percentage = models.FloatField()
    tax_amount = models.FloatField()
    total_price_with_tax = models.FloatField()

    def __str__(self):
        return f"{self.product.product_id} x {self.quantity}"


class Denomination(models.Model):
    value = models.IntegerField(unique=True, validators=[MinValueValidator(1)])
    count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.value} ({self.count})"


class PurchaseBalanceDenomination(models.Model):
    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.CASCADE,
        related_name="balance_denominations",
    )
    value = models.IntegerField()
    count = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.purchase_id}: {self.value} x {self.count}"
