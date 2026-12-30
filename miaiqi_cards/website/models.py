from django.db import models
from django.urls import reverse
from miaiqi_cards.postcards.models import GallerySection, SetsSection
from miaiqi_cards.contact.models import ContactSection
from miaiqi_cards.sections.models import TextSection, FooterSection
from miaiqi_cards.shop.models import ShopSection
from miaiqi_cards.welcome.models import WelcomeSection
from simple_page.models import Page


class MiaiqiCardsPage(Page):
    REGIONS = [
        ('main', 'Main Region'),
        ('footer', 'Footer'),
    ]
    REGION_SECTIONS = {
        'main': [
            WelcomeSection,
            TextSection,
            GallerySection,
            SetsSection,
            ShopSection,
            ContactSection,
        ],
        'footer': [FooterSection],
    }
    description = models.TextField(blank=True)

    def get_section(self, section_class):
        for section in self.sections.select_subclasses():
            if isinstance(section, section_class):
                return section
        return None

    @property
    def shop_section(self):
        return self.get_section(ShopSection)

    @property
    def contact_section(self):
        return self.get_section(ContactSection)

    def get_absolute_url(self):
        return reverse('page')


class InfoPageMixin:
    REGIONS = [
        ('main', 'Main Region'),
        ('footer', 'Footer'),
    ]
    REGION_SECTIONS = {
        'main': None,
        'footer': [FooterSection],
    }

    class Meta:
        proxy = True

    def get_absolute_url(self):
        return reverse('info-page', kwargs={'slug': self.slug})


class Impressum(InfoPageMixin, Page):
    pass


class ShippingAndPayment(InfoPageMixin, Page):
    pass
