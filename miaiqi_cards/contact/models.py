from django.db import models
from simple_page.models import Section


class ContactSection(Section):
    title = models.CharField(max_length=100)
    text = models.TextField(blank=True)
    confirmation_text = models.TextField(blank=True)

    def __str__(self):
        return self.title


class Contact(models.Model):
    email_address = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100, default="")
    last_name = models.CharField(max_length=100, default="")
    street = models.CharField(max_length=200, default="")
    city = models.CharField(max_length=100, default="")
    postal_code = models.CharField(max_length=20, default="")

    def __str__(self):
        return self.email_address


class Message(models.Model):
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE)
    subject = models.CharField(max_length=200)
    body = models.TextField()

    def __str__(self):
        return f'Message from {self.contact}'
