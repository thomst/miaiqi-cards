from django.contrib import admin
from . import models


@admin.register(models.ContactSection)
class ContactAdmin(admin.ModelAdmin):
    list_display = ['title']
    search_fields = ['title']


class ReadOnlyModelAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.Contact)
class ContactRequestAdmin(ReadOnlyModelAdmin):
    list_display = ['email_address']
    search_fields = ['email_address']


@admin.register(models.Message)
class MessageAdmin(ReadOnlyModelAdmin):
    list_display = ['subject', 'contact']
    search_fields = ['subject', 'contact__email_address']
