import functools
import logging
import smtplib
from datetime import timedelta

from django.utils import timezone
from django_q.tasks import schedule

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 5


def is_temporary(error):
    if isinstance(error, smtplib.SMTPResponseException):
        # 4xx replies mean "try again later", 5xx are permanent.
        return 400 <= error.smtp_code < 500
    return isinstance(error, (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, OSError))


def retry_on_temporary_error(func):
    """
    Re-enqueue an e-mail task with an exponential delay (2, 4, 8, ... minutes)
    if sending failed with a temporary error. Permanent errors and the error of
    the last attempt are raised as usual.

    Decorate a module-level function submitted to django_q.tasks.async_task:

        @retry_on_temporary_error
        def send_something(...):

    The attempt number is passed to the task as the keyword argument 'attempt'.
    """
    @functools.wraps(func)
    def wrapper(*args, attempt=1, **kwargs):
        task_name = f'{func.__module__}.{func.__qualname__}'
        try:
            return func(*args, **kwargs)
        except Exception as error:
            if not is_temporary(error) or attempt >= MAX_ATTEMPTS:
                # The arguments are not logged: they contain personal data.
                logger.exception('Task %s failed on attempt %s, giving up.', task_name, attempt)
                raise
            delay = timedelta(minutes=2 ** attempt)
            schedule(
                task_name, *args, attempt=attempt + 1,
                next_run=timezone.now() + delay,
                q_options={'ack_failure': True},
                **kwargs,
            )
            logger.warning(
                'Task %s failed on attempt %s with a temporary error (%r), retrying in %s.',
                task_name, attempt, error, delay,
            )
    return wrapper
