from collections import OrderedDict
from django.utils.text import slugify
from miaiqi_cards.postcards.models import Postcard


class LexwareCSV(list):
    """Represents a line in a Lexware CSV export for a product."""

    FORMAT = OrderedDict([
        ('Artikelnummer', None),
        ('GTIN/EAN', ''),
        ('Bezeichnung', None),
        ('Beschreibung', None),
        ('Notiz', ''),
        ('Einheit', 'Stück'),
        ('Steuerart', 'USt 0%'),
        ('VK (Netto)', '{str(product.price).replace(".", ",")}'),
    ])

    def __init__(self, articles):
        for article in articles:
            row = []
            for k, v in self.FORMAT.items():
                row.append(self._get_value(k, article))
            self.append(row)

    def _get_value(self, label, article):
        method = f'_get_{slugify(label).replace("-", "_")}'
        if hasattr(self, method):
            return getattr(self, method)(article)
        else:
            return self.FORMAT[label]

    def _get_artikelnummer(self, article):
        return article.article_number

    def _get_vk_netto(self, article):
        return str(article.price).replace('.', ',')

    def _get_bezeichnung(self, article):
        return article.content.title

    def _get_beschreibung(self, article):
        if article.content_type.model == Postcard._meta.model_name:
            return 'Postkarte'
        else:
            return f'{article.content.postcards.count()}er-Set Postkarten'

    @property
    def header(self):
        return self.FORMAT.keys()
