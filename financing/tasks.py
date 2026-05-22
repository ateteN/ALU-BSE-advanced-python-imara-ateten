from celery import shared_task
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_financing_alert(financing_request_id, event_type):
    logger.info(
        f"Alert triggered: financing request {financing_request_id} event={event_type}"
    )
    return {
        'financing_request_id': financing_request_id,
        'event_type': event_type,
        'status': 'alert_queued'
    }