from django.urls import path
from simple_page.views import page_view
from django.views.defaults import page_not_found
from . import views


urlpatterns = [
    path('', page_view, name='page'),
    path('favicon.ico/', page_not_found, {'exception': Exception('Favicon not found')}),
    path('impressum/', views.impressum_view, name='impressum'),
    path('versand-und-zahlung/', views.shipping_and_payment_view, name='shipping-and-payment'),
]
