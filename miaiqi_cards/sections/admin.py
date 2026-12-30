from django.contrib import admin
from . import models


@admin.register(models.TextSection)
class TextSectionAdmin(admin.ModelAdmin):
    list_display = ['title']
    search_fields = ['title']
