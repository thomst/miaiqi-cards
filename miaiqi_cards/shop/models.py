import csv
from io import StringIO
from decimal import Decimal
from solo.models import SingletonModel
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from miaiqi_cards.shop.csv import LexwareCSV
from simple_page.models import Section
from miaiqi_cards.postcards.models import Postcard, PostcardSet


class Shop(SingletonModel):
    privacy_policy = models.FileField(upload_to='legal_documents')
    terms_and_conditions = models.FileField(upload_to='legal_documents')
    cancellation_policy = models.FileField(upload_to='legal_documents')
    model_withdrawal_form = models.FileField(upload_to='legal_documents')

    @property
    def seller(self):
        return settings.SELLER

    @property
    def shop_email(self):
        return settings.SHOP_EMAIL


class ShopSection(Section):
    title = models.CharField(max_length=100)
    description_text = models.TextField()
    order_text = models.TextField(blank=True)
    checkout_text = models.TextField(blank=True)
    confirmation_text = models.TextField(blank=True)

    def __str__(self):
        return self.title


class ProductQuerySet(models.QuerySet):
    def as_csv(self):
        """Return all products as CSV string."""
        output = StringIO()
        writer = csv.writer(output)
        csv_data = LexwareCSV(self.all())
        writer.writerow(csv_data.header)
        for row in csv_data:
            writer.writerow(row)
        return output.getvalue()


class ProductManager(models.Manager):
    def get_queryset(self):
        return ProductQuerySet(self.model, using=self._db)

    def get_from_content(self, content):
        """Return the product of a postcard or postcard set."""
        return self.get(
            content_type=ContentType.objects.get_for_model(content),
            object_id=content.pk,
        )


class Product(models.Model):
    POSTCARD_PRICE = Decimal("2.50")
    SET_POSTCARD_PRICE = Decimal("2.00")

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        limit_choices_to=models.Q(
            app_label=Postcard._meta.app_label,
            model__in=(Postcard._meta.model_name, PostcardSet._meta.model_name),
        ),
    )
    object_id = models.PositiveBigIntegerField()
    content = GenericForeignKey('content_type', 'object_id')

    objects = ProductManager()

    @property
    def price(self):
        if self.content_type.model == Postcard._meta.model_name:
            return self.POSTCARD_PRICE
        else:
            count = self.content.postcards.count()
            price = self.SET_POSTCARD_PRICE * count
            return round(price, 2)

    @property
    def article_number(self):
        if isinstance(self.content, Postcard):
            return f'PC-{self.content.pk:0>3}'
        else:
            return f'SET-{self.content.pk:0>3}'

    def __str__(self):
        if isinstance(self.content, Postcard):
            return self.content.title
        else:
            return f'{self.content.title} ({self.content.postcards.count()} cards)'

    class Meta:
        unique_together = (('content_type', 'object_id'),)
