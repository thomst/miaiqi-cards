from datetime import date
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from drafthorse.models.accounting import ApplicableTradeTax, TradeAllowanceCharge
from drafthorse.models.document import Document
from drafthorse.models.party import TaxRegistration
from drafthorse.models.payment import PaymentMeans
from drafthorse.models.tradelines import LineItem
from drafthorse.utils import validate_xml
from facturx import generate_from_binary
from weasyprint import CSS, HTML


PACKAGE_DIR = Path(__file__).parent
XML_SCHEMA = 'FACTUR-X_EN16931'
XML_GUIDELINE = 'urn:cen.eu:en16931:2017'
CURRENCY = 'EUR'
ZERO = Decimal('0.00')
# Kleinunternehmer (§ 19 UStG): the supply is not subject to VAT. EN 16931
# category 'O' takes no VAT rate and VATEX-EU-O is its exemption reason code.
TAX_CATEGORY = 'O'
TAX_EXEMPTION_REASON_CODE = 'VATEX-EU-O'
TAX_EXEMPTION_REASON = 'Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.'

INVOICE_TEMPLATE = 'invoices/invoice.html'
INVOICE_CSS = PACKAGE_DIR / 'static/css/invoice.css'


class Invoice:
    def __init__(self, order, qr_data_uri):
        self.number = order.invoice_number
        self.date = date.today()
        self.seller = dict(
            name=settings.INVOICE_SELLER_NAME,
            street=settings.INVOICE_SELLER_STREET,
            city=settings.INVOICE_SELLER_CITY,
            zip_code=settings.INVOICE_SELLER_ZIP_CODE,
            country=settings.INVOICE_SELLER_COUNTRY_CODE,
            iban=settings.INVOICE_SELLER_IBAN,
            bic=settings.INVOICE_SELLER_BIC,
            tax_number=settings.INVOICE_SELLER_TAX_NUMBER,
            email=settings.INVOICE_SELLER_EMAIL,
        )
        self.buyer = dict(
            first_name=order.first_name,
            last_name=order.last_name,
            street=order.street,
            city=order.city,
            zip_code=order.postal_code,
            country=order.country,
        )
        self.items = order.cart_data['items']
        self.summary = Decimal(order.cart_data['summary'])
        self.discount = Decimal(order.cart_data['discount_amount'])
        self.shipping = Decimal(order.cart_data['shipping'])
        self.total = Decimal(order.cart_data['total'])
        self.tax_exemption_reason = TAX_EXEMPTION_REASON
        self.qr_data_uri = qr_data_uri

    def as_pdf(self):
        context = {'invoice': self, 'qr_data_uri': self.qr_data_uri}
        html = HTML(string=render_to_string(INVOICE_TEMPLATE, context))
        return html.write_pdf(stylesheets=[CSS(filename=str(INVOICE_CSS))])

    def as_xml(self):
        """Return the invoice as EN 16931 (ZUGFeRD / Factur-X) XML bytes."""
        tax = ZERO

        doc = Document()
        doc.context.guideline_parameter.id = XML_GUIDELINE
        doc.header.id = self.number
        doc.header.type_code = '380'
        doc.header.issue_date_time = self.date

        seller = doc.trade.agreement.seller
        seller.name = self.seller['name']
        seller.address.line_one = self.seller['street']
        seller.address.postcode = self.seller['zip_code']
        seller.address.city_name = self.seller['city']
        seller.address.country_id = self.seller['country']
        seller.tax_registrations.add(TaxRegistration(id=('FC', self.seller['tax_number'])))

        buyer = doc.trade.agreement.buyer
        buyer.name = f"{self.buyer['first_name']} {self.buyer['last_name']}"
        buyer.address.line_one = self.buyer['street']
        buyer.address.postcode = self.buyer['zip_code']
        buyer.address.city_name = self.buyer['city']
        buyer.address.country_id = self.buyer['country'] or self.seller['country']

        for number, item in enumerate(self.items, start=1):
            line = LineItem()
            line.document.line_id = str(number)
            line.product.name = item['product']
            line.agreement.net.amount = Decimal(item['unit_price'])
            line.agreement.net.basis_quantity = (Decimal(1), 'C62')
            line.delivery.billed_quantity = (Decimal(item['quantity']), 'C62')
            line.settlement.trade_tax.type_code = 'VAT'
            line.settlement.trade_tax.category_code = TAX_CATEGORY
            line.settlement.monetary_summation.total_amount = Decimal(item['total_price'])
            doc.trade.items.add(line)

        settlement = doc.trade.settlement
        settlement.currency_code = CURRENCY
        payment_means = PaymentMeans()
        payment_means.type_code = '58'
        payment_means.payee_account.iban = self.seller['iban']
        payment_means.payee_institution.bic = self.seller['bic']
        settlement.payment_means.add(payment_means)
        settlement.payment_reference = self.number

        allowence_charges = ((False, self.discount, 'Rabatt'), (True, self.shipping, 'Versand'))
        for is_charge, amount, reason in allowence_charges:
            if amount:
                entry = TradeAllowanceCharge()
                entry.indicator = is_charge
                entry.actual_amount = amount
                entry.reason = reason
                entry.trade_tax.type_code = 'VAT'
                entry.trade_tax.category_code = TAX_CATEGORY
                settlement.allowance_charge.add(entry)

        trade_tax = ApplicableTradeTax()
        trade_tax.type_code = 'VAT'
        trade_tax.category_code = TAX_CATEGORY
        trade_tax.basis_amount = self.total
        trade_tax.calculated_amount = tax
        trade_tax.exemption_reason = self.tax_exemption_reason
        trade_tax.exemption_reason_code = TAX_EXEMPTION_REASON_CODE
        settlement.trade_tax.add(trade_tax)

        summation = settlement.monetary_summation
        summation.line_total = self.summary
        summation.charge_total = self.shipping
        summation.allowance_total = self.discount
        summation.tax_basis_total = (self.total, CURRENCY)
        summation.tax_total = (tax, CURRENCY)
        summation.grand_total = (self.total, CURRENCY)
        summation.due_amount = self.total

        xml_data = doc.serialize(schema=XML_SCHEMA)
        validate_xml(xml_data, schema=XML_SCHEMA)
        return xml_data

    def as_zugferd_pdf(self):
        """Generate a ZUGFeRD-compliant PDF for the invoice."""
        return generate_from_binary(
            self.as_pdf(),
            self.as_xml(),
            flavor='factur-x',
            level='en16931',
            lang='de-DE'
            )
