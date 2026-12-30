import io
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from cart.cart import Cart
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from pypdf import PdfReader

from miaiqi_cards.postcards.models import Postcard
from miaiqi_cards.shop.forms import AddressForm
from miaiqi_cards.shop.models import Product
from miaiqi_cards.shop.order.models import Order
from .invoices import Invoice
from .models import InvoiceNumber


class InvoiceTemplateTests(SimpleTestCase):
    def render(self, **overrides):
        invoice = SimpleNamespace(
            number='TEST-2026-00001',
            date=date(2026, 11, 29),
            seller=dict(
                name='Miaiqi Cards', street='Seller Street 1', postal_code='10115', city='Berlin',
                country='DE', tax_number='123/456/78901', iban='DE89370400440532013000', bic='COBADEFFXXX',
            ),
            buyer=dict(
                first_name='Test', last_name='Customer', street='Postcard Street 1',
                postal_code='20095', city='Hamburg', country='DE',
            ),
            items=[{'product': 'Test postcard', 'quantity': 3, 'unit_price': '2.51', 'total_price': '7.53'}],
            summary=Decimal('7.53'),
            discount=Decimal('1.25'),
            shipping=Decimal('2.00'),
            total=Decimal('8.28'),
            tax_exemption_reason='Keine Umsatzsteuer.',
        )
        for name, value in overrides.items():
            setattr(invoice, name, value)
        return render_to_string('invoices/invoice.html', {'invoice': invoice})

    def test_renders_invoice_attributes(self):
        html = self.render()

        self.assertInHTML('<td>Test postcard</td>', html)
        self.assertInHTML('<td>3</td>', html)
        for value in ('2.51', '7.53', '-1.25', '2.00', '8.28'):
            self.assertInHTML(f'<td>{value} €</td>', html)
        for text in (
            'TEST-2026-00001', '29.11.2026', 'Miaiqi Cards', 'Seller Street 1', '10115 Berlin',
            'Steuernummer: 123/456/78901', 'IBAN: DE89370400440532013000', 'Test Customer',
            '20095 Hamburg', 'Keine Umsatzsteuer.',
        ):
            self.assertIn(text, html)
        self.assertNotIn('<th>Steuer</th>', html)

    def test_omits_zero_discount(self):
        self.assertNotIn('Rabatt', self.render(discount=Decimal('0.00')))


@override_settings(INVOICE_NUMBER_PATTERN='TEST-{year}-{number:0>5}')
class InvoiceNumberTests(TestCase):
    def create_cart(self):
        request = RequestFactory().get('/')
        request.session = {}
        return Cart(request)

    def test_numbers_are_consecutive_for_different_carts(self):
        with patch('miaiqi_cards.shop.invoices.models.date') as mock_date:
            mock_date.today.return_value.year = 2026
            first = InvoiceNumber.get_invoice_number(self.create_cart().cart.pk)
            second = InvoiceNumber.get_invoice_number(self.create_cart().cart.pk)
        self.assertEqual(first, 'TEST-2026-00001')
        self.assertEqual(second, 'TEST-2026-00002')

    def test_the_same_cart_keeps_its_number(self):
        cart = self.create_cart()
        first = InvoiceNumber.get_invoice_number(cart.cart.pk)
        again = InvoiceNumber.get_invoice_number(cart.cart.pk)
        self.assertEqual(first, again)
        self.assertEqual(InvoiceNumber.objects.count(), 1)

    def test_numbers_start_at_one_each_year(self):
        InvoiceNumber.objects.create(cart_id=1000, year=2000, number=7)
        with patch('miaiqi_cards.shop.invoices.models.date') as mock_date:
            mock_date.today.return_value.year = 2001
            self.assertEqual(InvoiceNumber.get_invoice_number(self.create_cart().cart.pk), 'TEST-2001-00001')
            mock_date.today.return_value.year = 2000
            self.assertEqual(InvoiceNumber.get_invoice_number(self.create_cart().cart.pk), 'TEST-2000-00008')

    def test_existing_cart_keeps_its_year_after_new_year(self):
        cart = self.create_cart()
        with patch('miaiqi_cards.shop.invoices.models.date') as mock_date:
            mock_date.today.return_value.year = 2026
            first = InvoiceNumber.get_invoice_number(cart.cart.pk)
            mock_date.today.return_value.year = 2027
            again = InvoiceNumber.get_invoice_number(cart.cart.pk)
        self.assertEqual(first, 'TEST-2026-00001')
        self.assertEqual(again, first)


