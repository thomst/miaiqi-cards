import smtplib
from datetime import timedelta
from unittest import mock

from django.test import TestCase
from django.utils import timezone
from django.utils.module_loading import import_string
from django_q.models import OrmQ, Schedule
from django_q.scheduler import scheduler
from django_q.signing import SignedPackage

from .mail_retry import MAX_ATTEMPTS, retry_on_temporary_error

ERRORS = dict(
    disconnected=smtplib.SMTPServerDisconnected('gone'),
    temporary=smtplib.SMTPResponseException(451, 'try later'),
    permanent=smtplib.SMTPResponseException(550, 'rejected'),
    other=ValueError('bug'),
)
calls = []


@retry_on_temporary_error
def flaky(failures, error, body=None):
    calls.append(body)
    if len(calls) <= failures:
        raise ERRORS[error]


class RetryOnTemporaryErrorTests(TestCase):
    def setUp(self):
        calls.clear()

    def test_scheduled_retry_preserves_arguments_and_succeeds(self):
        body = "Message with 'quotes', \n and ü"
        before = timezone.now()
        with self.assertLogs('miaiqi_cards.utils.mail_retry', level='WARNING'):
            flaky(1, 'disconnected', body=body)
        scheduled = Schedule.objects.get()
        self.assertEqual(scheduled.schedule_type, Schedule.ONCE)
        self.assertGreaterEqual(scheduled.next_run, before + timedelta(minutes=2))
        self.assertLessEqual(scheduled.next_run, timezone.now() + timedelta(minutes=2))

        Schedule.objects.update(next_run=timezone.now() - timedelta(seconds=1))
        scheduler()
        self.assertFalse(Schedule.objects.exists())
        queued = SignedPackage.loads(OrmQ.objects.get().payload)
        self.assertTrue(queued['ack_failure'])
        self.assertEqual(queued['args'], (1, 'disconnected'))
        self.assertEqual(queued['kwargs'], {'attempt': 2, 'body': body})
        import_string(queued['func'])(*queued['args'], **queued['kwargs'])
        self.assertEqual(calls, [body, body])
        self.assertFalse(Schedule.objects.exists())

    def test_temporary_smtp_reply_uses_exponential_backoff(self):
        for attempt in range(1, MAX_ATTEMPTS):
            with self.subTest(attempt=attempt):
                with mock.patch('miaiqi_cards.utils.mail_retry.schedule') as schedule:
                    before = timezone.now()
                    flaky(100, 'temporary', attempt=attempt)
                self.assertEqual(schedule.call_args.kwargs['attempt'], attempt + 1)
                self.assertEqual(schedule.call_args.kwargs['q_options'], {'ack_failure': True})
                self.assertGreaterEqual(
                    schedule.call_args.kwargs['next_run'],
                    before + timedelta(minutes=2 ** attempt),
                )

    def test_last_attempt_raises_without_scheduling(self):
        with self.assertLogs('miaiqi_cards.utils.mail_retry', level='ERROR'):
            with self.assertRaises(smtplib.SMTPServerDisconnected):
                flaky(100, 'disconnected', attempt=MAX_ATTEMPTS)
        self.assertFalse(Schedule.objects.exists())

    def test_permanent_and_other_errors_are_not_retried(self):
        for error, exception in (
            ('permanent', smtplib.SMTPResponseException),
            ('other', ValueError),
        ):
            with self.subTest(error=error):
                with self.assertLogs('miaiqi_cards.utils.mail_retry', level='ERROR'):
                    with self.assertRaises(exception):
                        flaky(100, error)
                self.assertFalse(Schedule.objects.exists())

    @mock.patch('miaiqi_cards.utils.mail_retry.schedule', side_effect=OSError('queue unavailable'))
    def test_scheduling_failure_is_raised(self, schedule):
        with self.assertRaisesRegex(OSError, 'queue unavailable'):
            flaky(100, 'temporary')
