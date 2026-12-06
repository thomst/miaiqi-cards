from ast import literal_eval
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import DatabaseError
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django_q.conf import Conf
from django_q.models import Schedule
from simple_page import renderers
from miaiqi_cards.utils.mail_retry import MAX_ATTEMPTS
from . import forms
from . import models
from .email import send_contact_mail
from .renderers import ContactRenderer

DATA = dict(email_address='visitor@example.com', subject='Hello', body='A message.')


@override_settings(
    CONTACT_RECIPIENT='owner@example.com',
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
)
class ContactTests(TestCase):
    def setUp(self):
        self.section = models.ContactSection.objects.create(
            title='Contact',
            confirmation_text='Thank you!',
        )
        self.url = reverse('contact-submit', args=[self.section.id])

    def test_form_rejects_line_break_in_subject(self):
        form = forms.ContactForm(dict(DATA, subject='Hello\nBcc: a@example.com'))
        self.assertIn('subject', form.errors)

    @patch.object(Conf, 'SYNC', True)
    def test_submit_sends_mail_with_visitor_as_sender(self):
        response = self.client.post(self.url, DATA)
        self.assertContains(response, 'Thank you!')
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.from_email, 'visitor@example.com')
        self.assertEqual(message.to, ['owner@example.com'])
        self.assertEqual(message.reply_to, ['visitor@example.com'])
        self.assertEqual(message.subject, 'Hello')
        self.assertEqual(message.body, 'A message.')
        stored = models.Message.objects.get()
        self.assertEqual(stored.contact.email_address, 'visitor@example.com')
        self.assertEqual(stored.body, 'A message.')

    def test_invalid_submit_redisplays_form_with_errors(self):
        response = self.client.post(self.url, dict(DATA, email_address='nope'))
        self.assertEqual(len(mail.outbox), 0)
        self.assertContains(response, 'class="error"')

    @patch('django.core.mail.EmailMessage.send', side_effect=ConnectionRefusedError('connection refused'))
    def test_send_failure_is_logged_by_task(self, send):
        contact = models.Contact.objects.create(email_address=DATA['email_address'])
        message = contact.message_set.create(subject=DATA['subject'], body=DATA['body'])
        with self.assertLogs('miaiqi_cards.utils.mail_retry', level='ERROR') as logs:
            with self.assertRaises(ConnectionRefusedError):
                send_contact_mail(message.pk, attempt=MAX_ATTEMPTS)
        self.assertIn('send_contact_mail', logs.output[0])

        with patch.object(Conf, 'SYNC', True), self.assertLogs('miaiqi_cards.utils.mail_retry', level='WARNING'):
            response = self.client.post(self.url, DATA)
        self.assertContains(response, 'Thank you!')
        scheduled = Schedule.objects.get()
        retried = models.Message.objects.exclude(pk=message.pk).get()
        self.assertEqual(literal_eval(scheduled.args), (retried.pk,))
        self.assertEqual(literal_eval(scheduled.kwargs), {
            'attempt': 2, 'q_options': {'ack_failure': True},
        })

    @patch('miaiqi_cards.contact.views.async_task', side_effect=OSError('queue unavailable'))
    def test_enqueue_failure_shows_error(self, task):
        with self.assertLogs('miaiqi_cards.contact.views', level='ERROR'):
            response = self.client.post(self.url, DATA)
        self.assertContains(response, 'konnte nicht gesendet werden')

    @patch('miaiqi_cards.contact.views.async_task', side_effect=DatabaseError('database unavailable'))
    def test_database_enqueue_failure_shows_error(self, task):
        with self.assertLogs('miaiqi_cards.contact.views', level='ERROR'):
            response = self.client.post(self.url, DATA)
        self.assertContains(response, 'konnte nicht gesendet werden')

    def test_submit_requires_post(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_contact_messages_are_read_only_in_admin(self):
        contact = models.Contact.objects.create(email_address=DATA['email_address'])
        message = contact.message_set.create(subject=DATA['subject'], body=DATA['body'])
        get_user_model().objects.create_superuser('admin', 'admin@example.com', 'pw')
        self.client.force_login(get_user_model().objects.get(username='admin'))

        self.assertEqual(self.client.get('/admin/contact/message/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin/contact/message/{message.pk}/change/').status_code, 200)
        self.assertEqual(self.client.get('/admin/contact/message/add/').status_code, 403)
        self.assertEqual(self.client.post(f'/admin/contact/message/{message.pk}/delete/', {'post': 'yes'}).status_code, 403)

    def test_form_view_renders_form(self):
        response = self.client.get(reverse('contact-form', args=[self.section.id]))
        self.assertContains(response, 'name="body"')

    def test_registered_renderer_renders_section(self):
        request = RequestFactory().get('/')
        renderer_cls = renderers.get_renderer(self.section)
        self.assertIs(renderer_cls, ContactRenderer)
        renderer = renderer_cls(self.section, None, None, request)
        html = renderer.render()
        self.assertIn('<h2>Contact</h2>', html)
        self.assertIn('<div class="contact">', html)
        self.assertIn('contact.css', str(renderer.media))
        self.assertIn('contact.js', str(renderer.media))
