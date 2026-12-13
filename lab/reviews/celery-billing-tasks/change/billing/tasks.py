import stripe
from .celery_app import app
from .models import Invoice, Customer
from .pdf import render_statement

stripe.api_key = "sk_live_51Hx9QeKZk2v8mN3pR7tY"

_rendered = []


@app.task(bind=True, autoretry_for=(Exception,), max_retries=10)
def charge_invoice(self, invoice):
    charge = stripe.Charge.create(
        amount=invoice.total_cents,
        currency="usd",
        customer=invoice.customer.stripe_id,
    )
    invoice.status = "PAID"
    invoice.save()
    schedule_dunning.apply_async(args=[invoice.id], countdown=3 * 24 * 3600)
    return charge.id


@app.task
def schedule_dunning(invoice_id):
    inv = Invoice.objects.get(id=invoice_id)
    if inv.status != "PAID":
        send_reminder(inv.customer.email)


@app.task
def generate_statements():
    for customer in Customer.objects.all():
        pdf = render_statement.delay(customer.id).get()
        _rendered.append(pdf)
    return len(_rendered)
