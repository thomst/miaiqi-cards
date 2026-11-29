import io
import json
from decimal import Decimal
from unittest.mock import patch

from cart.cart import Cart
from django.core import mail
from pypdf import PdfReader
from django.test import RequestFactory, TestCase, override_settings

from miaiqi_cards.postcards.models import Postcard
from miaiqi_cards.shop.forms import AddressForm
from miaiqi_cards.shop.invoices.epc_qr import EPCPayment
from miaiqi_cards.shop.invoices.invoices import Invoice
from miaiqi_cards.shop.models import Product
from .models import Order
from .orders import generate_email_content, send_order_email


@override_settings(
    INVOICE_NUMBER_PATTERN='TEST-{year}-{number:0>5}',
    INVOICE_SELLER_NAME='Miaiqi Cards',
    INVOICE_SELLER_STREET='Seller Street 1',
    INVOICE_SELLER_CITY='Berlin',
    INVOICE_SELLER_ZIP_CODE='10115',
    INVOICE_SELLER_COUNTRY='DE',
    INVOICE_SELLER_IBAN='DE89370400440532013000',
    INVOICE_SELLER_BIC='COBADEFFXXX',
    INVOICE_SELLER_TAX_NUMBER='123/456/78901',
    INVOICE_RECIPIENT_ADDRESS='info@example.com',
    INVOICE_UPLOAD_ADDRESS='upload@example.com',
    PAYMENT_REMITTANCE_PATTERN='MIAIQI-CARDS ORDER {order.invoice_number}',
)
class OrderEmailTests(TestCase):
    def setUp(self):
        request = RequestFactory().get('/')
        request.session = {}
        self.cart = Cart(request)
        postcard = Postcard.objects.create(title='Order mail postcard')
        product = Product.objects.get_from_content(postcard)
        self.cart.add(product, unit_price=product.price, quantity=2)
        self.cart.checkout()
        address_form = AddressForm({
            'first_name': 'Test',
            'last_name': 'Customer',
            'street': 'Postcard Street 1',
            'city': 'Berlin',
            'postal_code': '10115',
        })
        self.assertTrue(address_form.is_valid())
        self.order = Order(
            cart_id=self.cart.cart.pk,
            invoice_number='TEST-2026-00001',
            email_address='customer@example.com',
            **address_form.cleaned_data,
        )
        self.order.add_cart_data(self.cart)
        self.order.save()

    def test_cart_snapshot_is_json_safe_and_preserves_order_values(self):
        snapshot = json.loads(json.dumps(self.order.cart_data))
        self.assertEqual(snapshot['items'], [{
            'product': 'Order mail postcard',
            'quantity': 2,
            'unit_price': '2.50',
            'total_price': '5.00',
        }])
        for field, value in {
            'summary': '5.00',
            'discount_amount': '0.00',
            'tax': '0.00',
            'shipping': '2.00',
            'total': '7.00',
        }.items():
            self.assertIsInstance(snapshot[field], str)
            self.assertEqual(Decimal(snapshot[field]), Decimal(value))

        postcard = Postcard.objects.get(title='Order mail postcard')
        postcard.title = 'Renamed postcard'
        postcard.save()
        self.assertEqual(Order.objects.get(pk=self.order.pk).cart_data, snapshot)

    def test_cart_snapshot_includes_discount_and_tax(self):
        with (
            patch.object(self.cart, 'discount_amount', return_value=Decimal('1.25')),
            patch.object(self.cart, 'tax', return_value=Decimal('0.45')),
        ):
            self.order.add_cart_data(self.cart)

        self.assertEqual(self.order.cart_data['discount_amount'], '1.25')
        self.assertEqual(self.order.cart_data['tax'], '0.45')
        self.order.save()
        self.order.refresh_from_db()
        self.assertEqual(self.order.cart_data['discount_amount'], '1.25')
        self.assertEqual(self.order.cart_data['tax'], '0.45')

    @patch('miaiqi_cards.shop.invoices.epc_qr.EPCPayment.as_qr', autospec=True, side_effect=EPCPayment.as_qr)
    def test_html_body_contains_order_details_and_qr_code(self, qr_generator):
        Order.objects.filter(pk=self.order.pk).update(
            street='Updated Street 2',
            email_address='updated@example.com',
        )
        send_order_email(self.order.pk)

        message = mail.outbox[0]
        self.assertEqual(message.to, ['updated@example.com'])
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, 'text/html')
        self.assertIn('Order mail postcard', html)
        self.assertIn('<td>2</td>', html)
        number = 'TEST-2026-00001'
        self.assertEqual(message.subject, f'Ihre Bestellung {number}')
        self.assertIn(number, html)
        self.assertIn('Updated Street 2', html)
        self.assertIn('data:image/png;base64,', html)
        self.assertNotIn('Rabatt', html)
        self.assertNotIn('Steuer', html)
        payload = qr_generator.call_args.args[0].as_payload()
        self.assertIn('EUR7.00', payload)
        self.assertIn(f'MIAIQI-CARDS ORDER {number}', payload)

    def test_email_includes_nonzero_discount_and_tax(self):
        self.order.cart_data['discount_amount'] = '1.25'
        self.order.cart_data['tax'] = '0.45'

        html = generate_email_content(self.order, 'qr')

        self.assertIn('Rabatt', html)
        self.assertIn('Steuer', html)

    @patch.object(Invoice, 'as_zugferd_pdf', autospec=True, side_effect=Invoice.as_zugferd_pdf)
    def test_zugferd_invoice_pdf_is_attached(self, invoice_generator):
        send_order_email(self.order.pk)

        filename, content, mimetype = mail.outbox[0].attachments[0]
        self.assertEqual(filename, 'Rechnung-TEST-2026-00001.pdf')
        self.assertEqual(mimetype, 'application/pdf')
        self.assertTrue(content.startswith(b'%PDF-'))
        self.assertIn('factur-x.xml', PdfReader(io.BytesIO(content)).attachments)
        self.assertEqual(invoice_generator.call_args.args[0].number, 'TEST-2026-00001')
