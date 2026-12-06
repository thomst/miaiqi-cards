from django.db import models

from ...contact.models import Contact


class Order(models.Model):
    contact = models.ForeignKey(Contact, null=True, on_delete=models.SET_NULL)
    cart_id = models.PositiveBigIntegerField(unique=True)
    cart_data = models.JSONField()
    invoice_number = models.CharField(max_length=255, unique=True)
    first_name = models.TextField()
    last_name = models.TextField()
    street = models.TextField()
    city = models.TextField()
    postal_code = models.TextField()
    country = models.CharField(max_length=255)
    email_address = models.EmailField(max_length=320)

    def add_cart_data(self, cart):
        self.cart_data = {
            'items': [{
                'product': str(item.product),
                'quantity': item.quantity,
                'unit_price': str(item.unit_price),
                'total_price': str(item.total_price),
            } for item in cart],
            'summary': str(cart.summary()),
            'discount_amount': str(cart.discount_amount()),
            'tax': str(cart.tax()),
            'shipping': str(cart.shipping()),
            'total': str(cart.total()),
        }
