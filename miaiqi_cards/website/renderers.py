from simple_page import renderers
from django.conf import settings
from . import models


@renderers.register(models.MiaiqiCardsPage)
class MiaiqiCardsPageRenderer(renderers.PageRenderer):
    class Media:
        css = dict(all=[
            'css/miaiqi_cards.css',
            'css/sections.css',
            'css/footer.css',
            ])


@renderers.register(models.ShippingAndPayment)
class ShippingAndPaymentRenderer(renderers.PageRenderer):
    class Media:
        css = dict(all=[
            'css/info_page.css',
            'css/footer.css',
            ])


@renderers.register(models.Impressum)
class ImpressumRenderer(renderers.PageRenderer):
    class Media:
        css = dict(all=[
            'css/info_page.css',
            'css/footer.css',
            ])

    def get_context_data(self):
        context = super().get_context_data()
        context['seller'] = settings.SELLER
        return context
