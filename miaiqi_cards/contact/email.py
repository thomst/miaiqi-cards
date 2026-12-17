from django.conf import settings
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
    message = Message.objects.get(pk=message_id)
    email = EmailMessage(
        subject=message.subject,
        body=message.body,
        from_email=message.contact.email_address,
        to=[settings.SHOP_EMAIL],
        reply_to=[message.contact.email_address],
    )
    email.send()
