import json
import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger('secure_ai_chat')
logging.basicConfig(level=logging.INFO, format='%(message)s')


def log_security_event(event: str, severity: str = 'info', **details: Any) -> None:
    payload = {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'event': event,
        'severity': severity,
        **details,
    }
    logger.info(json.dumps(payload, ensure_ascii=False))
