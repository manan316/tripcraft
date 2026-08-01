"""
Structured JSON logging via structlog.
Tracks request ID, latency, upstream API call counts, cache hit/miss ratio.
"""

import logging
import structlog


def setup_logging() -> None:
    """Configure structlog for JSON-structured logging."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "tripcraft") -> structlog.BoundLogger:
    """Get a named structured logger."""
    return structlog.get_logger(name)
