from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from .models import Purchase

def send_invoice_email(purchase: Purchase) -> None:
    # Sends invoice to customer email
    
    
    try:
        subject = f"Invoice for Purchase #{purchase.id}"
        context = {"purchase": purchase}
        message = render_to_string("billing_app/bill_detail_email.txt", context)
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [purchase.customer_email],
            fail_silently=False,
        )
    except Exception as exc:
        print(f"Failed to send invoice email for purchase {purchase.id}: {exc}")
