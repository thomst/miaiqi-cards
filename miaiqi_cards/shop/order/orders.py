from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from miaiqi_cards.mail_retry import retry_on_temporary_error
from miaiqi_cards.shop.invoices.epc_qr import EPCPayment
from miaiqi_cards.shop.invoices.invoices import Invoice
from .models import Order

CSS_PATH = Path(__file__).parent / 'static' / 'css' / 'order.css'


def generate_email_content(order, qr_data_uri):
    return render_to_string('order/order.html', {
        'cart': order.cart_data,
        'address': order,
        'invoice_number': order.invoice_number,
        'css': CSS_PATH.read_text(encoding='utf-8'),
        'qr_data_uri': qr_data_uri,
        'seller_name': settings.INVOICE_SELLER_NAME,
        'seller_iban': settings.INVOICE_SELLER_IBAN,
        'seller_bic': settings.INVOICE_SELLER_BIC,
    })


@retry_on_temporary_error
def send_order_email(order_id):
    """Send the order details, EPC payment QR code and invoice PDF to the customer."""
    order = Order.objects.get(pk=order_id)
    payment = EPCPayment(order)
    qr_data_uri = payment.as_data_uri()
    html = generate_email_content(order, qr_data_uri)

    sender = settings.INVOICE_SENDER_ADDRESS
    bcc_addresses = settings.INVOICE_BCC_ADDRESSES.split(',')
    message = EmailMultiAlternatives(
        subject=f'Ihre Bestellung {order.invoice_number}',
        body=strip_tags(html),
        from_email=sender,
        to=[order.email_address],
        bcc=[sender] + bcc_addresses,
        reply_to=[sender],
    )
    message.attach_alternative(html, 'text/html')
    invoice_filename = settings.INVOICE_FILENAME_PATTERN.format(order=order)
    invoice = Invoice(order)
    message.attach(invoice_filename, invoice.as_pdf(), 'application/pdf')
    message.send()
