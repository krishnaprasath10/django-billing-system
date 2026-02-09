from typing import List, Dict, Tuple
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from .models import Product, Purchase, PurchaseItem, PurchaseBalanceDenomination

DENOMINATION_VALUES = [500, 50, 20, 10, 5, 2, 1]

class BillingError(Exception):
    """Custom exception for billing failures."""
    pass


def fetch_products_by_ids(product_lines: List[Dict]) -> Dict[str, Product]:
    """
    Fetch all products used in the bill in one query.
    product_lines: [{"product_id": "...", "quantity": int}, ...]
    """
    product_ids = [line["product_id"] for line in product_lines]
    products = Product.objects.filter(product_id__in=product_ids)
    product_map = {p.product_id: p for p in products}
    return product_map


def calculate_items_and_totals(product_lines: List[Dict]) -> Tuple[List[Dict], Dict]:
    """
    Calculate item-level amounts and bill-level totals.
    Returns (items_data, totals_dict)
    items_data: list of dicts with all computed fields.
    totals_dict: aggregate values.
    """
    try:
        product_map = fetch_products_by_ids(product_lines)
    except Exception as exc:
        raise BillingError(f"Failed to load products: {exc}")

    items_data = []
    total_without_tax = 0.0
    total_tax = 0.0

    for line in product_lines:
        pid = line["product_id"]
        qty = line["quantity"]

        try:
            product = product_map[pid]
        except KeyError:
            raise BillingError(f"Product with ID '{pid}' not found.")

        if product.available_stocks < qty:
            raise BillingError(
                f"Insufficient stock for product '{pid}'. "
                f"Requested {qty}, available {product.available_stocks}."
            )

        unit_price = float(product.unit_price)
        purchase_price = unit_price * qty
        tax_percent = float(product.tax_percentage)
        tax_amount = purchase_price * tax_percent / 100.0
        total_with_tax = purchase_price + tax_amount

        items_data.append(
            {
                "product": product,
                "unit_price": unit_price,
                "quantity": qty,
                "purchase_price": purchase_price,
                "tax_percentage": tax_percent,
                "tax_amount": tax_amount,
                "total_price_with_tax": total_with_tax,
            }
        )

        total_without_tax += purchase_price
        total_tax += tax_amount

    net_price = total_without_tax + total_tax
    rounded_net_price = int(net_price)  # floor

    totals = {
        "total_without_tax": total_without_tax,
        "total_tax": total_tax,
        "net_price": net_price,
        "rounded_net_price": rounded_net_price,
    }
    return items_data, totals


def compute_balance_denominations(balance: int, shop_denoms: Dict[int, int]) -> Dict[int, int]:
    """
    Greedy algorithm to compute how many notes/coins to give as balance
    using available shop_denoms.
    shop_denoms: {value: available_count}
    returns {value: used_count}
    Raises BillingError if exact amount cannot be made.
    """
    remaining = balance
    result: Dict[int, int] = {}

    for value in DENOMINATION_VALUES:
        available = shop_denoms.get(value, 0)
        if available <= 0:
            continue
        need = remaining // value
        use = min(need, available)
        if use > 0:
            result[value] = use
            remaining -= value * use

    if remaining != 0:
        raise BillingError("Cannot form exact change with available denominations.")

    return result


@transaction.atomic
def create_purchase_and_items(
    customer_email: str,
    product_lines: List[Dict],
    cash_paid: float,
    shop_denom_counts: Dict[int, int],
) -> Purchase:
    """
    High-level service that:
    - validates input
    - calculates totals
    - checks cash_paid
    - computes balance and denomination breakdown
    - updates Product stock
    - creates Purchase, PurchaseItem, PurchaseBalanceDenomination
    """

    if not product_lines:
        raise BillingError("At least one product must be added to the bill.")

    # calculate items, totals
    items_data, totals = calculate_items_and_totals(product_lines)
    rounded_net = totals["rounded_net_price"]

    if cash_paid < rounded_net:
        raise BillingError(
            f"Cash paid ({cash_paid}) is less than bill amount ({rounded_net})."
        )

    balance_to_customer = round(cash_paid - rounded_net, 2)
    balance_int = int(balance_to_customer)

    # compute denomination breakdown
    try:
        denom_breakdown = compute_balance_denominations(balance_int, shop_denom_counts)
    except BillingError:
        raise
    except Exception as exc:
        raise BillingError(f"Error while computing denominations: {exc}")

    # persist to DB
    try:
        purchase = Purchase.objects.create(
            customer_email=customer_email,
            total_without_tax=totals["total_without_tax"],
            total_tax=totals["total_tax"],
            net_price=totals["net_price"],
            rounded_net_price=rounded_net,
            cash_paid=cash_paid,
            balance_to_customer=balance_to_customer,
        )

        for item in items_data:
            # update product stock
            product = item["product"]
            new_stock = product.available_stocks - item["quantity"]
            if new_stock < 0:
                raise BillingError(
                    f"Race condition: product '{product.product_id}' out of stock."
                )
            product.available_stocks = new_stock
            product.save()

            PurchaseItem.objects.create(
                purchase=purchase,
                product=product,
                unit_price=item["unit_price"],
                quantity=item["quantity"],
                purchase_price=item["purchase_price"],
                tax_percentage=item["tax_percentage"],
                tax_amount=item["tax_amount"],
                total_price_with_tax=item["total_price_with_tax"],
            )

        for value, count in denom_breakdown.items():
            PurchaseBalanceDenomination.objects.create(
                purchase=purchase,
                value=value,
                count=count,
            )

        return purchase

    except BillingError:
        # re-raise custom errors
        raise
    except Exception as exc:
        raise BillingError(f"Unexpected error while saving purchase: {exc}")
