from django.db import models
from django.urls import reverse
from miaiqi_cards.postcards.models import GallerySection, SetsSection
from miaiqi_cards.contact.models import ContactSection
from miaiqi_cards.sections.models import TextSection
from miaiqi_cards.shop.models import ShopSection
from miaiqi_cards.welcome.models import WelcomeSection
from simple_page.models import Page


class MiaiqiCardsPage(Page):
    REGIONS = [('main', 'Main Region')]
    REGION_SECTIONS = {
        'main': [
            WelcomeSection,
            TextSection,
            GallerySection,
            SetsSection,
            ShopSection,
            ContactSection,
        ],
    }
    description = models.TextField(blank=True)

    def get_absolute_url(self):
        return reverse('page')


class Impressum(Page):
    class Meta:
        proxy = True

    def get_absolute_url(self):
        return reverse('info-page', kwargs={'slug': self.slug})


class ShippingAndPayment(Page):
    class Meta:
        proxy = True

    def get_absolute_url(self):
        return reverse('info-page', kwargs={'slug': self.slug})
