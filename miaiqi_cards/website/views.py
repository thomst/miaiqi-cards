from django.shortcuts import render


def impressum_view(request):
    return render(request, 'pages/impressum.html')


def shipping_and_payment_view(request):
    return render(request, 'pages/shipping_and_payment.html')