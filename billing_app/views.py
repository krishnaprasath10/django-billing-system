from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib import messages
from django.db import transaction
from .forms import BillingForm, DenominationInputForm, ProductLineForm
from .models import Purchase
from .services import create_purchase_and_items, BillingError, DENOMINATION_VALUES
from .email_utils import send_invoice_email


def billing_page(request):
    """
    Page 1: billing form. Dynamically add product lines with JS (simple version)
    and denomination counts.
    """
    if request.method == "POST":
        form = BillingForm(request.POST)
        denom_form = DenominationInputForm(request.POST)

        # build product lines from POST
        product_lines = []
        index = 0
        while True:
            pid_key = f"product_id_{index}"
            qty_key = f"quantity_{index}"
            if pid_key not in request.POST:
                break
            pid = request.POST.get(pid_key, "").strip()
            qty = request.POST.get(qty_key, "").strip()
            if pid and qty:
                try:
                    qty_int = int(qty)
                    if qty_int <= 0:
                        raise ValueError
                    product_lines.append({"product_id": pid, "quantity": qty_int})
                except ValueError:
                    messages.error(request, f"Invalid quantity for product row {index+1}.")
                    return render(
                        request,
                        "billing_app/billing_form.html",
                        {
                            "form": form,
                            "denom_form": denom_form,
                            "existing_lines": product_lines,
                        },
                    )
            index += 1

        if not form.is_valid() or not denom_form.is_valid():
            messages.error(request, "Please correct the errors in the form.")
            return render(
                request,
                "billing_app/billing_form.html",
                {
                    "form": form,
                    "denom_form": denom_form,
                    "existing_lines": product_lines,
                },
            )

        customer_email = form.cleaned_data["customer_email"]
        cash_paid = form.cleaned_data["cash_paid"]

        # map denomination form to dict {value: count}
        shop_denoms = {}
        try:
            for value in DENOMINATION_VALUES:
                field_name = f"d{value}"
                raw = denom_form.cleaned_data.get(field_name) or 0
                shop_denoms[value] = int(raw)
        except Exception:
            messages.error(request, "Invalid denomination data.")
            return render(
                request,
                "billing_app/billing_form.html",
                {
                    "form": form,
                    "denom_form": denom_form,
                    "existing_lines": product_lines,
                },
            )

        try:
            with transaction.atomic():
                purchase = create_purchase_and_items(
                    customer_email=customer_email,
                    product_lines=product_lines,
                    cash_paid=cash_paid,
                    shop_denom_counts=shop_denoms,
                )
        except BillingError as be:
            messages.error(request, str(be))
            return render(
                request,
                "billing_app/billing_form.html",
                {
                    "form": form,
                    "denom_form": denom_form,
                    "existing_lines": product_lines,
                },
            )
        except Exception as exc:
            messages.error(request, f"Unexpected error while generating bill: {exc}")
            return render(
                request,
                "billing_app/billing_form.html",
                {
                    "form": form,
                    "denom_form": denom_form,
                    "existing_lines": product_lines,
                },
            )

        # send email "asynchronously" (here just a simple function call)
        # In real world, use Celery / threading. We at least guard with try/except inside email_utils.
        send_invoice_email(purchase)

        return redirect(reverse("bill_detail", args=[purchase.id]))

    else:
        form = BillingForm()
        denom_form = DenominationInputForm()
        return render(
            request,
            "billing_app/billing_form.html",
            {
                "form": form,
                "denom_form": denom_form,
                "existing_lines": [],
            },
        )


def bill_detail(request, purchase_id):
    """
    Page 2: Show generated bill with all calculations and denomination breakdown.
    """
    purchase = get_object_or_404(Purchase, pk=purchase_id)
    return render(request, "billing_app/bill_detail.html", {"purchase": purchase})


def purchase_list(request):
    """
    List previous purchases for a customer (filter by email if query param provided).
    """
    email = request.GET.get("email")
    purchases = Purchase.objects.all().order_by("-created_at")
    if email:
        purchases = purchases.filter(customer_email=email)

    return render(
        request,
        "billing_app/purchase_list.html",
        {"purchases": purchases, "email": email},
    )


def purchase_detail(request, purchase_id):
    """
    Show details of a single previous purchase (items, totals, denominations).
    """
    purchase = get_object_or_404(Purchase, pk=purchase_id)
    return render(request, "billing_app/purchase_detail.html", {"purchase": purchase})
