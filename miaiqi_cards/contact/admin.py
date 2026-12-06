from django.contrib import admin
from miaiqi_cards.utils.readonly_admin import ReadOnlyModelAdmin
from . import models


@admin.register(models.ContactSection)
class ContactAdmin(admin.ModelAdmin):
    list_display = ['title']
    search_fields = ['title']


@admin.register(models.Contact)
class ContactRequestAdmin(ReadOnlyModelAdmin):
    list_display = ['email_address']
    search_fields = ['email_address']


@admin.register(models.Message)
class MessageAdmin(ReadOnlyModelAdmin):
    list_display = ['subject', 'contact']
    search_fields = ['subject', 'contact__email_address']
