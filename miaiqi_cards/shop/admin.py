from solo.admin import SingletonModelAdmin
from django.contrib import admin
from . import models


@admin.register(models.Shop)
class ShopAdmin(SingletonModelAdmin):
    pass


@admin.register(models.ShopSection)
class ShopSectionAdmin(admin.ModelAdmin):
    list_display = ['title']
    search_fields = ['title']