@override_settings(
    INVOICE_NUMBER_PATTERN='TEST-{year}-{number:0>5}',
    SELLER=dict(
        name='Miaiqi Cards',
        street='Seller Street 1',
        city='Berlin',
        postal_code='10115',
        country='Deutschland',
        country_code='DE',
        email='info@example.com',
        phone='0000000',
        iban='DE89370400440532013000',
        bic='COBADEFFXXX',
        tax_number='123/456/78901',
    ),
)
class InvoiceTests(TestCase):
    def create_cart(self):
        request = RequestFactory().get('/')
        request.session = {}
        cart = Cart(request)
        postcard = Postcard.objects.create(title='Invoice test postcard')
        product = Product.objects.get_from_content(postcard)
        cart.add(product, unit_price=product.price, quantity=3)
        return cart

    def create_address(self):
        address_form = AddressForm({
            'first_name': 'Test',
            'last_name': 'Customer',
            'street': 'Postcard Street 1',
            'city': 'Berlin',
            'postal_code': '10115',
        })
        self.assertTrue(address_form.is_valid())
        return address_form.cleaned_data

    def create_order(self):
        cart = self.create_cart()
        cart.checkout()
        order = Order(
            cart_id=cart.cart.pk,
            invoice_number='TEST-2026-00001',
            email_address='customer@example.com',
            **self.create_address(),
        )
        order.add_cart_data(cart)
        order.save()
        return order

    def test_as_pdf_returns_pdf_for_order(self):
        pdf = Invoice(self.create_order(), 'data:image/png;base64,').as_pdf()

        self.assertTrue(pdf.startswith(b'%PDF-'))

    def test_as_xml_describes_order_without_vat(self):
        xml = Invoice(self.create_order(), 'data:image/png;base64,').as_xml().decode()

        for expected in (
            'TEST-2026-00001', 'Seller Street 1', 'Test Customer', 'Invoice test postcard',
            '<ram:CategoryCode>O</ram:CategoryCode>', 'VATEX-EU-O', 'DE89370400440532013000',
        ):
            self.assertIn(expected, xml)
        self.assertNotIn('RateApplicablePercent', xml)

    def test_as_zugferd_pdf_embeds_xml(self):
        pdf = Invoice(self.create_order(), 'data:image/png;base64,').as_zugferd_pdf()

        self.assertTrue(pdf.startswith(b'%PDF-'))
        self.assertIn('factur-x.xml', PdfReader(io.BytesIO(pdf)).attachments)

    @patch('miaiqi_cards.shop.invoices.invoices.HTML')
    def test_invoice_template_includes_order_and_address_data(self, html_class):
        order = self.create_order()
        Postcard.objects.filter(title='Invoice test postcard').update(title='Renamed postcard')

        Invoice(order, 'data:image/png;base64,').as_pdf()

        rendered_html = html_class.call_args.kwargs['string']
        self.assertIn('TEST-2026-00001', rendered_html)
        self.assertIn('Miaiqi Cards', rendered_html)
        self.assertIn('DE89370400440532013000', rendered_html)
        self.assertIn('Test Customer', rendered_html)
        self.assertIn('Postcard Street 1', rendered_html)
        self.assertIn('10115 Berlin', rendered_html)
        self.assertIn('Invoice test postcard', rendered_html)
        self.assertNotIn('Renamed postcard', rendered_html)
        self.assertNotIn('Rabatt', rendered_html)
        self.assertIn('Umsatzsteuer', rendered_html)
