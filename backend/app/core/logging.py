"""Structured logging configuration for Compliance Shadow."""

import logging
import sys

LOGGER_NAME = "compliance_shadow"


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure and return the application logger.

    Uses a single stream handler with a consistent, parseable format. Calling
    repeatedly is idempotent — it will not stack duplicate handlers.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(log_level)

    if not any(
        isinstance(handler, logging.StreamHandler) and handler.stream is sys.stdout
        for handler in logger.handlers
    ):
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s %(name)s request_id=%(request_id)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    logger.propagate = False
    return logger


# Shared application logger.
logger = configure_logging()


class RequestIdFilter(logging.Filter):
    """Injects a ``request_id`` field onto every log record (default ``-``)."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = getattr(record, "request_id", "-")
        return True


logger.addFilter(RequestIdFilter())
