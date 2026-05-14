import logging
import os


DEFAULT_LOG_LEVEL = logging.INFO
LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"


def configure_logging(level: int | str | None = None) -> None:
    """Configure project logging with INFO output by default."""
    resolved_level = _resolve_log_level(level or os.getenv("LOG_LEVEL") or DEFAULT_LOG_LEVEL)

    logging.basicConfig(level=resolved_level, format=LOG_FORMAT)
    root_logger = logging.getLogger()
    root_logger.setLevel(resolved_level)

    formatter = logging.Formatter(LOG_FORMAT)
    for handler in root_logger.handlers:
        handler.setLevel(resolved_level)
        handler.setFormatter(formatter)


def _resolve_log_level(level: int | str) -> int:
    if isinstance(level, int):
        return level

    normalized_level = level.upper()
    resolved_level = getattr(logging, normalized_level, None)
    if isinstance(resolved_level, int):
        return resolved_level

    logging.getLogger(__name__).warning(
        "Unknown log level %r; falling back to INFO",
        level,
    )
    return DEFAULT_LOG_LEVEL
