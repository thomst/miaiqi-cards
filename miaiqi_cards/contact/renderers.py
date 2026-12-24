from altcha_django import AltchaField
from django.forms.widgets import Media
from django.template.loader import render_to_string
from simple_page import renderers
from . import forms
from . import models


@renderers.register(models.ContactSection)
class ContactRenderer(renderers.SectionRenderer):

    class Media:
        css = dict(all=['css/contact.css'])
        js = ['js/contact.js']

    @property
    def media(self):
        return Media(self.Media) + AltchaField().widget.media

    def get_form_html(self, form=None):
        context = dict(contact=self.section, form=form or forms.ContactForm())
        return render_to_string('contact/contact.html', context, self.request)

    def get_confirmation_html(self):
        context = dict(contact=self.section)
        return render_to_string('contact/confirmation.html', context, self.request)

    def get_context_data(self):
        context = super().get_context_data()
        context['contact_html'] = self.get_form_html()
        return context
