import logging
import smtplib
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from .models import ContactSection, Contact
from .renderers import ContactRenderer
from . import forms
from . import email
from django_q.tasks import async_task
from django.db import DatabaseError

logger = logging.getLogger(__name__)


@require_GET
def form_view(request, section_id):
    contact = get_object_or_404(ContactSection, pk=section_id)
    renderer = ContactRenderer(contact, request)
    return HttpResponse(renderer.get_form_html())


@require_POST
def submit_view(request, section_id):
    section = get_object_or_404(ContactSection, pk=section_id)
    renderer = ContactRenderer(section, request)
    form = forms.ContactForm(request.POST)

    if form.is_valid():
        email_address = form.cleaned_data['email_address'].lower()
        contact, _ = Contact.objects.get_or_create(email_address=email_address)
        message = contact.message_set.create(
            subject=form.cleaned_data['subject'],
            body=form.cleaned_data['body']
        )
    else:
        return HttpResponse(renderer.get_form_html(form))

    try:
        async_task(
            email.send_contact_mail,
            message.pk,
            q_options=dict(
                ack_failure=True,
                task_name=f'send_contact_mail-{message.pk}'
            )
        )

    except (smtplib.SMTPException, OSError, DatabaseError):
        logger.exception('Sending the contact mail failed.')
        form.add_error(None, 'Die Nachricht konnte nicht gesendet werden.')
        return HttpResponse(renderer.get_form_html(form))

    else:
        return HttpResponse(renderer.get_confirmation_html())
