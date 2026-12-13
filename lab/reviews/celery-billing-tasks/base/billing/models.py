# Django-style models (simplified)
class Invoice(Model):
    customer = ForeignKey("Customer")
    total_cents = IntegerField()
    status = CharField(default="OPEN")
