from django.contrib import admin
from miaiqi_cards.utils.readonly_admin import ReadOnlyModelAdmin
from . import models


@admin.register(models.Order)
class OrderAdmin(ReadOnlyModelAdmin):
    list_display = ['invoice_number', 'first_name', 'last_name', 'email_address']
    search_fields = ['invoice_number', 'last_name', 'email_address']
