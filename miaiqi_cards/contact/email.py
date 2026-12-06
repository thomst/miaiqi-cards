from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage
from .models import Message
from ..utils import retry_on_temporary_error


@retry_on_temporary_error
def send_contact_mail(message_id):
    """
    Send the contact message to the configured recipient, using the
    visitor's email address as sender. The mail is sent with django's
    standard EMAIL_* settings.
    """
    if not settings.CONTACT_RECIPIENT:
        raise ImproperlyConfigured('The CONTACT_RECIPIENT setting is empty.')

    message = Message.objects.get(pk=message_id)

    email = EmailMessage(
        subject=message.subject,
        body=message.body,
        from_email=message.contact.email_address,
        to=[settings.CONTACT_RECIPIENT],
        reply_to=[message.contact.email_address],
    )
    email.send()
