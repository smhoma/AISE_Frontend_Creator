import logging

from app import create_interface
from app.ui import CUSTOM_CSS, make_theme
from core.config import Settings
from core.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)


if __name__ == "__main__":
    settings = Settings.from_env()
    logger.info("Launching Screenshot-to-Frontend VLM Robot")
    try:
        create_interface().launch(
            server_name=settings.GRADIO_SERVER_NAME,
            server_port=settings.GRADIO_SERVER_PORT,
            theme=make_theme(),
            css=CUSTOM_CSS,
        )
    except Exception:
        logger.critical("Failed to launch Screenshot-to-Frontend interface", exc_info=True)
        raise
